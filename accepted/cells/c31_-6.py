"""c31_-6: the north-west corner of Studentski grad - two dorm slabs (bl. 22, 23),
shop blocks along Acad. Boris Stefanov and Dr. Yordan Josifov, a walk between the slabs.
Hand-made detail: worn concrete aprons in front of the shop blocks, the paved walk and
flower beds between the two slabs, benches, bins and bike racks where students stand."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "yard": .06, "grass": .06, "wood": .06, "parking": .0, "carriageway": .0}
_WORN = "#a49b8b"          # worn concrete of a yard apron, a shade darker than the pavement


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
    """yard + grass: the open ground an apron may be laid on (never under a pavement)."""
    gs = [S[k] for k in ("yard", "grass", "wood") if k in S]
    return shapely.unary_union(gs) if gs else shapely.Polygon()


def _apron(m, b, soft, reach=2.6, dz=.09, color=_WORN, clip=None):
    """Worn concrete in front of the main (street) edge of a shop block."""
    e = b.main_edge(); ring = b.ring; i = e["i"]
    p, q = Point(*ring[i]), Point(*ring[(i + 1) % len(ring)])
    nx, ny = e["normal"]
    poly = shapely.Polygon([(p.x, p.y), (q.x, q.y), (q.x + nx * reach, q.y + ny * reach), (p.x + nx * reach, p.y + ny * reach)]).intersection(soft)
    if clip is not None: poly = poly.intersection(clip)
    if poly.is_empty or poly.area < 2: return
    m.drape("concrete", poly, dz, 3, color)


def build(cell, m, lod):
    if lod > 0: return                                  # far away the ground module says it all
    S = surfaces(cell); soft = _soft(S)
    B = {b.id: b for b in D.in_cell("buildings", cell)}
    # ---- worn aprons in front of the shop blocks
    for bid in ("w461484854", "w461484850", "w450136687", "w54395035", "w259113010", "w461484846", "w450136692"):
        if bid in B: _apron(m, B[bid], soft, clip=_box(cell))
    # ---- Club 35 forecourt
    fc = shapely.box(4474, -2617, 4492, -2609).intersection(soft).intersection(_box(cell))
    if not fc.is_empty: m.drape("concrete", fc, .12, 4, _WORN)


def place(cell):
    S = surfaces(cell); lane = _lane(cell); hs = _inside(cell); cx, cy = _box(cell).centroid.coords[0]
    out = []

    def put(n, x, y, rot=0.0, dz=None, sc=1.0):
        p = Point(x, y)
        if lane.contains(p) or hs.contains(p): return
        z = ground(x, y) + (dz if dz is not None else _DZ.get(_cls(S, x, y), .06))
        out.append((n, round(x, 2), round(y, 2), round(z, 2), round(rot, 1), round(sc, 2)))

    # ---- the cobbled street between the slabs stays clear; furniture goes on the
    # ---- pavements of the shop streets instead
    for x, y in ((4500, -2642), (4520, -2642)): put("furniture/bench_iron", x, y, 0)
    put("furniture/bin_steel", 4510, -2643)
    for x, y in ((4544, -2636), (4578, -2637)): put("furniture/bench_iron", x, y, 180)
    put("furniture/bin_steel", 4552, -2636); put("furniture/bin_steel", 4586, -2637)
    put("furniture/bike_rack", 4560, -2636, 90); put("furniture/bike_rack", 4536, -2636, 90)
    for x, y in ((4449, -2680), (4448, -2700)): put("furniture/bench_iron", x, y, 270)
    put("furniture/bin_steel", 4451, -2690)
    # ---- bus stop: a bench and a bin a few steps away
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell: continue
        dx, dy = cx - p["x"], cy - p["y"]; L = math.hypot(dx, dy) or 1
        put("furniture/bench_iron", p["x"] + 4 * dx / L, p["y"] + 4 * dy / L, math.degrees(math.atan2(dy, dx)) - 90)
        put("furniture/bin_steel", p["x"] + 2.5 * dx / L, p["y"] + 2.5 * dy / L)
    return out
