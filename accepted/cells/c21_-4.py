"""Cell c21_-4: the office yard behind Filip Kutev / Van Gogh, and the fire station.

Shared modules draw the blocks and the streets; this file fills the empty yard
between them: gravel footpaths between the office doors and the panel block,
benches under the trees of the grass strip south of the fire station, and bins
at the entrances. No invented landmarks.
"""
import math
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

WALK = ("grass", "yard", "bare", "industrial", "path_unpaved")


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and g.covers(p):
            return k
    return None


def _on_walk(sf, x, y):
    return not R.in_lane(x, y) and _cls(sf, x, y) in WALK


def _worn(m, sf, pts, w=1.5):
    ok = [p for p in pts if _on_walk(sf, *p)]
    if len(ok) < 2:
        return
    m.drape("gravel", LineString(ok).buffer(w / 2, cap_style=1, join_style=1), 0.09, step=2.0, color="#a49c8e")


def build(cell, m, lod):
    if lod >= 2:
        return
    sf = surfaces(cell)
    # footpaths through the yard between the office blocks and the panel block
    _worn(m, sf, [(2452, -2318), (2456, -2302), (2462, -2288), (2468, -2278)])
    _worn(m, sf, [(2437, -2326), (2450, -2323), (2462, -2321), (2474, -2318)])
    _worn(m, sf, [(2495, -2258), (2490, -2266), (2483, -2272), (2475, -2277)])


def place(cell):
    r = rng(cell, "props")
    sf = surfaces(cell)
    # benches under the trees of the green strip
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    n = 0
    for p in sorted(trees, key=lambda q: (q["x"], q["y"])):
        if n >= 6:
            break
        x, y = p["x"], p["y"]
        if not _on_walk(sf, x, y):
            continue
        bx, by = R.push_out(x + 2.0, y + 0.6)
        if not _on_walk(sf, bx, by):
            continue
        n += 1
        yield "furniture/bench", bx, by, ground(bx, by) + 0.06, math.degrees(math.atan2(y - by, x - bx)), 1.0
    # bins at the office and fire-station entrances
    for x, y in ((2437, -2333), (2467, -2333), (2512, -2337), (2495, -2257)):
        px, py = R.push_out(x, y)
        if _cls(sf, px, py) in ("pavement", "path_paved"):
            yield "furniture/bin_steel", px, py, ground(px, py) + 0.13, r.uniform(0, 360), 1.0