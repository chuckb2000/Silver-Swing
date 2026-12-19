"""Line of Charm: an original 18-hole course designed for the game (design.py), built through
the normal pipeline. A private course: not on the course list, opened with a code in bonus
mode, never on a leaderboard (course_config "private"; DECISIONS.md "A private course from a
drawing", which this follows).

Nothing here is a real place: the land, the holes and the trees are made up (CLAUDE.md hard
rule 1 is about real courses). design.py has every hole's idea and geometry; this file turns
it into the pipeline's raw inputs:
  raw/line_of_charm.geojson   Overpass-style features (WGS84): boundary, tees, fairways,
                              greens, bunkers, waste sand, the creek, the lake, hole lines,
                              pins, the clubhouse
  raw/dtm.tif, raw/chm.tif    ground and canopy (EPSG:32610 at a made-up spot, 1 m)
  scorecard.csv               pars, stroke index and the yardages measured like s06
Run: python3 data/line_of_charm/make_line_of_charm.py [--plan]   (then make course NAME=line_of_charm)
--plan also draws build/plan.png, a quick map of the design.
"""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy import ndimage as ndi
from scipy.interpolate import RBFInterpolator
from shapely.geometry import LineString, Point, Polygon, MultiPolygon
from shapely.ops import polylabel, unary_union

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import design as D  # noqa: E402

X0, Y0 = 520000.0, 5000000.0  # the world's south-west corner (EPSG:32610), a made-up spot
PAD = 100
W, H = D.WORLD
YD = D.YD
to_ll = Transformer.from_crs(32610, 4326, always_xy=True)
TEE_SIZE = {"Blue": (20, 11), "White": (18, 10), "Red": (14, 9)}


def ll(x, y):
    lon, lat = to_ll.transform(X0 + x, Y0 + y)
    return [round(lon, 8), round(lat, 8)]


def ring(poly: Polygon):
    return [ll(x, y) for x, y in poly.exterior.coords]


def unit(b):
    """compass bearing (deg) -> unit vector"""
    r = math.radians(b)
    return math.sin(r), math.cos(r)


def bearing(dx, dy):
    return math.degrees(math.atan2(dx, dy)) % 360


class Hole:
    """a hole's frame: stations along its line, offsets to the right, the green's (u, v)"""

    def __init__(self, n, spec):
        self.n, self.spec = n, spec
        self.pts = [tuple(map(float, p)) for p in spec["line"]]
        self.seg = []
        s = 0.0
        for a, b in zip(self.pts, self.pts[1:]):
            L = math.dist(a, b)
            self.seg.append((s, a, b, L, bearing(b[0] - a[0], b[1] - a[1])))
            s += L
        self.L = s
        last = self.seg[-1]
        self.gb = last[4]  # approach bearing
        self.gc = self.pts[-1]

    def _seg_at(self, s):
        for k, (s0, a, b, L, br) in enumerate(self.seg):
            if s <= s0 + L or k == len(self.seg) - 1:
                return k
        return len(self.seg) - 1

    def bearing_at(self, s, blend=40.0):
        """the line's direction at s, turned smoothly through each bend over +-blend m"""
        k = self._seg_at(s)
        s0, a, b, L, br = self.seg[k]
        out = br
        if k > 0 and s - s0 < blend:  # near the start of this segment: blend from the previous
            prev = self.seg[k - 1][4]
            t = 0.5 + 0.5 * (s - s0) / blend
            out = prev + ((br - prev + 540) % 360 - 180) * t
        elif k < len(self.seg) - 1 and s0 + L - s < blend:
            nxt = self.seg[k + 1][4]
            t = 0.5 - 0.5 * (s0 + L - s) / blend
            out = br + ((nxt - br + 540) % 360 - 180) * t
        return out % 360

    def point(self, s):
        k = self._seg_at(s)
        s0, a, b, L, br = self.seg[k]
        t = (s - s0) / L
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t

    def pos(self, s, off=0.0):
        x, y = self.point(s)
        bx, by = unit(self.bearing_at(s))
        rx, ry = by, -bx  # right-hand normal
        return x + off * rx, y + off * ry

    def g(self, u, v):
        """green-local -> world"""
        bx, by = unit(self.gb)
        rx, ry = by, -bx
        return self.gc[0] + u * bx + v * rx, self.gc[1] + u * by + v * ry


def blob(cx, cy, a, b, axis, harm, seed, n=120):
    """an organic oval: half axes a (along `axis`, a bearing) and b, wobbled by harmonics"""
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 2 * math.pi, len(harm))
    ax, ay = unit(axis)
    rx, ry = ay, -ax
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n
        f = 1.0 + sum(amp * math.cos(m * t + p) for (m, amp), p in zip(harm, ph))
        lx, ly = a * math.cos(t) * f, b * math.sin(t) * f
        pts.append((cx + lx * ax + ly * rx, cy + lx * ay + ly * ry))
    return Polygon(pts).buffer(0)


