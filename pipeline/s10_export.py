"""Step 11: export engine-ready files to game/public/courses/<course>/ and
write data/<course>/validation_report.md (yardages + open items).

Engine encodings (all images are plain 8-bit PNGs so browsers decode them
exactly; the game reads them with colorSpaceConversion 'none'):
  surface.png  greyscale, value = surface id, 0.5 m/px, row 0 = north
  height.png   RGB, R*256+G = uint16 height (min..max), 1 m vertices, row 0 = north
  terrain/c_<col>_<row>.png  512 px art chunks (palette PNG)
"""
from __future__ import annotations

import json
import math
import shutil
import warnings
from datetime import date

import geopandas as gpd
import numpy as np
from PIL import Image

from pngcache import save_png
from shapely.geometry import MultiPolygon, Polygon

from common import build_dir, course_dir, course_name_from_argv, game_boundary, GORSE_SURF, WASTE_SURF, surf_ids, layout_dir, layouts, load_config, marsh_ids, marsh_outside_ids, out_dir, play_boundary, PX_PER_M, rnd, ROOT, SURF, World, write_json

warnings.filterwarnings("ignore")

CHUNK = 512
# optional per-theme minimap colours (palettes/<theme>.json "minimap" / "minimap_trees"), set in main()
MINIMAP: dict = {}
MINIMAP_TREES: dict = {}
# minimap tree colours (dark, lit) when the theme doesn't set them; cherries are the potomac blossoms
MAP_TREE_COLOURS = {"conifer": ([31, 74, 50], [58, 112, 74]), "deciduous": ([47, 96, 44], [80, 140, 66]),
                    "cherry": ([196, 96, 140], [244, 178, 206]),
                    "shrub": ([140, 60, 110], [226, 120, 170])}  # garden shrubs (garden.sprites)


def to_palette_png(arr: np.ndarray, path):
    """Save an RGB(A) array as an exact palette PNG when it has <= 256 colours."""
    img = Image.fromarray(arr)
    if arr.shape[-1] == 3:
        # count the colours as packed 24-bit ints (np.unique over rows sorted the whole image: 50 s a course)
        a = arr.reshape(-1, 3).astype(np.uint32)
        n_colours = len(np.unique((a[:, 0] << 16) | (a[:, 1] << 8) | a[:, 2]))
    if arr.shape[-1] == 3 and n_colours <= 256:
        pal_img = img.quantize(colors=n_colours, method=Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE)
        # verify exactness, fall back to RGB if quantisation changed a colour
        if np.array_equal(np.array(pal_img.convert("RGB")), arr):
            save_png(pal_img, path, optimize=True)
            return
    save_png(img, path, optimize=True)


def hex_rgb(h: str):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def schematic(surf_blocks_mode, P):
    col = {
        SURF["ob"]: "#5f8a45", SURF["rough"]: "#3f8a3c", SURF["fairway"]: "#62b64c", SURF["fringe"]: "#6cc052",
        SURF["green"]: "#86d667", SURF["tee"]: "#79c95c", SURF["bunker"]: "#eadcb3", SURF["water"]: "#3e72a3",
        SURF["cartpath"]: "#a79f8e", SURF["woods"]: "#2c5a33", SURF["ob_road"]: "#6a6b72", SURF["ob_water"]: "#3e72a3",
        SURF["ob_woods"]: "#294c2f", SURF["ob_building"]: "#8a6a58", SURF["building"]: "#9a5a48", SURF["range"]: "#73b15a",
        SURF["ob_sand"]: "#eadcb3", GORSE_SURF: "#5c6a2c", WASTE_SURF: "#e2d3a6",
    }
    col.update({SURF[k]: v for k, v in MINIMAP.items()})
    lut = np.zeros((32, 3), np.uint8)
    for k, v in col.items():
        v = v.lstrip("#")
        lut[k] = [int(v[i:i + 2], 16) for i in (0, 2, 4)]
    return lut[surf_blocks_mode]


