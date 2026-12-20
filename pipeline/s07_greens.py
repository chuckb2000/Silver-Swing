"""Step 8 (5.6 item 4): shape the greens by script.

Lidar is too coarse for real green breaks, so each green gets an analytic
model: a plane fitted to the bare-earth DEM over the green (tilt clamped to
1-3%), plus 1-2 low-frequency undulations (<= 1.5% local slope), a flat zone
(<= 2%) of 3 m radius around the pin, blended into the surrounding terrain
over 3 m. The same model is evaluated by the game at runtime.
Writes build/greens.json and appends the checks to build/greens_report.md.
"""
from __future__ import annotations

import json
import math
import warnings

import geopandas as gpd
import numpy as np
from shapely.geometry import Point

from common import build_dir, course_name_from_argv, load_config, rnd, write_json
from terrain import GreenModel, Terrain

warnings.filterwarnings("ignore")

BLEND = 3.0
PIN_R0, PIN_R1 = 3.0, 9.0
MAX_BUMP_SLOPE = 0.015
MAX_TILT = 0.025
UPPER = {"left": "on the right", "right": "on the left", "front": "at the back", "back": "at the front"}


def tier_for(spec, hole, green_c, tee, poly=None):
    """A tier line on a green (config `green_tiers`). `low_side` left/right (as seen
    from the tee): the line runs along the line of play through the green centre
    (Highland Links 9). `low_side` front/back: the line runs across the line of play;
    with `line_frac` (and the green polygon) it sits that fraction of the green's
    depth from the low edge (Langston 13: a small front tier), else through the
    centre. `drop_m` between the tiers; `width_m` of the step."""
    if "nx" in spec:
        # an explicit tier line (x, y on it, unit normal nx, ny towards the upper side): a course that
        # designs its greens (Line of Charm: a swale or two plateaus are two lines)
        return {"x": rnd(float(spec["x"]), 3), "y": rnd(float(spec["y"]), 3), "nx": rnd(float(spec["nx"]), 5),
                "ny": rnd(float(spec["ny"]), 5), "w": float(spec.get("width_m", 4.0)), "h": float(spec["drop_m"])}
    pts = hole["tees"][tee]["centerline"]
    (ax, ay), (bx, by) = pts[-2], pts[-1]
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    side = spec.get("low_side", "left")
    px, py = green_c.x, green_c.y
    if side in ("front", "back"):
        nx, ny = (ux, uy) if side == "front" else (-ux, -uy)  # normal points to the upper tier
        if spec.get("line_frac") is not None and poly is not None:
            s = [(x - green_c.x) * ux + (y - green_c.y) * uy for x, y in poly.exterior.coords]
            f = float(spec["line_frac"])
            s0 = min(s) + f * (max(s) - min(s)) if side == "front" else max(s) - f * (max(s) - min(s))
            px, py = green_c.x + ux * s0, green_c.y + uy * s0
    else:
        nx, ny = (uy, -ux) if side == "left" else (-uy, ux)  # normal points to the upper tier
    return {"x": rnd(px, 3), "y": rnd(py, 3), "nx": rnd(nx, 5), "ny": rnd(ny, 5),
            "w": float(spec.get("width_m", 4.0)), "h": float(spec["drop_m"])}


def upper_tier_pin(tier, poly, margin):
    """The centre of the green's part on the upper tier, at least `margin` m past the
    middle of the step (config green_tiers `pin: upper_tier`)."""
    from shapely.geometry import Polygon as P_
    nx, ny, x0, y0 = tier["nx"], tier["ny"], tier["x"], tier["y"]
    tx, ty = -ny, nx
    R = 500.0
    a = (x0 + nx * margin, y0 + ny * margin)
    half = P_([(a[0] - tx * R, a[1] - ty * R), (a[0] + tx * R, a[1] + ty * R),
               (a[0] + tx * R + nx * R, a[1] + ty * R + ny * R), (a[0] - tx * R + nx * R, a[1] - ty * R + ny * R)])
    part = poly.intersection(half)
    if part.is_empty:
        return None
    c = part.centroid
    return c if part.contains(c) else part.representative_point()


