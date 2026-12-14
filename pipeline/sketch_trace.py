"""Trace a course drawn by hand on paper (design chat, 2026-12-14): the shapes follow the centre
of the pen lines, so every edge sits on the line that was drawn.

    python3 pipeline/sketch_trace.py <id>

Input, in data/<id>/sketch/:
    sketch.jpg   the page, photographed and straightened (the page fills the picture)
    seeds.json   what each drawn shape is: {"shapes": {name: {"kind": green|fairway|bunker|tee|water,
                 "hole": n, "seeds": [[x, y], ...], "path": [[x, y], ...]}}, "pins": {hole: [x, y]},
                 "erase": [polygon, ...], "lines": [[[x0, y0], [x1, y1]], ...]} in page pixels.
                 A seed is a point inside the shape; a path is a line down the middle of a long shape
                 (the creek) - every piece of it the path crosses belongs to it. "erase" takes out
                 marks that are no outline (hatching that touches one); "lines" closes by hand a gap
                 too wide to close by itself.
Output:
    data/<id>/sketch/shapes.json      the shapes as polygons (page pixels, y down), the pins
    data/<id>/build/sketch/*.png      the drawing beside the trace, for checking every shape

How (each step has its constants below):
1. Pen: how much darker than the paper each pixel is, without the paper's own lines - a ruled
   line is long, straight, level and about as dark as itself (pen is darker than the ruled line it
   crosses); the red margin goes by its colour. Stipple dots are taken out.
2. Centre lines: the skeleton of the pen. Small pieces (marks) go; short spurs and level stubs of
   ruled lines are cut, so every loose end left is the end of a stroke.
3. Gaps: two loose ends that point at each other are joined; a loose end that runs into the side
   of another line close ahead is carried on to it. The page edge closes what runs off it.
4. Faces: the paper between the lines. A shape is the faces under its seeds (and along its path),
   with the line round it; slivers between it and a line a few px away go with it. Where marks
   cut a shape into pieces its whole outline is taken, if that outline holds no other seed. A
   bunker is its silhouette (the curls of its outline closed).
"""
from __future__ import annotations

import json
import math
import sys
from collections import deque
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage as ndi
from skimage.morphology import skeletonize

ROOT = Path(__file__).resolve().parent.parent
K = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))  # noqa: E731
N8 = np.ones((3, 3), int)
OFFS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]

INK = 48             # darkness (0-255) above the paper's that counts as pen
RULED_TYPICAL = 135  # a level line no darker than this is a ruled line ...
LONG = 91            # ... and so is a darker one that runs on this far, straight and level (px)
DOT_AREA = 45        # px of ink: a stipple dot is no bigger than this ...
DOT_SPAN = 8         # ... and no wider (a short piece of a faint outline is longer)
MIN_PIECE = 35       # px of centre line: a smaller piece on its own is a mark, not an outline
LEVEL_SPUR = 45      # px: a level spur up to this long is a ruled line's stub
MIN_END = 12         # px from a loose end back to where it meets another line: shorter is a spur
BRIDGE_PIECE = 30    # px: a smaller piece may only close itself
BAND_PIECE = 40000   # px: a face on a path bigger than this is the ground beside the shape
BUNKER_CLOSE = 11    # px: a bunker's inlets narrower than this are the curls of its outline
LEAK = 200000        # px: a shape this big ran out through a gap (reported; add a seed or a line)


def line_kernel(L, deg):
    k = np.zeros((L, L), np.uint8)
    c = L // 2
    dx, dy = math.cos(math.radians(deg)) * c, math.sin(math.radians(deg)) * c
    cv2.line(k, (int(round(c - dx)), int(round(c - dy))), (int(round(c + dx)), int(round(c + dy))), 1, 1)
    return k


