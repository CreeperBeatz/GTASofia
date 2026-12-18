"""c16_30: the rail yard's west end - the repair shed m2144824457 and the little hut
m2142424452 on the open gravel of the depot (the mapped yard-track lines cross the
cell but no rails are drawn here, so the ground reads as a material store).

build() lays the working apron around the shed and piles used sleepers in the
open ground south of it; place() keeps a work van in the gap between hut and shed,
a container by the sleeper stack and the bins at the doors - none of it on a rail
line, in a lane, inside a building or in a mapped tree.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06}
# map facts: repair shed (1439..1458 x 4450..4465), hut (1417..1430 x 4446..4457)
SHED = (1439, 4450, 1458, 4465)


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved"))
    free = U(("yard", "grass", "bare", "industrial")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.cell == cell] or [shapely.Polygon()])
    bx = cell_box(cell).buffer(30)
    lane = shapely.union_all([shapely.LineString(r["pts"]).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in D.roads if r.get("kind") in ("primary", "primary_link", "secondary", "tertiary", "tertiary_link",
                                                                   "residential", "service", "unclassified", "living_street")
                              and not r.get("tunnel") and not r.get("bridge") and shapely.LineString(r["pts"]).intersects(bx)]
                             or [shapely.Polygon()])
    rail = shapely.union_all([shapely.LineString(r["pts"]).buffer(2.5, cap_style=2)
                              for r in D.roads if r.get("kind", "").startswith("rail")
                              and shapely.LineString(r["pts"]).intersects(bx)] or [shapely.Polygon()])
    tb = cell_box(cell).buffer(6)
    tp = [(p["x"], p["y"]) for p in D.points.get("tree", []) if tb.contains(Point(p["x"], p["y"]))]
    trees = shapely.STRtree(shapely.points(np.array(tp).reshape(-1, 2))) if tp else None
    shapely.prepare(hs); shapely.prepare(lane); shapely.prepare(rail)
    return sf, free, hs, lane, rail, trees


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _drape_poly(m, poly, free, mat, dz, color=None):
    q = poly.intersection(free)
    if q.is_empty or q.area < 4: return
    for p in _polys(q):
        if p.area < 4: continue
        m.drape(mat, p, dz, 2.0, color=color)


def _free_pt(free, lane, hs, rail, trees, x, y, tree=1.0):
    p = Point(x, y)
    if not free.covers(p) or lane.contains(p) or hs.contains(p) or rail.contains(p): return False
    if trees is not None and len(trees.query(p.buffer(tree), predicate="intersects")): return False
    return True


def _sleepers(m, x, y, a, r, n=4):
    """a pile of used rail sleepers: 3 tiers of cross-ties, dusty wood, one on end on top"""
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    for tier in range(3):
        cnt = n - tier
        for i in range(cnt):
            u = (i - cnt / 2 + .5) * .34
            off = r.uniform(-.05, .05)
            px = x + ca * u - sa * off
            py = y + sa * u + ca * off
            z = ground(px, py) + .06 + tier * .17
            m.box("wood", (px, py, z + .085), (.26, 2.3 - tier * .12, .17), rot=a + r.uniform(-5, 5),
                  color=r.choice(["#6e5a44", "#7a6449", "#5f4e3b"]))
    m.box("wood", (x, y, ground(x, y) + .62), (.24, 1.9, .15), rot=a + r.uniform(-8, 8), color="#75603f")


def build(cell, m, lod):
    if lod > 0: return
    sf, free, hs, lane, rail, trees = _site(cell)
    r = rng(cell, "yard")

    # ---- the working apron around the repair shed: gravel, a little worn
    x0, y0, x1, y1 = SHED
    _drape_poly(m, sbox(x0 - 4.5, y0 - 4.5, x1 + 4.5, y1 + 4.5), free, "gravel", .05)

    # ---- two stacks of used sleepers in the open ground south of the shed,
    #      kept clear of every rail line and tree
    for (x, y, a) in [(1468.0, 4425.0, 0.0), (1473.5, 4426.5, 10.0), (1478.0, 4424.0, -8.0)]:
        if not _free_pt(free, lane, hs, rail, trees, x, y, tree=1.4): continue
        _sleepers(m, x, y, a, r)

    # ---- a worn footpath from the shed door towards the hut
    for t in [i / 6 for i in range(1, 6)]:
        px, py = 1438.5 - t * 7.5, 4457.5 + math.sin(t * 3.1) * 1.2
        q = sbox(px - .8, py - .5, px + .8, py + .5)
        p = Point(px, py)
        if not free.contains(q.representative_point()): continue
        if not _free_pt(free, lane, hs, rail, trees, px, py): continue
        m.drape("gravel", q, .03, 1.0)


def place(cell):
    sf, free, hs, lane, rail, trees = _site(cell)
    def ok(x, y, tree=1.6, want=None):
        c = _cls(sf, x, y)
        if c is None or c in _BLOCK or (want is not None and c not in want): return False
        return _free_pt(free, lane, hs, rail, trees, x, y, tree=tree)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []

    # ---- the work van in the gap between hut and shed, one by the shed's yard door
    for (x, y, a, kind) in [(1434.5, 4460.5, 90.0, "ducato"), (1447.0, 4467.5, 90.0, "minivan"),
                            (1420.0, 4462.0, 90.0, "hatch5")]:
        if not ok(x, y, tree=2.2): continue
        out.append(("vehicles/" + kind, x, y, z(x, y), a, 1.0))

    # ---- a container by the sleeper stack, bins at the hut's and the shed's door
    for (x, y, kind, rot) in [(1459.0, 4426.0, "container", 0.0),
                              (1423.0, 4443.0, "bin_steel", 0), (1441.5, 4466.5, "bin_steel", 0)]:
        if not ok(x, y, tree=2.4): continue
        out.append(("furniture/" + kind, x, y, z(x, y), rot, 1.0))

    # ---- a trashbag by the shed door: the yard is not spotless
    for (x, y) in [(1437.0, 4464.0), (1456.5, 4448.0)]:
        if not ok(x, y, tree=1.0): continue
        out.append(("furniture/trashbag", x, y, z(x, y), 0, 1.0))
    return out