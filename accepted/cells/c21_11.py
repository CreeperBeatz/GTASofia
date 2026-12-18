"""c21_11 - the park north of bul. Bulgaria / east of the footbridge.

The park already gets its trees, 120 lamps, 25 benches, 17 bins, the Simeon
Radev memorial statue, the "bul. Cherni vrah" bus-stop sign and the drinking
fountain from the point data via the shared furniture module. What is added
here: flower strips along the main paved path's edges (kept out of the traffic
lane where the secondary road crosses the south-east corner) and two concrete
planters marking the park entrance from that road.
"""
import math
from ks import ground, rng, surfaces, roads
from shapely.geometry import Point
from shapely.ops import unary_union

FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#a83a5a", "#c2b04a"]
BED_DZ = .12                   # soil bed over grass (.06), clears other overlays


def _parts(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if hasattr(g, "geoms") else [g]


def _lane():
    """Where cars may drive (as the checker sees it): no soil or flowers there."""
    return unary_union([roads.line(r).buffer(r["width"] / 2 + .3, cap_style=2)
                        for r in roads.drivable() if not r["bridge"] and not r["tunnel"]])


def _clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
        m.tri("plastic", [(x - ca, y - sa, z), (x + ca, y + sa, z), (x + ca, y + sa, z + h),
                          (x - ca, y - sa, z), (x + ca, y + sa, z + h), (x - ca, y - sa, z + h)],
              None, color)


def _planter(m, x, y, r):
    """1.3 m concrete planter with soil and flowers, as along Sofia pavements."""
    z = ground(x, y) + .03
    m.box("concrete", (x, y, z + .24), (1.3, 1.3, .48), 0, "#a8a49b")
    m.box("soil", (x, y, z + .46), (1.1, 1.1, .06), 0, "#6a5646")
    for _ in range(12):
        cx, cy = x + r.uniform(-.45, .45), y + r.uniform(-.45, .45)
        _clump(m, cx, cy, z + .49, r.uniform(.4, .7), r.uniform(.22, .4), r.choice(FLOWERS))


def build(cell, m, lod):
    if cell != "c21_11": return
    r = rng("c21_11", "park")
    if lod: return
    # flower strips where the main paved path meets the lawn
    sf = surfaces("c21_11")
    path = unary_union(_parts(sf.get("path_paved")))
    lawns = unary_union(_parts(sf.get("grass"))).difference(_lane())
    strips = [q for q in _parts(lawns.intersection(path.buffer(1.8)).difference(path)) if q.area > 18]
    strips.sort(key=lambda q: -q.area)
    for q in strips[:6]:
        m.drape("soil", q, BED_DZ, 2)
        inner = q.buffer(-.25)
        if inner.is_empty: continue
        # the strips are long thin bands: density follows their length, not their area
        x0, y0, x1, y1 = inner.bounds
        n = 0
        for gx in range(int((x1 - x0) / .95) + 1):
            for gy in range(int((y1 - y0) / .95) + 1):
                cx = x0 + gx * .95 + r.uniform(-.22, .22)
                cy = y0 + gy * .95 + r.uniform(-.22, .22)
                if not inner.contains(Point(cx, cy)) or roads.in_lane(cx, cy, .4): continue
                _clump(m, cx, cy, ground(cx, cy) + BED_DZ, r.uniform(.5, .95),
                       r.uniform(.22, .42), r.choice(FLOWERS))
                n += 1
                if n > 260: break
            if n > 260: break
    # two planters marking the park entrance from the road (off the lane)
    _planter(m, 2544.0, 615.0, r)
    _planter(m, 2550.5, 617.5, r)