def pen_darkness(img, L=31):
    """How much darker than the paper each pixel is, without the paper's own lines. A ruled line is
    a long, straight, level line about as dark as the pixel itself: its darkness is taken off. A pen
    stroke is darker than the ruled line it crosses, and a level pen stroke is darker than any ruled
    line, so pen keeps its darkness. The red margin lines go by their colour."""
    im = img.astype(np.int16)
    V = im.max(axis=2)
    red = im[..., 2] - np.maximum(im[..., 0], im[..., 1])
    paper = cv2.medianBlur(cv2.dilate(V.astype(np.uint8), K(9)), 31).astype(np.int16)
    d8 = np.clip(paper - V, 0, 255).astype(np.uint8)
    resp = np.zeros_like(d8)
    long_ = np.zeros_like(d8)
    for deg in (-8, -5, -2.5, 0, 2.5, 5, 8):
        resp = np.maximum(resp, cv2.morphologyEx(d8, cv2.MORPH_OPEN, line_kernel(L, deg)))
        long_ = np.maximum(long_, cv2.morphologyEx(d8, cv2.MORPH_OPEN, line_kernel(LONG, deg)))
    d, resp, long_ = d8.astype(np.int16), resp.astype(np.int16), long_.astype(np.int16)
    # on a ruled line: a level line about as dark as the pixel, which also runs on for LONG px about
    # as dark (how dark a ruled line looks depends on the light on the page, so no fixed level)
    ruled = (resp >= 50) & (d <= resp + 35) & ((resp <= RULED_TYPICAL) | (long_ >= resp - 25))
    pen = np.where(ruled, d - resp, d)
    pen[(red > 12) & (d < 150)] = 0
    return pen


def centre_lines(img, erase=(), ink_level=INK):
    pen = pen_darkness(img)
    raw = pen > ink_level
    # stipple: dots of ink on their own (a bunker's sand) - taken out before they can join up
    # (counted on the ink grown by 2 px, so a stroke broken into bits - where a ruled line was taken
    # off along it - stays one piece)
    grown = cv2.dilate(raw.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    lab, n = ndi.label(grown, N8)
    objs = ndi.find_objects(lab)
    area = np.bincount(lab[raw])
    area = np.pad(area, (0, n + 1 - len(area)))
    dots = [i + 1 for i, o in enumerate(objs) if area[i + 1] <= DOT_AREA and max(o[0].stop - o[0].start, o[1].stop - o[1].start) <= DOT_SPAN + 4]
    raw &= ~np.isin(lab, dots)
    ink = cv2.morphologyEx(raw.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)
    for poly in erase:  # marks that are not outlines (config "erase")
        m = np.zeros(ink.shape, np.uint8)
        cv2.fillPoly(m, [np.array(poly, np.int32)], 1)
        ink &= ~m.astype(bool)
    sk = skeletonize(ink)
    # marks that are no outline - stipple, the wave marks in the creek, specks - are small pieces on
    # their own: they would split a shape (a bunker's sand) into bits
    lab, n = ndi.label(sk, N8)
    sizes = np.asarray(ndi.sum(sk, lab, range(1, n + 1)))
    sk = sk & np.isin(lab, 1 + np.nonzero(sizes >= MIN_PIECE)[0])
    return sk, pen, ink


RING = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]


def crossing(sk):
    """Crossing number of each pixel: 1 at a line's end, 2 along it, 3+ where lines meet
    (counted round the 8 neighbours, so a skeleton's little corner triangles still count right)."""
    p = np.pad(sk, 1).astype(np.int8)
    H, W = sk.shape
    ring = [p[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] for dy, dx in RING]
    t = sum(((ring[i] == 0) & (ring[(i + 1) % 8] == 1)).astype(np.int8) for i in range(8))
    return np.where(sk, t, 0)


def endpoints(sk):
    return np.argwhere(crossing(sk) == 1)


def walk(sk, start, steps):
    """Skeleton pixels within `steps` of start along the skeleton (BFS), with their distances."""
    seen = {tuple(start): 0}
    q = deque([tuple(start)])
    H, W = sk.shape
    while q:
        p = q.popleft()
        if seen[p] >= steps:
            continue
        for dy, dx in OFFS:
            r = (p[0] + dy, p[1] + dx)
            if 0 <= r[0] < H and 0 <= r[1] < W and sk[r] and r not in seen:
                seen[r] = seen[p] + 1
                q.append(r)
    return seen


