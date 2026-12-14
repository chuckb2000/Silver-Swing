"""mysample1: the developer's hand-drawn eight-hole course (a sheet of lined paper,
2026-12-14), built through the normal pipeline. A private course: not on the course
list, opened with a code in bonus mode, and never on a leaderboard (course_config
"private"; DECISIONS.md "A private course from a drawing").

The drawing is the only source (sketch/sketch.jpg, straightened). pipeline/sketch_trace.py
traces its shapes along the centre of the pen lines into sketch/shapes.json (page pixels,
y down), from sketch/seeds.json (which drawn shape is what): greens, fairways, bunkers, the
two tee boxes of each hole and the creek. The developer's calls (2026-12-14): the
routing as read from the numbers and flags, about 2,500 yd at par 30, a parkland
setting. Everything the drawing doesn't say is made up here and listed below; this
is not a real place (CLAUDE.md hard rule 1 is about real courses).

Made up (not in the drawing): the scale (the back tees total about 2,500 yd), the
ground (gently rolling, the creek in a shallow valley, the slopes the hatch marks
show), the trees (parkland: clumps between the holes and a line along the creek,
none on the lines of play), the tee set names (Blue = the box farther from the green,
White = the nearer) and the stroke index.

Writes raw/mysample1.geojson (Overpass-style, WGS84), raw/dtm.tif and raw/chm.tif
(EPSG:32610, metres, a made-up spot at x 500000 / y 5000000) and scorecard.csv.
Run: python3 pipeline/sketch_trace.py mysample1 && python3 data/mysample1/make_mysample1.py
     (then make course NAME=mysample1)
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy import ndimage as ndi
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import polylabel

HERE = Path(__file__).resolve().parent
X0, Y0 = 500000.0, 5000000.0   # the world's south-west corner (EPSG:32610), as the practice ground
S = 0.365                      # metres per page pixel: the back tees come to about 2,500 yd
M = 64.0                       # lawn and trees round the page (the page edge is out of bounds)
PAD = 100                      # raster beyond the world
YD = 0.9144
to_ll = Transformer.from_crs(32610, 4326, always_xy=True)

SK = json.load(open(HERE / "sketch" / "shapes.json"))
PW, PH = SK["page_px"]
W = math.ceil(2 * M + PW * S)
H = math.ceil(2 * M + PH * S)

PARS = {1: 4, 2: 3, 3: 4, 4: 5, 5: 3, 6: 4, 7: 4, 8: 3}
# stroke index: the long par 5 hardest, the short par 3 easiest
SI = {4: 1, 6: 2, 7: 3, 1: 4, 3: 5, 5: 6, 2: 7, 8: 8}
# where each hole bends (page pixels): the middle of the fairway at each turn, as drawn
BENDS = {
    1: [(120, 1013), (227, 773)],   # up the long fairway, through the neck to green 1
    2: [],
    3: [(560, 80), (773, 173)],     # along the banana fairway, round its bend to green 3
    4: [(933, 587), (833, 1100)],   # first fairway, over the creek, down the second to green 4
    5: [],
    6: [(400, 867), (427, 507)],    # over the creek to the lower fairway, up the upper one to green 6
    7: [(667, 600)],                # down the fairway, over the creek and the approach to green 7
    8: [],
}
SHAPES = {s["name"]: s for s in SK["shapes"]}


def m(px, py):
    """page pixel -> local metres (x east, y north)"""
    return (M + px * S, M + (PH - py) * S)


def ll(x, y):
    lon, lat = to_ll.transform(X0 + x, Y0 + y)
    return [round(lon, 8), round(lat, 8)]


def poly_m(s):
    return Polygon([m(x, y) for x, y in s["poly"]]).buffer(0)


def ring(poly: Polygon):
    p = [ll(x, y) for x, y in poly.exterior.coords]
    return p


feats = []
nid = [1000]


def add(geom_type, coords, tags, kind="way"):
    nid[0] += 1
    feats.append({"type": "Feature", "id": f"{kind}/{nid[0]}", "properties": tags,
                  "geometry": {"type": geom_type, "coordinates": coords}})


def tees_of(n):
    """The hole's two boxes: (Blue = farther from the green, White = nearer)."""
    g = poly_m(SHAPES[f"green{n}"])
    boxes = [poly_m(s) for s in SK["shapes"] if s["kind"] == "tee" and s["hole"] == n]
    assert len(boxes) == 2, (n, len(boxes))
    gc = g.centroid
    boxes.sort(key=lambda b: -b.centroid.distance(gc))
    return boxes