GREEN_HARM = [(2, 0.035), (3, 0.045), (4, 0.02)]
BUNKER_HARM = [(2, 0.06), (3, 0.09), (4, 0.06), (5, 0.05), (7, 0.03)]


def ribbon(h: Hole, prof, seed, wob=3.2, step=2.0):
    """a fairway between stations, half widths interpolated (left, right), edges wobbled at two
    scales, the start rounded off (a fairway doesn't begin with a straight cut)"""
    ss = np.arange(prof[0][0], prof[-1][0] + 0.01, step)
    S = [p[0] for p in prof]
    wl = np.interp(ss, S, [p[1] for p in prof])
    wr = np.interp(ss, S, [p[2] for p in prof])
    rng = np.random.default_rng(seed)

    def wobble():
        a = ndi.gaussian_filter1d(rng.normal(size=len(ss)), 12) * 11
        b = ndi.gaussian_filter1d(rng.normal(size=len(ss)), 4) * 5
        return wob * np.clip(a, -1.6, 1.6) + 0.35 * wob * np.clip(b, -1.5, 1.5)
    wl = wl + wobble()
    wr = wr + wobble()
    nose = np.clip(0.4 + 0.6 * np.sqrt(np.clip((ss - ss[0]) / 26.0, 0, 1)), 0.4, 1.0)
    wl, wr = wl * nose, wr * nose
    left = [h.pos(s_, -w) for s_, w in zip(ss, wl)]
    right = [h.pos(s_, w) for s_, w in zip(ss, wr)]
    poly = Polygon(right + left[::-1]).buffer(0)
    return poly.buffer(6, join_style=1).buffer(-6, join_style=1)


def strip(h: Hole, s0, s1, c_off, hw, seed, wob=2.0):
    """a fairway piece along the hole at a set offset, rounded at both ends"""
    ss = np.arange(s0, s1 + 0.01, 2.0)
    rng = np.random.default_rng(seed)
    n1 = ndi.gaussian_filter1d(rng.normal(size=len(ss)), 7) * 8
    taper = np.minimum(1, np.minimum((ss - s0) / 14 + 0.35, (s1 - ss) / 14 + 0.35))
    w = (hw + wob * np.clip(n1, -1.5, 1.5)) * np.clip(taper, 0.35, 1)
    left = [h.pos(s, c_off - x) for s, x in zip(ss, w)]
    right = [h.pos(s, c_off + x) for s, x in zip(ss, w)]
    return Polygon(right + left[::-1]).buffer(0).buffer(5, join_style=1).buffer(-5, join_style=1)


def waste_area(h: Hole, s0, s1, o0, o1, seed):
    """a sandy waste across or beside the hole: overlapping blobs along the band (ragged, not a
    strip), with a few islands of scrub grass left in it"""
    rng = np.random.default_rng(seed)
    parts = []
    span = s1 - s0
    k = max(3, int(span / 14))
    for i in range(k + 1):
        st = s0 + span * i / k + rng.uniform(-5, 5)
        width = (o1 - o0)
        off = o0 + width * rng.uniform(0.35, 0.65)
        a = rng.uniform(0.7, 0.95) * max(span / k, 12)
        b = rng.uniform(0.42, 0.55) * width
        x, y = h.pos(min(max(st, s0), s1), off)
        parts.append(blob(x, y, a, b, h.bearing_at(st) + rng.uniform(-12, 12),
                          [(2, 0.12), (3, 0.14), (5, 0.08), (7, 0.05)], seed + i))
    area = unary_union(parts).buffer(3).buffer(-3)
    # scrub islands
    holes_ = []
    for i in range(max(1, int(area.area / 2500))):
        st = rng.uniform(s0 + 8, s1 - 8)
        off = rng.uniform(o0 + 6, o1 - 6)
        x, y = h.pos(st, off)
        holes_.append(blob(x, y, rng.uniform(3, 7), rng.uniform(2.5, 5), rng.uniform(0, 180), [(3, 0.15)], seed + 99 + i))
    return area.difference(unary_union(holes_)).buffer(0)