def branch_from(sk, cn, e, limit):
    """The pixels from a line's end back to where it meets another line (at most `limit`), and
    whether it got there (False: a piece on its own)."""
    H, W = sk.shape
    path, seen, frontier = [tuple(e)], {tuple(e)}, [tuple(e)]
    while frontier and len(path) <= limit:
        nxt = []
        for p in frontier:
            for dy, dx in OFFS:
                r = (p[0] + dy, p[1] + dx)
                if 0 <= r[0] < H and 0 <= r[1] < W and sk[r] and r not in seen:
                    seen.add(r)
                    if cn[r] >= 3:
                        return path, True  # reached the line it hangs off
                    nxt.append(r)
        path.extend(nxt)
        frontier = nxt
    return path, bool(frontier)


def prune(sk, length=10, rounds=2):
    """Short spurs off a line (a blobby stroke end forks; stipple touching an outline; hatch ticks)
    are cut, so every loose end left is the end of a real stroke."""
    sk = sk.copy()
    for _ in range(rounds):
        cn = crossing(sk)
        cut = []
        for e in np.argwhere(cn == 1):
            path, joined = branch_from(sk, cn, e, LEVEL_SPUR)
            if not joined:
                continue  # a piece on its own (kept as a mark), or a long line
            if len(path) <= length:
                cut.extend(path)
            elif len(path) <= LEVEL_SPUR:
                # a longer spur lying level is the stub of a ruled line where it meets a stroke
                (y0, x0), (y1, x1) = path[0], path[-1]
                if abs(y1 - y0) <= 0.3 * abs(x1 - x0):
                    cut.extend(path)
        if not cut:
            break
        for p in cut:
            sk[p] = False
    return sk


def end_direction(sk, e, back=10, own=30):
    """Which way a line is going at its loose end (unit vector, rows/cols), and the pixels near it
    along the line."""
    near = walk(sk, e, own)
    top = max(near.values())
    if top < 4:
        return None, near  # a speck
    far = [p for p, k in near.items() if k >= min(back, top)]
    u = e - np.mean(far, axis=0)
    L = np.hypot(*u)
    return (u / L if L else None), near


def bridge(sk, reach=24, reach_side=15, max_angle=50):
    """Close the gaps in outlines. Two loose ends that point at each other are joined (up to `reach`
    px); a loose end that runs into the side of another line is carried on to it only when that
    line is close (`reach_side`): a flagpole or hatch tick ending near an outline is left alone."""
    out = sk.copy()
    pts = np.argwhere(sk)
    from scipy.spatial import cKDTree
    tree = cKDTree(pts)
    added = []
    cos_max = math.cos(math.radians(max_angle))
    cn = crossing(sk)
    comp, _ = ndi.label(sk, N8)
    comp_size = np.bincount(comp.ravel())
    ends = {}
    for e in endpoints(sk):
        path, joined = branch_from(sk, cn, e, MIN_END)
        if joined and len(path) < MIN_END:
            continue  # a spur, not a stroke's end
        u, near = end_direction(sk, e)
        if u is not None:
            ends[tuple(e)] = (u, near)
    end_tree = cKDTree(np.array(list(ends))) if ends else None
    end_list = list(ends)
    done = set()
    for e, (u, near) in ends.items():
        if e in done:
            continue
        ea = np.array(e)
        # a small piece on its own (a tee box, a hole number) may only close itself
        own_only = comp_size[comp[e]] < BRIDGE_PIECE
        best = None
        # 1. another loose end, pointing back this way
        for j in end_tree.query_ball_point(ea, reach):
            f = end_list[j]
            if f == e or f in near or (own_only and comp[f] != comp[e]):
                continue
            v = np.array(f) - ea
            dist = np.hypot(*v)
            if dist == 0 or np.dot(u, v) / dist < cos_max or np.dot(ends[f][0], -v) / dist < math.cos(math.radians(75)):
                continue
            score = dist * (1 + 2 * (1 - np.dot(u, v) / dist))
            if best is None or score < best[0]:
                best = (score, f)
        # 2. the side of a line close ahead
        if best is None:
            for j in tree.query_ball_point(ea, reach_side):
                c = tuple(pts[j])
                if c in near or (own_only and comp[c] != comp[e]):
                    continue
                v = np.array(c) - ea
                dist = np.hypot(*v)
                if dist == 0 or np.dot(u, v) / dist < cos_max:
                    continue
                score = dist * (1 + 2 * (1 - np.dot(u, v) / dist))
                if best is None or score < best[0]:
                    best = (score, c)
        if best is not None:
            c = best[1]
            cv2.line(out.view(np.uint8), (int(e[1]), int(e[0])), (int(c[1]), int(c[0])), 1, 1)
            added.append(((int(e[1]), int(e[0])), (int(c[1]), int(c[0]))))
            done.add(e)
            done.add(c)
    return out.astype(bool), added