def green_centre(g: Polygon) -> Point:
    return g.centroid if g.contains(g.centroid) else g.representative_point()


def measure(n, box):
    """As pipeline s06 measures: tee box centre, the bends ahead of it, green centre."""
    g = poly_m(SHAPES[f"green{n}"])
    tee = polylabel(box, tolerance=0.05)
    line = LineString([(tee.x, tee.y)] + [m(*b) for b in BENDS[n]] + [(green_centre(g).x, green_centre(g).y)])
    return line.length


def hole_line(n):
    blue = tees_of(n)[0]
    tee = polylabel(blue, tolerance=0.05)
    g = green_centre(poly_m(SHAPES[f"green{n}"]))
    return [(tee.x, tee.y)] + [m(*b) for b in BENDS[n]] + [(g.x, g.y)]


def creek_m():
    """The creek as drawn, carried on past the page edges in the direction it leaves them."""
    c = poly_m(SHAPES["creek"])
    ext = []
    for side in ("w", "e"):
        # the creek's points on that page edge, and its direction there from points a little inside
        xs = np.array(c.exterior.coords)
        edge_x = M + (0 if side == "w" else PW * S)
        near = xs[np.abs(xs[:, 0] - edge_x) < 2.0]
        inner = xs[np.abs(xs[:, 0] - (edge_x + (40 if side == "w" else -40))) < 6.0]
        if not len(near) or not len(inner):
            continue
        p0 = near.mean(axis=0)
        d = p0 - inner.mean(axis=0)
        d /= np.linalg.norm(d)
        half = (near[:, 1].max() - near[:, 1].min()) / 2 + 1.0
        nrm = np.array([-d[1], d[0]])
        far = p0 + d * (M + PAD)
        back = p0 - d * 3.0
        ext.append(Polygon([back + nrm * half, far + nrm * half, far - nrm * half, back - nrm * half]))
    for e in ext:
        c = c.union(e)
    return c