def blowout(x, y, Lb, Wb, b, seed):
    rng = np.random.default_rng(seed)
    parts = [blob(x, y, Lb / 2, Wb / 2, b, [(2, 0.14), (3, 0.16), (5, 0.1), (8, 0.05)], seed)]
    ux, uy = unit(b)
    for i in range(3):  # fingers
        t = rng.uniform(-0.45, 0.45) * Lb
        side = rng.choice([-1, 1])
        cx, cy = x + ux * t + uy * side * Wb * 0.45, y + uy * t - ux * side * Wb * 0.45
        parts.append(blob(cx, cy, rng.uniform(0.2, 0.32) * Lb, rng.uniform(0.25, 0.4) * Wb, b + rng.uniform(-60, 60),
                          [(3, 0.15), (5, 0.1)], seed + 7 + i))
    return unary_union(parts).buffer(2).buffer(-2)


def chaikin(pts, k=3, closed=False):
    P = np.array(pts, float)
    for _ in range(k):
        Q = []
        rng_ = range(len(P)) if closed else range(len(P) - 1)
        for i in rng_:
            a, b = P[i], P[(i + 1) % len(P)]
            Q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        if not closed:
            Q = [P[0]] + Q + [P[-1]]
        P = np.array(Q)
    return [tuple(p) for p in P]


def creek_poly():
    pts = chaikin(D.CREEK, 3)
    line = LineString(pts)
    # wider low down: 6 m at the top, 10 m at the bottom
    parts = []
    for i in range(len(pts) - 1):
        w = 3.0 + 2.0 * i / len(pts)
        parts.append(LineString([pts[i], pts[i + 1]]).buffer(w, cap_style=1))
    return unary_union(parts).buffer(1.2).buffer(-1.2), line


def lake_poly():
    return Polygon(chaikin(D.LAKE, 2, closed=True)).buffer(0)


def build_features():
    holes = {n: Hole(n, s) for n, s in D.HOLES.items()}
    F = {"tee": [], "fairway": [], "green": [], "bunker": [], "waste": [], "line": {}, "pin": {}, "tees": {}}
    seed = 7000
    for n, h in holes.items():
        sp = h.spec
        seed += 101
        # tees: boxes along the line at their stations (and offsets)
        F["tees"][n] = {}
        for ts, (s, off) in sp["tees"].items():
            x, y = h.pos(s, off)
            Lb, Wb = TEE_SIZE[ts]
            b = h.bearing_at(s)
            box = blob(x, y, Lb / 2, Wb / 2, b, [(4, 0.12)], seed + len(ts), n=64)
            box = Polygon([(x + p * unit(b)[0] * Lb / 2 + q * unit(b)[1] * Wb / 2,
                            y + p * unit(b)[1] * Lb / 2 - q * unit(b)[0] * Wb / 2)
                           for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]).buffer(1.8, join_style=1).buffer(-1.2)
            F["tee"].append((n, ts, box))
            F["tees"][n][ts] = box
        # fairway(s)
        fw = []
        if sp.get("fairway"):
            fw.append(ribbon(h, sp["fairway"], seed))
        for k, (s0, s1, c, hw) in enumerate(sp.get("extra_fairway", [])):
            fw.append(strip(h, s0, s1, c, hw, seed + 11 + k))
        for k, (u, v, La, Wa, rot) in enumerate(sp.get("apron", [])):
            x, y = h.g(u, v)  # a fairway apron by the green (the Redan's kick plate)
            fw.append(blob(x, y, La / 2, Wa / 2, h.gb + rot, [(2, 0.08), (3, 0.08)], seed + 15 + k))
        if fw:
            F["fairway"].append((n, unary_union(fw)))
        # green
        gs = sp["green"]
        gx, gy = h.gc
        green = blob(gx, gy, gs["len"] / 2, gs["wid"] / 2, h.gb + gs["axis"], GREEN_HARM, seed + 3)
        F["green"].append((n, green))
        F["pin"][n] = (gx, gy)
        # bunkers
        for k, bk in enumerate(sp.get("bunkers", [])):
            if bk[0] == "g":
                _, u, v, Lb, Wb, rot = bk
                x, y = h.g(u, v)
                b = h.gb + rot
                kind = "greenside"
            else:
                s, off, Lb, Wb, rot = bk
                x, y = h.pos(s, off)
                b = h.bearing_at(s) + rot
                kind = "fairway"
            poly = blob(x, y, Lb / 2, Wb / 2, b, BUNKER_HARM, seed + 20 + k)
            F["bunker"].append((n, kind, poly.difference(green.buffer(1.6))))
        for k, w in enumerate(sp.get("waste", [])):
            _, s0, s1, o0, o1 = w
            F["waste"].append((n, waste_area(h, s0, s1, o0, o1, seed + 40 + k)))
        F["line"][n] = [tuple(p) for p in h.pts]
    keep = unary_union([g for _, g in F["fairway"]] + [g for _, g in F["green"]] + [g for _, _, g in F["tee"]]
                       + [LineString(h.pts).buffer(16) for h in holes.values()]).buffer(14)
    F["sand"] = []
    for k, (x, y, Lb, Wb, b) in enumerate(getattr(D, "BLOWOUTS", [])):
        g = blowout(x, y, Lb, Wb, b, 9100 + 13 * k).difference(keep)
        if g.area > 60:
            F["sand"].append(g)
    return holes, F


