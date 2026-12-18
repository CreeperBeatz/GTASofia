"""c17_30: the depot yard - the big hall of w166927374, the warehouse row north of it,
the depot rail cutting on the east and the little switchman's hut.

The yard between hall and warehouses is gravel, grass and concrete. build() paints
the loading apron along the hall's west wall, the parking bays and wheel stops;
place() parks the work vans and cars, sets the freight containers where the depot
keeps them - always off the rails, out of the lanes, out of the buildings and
clear of the mapped trees.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06}

# map facts: hall w166927374 (1638..1674 x 4481..4517), warehouse row y 4559..4587,
# hut m2172324467 (1721..1726 x 4464..4469). The depot tracks run right up to the
# hall's south face, so the working ground is the strip WEST of the hall.
APRON = [(1627.5, 4484), (1627.5, 4516), (1637.5, 4516), (1637.5, 4484)]   # along the hall's west wall
BAY_X0, BAY_PITCH = 1608.5, 3.0          # 5 van bays, nose south, stripes run north-south
BAY_Y0, BAY_Y1 = 4491.0, 4503.5
BAY_CY = 4497.2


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
    # depot tracks (rail_rail / rail_tram): not traffic lanes, but nothing may stand on them
    rail = shapely.union_all([shapely.LineString(r["pts"]).buffer(2.5, cap_style=2)
                              for r in D.roads if r.get("kind", "").startswith("rail")
                              and shapely.LineString(r["pts"]).intersects(bx)] or [shapely.Polygon()])
    # the mapped trees: props never stand in one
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


def build(cell, m, lod):
    if lod > 0: return
    sf, free, hs, lane, rail, trees = _site(cell)

    # ---- concrete loading apron along the hall's west wall, 5 cm proud of the ground
    _drape_poly(m, shapely.Polygon(APRON), free, "concrete", .05)

    # ---- the working yard in front of the hall's south face: worn gravel, tracks run over it
    _drape_poly(m, sbox(1640, 4460, 1676, 4481), free, "gravel", .05)

    # ---- parking bay stripes: 1 cm of paint, bays face south
    for i in range(6):
        x0 = BAY_X0 + i * BAY_PITCH
        stripe = sbox(x0, BAY_Y0, x0 + .12, BAY_Y1)
        if free.contains(stripe.representative_point()):
            _drape_poly(m, stripe, free, "marking", .065)

    # ---- wheel stops at the head of every bay (0.9 x .18 x .13 m, across the bay)
    for i in range(5):
        x = BAY_X0 + BAY_PITCH * (i + .5)
        y = BAY_Y0 - .35
        p = Point(x, y)
        if not free.covers(p) or lane.contains(p) or hs.contains(p) or rail.contains(p): continue
        z = ground(x, y) + .05
        m.box("concrete", (x, y, z + .065), (.9, .18, .13), color="#a49e92")


def place(cell):
    sf, free, hs, lane, rail, trees = _site(cell)
    def ok(x, y, clr=1.2, tree=1.6, want=None):
        c = _cls(sf, x, y)
        if c is None or c in _BLOCK or (want is not None and c not in want): return False
        p = Point(x, y)
        if not free.covers(p): return False
        if lane.contains(p) or hs.contains(p) or rail.contains(p): return False
        if trees is not None and len(trees.query(p.buffer(tree), predicate="intersects")): return False
        return True
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []

    # ---- work vans nose-south in the marked bays west of the hall
    for i, kind in enumerate(("ducato", "minivan", "ducato", "hatch5", "ducato")):
        x = BAY_X0 + BAY_PITCH * (i + .5)
        if not ok(x, BAY_CY, tree=2.2): continue
        out.append(("vehicles/" + kind, x, BAY_CY, z(x, BAY_CY), 90.0, 1.0))

    # ---- a couple of containers against the hall's west wall (loading side)
    for (x, y, kind) in [(1631.0, 4505.5, "container"), (1631.0, 4512.0, "container_green")]:
        if not ok(x, y, tree=3.2): continue
        out.append(("furniture/" + kind, x, y, z(x, y), 90.0, 1.0))

    # ---- cars where the warehouse crews park, south of the row
    for (x, y, a, kind) in [(1634.0, 4552.0, 180.0, "punto"), (1644.0, 4552.0, 0.0, "hatch"),
                            (1656.0, 4553.0, 180.0, "wagon"), (1620.0, 4548.0, 0.0, "logan"),
                            (1664.0, 4554.0, 90.0, "compact")]:
        if not ok(x, y, tree=2.2): continue
        out.append(("vehicles/" + kind, x, y, z(x, y), a, 1.0))

    # ---- a container and bins by the switchman's hut, east of the cutting
    for (x, y, kind, rot) in [(1698.5, 4475.0, "container", 0.0),
                              (1701.0, 4472.0, "bin_steel", 0), (1695.5, 4471.5, "bin_steel", 0)]:
        if not ok(x, y, tree=2.4): continue
        out.append(("furniture/" + kind, x, y, z(x, y), rot, 1.0))

    # ---- bollards along the apron's west edge so vans do not mount the kerb
    for i in range(6):
        x, y = 1626.6, 4487.0 + i * 4.5
        if not ok(x, y, tree=.9, want=("grass", "industrial", "yard")): continue
        out.append(("furniture/bollard", x, y, z(x, y), 0, 1.0))

    # ---- a trashbag or two: the depot is not spotless
    for (x, y) in [(1618.0, 4546.0), (1650.0, 4556.0), (1625.0, 4488.5)]:
        if not ok(x, y, tree=1.0): continue
        out.append(("furniture/trashbag", x, y, z(x, y), 0, 1.0))
    return out