def block_mode(surf, f):
    H, W = surf.shape
    Hb, Wb = H // f, W // f
    blocks = surf[:Hb * f, :Wb * f].reshape(Hb, f, Wb, f).transpose(0, 2, 1, 3).reshape(Hb, Wb, f * f)
    counts = np.stack([(blocks == c).sum(-1) for c in range(32)], -1)
    # prefer small but important features (bunker, water, green) when present in >= 30% of the block
    for c, wgt in ((SURF["bunker"], 1.8), (SURF["water"], 1.6), (SURF["green"], 1.6), (SURF["cartpath"], 0.8)):
        counts[..., c] = counts[..., c] * wgt
    return counts.argmax(-1).astype(np.uint8)


def render_map(surf, z_px, trees, world, f, region=None):
    """Schematic map at f art-pixels per map pixel (f=4 -> 2 m/px)."""
    mode = block_mode(surf, f)
    rgb = schematic(mode, None).astype(np.float32)
    # light hillshade
    zb = z_px[: mode.shape[0] * f, : mode.shape[1] * f].reshape(mode.shape[0], f, mode.shape[1], f).mean((1, 3))
    m_per = f / PX_PER_M
    gy, gx = np.gradient(zb, m_per)
    shade = (-gx * -1 + gy * -1) * -1  # NW light
    shade = np.clip((-gx + gy) * 1.2, -0.25, 0.25)  # x east, rows go south => gy is -dz/dnorth
    rgb *= (1 + shade[..., None] * 0.6)
    img = np.clip(rgb, 0, 255).astype(np.uint8)
    # trees as top-down canopy blobs
    Hm, Wm = mode.shape
    for t in trees:
        cx = t["x"] / m_per
        cy = (world.height - t["y"]) / m_per
        r = max(0.8, t["r"] / m_per)
        x0, x1 = int(cx - r - 1), int(cx + r + 2)
        y0, y1 = int(cy - r - 1), int(cy + r + 2)
        if x1 < 0 or y1 < 0 or x0 >= Wm or y0 >= Hm:
            continue
        yy, xx = np.mgrid[max(0, y0):min(Hm, y1), max(0, x0):min(Wm, x1)]
        d = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy)
        inside = d <= r
        if t["type"] in MINIMAP_TREES:
            dark, lite = (np.array(hex_rgb(c)) for c in MINIMAP_TREES[t["type"]])
        else:
            dark, lite = (np.array(c) for c in MAP_TREE_COLOURS.get(t["type"], MAP_TREE_COLOURS["deciduous"]))
        hl = (xx + 0.5 - cx + yy + 0.5 - cy) < -r * 0.35
        sub = img[yy, xx]
        sub[inside] = dark
        sub[inside & hl] = lite
        img[yy, xx] = sub
    return img


def nines_of(spec, numbers: list[int]):
    """course_config.json "nines" (optional; a club of three or more nines):
    [{"id": "red", "name": "Red", "holes": [1, 9]}, ...] with "holes" a first-last
    range or a list of the course's hole numbers. Every hole in exactly one nine."""
    if not spec:
        return None
    import re
    out = []
    for n in spec:
        hs = n["holes"]
        hs = list(range(hs[0], hs[1] + 1)) if len(hs) == 2 and hs[1] - hs[0] > 1 else list(hs)
        if not re.fullmatch(r"[a-z0-9_]{1,16}", n["id"]):
            raise SystemExit(f"[s10] nine id {n['id']!r}: lower-case letters, digits and _ only (at most 16)")
        out.append({"id": n["id"], "name": n.get("name", n["id"]), "holes": hs})
    flat = [h for n in out for h in n["holes"]]
    if len(out) < 3 or sorted(flat) != sorted(numbers) or len(set(flat)) != len(flat):
        raise SystemExit(f"[s10] nines must be three or more and cover every hole once: {flat} vs {numbers}")
    return out


def theme_has_shrubs(theme: str) -> bool:
    """Does the theme draw its own bushes (palettes/<theme>.json "trees": {"shrub": ...})?"""
    pal = ROOT / "assets-src" / "palettes" / f"{theme}.json"
    return pal.exists() and bool(json.load(open(pal)).get("trees", {}).get("shrub"))


def update_course_lists():
    """Remake the game's course lists from every exported course.json (game/scripts/course-lists.mjs).
    They are generated, not committed, so no course build edits a shared file; the game's build
    and dev server make them too, so a machine without node only skips this convenience."""
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        print("[s10] node not found: courses/index.json is made by the game's build instead")
        return
    subprocess.run([node, "scripts/course-lists.mjs"], cwd=ROOT / "game", check=True)