def measure(h: Hole, box: Polygon):
    """as pipeline s06 measures: the box's centre, the bends ahead of it, the green's centre"""
    tee = polylabel(box, tolerance=0.05)
    line = LineString(h.pts)
    s0 = line.project(tee)
    bends = [p for p in h.pts[1:-1] if line.project(Point(p)) > s0 + 1.0]
    return LineString([(tee.x, tee.y)] + bends + [h.gc]).length


# ----------------------------------------------------------------------------------------------
def write_geojson(holes, F, creek, lake, boundary):
    feats = []
    nid = [1000]

    def add(gt, coords, tags, kind="way"):
        nid[0] += 1
        feats.append({"type": "Feature", "id": f"{kind}/{nid[0]}", "properties": tags,
                      "geometry": {"type": gt, "coordinates": coords}})

    def polys(g):
        return list(g.geoms) if isinstance(g, MultiPolygon) else [g]

    add("Polygon", [ring(boundary)], {"leisure": "golf_course", "name": "Line of Charm"})
    for n, ts, box in F["tee"]:
        add("Polygon", [ring(box)], {"golf": "tee", "hole": str(n), "tee_set": ts})
    for n, g in F["fairway"]:
        for p in polys(g.difference(lake).difference(creek)):
            if p.area > 30:
                add("Polygon", [ring(p)], {"golf": "fairway"})
    for n, g in F["green"]:
        add("Polygon", [ring(g)], {"golf": "green"})
    for n, kind, g in F["bunker"]:
        for p in polys(g):
            if p.area > 8:
                add("Polygon", [ring(p)], {"golf": "bunker"})
    for n, g in F["waste"]:
        for p in polys(g.difference(lake).difference(creek)):
            if p.area > 30:
                add("Polygon", [ring(p)], {"golf": "bunker", "sand": "waste"})
    for g in F["sand"]:
        for p in polys(g):
            if p.area > 30:
                add("Polygon", [ring(p)], {"natural": "sand"})
    inside = creek.intersection(boundary)
    for p in polys(inside):
        add("Polygon", [ring(p)], {"natural": "water", "waterway": "stream", "golf": "lateral_water_hazard", "name": "the barranca"})
    for p in polys(creek.difference(boundary)):
        if p.area > 1:
            add("Polygon", [ring(p)], {"natural": "water", "waterway": "stream"})
    add("Polygon", [ring(lake)], {"natural": "water", "golf": "lateral_water_hazard", "name": "the lake"})
    c = D.CLUBHOUSE
    cx, cy = c["at"]
    hb = blob(cx, cy, c["size"][0] / 2, c["size"][1] / 2, 90 + c["rot"], [], 1, n=4)
    bx, by = unit(90 + c["rot"])
    L2, W2 = c["size"][0] / 2, c["size"][1] / 2
    house = Polygon([(cx + p * bx * L2 + q * by * W2, cy + p * by * L2 - q * bx * W2) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    add("Polygon", [ring(house)], {"building": "clubhouse", "name": "clubhouse"})
    for n, h in holes.items():
        add("Point", ll(*F["pin"][n]), {"golf": "pin", "ref": str(n)}, "node")
        add("LineString", [ll(x, y) for x, y in F["line"][n]],
            {"golf": "hole", "ref": str(n), "par": str(h.spec["par"]), "handicap": str(h.spec["si"]), "name": h.spec["name"]})
    json.dump({"type": "FeatureCollection", "features": feats}, open(HERE / "raw" / "line_of_charm.geojson", "w"), indent=1)
    return feats


# ----------------------------------------------------------------------------------------------
def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def build_rasters(holes, F, creek, creek_line, lake, boundary):
    xs = np.arange(-PAD, W + PAD) + 0.5
    ys = np.arange(H + PAD - 1, -PAD - 1, -1) + 0.5
    X, Y = np.meshgrid(xs, ys)
    shape = X.shape
    tr = from_origin(-PAD, H + PAD, 1.0, 1.0)

    def mask(geoms):
        geoms = [g for g in geoms if not g.is_empty]
        if not geoms:
            return np.zeros(shape, bool)
        return rasterize([(g, 1) for g in geoms], out_shape=shape, transform=tr, dtype="uint8").astype(bool)

    def dist_to(mk):
        return ndi.distance_transform_edt(~mk)

    def dist_in(mk):
        return ndi.distance_transform_edt(mk)

    rng = np.random.default_rng(1219)
    # 1. the landform: a smooth surface through the control points (on a 10 m grid, then 1 m)
    P = np.array([(x, y) for x, y, _ in D.LAND], float)
    Z = np.array([z for _, _, z in D.LAND], float)
    rbf = RBFInterpolator(P, Z, kernel="thin_plate_spline", smoothing=40.0)
    gx = np.arange(-PAD, W + PAD + 10, 10.0)
    gy = np.arange(H + PAD, -PAD - 10, -10.0)
    GX, GY = np.meshgrid(gx, gy)
    coarse = rbf(np.c_[GX.ravel(), GY.ravel()]).reshape(GX.shape)
    z = ndi.zoom(coarse, 10.0, order=3)[:shape[0], :shape[1]]
    # long gentle rolls
    for wl, amp in ((260, 0.9), (170, 0.6), (95, 0.35)):
        a = rng.uniform(0, 2 * math.pi)
        p1, p2 = rng.uniform(0, 2 * math.pi, 2)
        u = X * math.cos(a) + Y * math.sin(a)
        v = -X * math.sin(a) + Y * math.cos(a)
        z += amp * np.sin(2 * math.pi * u / wl + p1) * np.cos(2 * math.pi * v / (wl * 1.3) + p2)
    # the heath (north and north-east): dune hummocks, strongest where the heath is highest
    heath = smoothstep((Y - 900) / 220) * smoothstep((X - 380) / 200)
    dunes = ndi.gaussian_filter(rng.normal(size=shape), 15)
    dunes /= dunes.std()
    z += 1.0 * dunes * heath
    # 2. the barranca's valley and channel, its bed falling steadily to the south boundary
    creek_mk = mask([creek])
    d_creek = dist_to(creek_mk)
    z -= 3.0 * np.exp(-(d_creek / 38.0) ** 2)
    cl = creek_line
    # bed level by distance along the creek (54 m at the top, 41 m at the bottom)
    near_i, near_j = np.nonzero(d_creek < 12)
    if len(near_i):
        pts = np.c_[X[near_i, near_j], Y[near_i, near_j]]
        s = np.array([cl.project(Point(p)) for p in pts[:: 1]])
        bed = 54.0 - 13.0 * s / cl.length
        zz = z[near_i, near_j]
        w = smoothstep(1 - d_creek[near_i, near_j] / 12)
        z[near_i, near_j] = zz * (1 - w) + np.minimum(zz, bed + 0.8 + 0.12 * d_creek[near_i, near_j] ** 1.2) * w
        inch = creek_mk[near_i, near_j]
        z[near_i[inch], near_j[inch]] = bed[inch] - 0.6
    # 3. the lake: a basin at 40 m with a shore falling to it
    lake_mk = mask([lake])
    d_lake = dist_to(lake_mk)
    # a short bank where the 18th's fairway wraps the bay (its landing ground stays level), a long
    # falling shore elsewhere
    fw18 = mask([g for n, g in F["fairway"] if n == 18])
    reach = 45.0 - 27.0 * smoothstep(1 - dist_to(fw18) / 40.0)
    shore = smoothstep(1 - d_lake / reach)
    z = z * (1 - shore) + np.minimum(z, 40.6 + 0.06 * d_lake) * shore
    z[lake_mk] = 40.0 - 1.8 * smoothstep(dist_in(lake_mk)[lake_mk] / 20)

    # 4. the holes: fairways smoothed, tee pads, greens and their surrounds, bunkers, features
    fw_mk = mask([g for _, g in F["fairway"]])
    zs = ndi.gaussian_filter(z, 7)
    wf = ndi.gaussian_filter(fw_mk.astype(float), 6)
    z = z * (1 - wf) + zs * wf
    for n, h in holes.items():
        sp = h.spec
        if "hogsback" in sp:
            s0, s1, ht = sp["hogsback"]
            for s in np.arange(s0, s1, 2.0):
                x, y = h.pos(s)
                k = smoothstep(min(s - s0, s1 - s) / 25)
                d2 = (X - x) ** 2 + (Y - y) ** 2
                bump = ht * k * np.exp(-d2 / (2 * 16.0 ** 2))
                z = np.maximum(z, z + bump * 0.0) + bump * 0.08  # accumulate a ridge along the line
        if "swale" in sp:
            s, depth = sp["swale"]
            x, y = h.pos(s)
            bx, by = unit(h.bearing_at(s))
            along = (X - x) * bx + (Y - y) * by
            across = (X - x) * by - (Y - y) * bx
            z -= depth * np.exp(-(along / 7.0) ** 2) * smoothstep(1 - np.abs(across) / 40)
        if "nose" in sp:
            s, off = sp["nose"]
            x, y = h.pos(s, off)
            z += 1.3 * np.exp(-((X - x) ** 2 + (Y - y) ** 2) / (2 * 8.0 ** 2))
    # tees: level pads a little above the ground
    for n, ts, box in F["tee"]:
        tm = mask([box])
        lvl = z[tm].mean() + 0.35
        w = smoothstep(1 - dist_to(tm) / 4.0)
        z = z * (1 - w) + lvl * w
    # greens: a plane with the designed fall, and the surround the design asks for
    for n, g in F["green"]:
        h = holes[n]
        gs = h.spec["green"]
        gm = mask([g])
        dg = dist_to(gm)
        di = dist_in(gm)
        cx, cy = h.gc
        z0 = z[gm].mean()
        sur = gs.get("surround", "open")
        bx, by = unit(h.gb)
        rx, ry = by, -bx
        U = (X - cx) * bx + (Y - cy) * by
        V = (X - cx) * rx + (Y - cy) * ry
        if sur == "plateau":
            z0 += 1.4
        if sur == "punchbowl":
            z0 -= 0.9
        tdir, pct = gs["tilt"]
        tx, ty = unit(h.gb + tdir)  # the direction the green falls towards
        plane = z0 - pct / 100.0 * ((X - cx) * tx + (Y - cy) * ty)
        reach = {"crowned": 16.0, "plateau": 14.0, "punchbowl": 26.0}.get(sur, 11.0)
        w = smoothstep(1 - dg / reach)
        w[gm] = 1.0
        # the surround's own shape, relative to the green's edge
        off = np.zeros(shape)
        ring_ = (~gm) & (dg < reach)
        if sur == "crowned":
            off = -1.5 * smoothstep(dg / 9.0)
        elif sur == "plateau":
            off = -1.6 * smoothstep(dg / 7.0)
        elif sur == "punchbowl":
            front = (U < 0) & (np.abs(V) < np.abs(U) * 0.55 + 6)
            rim = 2.4 * np.exp(-((dg - 13.0) / 5.5) ** 2)
            off = np.where(front, -0.2 * smoothstep(dg / 8), rim)
        elif sur == "redan":
            # the bank short right that feeds a ball left onto the green, and a fall at the back left
            off = np.where((U > 0) & (V < 0), -0.55 * smoothstep(dg / 8.0), 0.0)
        elif sur.startswith("falls-") or sur.startswith("open-"):
            side = sur.split("-")[1]
            sel = {"left": V < 0, "right": V > 0, "back": U > 0, "front": U < 0}[side]
            if sur.startswith("falls-"):
                off = np.where(sel, -1.2 * smoothstep(dg / 8.0), 0.0)
            else:  # open on that side: the approach runs on to it; a fall on the other side
                off = np.where(sel, 0.0, -0.7 * smoothstep(dg / 8.0))
        target = plane + np.where(gm, 0.0, off)
        z = np.where(gm | ring_, z * (1 - w) + target * w, z)
        if sur == "redan":
            zone = smoothstep((4 - U) / 6) * smoothstep((V + 4) / 6) * smoothstep((44 + U) / 8)
            bank = 0.065 * np.minimum(dg, 18.0) * (1 - smoothstep((dg - 20.0) / 10.0))
            z = z + np.where(gm, 0.0, zone * bank)
    # bunkers and waste: sand a little below the grass
    for n, kind, g in F["bunker"]:
        bm = mask([g])
        if not bm.any():
            continue
        depth = 1.2 if kind == "greenside" else 0.9
        z -= depth * smoothstep(dist_in(bm) / 2.5) * bm + 0.25 * depth * smoothstep(1 - dist_to(bm) / 2.0) * (~bm)
    for g in [g for _, g in F["waste"]] + F["sand"]:
        wm = mask([g])
        z -= 0.35 * smoothstep(dist_in(wm) / 4.0) * wm
    utm = from_origin(X0 - PAD, Y0 + H + PAD, 1.0, 1.0)
    prof = dict(driver="GTiff", height=shape[0], width=shape[1], count=1, dtype="float32", crs="EPSG:32610", transform=utm,
                compress="deflate", predictor=3, tiled=True)
    with rasterio.open(HERE / "raw" / "dtm.tif", "w", **prof) as f:
        f.write(z.astype(np.float32), 1)

    # 5. trees: Monterey-type pines on the heath and between the holes, oaks down the barranca
    # and round the lake, none on a line of play, an approach or a green's surround
    play = []
    for n, h in holes.items():
        play.append(LineString(h.pts).buffer(20))
        if len(h.pts) > 2 and "oak" not in h.spec:
            play.append(Polygon(h.pts).convex_hull.buffer(12))
        if h.spec["par"] == 3:
            play.append(LineString(h.pts).buffer(30))
        fws = [g for m, g in F["fairway"] if m == n]
        gr = [g for m, g in F["green"] if m == n][0]
        if fws:
            fw = fws[0]
            # the approach fan: the fairway's last 170 m and the green, joined
            tail = fw.intersection(Point(h.gc).buffer(190))
            play.append(unary_union([tail, gr]).convex_hull.buffer(6))
        play.append(gr.buffer(22))
    keep_off = mask(play) | (dist_to(fw_mk) < 8) | (dist_to(mask([g for _, _, g in F["tee"]])) < 7) | \
        (dist_to(mask([g for _, _, g in F["bunker"]])) < 5) | (dist_to(mask([g for _, g in F["waste"]])) < 3) | \
        (d_creek < 4) | (d_lake < 5)
    house = Point(D.CLUBHOUSE["at"]).buffer(45)
    keep_off |= mask([house])
    inside = mask([boundary])
    ok = ~keep_off
    noise = ndi.gaussian_filter(rng.normal(size=shape), 16)
    noise /= noise.std()
    spots = []
    cells: dict = {}

    def try_place(x, y, spacing, kind=None):
        i, j = int(H + PAD - y), int(x + PAD)
        if not (0 <= i < shape[0] and 0 <= j < shape[1]) or not ok[i, j]:
            return False
        cx_, cy_ = int(x // 10), int(y // 10)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for qx, qy in cells.get((cx_ + a, cy_ + b), ()):
                    if (qx - x) ** 2 + (qy - y) ** 2 < spacing ** 2:
                        return False
        cells.setdefault((cx_, cy_), []).append((x, y))
        spots.append((x, y, kind))
        return True

    # the specimen oak on the 10th's corner, and pines along the left of the 1st
    special = []
    for n, h in holes.items():
        if "oak" in h.spec:
            s, off, ht, r = h.spec["oak"]
            x, y = h.pos(s, off)
            special.append((x, y, ht, r, False))
            cells.setdefault((int(x // 10), int(y // 10)), []).append((x, y))
    for (x, y, ht, r, con) in special:
        pass
    stands = ndi.gaussian_filter(rng.normal(size=shape), 26)
    stands /= stands.std()
    loose = ndi.gaussian_filter(rng.normal(size=shape), 6)
    loose /= loose.std()
    sand_mk = mask(F["sand"])
    cand = rng.uniform([-PAD / 2, -PAD / 2], [W + PAD / 2, H + PAD / 2], size=(140000, 2))
    for x, y in cand:
        i, j = int(H + PAD - y), int(x + PAD)
        if not (0 <= i < shape[0] and 0 <= j < shape[1]) or sand_mk[i, j]:
            continue
        if inside[i, j]:
            if stands[i, j] > 0.2:
                try_place(x, y, 7.2)          # a stand of pines
            elif loose[i, j] > 1.25:
                try_place(x, y, 15.0)         # a loose tree in the open
        elif stands[i, j] > -0.9:
            try_place(x, y, 7.0)              # the woods beyond the boundary
    # round the lake: a few oaks, set back from the water
    shore_ = (d_lake > 9) & (d_lake < 30) & inside & ok
    si_, sj_ = np.nonzero(shore_)
    for k in rng.permutation(len(si_))[:1500]:
        if loose[si_[k], sj_[k]] > 0.4:
            try_place(sj_[k] - PAD + 0.5, H + PAD - si_[k] - 0.5, 18.0, "oak")
    # oaks along both banks of the barranca, 6-9 m out
    bank = (d_creek > 6) & (d_creek < 9) & inside & ok
    bi, bj = np.nonzero(bank)
    for k in rng.permutation(len(bi))[:6000]:
        try_place(bj[k] - PAD + 0.5, H + PAD - bi[k] - 0.5, 11.0, "oak")
    chm = np.zeros(shape, np.float32)

    def stamp(x, y, ht, r, conifer):
        i0, i1 = int(H + PAD - y - r - 1), int(H + PAD - y + r + 2)
        j0, j1 = int(x + PAD - r - 1), int(x + PAD + r + 2)
        i0, j0 = max(i0, 0), max(j0, 0)
        d = np.hypot(X[i0:i1, j0:j1] - x, Y[i0:i1, j0:j1] - y)
        cap = np.where(d < r, ht * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)) ** (0.9 if conifer else 0.5), 0)
        chm[i0:i1, j0:j1] = np.maximum(chm[i0:i1, j0:j1], cap)

    n_con = 0
    for x, y, kind in spots:
        south = y < 520
        near_creek = d_creek[int(H + PAD - y), int(x + PAD)] < 30
        p_con = 0.2 if (kind == "oak" or near_creek) else (0.5 if south else 0.84)
        conifer = rng.random() < p_con
        n_con += conifer
        ht = rng.uniform(13, 24) if conifer else rng.uniform(11, 19)
        r = ht * (rng.uniform(0.15, 0.2) if conifer else rng.uniform(0.27, 0.35))
        stamp(x, y, ht, r, conifer)
    for (x, y, ht, r, con) in special:
        stamp(x, y, ht, r, con)
    with rasterio.open(HERE / "raw" / "chm.tif", "w", **prof) as f:
        f.write(chm, 1)
    return z, len(spots) + len(special), n_con


def plan(holes, F, creek, lake, boundary, out):
    from PIL import Image, ImageDraw
    S = 1.0
    img = Image.new("RGB", (W, H), (64, 98, 52))
    d = ImageDraw.Draw(img)

    def P(p):
        return (p[0], H - p[1])

    def fill(g, col):
        for p in (g.geoms if isinstance(g, MultiPolygon) else [g]):
            if not p.is_empty:
                d.polygon([P(q) for q in p.exterior.coords], fill=col)

    d.polygon([P(q) for q in boundary.exterior.coords], outline=(230, 230, 230))
    for n, g in F["waste"]:
        fill(g, (214, 196, 150))
    for g in F["sand"]:
        fill(g, (226, 210, 168))
    for n, g in F["fairway"]:
        fill(g, (122, 170, 82))
    fill(creek, (60, 110, 190))
    fill(lake, (60, 110, 190))
    for n, ts, g in F["tee"]:
        fill(g, {"Blue": (90, 140, 230), "White": (240, 240, 240), "Red": (220, 80, 80)}[ts])
    for n, kind, g in F["bunker"]:
        fill(g, (238, 228, 196))
    for n, g in F["green"]:
        fill(g, (150, 214, 110))
    for n, h in holes.items():
        d.line([P(p) for p in h.pts], fill=(255, 255, 200), width=1)
        x, y = P(h.pts[0])
        d.text((x + 8, y - 8), str(n), fill=(255, 255, 255))
    img.save(out)


def main():
    holes, F = build_features()
    boundary = Polygon(chaikin(D.BOUNDARY, 3, closed=True)).buffer(0)
    creek, creek_line = creek_poly()
    lake = lake_poly()
    (HERE / "raw").mkdir(exist_ok=True)
    feats = write_geojson(holes, F, creek, lake, boundary)
    if "--plan" in sys.argv:
        (HERE / "build").mkdir(exist_ok=True)
        plan(holes, F, creek, lake, boundary, HERE / "build" / "plan.png")
    card = []
    for n, h in holes.items():
        yd = {ts: round(measure(h, F["tees"][n][ts]) / YD) for ts in D.TEE_SETS}
        card.append((n, h.spec["par"], h.spec["si"], yd["Blue"], yd["White"], yd["Red"]))
    with open(HERE / "scorecard.csv", "w", newline="") as f:
        wtr = csv.writer(f)
        wtr.writerow(["hole", "par", "handicap", "blue", "white", "red"])
        for row in card:
            wtr.writerow(row)
    totals = {"Blue": sum(r[3] for r in card), "White": sum(r[4] for r in card), "Red": sum(r[5] for r in card)}
    cfg_path = HERE / "course_config.json"
    if cfg_path.exists():
        cfg = json.load(open(cfg_path))
        if any(t.get("total_yd") != totals.get(t["name"], t.get("total_yd")) for t in cfg["tee_sets"]):
            for t in cfg["tee_sets"]:
                t["total_yd"] = totals.get(t["name"], t.get("total_yd"))
            json.dump(cfg, open(cfg_path, "w"), indent=2)
            open(cfg_path, "a").write("\n")
    if "--no-rasters" not in sys.argv:
        z, ntrees, ncon = build_rasters(holes, F, creek, creek_line, lake, boundary)
        print(f"[line_of_charm] dtm {z.min():.1f}-{z.max():.1f} m, {ntrees} trees ({ncon} pines)")
    par = sum(h.spec["par"] for h in holes.values())
    print(f"[line_of_charm] world {W} x {H} m, {len(feats)} features, par {par}; "
          f"Blue {totals['Blue']} yd, White {totals['White']} yd, Red {totals['Red']} yd")
    for r in card:
        print(f"  {r[0]:2d} par {r[1]} SI {r[2]:2d}  {r[3]:3d} / {r[4]:3d} / {r[5]:3d}  {D.HOLES[r[0]]['name']}")


if __name__ == "__main__":
    main()