def main():
    name = course_name_from_argv()
    cfg = load_config(name)
    # one entry per hole as a rule; a course may give a hole several (each a tier line)
    tiers_all: dict[int, list] = {}
    for t in cfg.get("green_tiers", []):
        tiers_all.setdefault(int(t["hole"]), []).append(t)
    tiers_cfg = {h: ts[0] for h, ts in tiers_all.items()}
    # optional: designed undulations (green_bumps: {"hole", "bumps": [{x, y, a, s}]}) in place of the
    # random ones (Line of Charm: ridges, hollows, a horseshoe)
    bumps_cfg = {int(b["hole"]): b["bumps"] for b in cfg.get("green_bumps", [])}
    # optional: a green the course knows to be steeper than the usual cap (Waverley 11, developer 2026-10-19)
    tilt_cfg = {int(t["hole"]): t for t in cfg.get("green_tilt", [])}
    bdir = build_dir(name)
    base = np.load(bdir / "height_base.npy").astype(np.float64)
    holes = json.load(open(bdir / "holes.json"))
    g = gpd.read_file(bdir / "course_local.geojson")
    greens = g[g.kind == "green"]
    hole_by_no = {h["number"]: h for h in holes}
    # with several layouts (s06 writes them all into holes.json) a green's key is
    # 1000 * (layout index + 1) + hole number, so seeds stay unique per green
    lay_ids = list(dict.fromkeys(h["layout"] for h in holes if "layout" in h))
    pin_for = {h["green_osm"]: ((1000 * (lay_ids.index(h["layout"]) + 1) + h["number"]) if "layout" in h else h["number"], h["pin"])
               for h in holes}
    label = {h["green_osm"]: f"{h['layout'].split('_')[-1]} {h['number']}" for h in holes if "layout" in h}
    t0 = Terrain(base, [])
    notes = []
    models, report = [], ["# Green shaping checks", "", "| green | hole | fitted tilt % | used tilt % | bumps | max slope % | max slope within 3 m of pin % |", "|---|---|---|---|---|---|---|"]
    for k, (_, row) in enumerate(greens.iterrows()):
        poly = row.geometry
        if poly.geom_type == "MultiPolygon":
            poly = max(poly.geoms, key=lambda p: p.area)
        poly = poly.simplify(0.15)
        c = poly.centroid
        minx, miny, maxx, maxy = poly.bounds
        pts = [(x, y) for x in np.arange(minx, maxx, 0.5) for y in np.arange(miny, maxy, 0.5) if poly.contains(Point(x, y))]
        P = np.array(pts)
        Z = np.array([t0.base_z(x, y) for x, y in pts])
        A = np.c_[np.ones(len(P)), P[:, 0] - c.x, P[:, 1] - c.y]
        coef, *_ = np.linalg.lstsq(A, Z, rcond=None)
        z0, gx, gy = coef
        tilt = math.hypot(gx, gy)
        hole_no, pin = pin_for.get(row.osm, (None, None))
        cap = tilt_cfg[hole_no]["max_tilt"] if hole_no in tilt_cfg else MAX_TILT
        floor = tilt_cfg[hole_no].get("min_tilt", 0.01) if hole_no in tilt_cfg else 0.01  # optional: the practice ground's flat green
        used = min(cap, max(floor, tilt))
        if tilt > 1e-9:
            gx, gy = gx / tilt * used, gy / tilt * used
        seed = 7919 * (hole_no or (100 + k)) + 13
        rng = np.random.default_rng(seed)
        bumps = []
        inner = poly.buffer(-2.0)
        nb = 1 + int(rng.random() < 0.6)
        tiers = [tier_for(t, hole_by_no[hole_no], c, cfg["default_tee"], poly) for t in tiers_all.get(hole_no, [])]
        if tiers:
            nb = 0  # the tier is this green's feature; no random undulations on top of it
        if hole_no in tilt_cfg and "bumps" in tilt_cfg[hole_no]:
            nb = int(tilt_cfg[hole_no]["bumps"])  # the slope is this green's feature
        if hole_no in bumps_cfg:
            bumps = [{"x": rnd(float(b["x"])), "y": rnd(float(b["y"])), "a": rnd(float(b["a"]), 4), "s": rnd(float(b["s"]), 2)}
                     for b in bumps_cfg[hole_no]]
            nb = 0
        tries = 0
        while len(bumps) < nb and tries < 200 and not inner.is_empty:
            tries += 1
            bx = rng.uniform(minx, maxx)
            by = rng.uniform(miny, maxy)
            if not inner.contains(Point(bx, by)):
                continue
            if pin is not None and math.hypot(bx - pin[0], by - pin[1]) < 7.5:
                continue
            if any(math.hypot(bx - b["x"], by - b["y"]) < 6 for b in bumps):
                continue
            s = float(rng.uniform(3.5, 6.0))
            a = float(rng.uniform(0.55, 0.9)) * MAX_BUMP_SLOPE / 0.6065 * s * (1 if rng.random() < 0.5 else -1)
            bumps.append({"x": rnd(bx), "y": rnd(by), "a": rnd(a, 4), "s": rnd(s, 2)})
        d = {
            "id": row.osm, "hole": hole_no,
            "poly": [[rnd(x), rnd(y)] for x, y in poly.exterior.coords],
            "cx": rnd(c.x, 3), "cy": rnd(c.y, 3), "z0": rnd(z0, 4), "gx": rnd(gx, 5), "gy": rnd(gy, 5),
            "bumps": bumps, "blend": BLEND,
        }
        if tiers:
            d["tiers"] = tiers
        if pin is not None:
            gm = GreenModel(d)
            zp = gm.model(pin[0], pin[1])
            f = min(used, 0.015)
            fx, fy = (gx / used * f, gy / used * f) if used > 0 else (0.0, 0.0)
            # on a tiered green the flat zone blends out within 1 m, so it doesn't level the step (nor a
            # green's designed rolls: green_bumps)
            r1 = PIN_R0 + 1.0 if (tiers or hole_no in bumps_cfg) else PIN_R1
            d["pinFlat"] = {"px": pin[0], "py": pin[1], "r0": PIN_R0, "r1": r1, "zp": rnd(zp, 4), "fx": rnd(fx, 5), "fy": rnd(fy, 5)}
        gm = GreenModel(d)
        # checks
        def slope_at(x, y, e=0.25):
            return math.hypot(gm.shaped(x + e, y) - gm.shaped(x - e, y), gm.shaped(x, y + e) - gm.shaped(x, y - e)) / (2 * e)
        s_all = max(slope_at(x, y) for x, y in pts)
        s_pin = max((slope_at(x, y) for x, y in pts if pin is not None and math.hypot(x - pin[0], y - pin[1]) <= 3.0), default=0)
        d["check"] = {"max_slope_pct": rnd(s_all * 100, 2), "max_pin_slope_pct": rnd(s_pin * 100, 2), "fitted_tilt_pct": rnd(tilt * 100, 2)}
        models.append(d)
        report.append(f"| {row.osm} | {label.get(row.osm, hole_no) or 'practice'} | {tilt * 100:.1f} | {used * 100:.1f} | {len(bumps)} | {s_all * 100:.1f} | {s_pin * 100:.1f} |")
        if tiers and len(tiers) > 1:
            notes.append(f"- Hole {hole_no}: {len(tiers)} tier lines (config green_tiers): "
                         + "; ".join(f"step {t['h']:.2f} m over {t['w']:.1f} m" for t in tiers) + ". The max slope above is the steps, by design.")
        elif tiers:
            tr = tiers[0]
            mx, my = (c.x, c.y) if tiers_cfg[hole_no].get("low_side", "left") in ("left", "right") else (tr["x"], tr["y"])
            hi = gm.shaped(mx + 4 * tr["nx"], my + 4 * tr["ny"]) - gm.shaped(mx - 4 * tr["nx"], my - 4 * tr["ny"])
            notes.append(f"- Hole {hole_no}: two-tiered green ({tiers_cfg[hole_no].get('note', 'config green_tiers')}): "
                         f"step {tr['h']:.2f} m over {tr['w']:.1f} m{' along the line of play' if tiers_cfg[hole_no].get('low_side', 'left') in ('left', 'right') else ' across the line of play'}, upper tier "
                         f"{UPPER[tiers_cfg[hole_no].get('low_side', 'left')]}; measured {hi:.2f} m between points 4 m either side. "
                         f"The max slope above is the step itself, by design.")
    write_json(bdir / "greens.json", models)
    if notes:
        report += [""] + notes
    (bdir / "greens_report.md").write_text("\n".join(report) + "\n")
    print("\n".join(report))


if __name__ == "__main__":
    main()
