"""c33_-6: the east edge of Studentski grad - one 4-storey block on Acad. Stefan
Mladenov, two car-repair sheds and two wooden sheds at the edge of the wood, and the
wood itself with its benches, water point and bikes.
Hand-made detail: gravel aprons in front of the sheds and the block, a clearing with a
picnic table and boards where the paths meet the wood."""
import math
import shapely
from shapely import affinity
from shapely.geometry import Point
from ks import D, ground, rng, surfaces

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "yard": .06, "grass": .06, "wood": .06, "parking": .0, "carriageway": .0}
_GRAVEL = "#a89e8d"


def _box(cell): return shapely.box(*D.cells[cell]["bounds"])


def _lane(cell):
    from ks import roads as RO
    near = _box(cell).buffer(30)
    gs = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
          for r in RO.drivable() if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    return shapely.union_all(gs) if gs else Point(1e9, 1e9)


def _inside(cell):
    near = _box(cell).buffer(30)
    gs = [b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
    return shapely.union_all(gs) if gs else Point(1e9, 1e9)


def _cls(S, x, y):
    p = Point(x, y)
    for k, g in S.items():
        if g.contains(p): return k
    return ""


def _soft(S):
    gs = [S[k] for k in ("yard", "grass", "wood") if k in S]
    return shapely.unary_union(gs) if gs else shapely.Polygon()


def _apron(m, b, soft, reach=3.0, dz=.08, color=_GRAVEL, clip=None):
    e = b.main_edge(); ring = b.ring; i = e["i"]
    p, q = Point(*ring[i]), Point(*ring[(i + 1) % len(ring)])
    nx, ny = e["normal"]
    poly = shapely.Polygon([(p.x, p.y), (q.x, q.y), (q.x + nx * reach, q.y + ny * reach), (p.x + nx * reach, p.y + ny * reach)]).intersection(soft)
    if clip is not None: poly = poly.intersection(clip)
    if poly.is_empty or poly.area < 2: return
    m.drape("gravel", poly, dz, 3, color)


def build(cell, m, lod):
    if lod > 0: return
    S = surfaces(cell); soft = _soft(S)
    B = {b.id: b for b in D.in_cell("buildings", cell)}
    for bid in ("m2492417399", "m2493817400", "w442670158", "w442670161"):
        if bid in B: _apron(m, B[bid], soft, reach=3.5 if bid.startswith("m24") else 2.5, clip=_box(cell))
    if "w614283055" in B: _apron(m, B["w614283055"], soft, reach=2.5, dz=.12, color="#a49b8b", clip=_box(cell))
    # ---- worn clearing where the footways meet the wood and the sheds
    cl = shapely.box(4852, -2668, 4868, -2652).intersection(soft)
    if not cl.is_empty: m.drape("gravel", cl, .1, 3, _GRAVEL)


def place(cell):
    S = surfaces(cell); lane = _lane(cell); hs = _inside(cell); cx, cy = _box(cell).centroid.coords[0]
    out = []

    def put(n, x, y, rot=0.0, dz=None, sc=1.0):
        p = Point(x, y)
        if lane.contains(p) or hs.contains(p): return
        z = ground(x, y) + (dz if dz is not None else _DZ.get(_cls(S, x, y), .06))
        out.append((n, round(x, 2), round(y, 2), round(z, 2), round(rot, 1), round(sc, 2)))

    # ---- clearing: a table to sit at, boards and bikes where the paths meet
    put("furniture/picnic_table", 4858, -2660, 20); put("furniture/picnic_table", 4862, -2664, 110)
    put("furniture/info_board", 4846, -2676, 90); put("furniture/bike_rack", 4849, -2679, 90)
    put("furniture/bin_steel", 4866, -2646)
    for x, y in ((4855, -2652), (4864, -2656)): put("trees/shrub", x, y, 0)
    # ---- the clearing: one more bench and shrubs at its edge
    put("furniture/bench_iron", 4856, -2664, 20)
    for x, y in ((4852, -2666), (4866, -2662)): put("trees/shrub", x, y, 0)
    # ---- bus stop and the wood gate
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell: continue
        dx, dy = cx - p["x"], cy - p["y"]; L = math.hypot(dx, dy) or 1
        put("furniture/bench_iron", p["x"] + 4 * dx / L, p["y"] + 4 * dy / L, math.degrees(math.atan2(dy, dx)) - 90)
    for p in D.points.get("gate", []):
        if p.get("cell") != cell: continue
        put("furniture/info_board", p["x"] + 2, p["y"] + 1.5, 90)
    return out