def export_greens(src_dir, out):
    """Copy one layout's putting views (s09b) into its course folder."""
    if (out / "greens").exists():
        shutil.rmtree(out / "greens")
    (out / "greens").mkdir(parents=True)
    gv_path = src_dir / "greens" / "green_views.json"
    green_views = json.load(open(gv_path)) if gv_path.exists() else []
    for v in green_views:
        for layer in ("far", "near", "close"):
            for key in ("file", "trees", "treesImage"):
                src = src_dir / v[layer][key]
                if key == "file":
                    to_palette_png(np.array(Image.open(src).convert("RGB")), out / v[layer][key])
                else:
                    shutil.copy(src, out / v[layer][key])
    return green_views


def export_minimaps(holes, tee_of, surf, z_px, trees, world, green_by_osm, out):
    (out / "maps").mkdir(parents=True, exist_ok=True)
    minimaps = []
    for h in holes:
        t = h["tees"][tee_of]
        pts = np.array(t["centerline"] + [h["pin"]])
        gpoly = Polygon(green_by_osm[h["green_osm"]]["poly"])
        gb = gpoly.bounds
        x0, y0 = min(pts[:, 0].min(), gb[0]) - 28, min(pts[:, 1].min(), gb[1]) - 28
        x1, y1 = max(pts[:, 0].max(), gb[2]) + 28, max(pts[:, 1].max(), gb[3]) + 28
        bw, bh = x1 - x0, y1 - y0
        # keep at least a 1:1.6 aspect so straight holes still show their surroundings
        if bh < bw / 1.6:
            pad = (bw / 1.6 - bh) / 2
            y0, y1 = y0 - pad, y1 + pad
        elif bw < bh / 1.6:
            pad = (bh / 1.6 - bw) / 2
            x0, x1 = x0 - pad, x1 + pad
        bw, bh = x1 - x0, y1 - y0
        box = (72, 104) if bh >= bw else (104, 72)
        mpp = max(2, math.ceil(max(bw / box[0], bh / box[1])))
        f = int(mpp * PX_PER_M)
        wpx, hpx = int(math.ceil(bw / mpp)), int(math.ceil(bh / mpp))
        # crop surface block aligned to f
        c0 = int(x0 * PX_PER_M) // f * f
        r0 = int((world.height - y1) * PX_PER_M) // f * f
        c0 = max(0, c0); r0 = max(0, r0)
        sub = surf[r0:r0 + hpx * f, c0:c0 + wpx * f]
        zsub = z_px[r0:r0 + hpx * f, c0:c0 + wpx * f]
        local_world = World({"world": {"x0": 0, "y0": 0, "width": world.width, "height": world.height}, "epsg": world.epsg})
        # shift trees into the crop frame
        mx0 = c0 / PX_PER_M
        my1 = world.height - r0 / PX_PER_M
        tr_sub = [dict(tt, x=tt["x"] - mx0, y=tt["y"] - (my1 - sub.shape[0] / PX_PER_M)) for tt in trees
                  if mx0 - 10 <= tt["x"] <= mx0 + sub.shape[1] / PX_PER_M + 10 and my1 - sub.shape[0] / PX_PER_M - 10 <= tt["y"] <= my1 + 10]
        local_world.height = sub.shape[0] / PX_PER_M
        img = render_map(sub, zsub, tr_sub, local_world, f)
        fname = f"hole{h['number']:02d}.png"
        save_png(Image.fromarray(img), out / "maps" / fname, optimize=True)
        minimaps.append({"hole": h["number"], "file": f"maps/{fname}", "x0": rnd(mx0, 3), "y1": rnd(my1, 3), "mPerPx": mpp,
                         "w": int(img.shape[1]), "h": int(img.shape[0])})
    return minimaps



