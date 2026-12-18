"""c11_33 — the courtyards of бл.122/123: worn dirt paths from the entrances to the
playgrounds, a paved spot in front of the corner shop, benches and bins.

Visible parts:
  * бл.122 (w58368168) staircase entrances on the NE face, бл.123 (w58368165) on its
    NE face; playground sets between them and the ravine at (537-582, 5169-5199).
  * the 3-floor corner shop w427396471 at (411, 5161) with a small paved forecourt on
    its free side.
Colours: worn soil #9b8a6e, pale slabs #b7b1a5.
"""
import math
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng
from ks import roads as R

PATHS = [
    [(502, 5173), (525, 5171), (545, 5176), (562, 5182)],   # бл.122 -> playgrounds
    [(515, 5161), (532, 5166), (548, 5173)],                # бл.122, second stair
    [(568, 5150), (569, 5160), (570, 5170)],                # бл.123 -> playgrounds
    [(556, 5147), (560, 5157), (563, 5167)],                # бл.123, second stair
]
SHOP = "w427396471"


def _free(x, y, polys, gap=0.8):
    if R.in_lane(x, y):
        return False
    p = Point(x, y)
    return not any(q.buffer(gap).contains(p) for q in polys)


def _front(b, polys, gap=2.6):
    """A free spot `gap` m outside the building; (x, y, rot) of the facing direction."""
    cx, cy = b["centre"]
    hw, hh = b["box"][0] / 2 + gap, b["box"][1] / 2 + gap
    for k in range(8):
        a = math.radians(k * 45)
        x, y = cx + hw * math.cos(a), cy + hh * math.sin(a)
        if _free(x, y, polys):
            return x, y, k * 45
    return None


def _pad(m, x, y, rot, ln, wd):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    ring = [(x + u * c - v * s, y + u * s + v * c) for u, v in
            ((-ln / 2, -wd / 2), (ln / 2, -wd / 2), (ln / 2, wd / 2), (-ln / 2, wd / 2))]
    m.drape("paving_slab", Polygon(ring), 0.12, 2, "#b7b1a5")


def build(cell, m, lod):
    polys = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    for line in PATHS:
        m.drape("gravel", LineString(line).buffer(1.1, cap_style=2), 0.08, 2, "#b6b0a6")
    b = D.by_id[SHOP]
    f = _front(b, polys)
    if f:
        _pad(m, f[0], f[1], f[2] + 90, 14.0, 6.0)


def place(cell):
    out = []
    # benches face the playgrounds, bins at their ends
    for x, y, rot in [(545, 5174.5, 0), (563, 5180.5, 90)]:
        out.append(("furniture/bench", x, y, ground(x, y) + 0.06, rot, 1.0))
    for x, y in [(549, 5172.5), (566, 5178.5)]:
        out.append(("furniture/bin_steel", x, y, ground(x, y) + 0.06, 0, 1.0))
    # shop forecourt: bench and bin along the facade
    b = D.by_id[SHOP]
    polys = [Polygon(q["ring"]) for q in D.in_cell("buildings", cell)]
    f = _front(b, polys)
    if f:
        x, y, rot = f
        a = math.radians(rot + 90)
        for sgn, name in ((2.2, "bench"), (-2.6, "bin_steel")):
            bx, by = x + sgn * math.cos(a), y + sgn * math.sin(a)
            if R.in_lane(bx, by):
                continue
            out.append(("furniture/" + name, bx, by, ground(bx, by) + 0.13, rot + 90, 1.0))
    return out