def faces(lines):
    """The paper between the lines (4-connected, so an 8-connected line can't be crossed)."""
    free = ~lines
    lab, n = ndi.label(free)  # default structure: 4-connected
    return lab, n


def shapes_from(lines, cfg):
    """Each shape: the faces under its seeds, with the line round them, holes filled. Where marks
    inside an outline (stipple run together, a flag) cut the inside into pieces, the whole of the
    outline is taken instead - as long as that outline holds no other shape's seed."""
    lab, n = faces(lines)
    sizes = np.bincount(lab.ravel())
    lines_lab, nl = ndi.label(lines, N8)
    seeds_of = {name: [tuple(p) for p in s['seeds']] for name, s in cfg['shapes'].items()}
    out, notes = {}, {}
    for name, s in cfg['shapes'].items():
        ids = set()
        pts = [tuple(p) for p in s['seeds']]
        # a band (the creek): a line of seeds down its middle, every 4 px; the faces it crosses
        # that are no bigger than a piece of the band
        path = s.get('path', [])
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            k = max(1, int(math.hypot(x1 - x0, y1 - y0) // 4))
            for t in range(k + 1):
                x, y = int(round(x0 + (x1 - x0) * t / k)), int(round(y0 + (y1 - y0) * t / k))
                if lab[y, x] and sizes[lab[y, x]] < BAND_PIECE:
                    ids.add(int(lab[y, x]))
        for x, y in pts:
            f = lab[y, x]
            if f == 0:  # on a line: the biggest face next to it
                win = lab[max(0, y - 3):y + 4, max(0, x - 3):x + 4]
                vals = [v for v in np.unique(win) if v]
                f = max(vals, key=lambda v: sizes[v]) if vals else 0
            if f:
                ids.add(int(f))
        m = np.isin(lab, list(ids))
        # the line round the faces, and any line within a few px of them (a double-drawn edge, a
        # wave mark against a bank): slivers between them are filled with the shape
        ring = lines & cv2.dilate(m.astype(np.uint8), K(15 if s["kind"] == "water" else 5)).astype(bool)
        a = ndi.binary_fill_holes(m | ring)
        how = 'faces'
        if a.sum() > LEAK:
            how = 'LEAK'
        else:
            comps = [c for c in np.unique(lines_lab[ring]) if c]
            whole = ndi.binary_fill_holes(np.isin(lines_lab, comps))
            others = [p for k, ps in seeds_of.items() if k != name for p in ps if whole[p[1], p[0]]]
            if whole.sum() > a.sum() and not others and whole.sum() < 4 * a.sum() + 2000:
                a, how = whole, 'outline'
        if s['kind'] == 'bunker' and how != 'LEAK':
            # a bunker drawn with curls and scallops: its silhouette (inlets a few px wide closed)
            a = ndi.binary_fill_holes(cv2.morphologyEx(a.astype(np.uint8), cv2.MORPH_CLOSE, K(BUNKER_CLOSE)).astype(bool))
        # no 1-px tails (a ruled line's stub or a flagpole along the outline)
        a = cv2.morphologyEx(a.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
        out[name] = a
        notes[name] = (how, int(m.sum()))
    return out, notes, lab


def polygon(mask, eps=0.7, sigma=1.2):
    """The shape's outline: its outer contour, smoothed a little along its length (the pixel steps
    of the centre line, not the wobble of the hand) and simplified."""
    cnts, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cnts, key=cv2.contourArea).reshape(-1, 2).astype(float)
    if len(c) > 12:
        c = np.stack([ndi.gaussian_filter1d(c[:, 0], sigma, mode="wrap"), ndi.gaussian_filter1d(c[:, 1], sigma, mode="wrap")], 1)
    c = cv2.approxPolyDP(c.astype(np.float32).reshape(-1, 1, 2), eps, True).reshape(-1, 2)
    return [[round(float(x), 1), round(float(y), 1)] for x, y in c]


KIND_COL = {"green": (0, 160, 0), "fairway": (60, 200, 120), "bunker": (0, 150, 255), "tee": (200, 0, 200), "water": (255, 120, 0)}
KIND_FILL = {"green": (60, 200, 60), "fairway": (150, 235, 150), "bunker": (120, 220, 245), "tee": (210, 130, 240), "water": (235, 160, 80)}


def review(img, cfg, shapes, out_dir: Path):
    """The drawing beside the trace (whole page, and in four parts at full size)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    over = (img * 0.7 + 255 * 0.3).astype(np.uint8)
    for kind in ("fairway", "water", "green", "bunker", "tee"):
        for name, s in cfg["shapes"].items():
            if s["kind"] == kind and shapes[name].sum() < LEAK:
                m = shapes[name]
                over[m] = (over[m] * 0.55 + np.array(KIND_FILL[kind]) * 0.45).astype(np.uint8)
    for name, s in cfg["shapes"].items():
        if shapes[name].sum() < LEAK:
            cnts, _ = cv2.findContours(shapes[name].astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            cv2.drawContours(over, cnts, -1, KIND_COL[s["kind"]], 1)
    H, W = img.shape[:2]
    cv2.imwrite(str(out_dir / "page.png"), cv2.hconcat([img, over]))
    for i, (y0, y1) in enumerate(((0, H // 2 + 20), (H // 2 - 20, H))):
        for j, (x0, x1) in enumerate(((0, W // 2 + 20), (W // 2 - 20, W))):
            cv2.imwrite(str(out_dir / f"part_{i}{j}.png"), cv2.hconcat([img[y0:y1, x0:x1], over[y0:y1, x0:x1]]))


def trace(img, cfg):
    sk, pen, ink = centre_lines(img, cfg.get("erase", []))
    sk = prune(sk)
    sk[0, :] = sk[-1, :] = sk[:, 0] = sk[:, -1] = True  # the page edge closes what runs off it
    lines, added = bridge(sk)
    for a, b in cfg.get("lines", []):
        cv2.line(lines.view(np.uint8), tuple(a), tuple(b), 1, 1)
    shapes, notes, _ = shapes_from(lines, cfg)
    return shapes, notes, lines, added


def main(argv):
    if len(argv) != 1:
        sys.exit(__doc__)
    cid = argv[0]
    sdir = ROOT / "data" / cid / "sketch"
    img = cv2.imread(str(sdir / "sketch.jpg"))
    cfg = json.load(open(sdir / "seeds.json"))
    shapes, notes, lines, added = trace(img, cfg)
    leaks = [k for k, (how, _) in notes.items() if how == "LEAK"]
    out = {"page_px": [img.shape[1], img.shape[0]],
           "note": "traced from the drawing (sketch.jpg) by pipeline/sketch_trace.py: page pixels, y down",
           "shapes": [{"name": name, "kind": s["kind"], "hole": s.get("hole", 0), "poly": polygon(shapes[name])}
                      for name, s in cfg["shapes"].items() if name not in leaks],
           "pins": cfg.get("pins", {}), "hatch": cfg.get("hatch", {})}
    json.dump(out, open(sdir / "shapes.json", "w"), indent=0)
    review(img, cfg, shapes, ROOT / "data" / cid / "build" / "sketch")
    for k, (how, face) in notes.items():
        print(f"[trace] {k:10s} {how:8s} {int(shapes[k].sum()):7d} px")
    print(f"[trace] {len(out['shapes'])} shapes, {len(added)} gaps closed; review: data/{cid}/build/sketch/")
    if leaks:
        print(f"[trace] OPEN (ran out through a gap - add a seed, a path or a line): {', '.join(leaks)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