def integral_areas(g, cfg, world, boundary):
    """Integral objects (course_config "integral"; Old Course chat, 2026-11-13): roads, paths and walls
    the local rules make part of the course. A ball on a cart path or building inside one plays as it
    lies. Each entry: {"name": ..., "osm": [feature ids] with "buffer_m" (lines become strips), and/or
    "lonlat": [[lon, lat], ...] (a ring traced by hand)}. Clipped to the boundary; course.json
    "integral": [{"name", "poly"}], one entry per part."""
    from pyproj import Transformer
    from shapely.ops import unary_union
    out = []
    to_utm = Transformer.from_crs(4326, world.epsg, always_xy=True)
    for it in cfg.get("integral") or []:
        parts = []
        ids = it.get("osm") or []
        if ids:
            sel = g[g.osm.isin(ids)]
            missing = sorted(set(ids) - set(sel.osm))
            if missing:
                raise SystemExit(f"[s10] integral {it['name']!r}: no feature {missing} in course_local.geojson")
            buf = float(it.get("buffer_m", 0.5))
            parts += [geom.buffer(buf) for geom in sel.geometry]
        if it.get("lonlat"):
            ring = [world.to_local(*to_utm.transform(lon, lat)) for lon, lat in it["lonlat"]]
            parts.append(Polygon(ring).buffer(0))
        geom = unary_union(parts).intersection(boundary) if parts else None
        if geom is None or geom.is_empty:
            raise SystemExit(f"[s10] integral {it['name']!r}: nothing inside the boundary")
        polys = [p for p in getattr(geom, "geoms", [geom]) if p.geom_type == "Polygon" and p.area >= 1]
        for p in polys:
            out.append({"name": it["name"], "poly": [[rnd(x), rnd(y)] for x, y in p.simplify(0.2).exterior.coords]})
    return out


