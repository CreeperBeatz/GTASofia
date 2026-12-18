"""Cell c20_-5: the commercial yard off bul. Cherni Vrah (towers, retail, garages).

Fills what the shared modules leave flat: worn gravel footpaths criss-crossing
the yard between the tower blocks and the retail pavilions, benches on the
pavement by the shops, the recycling corner with its containers, and a
clothes line in the yard of the old houses of Cherni Vrah 102И.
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


def _worn(m, sf, pts, w=1.6):
    ok = [p for p in pts if _on_walk(sf, *p)]
    if len(ok) < 2:
        return
    m.drape("gravel", LineString(ok).buffer(w / 2, cap_style=1, join_style=1), 0.09, step=2.0, color="#a49c8e")


def build(cell, m, lod):
    if lod >= 2:
        return
    r = rng(cell, "yard")
    sf = surfaces(cell)
    # worn paths between the blocks
    _worn(m, sf, [(2295, -2468), (2300, -2478), (2306, -2490), (2312, -2500)])
    _worn(m, sf, [(2330, -2462), (2340, -2472), (2350, -2482)])
    _worn(m, sf, [(2290, -2440), (2300, -2444), (2312, -2448), (2324, -2450)])
    _worn(m, sf, [(2210, -2576), (2214, -2571), (2219, -2566), (2224, -2562)])
    # recycling corner: gravel apron, two containers
    rx, ry = 2211.0, -2414.0
    if _on_walk(sf, rx, ry):
        ring = [(rx + 4.5 * math.cos(i * math.pi / 8), ry + 4.5 * math.sin(i * math.pi / 8)) for i in range(16)]
        m.drape("gravel", LineString([(rx - 3, ry), (rx + 3, ry)]).buffer(2.6, cap_style=1, join_style=1), 0.08, step=2.0, color="#a49c8e")
    # clothes line in the yard of the old houses
    if lod == 0:
        x0, y0, x1, y1 = 2208.0, -2577.0, 2214.0, -2574.0
        if _on_walk(sf, x0, y0) and _on_walk(sf, x1, y1):
            z0, z1 = ground(x0, y0), ground(x1, y1)
            for (px, py, pz) in ((x0, y0, z0), (x1, y1, z1)):
                m.tube("wood", [(px, py, pz), (px, py, pz + 2.2)], 0.05, 6, "#8a6f52")
            m.tube("metal_dark", [(x0, y0, z0 + 2.15), (x1, y1, z1 + 2.15)], 0.012, 4, "#5f5c56")
            cols = ["#bdb9ae", "#77828c", "#9d7b62"]
            for i, t in enumerate((0.3, 0.55, 0.8)):
                px = x0 + (x1 - x0) * t
                py = y0 + (y1 - y0) * t
                pz = z0 + (z1 - z0) * t + 2.13
                m.box("fabric", (px, py, pz - 0.35), (0.55, 0.02, 0.7), 0.0, cols[i])


def place(cell):
    r = rng(cell, "props")
    sf = surfaces(cell)
    # recycling containers
    rx, ry = 2211.0, -2414.0
    if _on_walk(sf, rx, ry):
        yield "furniture/container_green", rx - 1.2, ry, ground(rx, ry) + 0.06, 90, 1.0
        yield "furniture/container", rx + 1.4, ry + 0.3, ground(rx, ry) + 0.06, 90, 1.0
    # benches on the pavement by the shops
    for x, y in ((2292, -2438), (2300, -2441), (2296, -2496)):
        px, py = R.push_out(x, y)
        if _cls(sf, px, py) in ("pavement", "path_paved"):
            yield "furniture/bench", px, py, ground(px, py) + 0.13, r.uniform(0, 360), 1.0
    # bin by the shop door
    px, py = R.push_out(2289.0, -2439.0)
    if _cls(sf, px, py) in ("pavement", "path_paved"):
        yield "furniture/bin_steel", px, py, ground(px, py) + 0.13, r.uniform(0, 360), 1.0