def main():
    boundary = Polygon([m(0, 0), m(PW, 0), m(PW, PH), m(0, PH)])
    add("Polygon", [ring(boundary)], {"leisure": "golf_course", "name": "mysample1"})
    for s in SK["shapes"]:
        k = s["kind"]
        if k in ("green", "fairway", "bunker"):
            add("Polygon", [ring(poly_m(s))], {"golf": k})
    creek = creek_m()
    # the penalty area is the creek on the page; past the page edges it is just water (out of bounds anyway)
    inside = creek.intersection(boundary)
    add("Polygon", [ring(inside)], {"natural": "water", "waterway": "stream", "golf": "lateral_water_hazard", "name": "the creek"})
    for part in getattr(creek.difference(boundary), "geoms", [creek.difference(boundary)]):
        if part.area > 1:
            add("Polygon", [ring(part)], {"natural": "water", "waterway": "stream"})
    card = []
    for n in range(1, 9):
        blue, white = tees_of(n)
        for box, ts in ((blue, "Blue"), (white, "White")):
            add("Polygon", [ring(box)], {"golf": "tee", "hole": str(n), "tee_set": ts})
        px, py = SK["pins"][str(n)]
        g = poly_m(SHAPES[f"green{n}"])
        pin = Point(m(px, py))
        if not g.buffer(-3.0).contains(pin):  # a flag drawn on the edge: the nearest spot 3 m inside
            inner = g.buffer(-3.0)
            pin = inner.exterior.interpolate(inner.exterior.project(pin))
        # the close-up putting view (48 m, centred on the green) must show the pin with 12 m to spare:
        # a flag drawn farther out on a big green comes in toward the middle (hole 2, about 2 m)
        gc = green_centre(g)
        k = min(1.0, 11.5 / max(abs(pin.x - gc.x), abs(pin.y - gc.y), 1e-9))
        pin = Point(gc.x + (pin.x - gc.x) * k, gc.y + (pin.y - gc.y) * k)
        add("Point", ll(pin.x, pin.y), {"golf": "pin", "ref": str(n)}, "node")
        add("LineString", [ll(x, y) for x, y in hole_line(n)], {"golf": "hole", "ref": str(n), "par": str(PARS[n])})
        card.append((n, PARS[n], SI[n], round(measure(n, blue) / YD), round(measure(n, white) / YD)))
    json.dump({"type": "FeatureCollection", "features": feats}, open(HERE / "raw" / "mysample1.geojson", "w"), indent=1)

    # rasters on a 1 m grid over the world and PAD beyond, rows north -> south --------------------
    xs = np.arange(-PAD, W + PAD) + 0.5
    ys = np.arange(H + PAD - 1, -PAD - 1, -1) + 0.5
    X, Y = np.meshgrid(xs, ys)
    tr = from_origin(-PAD, H + PAD, 1.0, 1.0)  # local metres; written in UTM below
    shape = X.shape

    def mask(geoms):
        return rasterize([(g, 1) for g in geoms], out_shape=shape, transform=tr, dtype="uint8").astype(bool)

    def dist_to(mk):
        return ndi.distance_transform_edt(~mk)

    polys = {k: [poly_m(s) for s in SK["shapes"] if s["kind"] == k] for k in ("green", "fairway", "bunker", "tee")}
    creek_mk = mask([creek])
    d_creek = dist_to(creek_mk)

    # ground: gently rolling parkland, falling to the creek -------------------------------------
    rng = np.random.default_rng(1214)
    z = np.full(shape, 60.0)
    for wl, amp in ((260, 1.6), (170, 1.1), (110, 0.7), (75, 0.35)):
        a = rng.uniform(0, 2 * math.pi)
        ph1, ph2 = rng.uniform(0, 2 * math.pi, 2)
        u = X * math.cos(a) + Y * math.sin(a)
        v = -X * math.sin(a) + Y * math.cos(a)
        z += amp * np.sin(2 * math.pi * u / wl + ph1) * np.cos(2 * math.pi * v / (wl * 1.3) + ph2)
    z -= 3.2 * np.exp(-(d_creek / 40.0) ** 2)  # the creek's valley, 3 m deep and about 80 m across
    z -= 0.9 * np.clip(1 - d_creek / 2.0, 0, 1) * creek_mk  # its bed
    # the hatch marks: slopes the developer drew
    # hole 1: a rise from the neck of the fairway up to green 1 (the marks by the neck are its steepest part)
    cx, cy = m(245, 640)
    z += 3.0 * np.exp(-((X - cx) ** 2 + (Y - cy) ** 2) / (2 * 60.0 ** 2))
    # hole 3: the fairway falls away past the marks at its bend, green 3 in a shallow bowl
    cx, cy = m(840, 300)
    z -= 2.4 * np.exp(-((X - cx) ** 2 + (Y - cy) ** 2) / (2 * 45.0 ** 2))
    # tee boxes: level pads a little above the ground round them
    for t in polys["tee"]:
        tm = mask([t])
        lvl = z[tm].mean() + 0.3
        w = np.clip(1 - dist_to(tm) / 3.0, 0, 1)
        z = z * (1 - w) + lvl * w
    utm = from_origin(X0 - PAD, Y0 + H + PAD, 1.0, 1.0)
    prof = dict(driver="GTiff", height=shape[0], width=shape[1], count=1, dtype="float32", crs="EPSG:32610", transform=utm)
    with rasterio.open(HERE / "raw" / "dtm.tif", "w", **prof) as f:
        f.write(z.astype(np.float32), 1)

    # trees: parkland clumps between the holes, a line along the creek, woods round the page ------
    page = mask([boundary])
    keep_off = (dist_to(mask(polys["fairway"])) < 7) | (dist_to(mask(polys["green"])) < 12) | \
               (dist_to(mask(polys["tee"])) < 6) | (dist_to(mask(polys["bunker"])) < 4) | (d_creek < 2.5)
    lines = mask([LineString(hole_line(n)) for n in range(1, 9)])
    keep_off |= dist_to(lines) < 16  # every line of play stays open
    ok = ~keep_off
    # clumps: a smooth noise field, trees where it is high
    noise = ndi.gaussian_filter(rng.normal(size=shape), 14)
    noise /= noise.std()
    spots = []
    cells: dict[tuple[int, int], list[tuple[float, float]]] = {}

    def try_place(x, y, spacing):
        i, j = int(H + PAD - y), int(x + PAD)
        if not (0 <= i < shape[0] and 0 <= j < shape[1]) or not ok[i, j]:
            return
        cx_, cy_ = int(x // 10), int(y // 10)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for qx, qy in cells.get((cx_ + a, cy_ + b), ()):
                    if (qx - x) ** 2 + (qy - y) ** 2 < spacing ** 2:
                        return
        cells.setdefault((cx_, cy_), []).append((x, y))
        spots.append((x, y, i))

    cand = rng.uniform([-PAD / 2, -PAD / 2], [W + PAD / 2, H + PAD / 2], size=(26000, 2))
    for x, y in cand:
        i, j = int(H + PAD - y), int(x + PAD)
        if not (0 <= i < shape[0] and 0 <= j < shape[1]):
            continue
        inside = page[i, j]
        if inside and noise[i, j] > 0.35:
            try_place(x, y, 8.5)
        elif not inside and noise[i, j] > -0.6:
            try_place(x, y, 8.0)
    # along both banks of the creek, 5-8 m out
    bank = (d_creek > 4.5) & (d_creek < 7.5) & page
    bi, bj = np.nonzero(bank)
    order = rng.permutation(len(bi))
    for k in order[:4000]:
        try_place(bj[k] - PAD + 0.5, H + PAD - bi[k] - 0.5, 9.0)
    chm = np.zeros(shape, np.float32)
    for x, y, _ in spots:
        conifer = rng.random() < 0.2
        h = rng.uniform(13, 24)
        r = h * (rng.uniform(0.13, 0.17) if conifer else rng.uniform(0.24, 0.32))
        i0, i1 = int(H + PAD - y - r - 1), int(H + PAD - y + r + 2)
        j0, j1 = int(x + PAD - r - 1), int(x + PAD + r + 2)
        i0, j0 = max(i0, 0), max(j0, 0)
        d = np.hypot(X[i0:i1, j0:j1] - x, Y[i0:i1, j0:j1] - y)
        cap = np.where(d < r, h * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)) ** (0.9 if conifer else 0.5), 0)
        chm[i0:i1, j0:j1] = np.maximum(chm[i0:i1, j0:j1], cap)
    with rasterio.open(HERE / "raw" / "chm.tif", "w", **prof) as f:
        f.write(chm, 1)

    with open(HERE / "scorecard.csv", "w", newline="") as f:
        wtr = csv.writer(f)
        wtr.writerow(["hole", "par", "handicap", "blue", "white"])
        for row in card:
            wtr.writerow(row)
    tb, tw = sum(r[3] for r in card), sum(r[4] for r in card)
    # the tee sets' totals in course_config.json follow the card
    cfg_path = HERE / "course_config.json"
    cfg = json.load(open(cfg_path))
    totals = {"Blue": tb, "White": tw}
    if any(t.get("total_yd") != totals.get(t["name"], t.get("total_yd")) for t in cfg["tee_sets"]):
        for t in cfg["tee_sets"]:
            t["total_yd"] = totals.get(t["name"], t.get("total_yd"))
        json.dump(cfg, open(cfg_path, "w"), indent=2)
        open(cfg_path, "a").write("\n")
    print(f"[mysample1] world {W} x {H} m, {len(feats)} features, {len(spots)} trees, "
          f"dtm {z.min():.1f}-{z.max():.1f} m; Blue {tb} yd, White {tw} yd, par {sum(PARS.values())}")
    for r in card:
        print(f"  hole {r[0]}: par {r[1]}, SI {r[2]}, Blue {r[3]} yd, White {r[4]} yd")


if __name__ == "__main__":
    main()