def main():
    name = course_name_from_argv()
    cfg = load_config(name)
    world = World(cfg)
    cdir = course_dir(name)
    bdir = build_dir(name)
    lays = layouts(cfg)
    shared = lays[0]["shared"]
    out = out_dir(name)
    theme = json.load(open(ROOT / "assets-src" / "palettes" / f"{cfg['theme']}.json"))
    MINIMAP.update(theme.get("minimap", {}))
    MINIMAP_TREES.update(theme.get("minimap_trees", {}))
    if (out / "terrain").exists():
        shutil.rmtree(out / "terrain")
    (out / "terrain").mkdir(parents=True)
    (out / "maps").mkdir(exist_ok=True)

    # terrain chunks ----------------------------------------------------------
    art = np.array(Image.open(bdir / "art" / "terrain.png").convert("RGB"))
    H, W = art.shape[:2]
    cols, rows = math.ceil(W / CHUNK), math.ceil(H / CHUNK)
    for j in range(rows):
        for i in range(cols):
            to_palette_png(art[j * CHUNK:(j + 1) * CHUNK, i * CHUNK:(i + 1) * CHUNK], out / "terrain" / f"c_{i}_{j}.png")
    # putting views (s09b): high-resolution green art and tree atlases
    if not shared:
        green_views = export_greens(bdir, out)
    elif (out / "greens").exists():
        shutil.rmtree(out / "greens")

    # surface map -------------------------------------------------------------
    surf = np.load(bdir / "surface.npy")
    save_png(Image.fromarray(surf, "L"), out / "surface.png", optimize=True)
    shutil.copy(bdir / "surface_legend.json", out / "surface_legend.json")
    map_surf = surf  # what the minimaps draw (range_art "rough": a range drawn as rough, as in s09)
    if cfg.get("range_art") == "rough":
        map_surf = surf.copy()
        map_surf[surf == SURF["range"]] = SURF["rough"]
    if cfg.get("rock_water_osm"):  # penalty areas over rock drawn as rock (s09_render, rock_water_osm)
        from rasterio.features import rasterize as _rasterize
        from rasterio.transform import Affine as _Affine
        _g = gpd.read_file(bdir / "course_local.geojson")
        _rock = _rasterize([(geom, 1) for geom in _g[_g.osm.isin(cfg["rock_water_osm"])].geometry], out_shape=surf.shape,
                           transform=_Affine(1 / PX_PER_M, 0, 0, 0, -1 / PX_PER_M, cfg["world"]["height"]),
                           fill=0, dtype="uint8").astype(bool) & (surf == SURF["water"])
        map_surf = map_surf.copy()
        map_surf[_rock] = SURF["ob_road"]

    # heightmap ------------------------------------------------------------------
    hb = np.load(bdir / "height_base.npy").astype(np.float64)
    zmin, zmax = float(hb.min()), float(hb.max())
    q = np.round((hb - zmin) / (zmax - zmin) * 65535).astype(np.uint16)
    q = np.flipud(q)  # row 0 = north
    rgb = np.zeros(q.shape + (3,), np.uint8)
    rgb[..., 0] = q >> 8
    rgb[..., 1] = q & 255
    save_png(Image.fromarray(rgb, "RGB"), out / "height.png", optimize=True)
    write_json(out / "height.json", {"cols": int(q.shape[1]), "rows": int(q.shape[0]), "res": 1.0,
                                      "min": round(zmin, 4), "max": round(zmax, 4), "encoding": "R*256+G, row0=north",
                                      "samples": [[i, j, round(float(hb[j, i]), 4)] for i, j in
                                                  ((round(f * (hb.shape[1] - 1)), round(f * (hb.shape[0] - 1))) for f in (0.1, 0.5, 0.9))]})

    # trees -------------------------------------------------------------------
    # c: 1 = conifer, 2 = flowering cherry (potomac theme), 3 = flowering shrub (garden.sprites; sprites/shrubs.png)
    trees = json.load(open(bdir / "trees.json"))
    write_json(out / "trees.json", {
        "x": [t["x"] for t in trees], "y": [t["y"] for t in trees], "h": [t["h"] for t in trees],
        "r": [t["r"] for t in trees], "c": [{"conifer": 1, "cherry": 2, "shrub": 3}.get(t["type"], 0) for t in trees],
    })

    # maps --------------------------------------------------------------------
    z_px = np.load(bdir / "z_px.npy")
    overview = render_map(map_surf, z_px, trees, world, 4)
    save_png(Image.fromarray(overview), out / "maps" / "overview_2m.png", optimize=True)

    g = gpd.read_file(bdir / "course_local.geojson")
    greens = json.load(open(bdir / "greens.json"))
    green_by_osm = {gm["id"]: gm for gm in greens}

    # world-wide parts of course.json -------------------------------------------
    boundary = game_boundary(g, cfg)  # one polygon: the largest part, or the parts joined (join_boundary_parts)
    water = []
    for _, r in g[g.kind.isin(["lateral_water_hazard", "water_hazard"])].iterrows():
        kind = "red" if r.kind == "lateral_water_hazard" else "yellow"
        pen = r.tags.get("penalty")
        if pen in ("red", "yellow"):
            kind = pen
        geom = r.geometry
        poly = max(geom.geoms, key=lambda p: p.area) if isinstance(geom, MultiPolygon) else geom
        water.append({"id": r.osm, "penalty": kind, "poly": [[rnd(x), rnd(y)] for x, y in poly.exterior.coords],
                      **({"marsh": True} if r.osm in marsh_ids(cfg) else {})})
    # water features named in cfg red_water_osm (a river along the course) are red
    # penalty areas, also where they lie outside the boundary (s08 paints them)
    for _, r in g[g.osm.isin(cfg.get("red_water_osm") or [])].iterrows():
        from shapely.geometry import box as _box
        geom = r.geometry.intersection(_box(0, 0, cfg["world"]["width"], cfg["world"]["height"]))
        if r.osm in marsh_ids(cfg) and r.osm not in marsh_outside_ids(cfg):  # a marsh is a penalty area inside the boundary (s08)
            geom = geom.intersection(play_boundary(g, cfg)).buffer(0)
        if geom.is_empty:
            continue
        if geom.geom_type == "GeometryCollection":
            geom = MultiPolygon([p for p in geom.geoms if p.geom_type == "Polygon"])
        parts = list(geom.geoms) if isinstance(geom, MultiPolygon) else [geom]
        for k, poly in enumerate(sorted(parts, key=lambda p: -p.area)):
            if poly.area < 50:
                continue
            water.append({"id": r.osm if k == 0 else f"{r.osm}:{k}", "penalty": "red",
                          "poly": [[rnd(x), rnd(y)] for x, y in poly.exterior.coords],
                          **({"marsh": True} if r.osm in marsh_ids(cfg) else {})})
    meta = json.load(open(bdir / "art" / "render_meta.json"))
    bh_by_osm = {b["osm"]: b["h"] for b in meta["buildings"]}
    buildings = []
    near = boundary.buffer(40)
    for _, r in g[g.kind == "building"].iterrows():
        geom = r.geometry
        prefix = f"{r.osm}:"
        parts = [o for o in bh_by_osm if o.startswith(prefix)]
        if parts:  # OSM building parts (s09): each collides at its own height, e.g. a lighthouse tower
            for o in parts:
                poly = g[g.osm == o.split(":", 1)[1]].geometry.iloc[0]
                if near.intersects(poly):
                    buildings.append({"id": o, "h": bh_by_osm[o], "inside": bool(boundary.intersects(poly)),
                                      "poly": [[rnd(x, 1), rnd(y, 1)] for x, y in poly.simplify(0.3).exterior.coords]})
            continue
        polys = list(geom.geoms) if isinstance(geom, MultiPolygon) else [geom]
        for poly in polys:
            if poly.area < 4:
                continue
            if not near.intersects(poly):
                continue
            buildings.append({"id": r.osm, "h": bh_by_osm.get(r.osm, 6.0), "inside": bool(boundary.intersects(poly)),
                              "poly": [[rnd(x, 1), rnd(y, 1)] for x, y in poly.simplify(0.3).exterior.coords]})

    integral = integral_areas(g, cfg, world, boundary)

    for lay in lays:
        ldir = layout_dir(name, lay)
        lout = out_dir(lay["id"]) if shared else out
        holes = json.load(open(ldir / "holes.json"))
        if shared:
            for f in ("maps", "terrain"):
                if (lout / f).exists():
                    shutil.rmtree(lout / f)
            green_views = export_greens(ldir, lout)
            shutil.copy(out / "trees.json", lout / "trees.json")    # the game loads these two from the course folder
            shutil.copy(out / "height.json", lout / "height.json")
        minimaps = export_minimaps(holes, lay["default_tee"], map_surf, z_px, trees, world, green_by_osm, lout)
        hole_out = []
        for h in holes:
            hole_out.append({
                "number": h["number"], "par": h["par"], "handicap": h["handicap"],
                "tees": {ts: {"x": tv["x"], "y": tv["y"], "yd": round(tv["adjusted_yd"]), "adjYd": tv["adjusted_yd"], "realYd": tv["real_yd"], "cardYd": tv["card_yd"],
                              "centerline": tv["centerline"]} for ts, tv in h["tees"].items()},
                "greenId": h["green_osm"], "greenCenter": h["green_center"], "pin": h["pin"],
            })
        # shared world files live in the data folder's own course folder (courses/<id>/)
        pre = f"../{cfg['id']}/" if shared else ""
        mine = {h["green_osm"]: h["number"] for h in holes}
        course = {
            "id": lay["id"], "name": lay["name"], "location": cfg["location"], "state": cfg["state"],
            "architects": cfg["architects"],
            "theme": cfg["theme"],
            "attribution": list(cfg["attribution"]),
            "world": {"width": world.width, "height": world.height, "pxPerM": PX_PER_M, "utmOrigin": [world.x0, world.y0], "epsg": world.epsg},
            "teeSets": [{"name": t["name"], "rating": t["rating"], "slope": t["slope"], "totalYd": t["total_yd"]} for t in lay["tee_sets"] if t.get("playable")],
            "defaultTee": lay["default_tee"],
            "par": sum(h["par"] for h in holes),
            "holes": hole_out,
            "greens": [{k: (v if k != "hole" or not shared else mine.get(gm["id"])) for k, v in gm.items() if k != "check"} for gm in greens],
            "water": water,
            "boundary": [[rnd(x), rnd(y)] for x, y in boundary.exterior.coords],
            "buildings": buildings,
            "terrain": {"chunk": CHUNK, "cols": cols, "rows": rows, "pattern": pre + "terrain/c_{i}_{j}.png"},
            "waterFrames": [],  # water is drawn still (playtest: no animation needed)
            "greenViews": green_views,
            "wind": cfg.get("wind_mph", {"minMph": 1, "maxMph": 7}),
            "height": {"file": pre + "height.png", "meta": "height.json"},
            "surface": {"file": pre + "surface.png", "ids": surf_ids(cfg), "obIds": [v for k, v in SURF.items() if k.startswith("ob") or k == "range"]},
            "trees": {"file": "trees.json"},
            "maps": {"overview": pre + "maps/overview_2m.png", "overviewMPerPx": 2, "holes": minimaps},
        }
        if shared:
            course.update({"group": cfg["id"], "groupName": cfg["name"], "layout": lay.get("short") or lay["name"]})
        nines = nines_of(lay.get("nines") if shared else cfg.get("nines"), [h["number"] for h in holes])
        if nines:
            course["nines"] = nines  # a club of three or more nines: the game offers each pair and each nine
        if theme_has_shrubs(cfg["theme"]):
            course["shrubs"] = f"shrubs_{cfg['theme']}"  # trees.json c: 3 drawn from the theme's own bushes (gorse)
        if integral:
            course["integral"] = integral  # roads, paths, walls played as they lie (no free relief)
        if cfg.get("practice"):
            course["practice"] = True  # the practice ground is opened from its own button, not the course list
        if cfg.get("private"):
            course["private"] = True  # opened with a code in bonus mode; off the course list and every board (mysample1)
        write_json(lout / "course.json", course)

    # validation report -------------------------------------------------------
    table = (bdir / "validation_table.md").read_text()
    audit = (bdir / "audit.md").read_text()
    trees_rep = json.load(open(bdir / "trees_report.json"))
    greens_rep = (bdir / "greens_report.md").read_text()
    adjustments = json.load(open(cdir / "adjustments.json"))
    if isinstance(adjustments, dict):  # several layouts: {layout id: [...]}
        name_of = {l_["id"]: l_.get("short") or l_["id"] for l_ in lays}
        adjustments = [dict(a, tee_set=f"{name_of[lid]} course, {a['tee_set']}") for lid, lst in adjustments.items() for a in lst]
    # course-specific open items and notes, written by hand (optional)
    notes_path = cdir / "report_notes.md"
    spec_items = ["", notes_path.read_text().strip()] if notes_path.exists() else []
    lines = [table.strip(), *spec_items, "", "## Playability adjustments", ""]
    if adjustments:
        for a in adjustments:
            lines.append(f"- Hole {a['hole']} ({a['tee_set']}): {a['reason']} -> {a['adjusted_yd']} yd (real {a['real_yd']} yd).")
    else:
        lines.append("- none")
    lines += ["", f"## Tree detection ({trees_rep['source']})", "",
              f"- {trees_rep['detected']} trees detected in the world extent ({trees_rep['inside_course']} inside the course), "
              f"{trees_rep['conifer']} conifers / {trees_rep['deciduous']} deciduous"
              + (f" / {trees_rep['cherry']} flowering cherries" if "cherry" in trees_rep else "")
              + (f" (plus {trees_rep['shrub']} flowering shrubs in the garden, c: 3)" if "shrub" in trees_rep else "")
              + f"; median height {trees_rep['height_p50_m']:.1f} m, max {trees_rep['height_max_m']:.1f} m.",
              f"- Dropped: {trees_rep['dropped']['building']} tops on building footprints, {trees_rep['dropped']['lake']} over the lake, {trees_rep['dropped']['tiny']} tiny crowns.",
              f"- Dropped on playing surfaces (spec 5.4): {len(trees_rep['dropped_on_playing_surfaces'])} -> " + ", ".join(f"{d['on']} {d['osm']} ({d['h']} m)" for d in trees_rep['dropped_on_playing_surfaces']),
              *([f"- Dropped from tee shots (s06b): {len(trees_rep['dropped_for_tee_shots'])} -> "
                 + ", ".join(f"{'/'.join(d['tee_shots'])} ({d['h']} m tree, {d['from_tee_m']} m from the tee)" for d in trees_rep['dropped_for_tee_shots'])]
                if trees_rep.get("dropped_for_tee_shots") else []),
              f"- OSM natural=tree points matched by a detected tree within 4 m: {trees_rep['osm_tree_points_matched_within_4m']} of {trees_rep['osm_tree_points']}.",
              f"- {trees_rep['type_method']}",
              "", greens_rep.strip(), "", audit.strip(), ""]
    (cdir / "validation_report.md").write_text("\n".join(lines) + "\n")
    outs = [out] + ([out_dir(l_["id"]) for l_ in lays] if shared else [])
    sizes = sum(p.stat().st_size for o in outs for p in o.rglob("*") if p.is_file())
    print(f"[s10] exported to {', '.join(str(o.relative_to(ROOT)) for o in outs)}: {cols}x{rows} chunks, {len(trees)} trees, {len(buildings)} buildings, {sizes / 1e6:.1f} MB total")
    update_course_lists()


if __name__ == "__main__":
    main()
