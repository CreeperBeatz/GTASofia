"""c-15_05: villa and village plots along Опълченец, Полет and the gravel Райловско градище.

Cell detail: a worn soil trace from every house door to the street it faces (the village
pattern: concrete or earth path across the yard), a couple of benches under the roadside
tree groups and waste bags by the sheds. Traces are clipped to grass/yard so they never
run over paving or the carriageway, and stay >= 3 cm above the grass drape.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks.data import cell_box

SOIL_DZ = .09                 # grass/yard drape at 0.06; the trace must stay >= 2 cm clear
TINTS = ("#e6ddc8", "#ded4bc", "#e9e2d2", "#e2d8c2")

BENCHES = [(-4769.5, -551.0, 20), (-4651.0, -541.0, 160)]        # under the roadside tree groups
BAGS = [(-4745.5, -575.0), (-4775.0, -483.0), (-4707.0, -459.0)]  # by the sheds, one at a cluster corner


def _ground_on(cell):
    sf = surfaces(cell)
    on = [sf[k] for k in ("grass", "yard", "wood") if sf.get(k) is not None and not sf[k].is_empty]
    g = shapely.union_all(on) if on else shapely.Polygon()
    shapely.prepare(g)
    return g


def _drape_trace(m, g, bx, tint):
    piece = g.intersection(bx)
    if piece.is_empty: return
    parts = [piece] if piece.geom_type == "Polygon" else list(getattr(piece, "geoms", []))
    for q in parts:
        if q.geom_type != "Polygon" or q.area < .3: continue
        m.drape("soil", q, SOIL_DZ, 2, tint)


def _door_trace(m, cell, b, on, bx, r):
    """Worn earth path from the door side of a house to the street edge in front of it."""
    edges = [e for e in b.get("edges", []) if e.get("party", 0) < .5 and .8 < e.get("road_dist", 99) <= 22]
    if not edges: return
    e = min(edges, key=lambda e: e.get("road_dist", 99))
    R = b["ring"]; i = e["i"]; p0, p1 = R[i], R[(i + 1) % len(R)]
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    nx, ny = e["normal"]
    ln = min(e["road_dist"] - .6, 18.0)
    if ln < 1.2: return
    pts = [(mx + nx * .3, my + ny * .3)]
    for k in range(1, 4):
        t = ln * k / 3.0
        s = r.uniform(-.6, .6) if k < 3 else 0.0
        pts.append((mx + nx * t - ny * s, my + ny * t + nx * s))
    g = LineString(pts).buffer(r.uniform(.8, 1.1), cap_style=1, join_style=1).intersection(on)
    _drape_trace(m, g, bx, r.choice(TINTS))


def build(cell, m, lod):
    sf = surfaces(cell)
    on = _ground_on(cell)
    if on.is_empty: return
    bx = cell_box(cell)
    r = rng(cell, "door-traces")
    for b in D.in_cell("buildings", cell):
        if b.get("kind") in ("shed", "garages", "service"): continue
        _door_trace(m, cell, b, on, bx, r)


def place(cell):
    sf = surfaces(cell)
    u = lambda keys: (lambda g: (shapely.prepare(g), g)[1])(shapely.union_all([sf[k] for k in keys if sf.get(k) is not None])) if any(sf.get(k) is not None for k in keys) else shapely.Polygon()
    bld, car = u(("building",)), u(("carriageway",))
    pav = u(("pavement", "path_paved"))
    for x, y, rot in BENCHES:
        p = Point(x, y)
        if bld.contains(p) or car.contains(p): continue
        yield "furniture/bench", x, y, ground(x, y) + (.13 if pav.contains(p) else 0.0), rot, 1.0
    for x, y in BAGS:
        p = Point(x, y)
        if bld.contains(p) or car.contains(p): continue
        yield "furniture/trashbag", x, y, ground(x, y), 0.0, 1.0