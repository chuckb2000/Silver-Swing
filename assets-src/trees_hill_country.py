"""Tree sprites for the `hill_country` theme (Westlake Country Club, Austin TX; course chat,
2026-11-21). The first Texas course: a creek-valley course on Barton Creek in the Texas Hill
Country, its holes lined with Texas live oaks and Ashe juniper ("cedar") on the limestone
slopes, cedar elms on the flats and bald cypress along the creek.

Same sizes, keys and anchors as the other sets (`<c|d>_<w>_<h>_<variant>`):

  c_*_0, 2  Ashe juniper: the conical trees.conifer shape in a dark blue-green, its outline
            ragged (a few edge pixels dropped) so it reads as the bushy, irregular cedar of the
            hills rather than a planted spruce
  c_*_1     bald cypress of the creek banks: the conical shape in a soft yellow-green with
            see-through gaps (feathery, deciduous needles)
  d_*_0, 2  Texas live oak: the broad, dense, dark olive crown on a short trunk
            (trees_monterey's live oak in this theme's colours)
  d_*_1     cedar elm: the rounded trees.deciduous crown in a fresh mid green

The lidar's conifer / broad-crown split is by crown shape only (pipeline s05) and the variant
(tree index mod 3) picks the species, so this is a drawing choice per crown shape, not a
surveyed species map. palettes/hill_country.json names these painters, so
`python3 assets-src/build_assets.py --theme hill_country` builds sprites/trees_hill_country.*
and pipeline s09b draws the same trees in the putting views. Nothing shared changes.
"""
from __future__ import annotations

import numpy as np

import trees as base
import trees_monterey as mon
from atlas import hex2rgba


def _pal(*h):
    return [hex2rgba(c) for c in h]


JUNIPER = _pal("#0e1f1c", "#1b3530", "#264840", "#335b4f", "#4a7565")
CYPRESS = _pal("#1a2a12", "#35501f", "#4a6a28", "#628634", "#83a548")
LIVE_OAK = _pal("#161f10", "#27381a", "#344a21", "#435e29", "#5b7a36")
ELM = _pal("#14290f", "#2a5220", "#3a6c2a", "#4f8836", "#6fa64a")
TRUNK = _pal("#211812", "#47372b", "#6a5644")
CYP_TRUNK = _pal("#2a1c14", "#6a4632", "#94684c")      # the cypress's red-brown bark


def _recolor(img: np.ndarray, src: list, dst: list, where: np.ndarray | None = None) -> np.ndarray:
    out = img.copy()
    for s, d in zip(src, dst):
        m = np.all(img == np.array(s, np.uint8), axis=-1)
        if where is not None:
            m &= where
        out[m] = d
    return out


def _thin(img: np.ndarray, tones: list, share: float, to, seed: int) -> np.ndarray:
    """Drop `share` of the pixels of these tones to `to` (a darker tone), seeded."""
    rng = np.random.default_rng(seed)
    m = np.zeros(img.shape[:2], bool)
    for c in tones:
        m |= np.all(img == np.array(c, np.uint8), axis=-1)
    img = img.copy()
    img[m & (rng.random(m.shape) < share)] = to
    return img


def _ragged(img: np.ndarray, outline, seed: int) -> np.ndarray:
    """Cut 1-px notches into about a fifth of the crown's outline (the outline pixel goes and
    the pixel inside it becomes outline), so the silhouette is irregular."""
    rng = np.random.default_rng(seed)
    a = img[..., 3] > 0
    H = a.shape[0]
    p = np.pad(a, 1)
    edge = a & ~(p[2:, 1:-1] & p[:-2, 1:-1] & p[1:-1, 2:] & p[1:-1, :-2])
    rows = np.arange(H)[:, None] < int(H * 0.8)          # leave the trunk and base alone
    drop = edge & rows & (rng.random(a.shape) < 0.2)
    img = img.copy()
    img[drop] = 0
    solid = img[..., 3] > 0
    pd = np.pad(drop, 1)
    near = (pd[2:, 1:-1] | pd[:-2, 1:-1] | pd[1:-1, 2:] | pd[1:-1, :-2]) & solid & ~edge
    img[near] = outline
    return img


def conifer(W: int, H: int, variant: int) -> np.ndarray:
    img = base.conifer(W, H, variant)
    if variant % 3 == 1:
        img = _recolor(_recolor(img, base.CON, CYPRESS), base.TRUNK, CYP_TRUNK)
        return _thin(img, CYPRESS[2:], 0.16, CYPRESS[1], 5211 * W + 31 * H + variant)
    img = _recolor(_recolor(img, base.CON, JUNIPER), base.TRUNK, TRUNK)
    return _ragged(img, JUNIPER[0], 7307 * W + 29 * H + variant)


def deciduous(W: int, H: int, variant: int) -> np.ndarray:
    if variant % 3 == 1:
        img = base.deciduous(W, H, variant)
        return _recolor(_recolor(img, base.DEC, ELM), base.TRUNK, TRUNK)
    img = mon._live_oak(W, H, variant)
    return _recolor(_recolor(img, mon.LIVE_OAK, LIVE_OAK), mon.OAK_TRUNK, TRUNK)
