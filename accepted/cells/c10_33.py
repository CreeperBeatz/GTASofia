"""c10_33 — the shop row along Вяра / 23-ти декември: paved frontages, benches, bins
and clotheslines in the old villa yards.

Visible parts:
  * m2031025063 corner shop pavilion (301-319, 5056-5071), m2020525030 the long shop
    block (202-229, 5009-5051 inside the cell), w427400997 / w427396428 the two
    eateries further up the street; each gets a paved forecourt on its free side.
  * pre-1975 villas with yards; clotheslines on the north side when the yard is free.
Colours: pale slabs #b5afa3, worn soil #9b8a6e.
"""
import math
from shapely.geometry import Point, Polygon
from ks import D, ground, rng
from ks import roads as R

SHOPS = ["m2031025063", "m2020525030", "w427400997", "w427396428"]


def _free(x, y, polys, gap=0.8):
    """Not in a traffic lane and not inside any building."""
    if R.in_lane(x, y):
        return False
    p = Point(x, y)
    return not any(q.buffer(gap).contains(p) for q in polys)


def _front(b, polys, gap=2.6):
    """A free spot `gap` m outside the building, first direction that works; (x, y, rot)."""
    cx, cy = b["centre"]
    hw, hh = b["box"][0] / 2 + gap, b["box"][1] / 2 + gap
    for k in range(8):
        a = math.radians(k * 45)
        x, y = cx + hw * math.cos(a), cy + hh * math.sin(a)
        if _free(x, y, polys):
            return x, y, k * 45
    return None


def _pad(m, x, y, rot, ln, wd):
    """A paved forecourt rectangle, long side perpendicular to the facing direction."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    ring = [(x + u * c - v * s, y + u * s + v * c) for u, v in
            ((-ln / 2, -wd / 2), (ln / 2, -wd / 2), (ln / 2, wd / 2), (-ln / 2, wd / 2))]
    m.drape("paving_slab", Polygon(ring), 0.12, 2, "#b5afa3")


def _clothesline(m, x, y, rot, ln):
    """Two weathered poles and three lines; the yard fixture every Sofia villa has."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    z = ground(x, y)
    for u in (-ln / 2, ln / 2):
        px, py = x + u * c, y + u * s
        m.tube("wood", [(px, py, z - 0.3), (px, py, z + 1.9)], 0.045, 6, "#8a7458")
    for v in (1.0, 1.4, 1.8):
        m.tube("metal_dark", [(x - ln / 2 * c, y - ln / 2 * s, z + v), (x + ln / 2 * c, y + ln / 2 * s, z + v)], 0.008, 4, "#b9bdc0")


def build(cell, m, lod):
    byid = {b["id"]: b for b in D.in_cell("buildings", cell)}
    polys = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    for sid in SHOPS:
        b = byid.get(sid)
        if not b:
            continue
        f = _front(b, polys)
        if f:
            _pad(m, f[0], f[1], f[2] + 90, max(10.0, b["box"][0] * 0.8), 6.0)
    # clotheslines in the old villa yards (pre-1975 houses), north side when free
    r = rng(cell, "yards")
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "house" or b["area"] < 60 or (b["year_est"] or 1960) >= 1975:
            continue
        if r.random() > 0.45:
            continue
        ys = [p[1] for p in b["ring"]]
        x, y = b["centre"][0], max(ys) + 3.5
        ln = 5.0 + r.uniform(-1.0, 2.0)
        rot = r.choice([0, 90])
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        if not all(_free(x + u * c, y + u * s, polys) for u in (-ln / 2, 0, ln / 2)):
            continue
        _clothesline(m, x, y, rot, ln)


def place(cell):
    byid = {b["id"]: b for b in D.in_cell("buildings", cell)}
    polys = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    out = []
    for sid in SHOPS:
        b = byid.get(sid)
        if not b:
            continue
        f = _front(b, polys)
        if not f:
            continue
        x, y, rot = f
        a = math.radians(rot + 90)
        for sgn, name in ((2.2, "bench"), (-2.6, "bin_steel")):
            bx, by = x + sgn * math.cos(a), y + sgn * math.sin(a)
            if R.in_lane(bx, by):
                continue
            out.append(("furniture/" + name, bx, by, ground(bx, by) + 0.13, rot + 90, 1.0))
    return out