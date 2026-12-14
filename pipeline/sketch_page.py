"""Straighten the photo of a drawn course into the page the tracer reads (design chat, 2026-12-14).

    python3 pipeline/sketch_page.py <id> <photo> [--corners X,Y X,Y X,Y X,Y] [--width 1100] [--height H]

Finds the sheet's drawing area in the photo - the white paper, below a printed header if there is
one - as four straight edges (a thumb over a corner doesn't matter: each edge is fitted to what
can be seen of it), or takes the four corners given (top-left, top-right, bottom-right,
bottom-left, in the photo's pixels as it stands upright). Writes:

    data/<id>/sketch/sketch.jpg    the page, straightened (`--width` px wide; the height from the
                                   sheet's sides, or `--height`)
    data/<id>/sketch/page.json     the corners used and the size, so it can be redone
    data/<id>/build/sketch/corners.png   the photo with the corners drawn, to check them

Check corners.png before tracing: the corners should sit on the sheet's corners (under the
header, if the pad has one). If they don't, read the four corners off it and pass --corners.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent


def load_upright(path: Path) -> np.ndarray:
    """The photo the way it was taken (phones store it turned and say so in EXIF)."""
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    return cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)


def find_corners(img: np.ndarray) -> np.ndarray:
    """The sheet's white drawing area as four corners (TL, TR, BR, BL), from four fitted edges."""
    H, W = img.shape[:2]
    k = 1000 / max(H, W)
    small = cv2.resize(img, (int(W * k), int(H * k)), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    paper = ((hsv[..., 2] > 150) & (hsv[..., 1] < 45)).astype(np.uint8)
    # the pen and the ruled lines are dark: close them into the paper
    paper = cv2.morphologyEx(paper, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(paper, 4)
    if n < 2:
        raise SystemExit("[page] no white sheet found: pass --corners")
    big = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    mask = (lab == big).astype(np.uint8)
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    pts = max(cnts, key=cv2.contourArea).reshape(-1, 2).astype(float)
    cx, cy = pts.mean(axis=0)
    # each boundary point belongs to the side it faces; fit a line to each side's points, robustly
    ang = np.degrees(np.arctan2(pts[:, 1] - cy, pts[:, 0] - cx))
    hw, hh = (pts[:, 0].max() - pts[:, 0].min()) / 2, (pts[:, 1].max() - pts[:, 1].min()) / 2
    corner_ang = math.degrees(math.atan2(hh, hw))
    sides = {
        "top": (ang < -corner_ang) & (ang > -180 + corner_ang),
        "bottom": (ang > corner_ang) & (ang < 180 - corner_ang),
        "left": (ang > 180 - corner_ang) | (ang < -180 + corner_ang),
        "right": (ang > -corner_ang) & (ang < corner_ang),
    }
    lines = {}
    for name, sel in sides.items():
        p = pts[sel]
        # keep the middle of each side (away from the corners, where a thumb or a curl bends it)
        if name in ("top", "bottom"):
            lo, hi = np.percentile(p[:, 0], [15, 85])
            p = p[(p[:, 0] > lo) & (p[:, 0] < hi)]
        else:
            lo, hi = np.percentile(p[:, 1], [15, 85])
            p = p[(p[:, 1] > lo) & (p[:, 1] < hi)]
        best = None
        rng = np.random.default_rng(0)
        for _ in range(300):  # RANSAC: the line most of the side's points lie on
            a, b = p[rng.choice(len(p), 2, replace=False)]
            d = b - a
            if np.hypot(*d) < 20:
                continue
            nrm = np.array([-d[1], d[0]]) / np.hypot(*d)
            inl = np.abs((p - a) @ nrm) < 2.5
            if best is None or inl.sum() > best[0]:
                best = (inl.sum(), inl)
        q = p[best[1]]
        vx, vy, x0, y0 = cv2.fitLine(q.astype(np.float32), cv2.DIST_L2, 0, 0.01, 0.01).ravel()
        lines[name] = (np.array([x0, y0]), np.array([vx, vy]))

    def meet(l1, l2):
        (p1, d1), (p2, d2) = lines[l1], lines[l2]
        A = np.array([d1, -d2]).T
        t = np.linalg.solve(A, p2 - p1)
        return p1 + t[0] * d1

    corners = np.array([meet("top", "left"), meet("top", "right"), meet("bottom", "right"), meet("bottom", "left")])
    return corners / k


def straighten(img: np.ndarray, corners: np.ndarray, width: int, height: int | None = None) -> np.ndarray:
    tl, tr, br, bl = corners
    if not height:
        w = (np.hypot(*(tr - tl)) + np.hypot(*(br - bl))) / 2
        h = (np.hypot(*(bl - tl)) + np.hypot(*(br - tr))) / 2
        height = int(round(width * h / w))
    M = cv2.getPerspectiveTransform(corners.astype(np.float32), np.float32([[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]]))
    return cv2.warpPerspective(img, M, (width, height), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def main(argv):
    opts = {"--width": 1, "--height": 1, "--corners": 4}
    skip = set()
    for k, n in opts.items():
        if k in argv:
            i = argv.index(k)
            skip.update(range(i, i + n + 1))
    args = [a for j, a in enumerate(argv) if j not in skip]
    if len(args) < 2:
        sys.exit(__doc__)
    cid, photo = args[0], Path(args[1])
    width, height = 1100, None
    corners = None
    if "--width" in argv:
        width = int(argv[argv.index("--width") + 1])
    if "--height" in argv:
        height = int(argv[argv.index("--height") + 1])
    if "--corners" in argv:
        i = argv.index("--corners")
        corners = np.array([[float(v) for v in c.split(",")] for c in argv[i + 1:i + 5]])
    img = load_upright(photo)
    found = corners is None
    if found:
        corners = find_corners(img)
    page = straighten(img, corners, width, height)
    sdir = ROOT / "data" / cid / "sketch"
    sdir.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(sdir / "sketch.jpg"), page, [cv2.IMWRITE_JPEG_QUALITY, 95])
    json.dump({"photo": photo.name, "photo_px": [img.shape[1], img.shape[0]], "corners": [[round(float(x), 1), round(float(y), 1)] for x, y in corners],
               "found": found, "page_px": [page.shape[1], page.shape[0]]}, open(sdir / "page.json", "w"), indent=1)
    out = ROOT / "data" / cid / "build" / "sketch"
    out.mkdir(parents=True, exist_ok=True)
    prev = img.copy()
    cv2.polylines(prev, [corners.astype(np.int32)], True, (0, 0, 255), max(2, img.shape[1] // 400))
    for (x, y), lab in zip(corners, ("TL", "TR", "BR", "BL")):
        cv2.circle(prev, (int(x), int(y)), max(6, img.shape[1] // 120), (0, 0, 255), -1)
        cv2.putText(prev, f"{lab} {int(x)},{int(y)}", (int(x) + 12, int(y) - 12), cv2.FONT_HERSHEY_SIMPLEX, img.shape[1] / 1400, (0, 0, 255), 2)
    cv2.imwrite(str(out / "corners.png"), prev)
    print(f"[page] {'found' if found else 'given'} corners {[[int(x), int(y)] for x, y in corners]}; "
          f"page {page.shape[1]} x {page.shape[0]} px -> data/{cid}/sketch/sketch.jpg; check data/{cid}/build/sketch/corners.png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
