"""c32_-6: the middle of Studentski grad - dorm bl. 21, the ДКЦ 5 clinic with its
courtyard, the kindergarten with two play courts, the 8-storey Lidl/KFC block and the
row of 1-storey shop pavilions on Dr. Yordan Josifov.
Hand-made detail: paved clinic courtyard, sand in the kindergarten courts, worn aprons
in front of the pavilions, benches / bins / bike racks on the shop pavement."""
import math
import shapely
from shapely import affinity
from shapely.geometry import Point
from ks import D, ground, rng, surfaces

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "yard": .06, "grass": .06, "wood": .06, "parking": .0, "carriageway": .0}
_WORN = "#a49b8b"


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


def _apron(m, b, soft, reach=2.4, dz=.09, color=_WORN, clip=None):
    e = b.main_edge(); ring = b.ring; i = e["i"]
    p, q = Point(*ring[i]), Point(*ring[(i + 1) % len(ring)])
    nx, ny = e["normal"]
    poly = shapely.Polygon([(p.x, p.y), (q.x, q.y), (q.x + nx * reach, q.y + ny * reach), (p.x + nx * reach, p.y + ny * reach)]).intersection(soft)
    if clip is not None: poly = poly.intersection(clip)
    if poly.is_empty or poly.area < 2: return
    m.drape("concrete", poly, dz, 3, color)


def _hole(m, b, k, mat, dz, color, step=4):
    """One courtyard hole of a building: paved or sanded floor."""
    q = shapely.Polygon(b.holes[k]).buffer(-.4)
    if q.is_empty or q.area < 4: return
    m.drape(mat, q, dz, step, color)


def build(cell, m, lod):
    if lod > 0: return
    S = surfaces(cell); soft = _soft(S)
    B = {b.id: b for b in D.in_cell("buildings", cell)}
    # ---- clinic courtyard and the two kindergarten courts
    if "r1022959" in B: _hole(m, B["r1022959"], 0, "paving", .15, "#a8a49a")
    if "r1020109" in B:
        for k in (0, 1): _hole(m, B["r1020109"], k, "sand", .1, "#b3a284", 3)
    # ---- worn aprons in front of the shop pavilions and blocks
    for bid in ("w461484847", "w442670145", "w442670172", "w461484848", "w89453923", "w574814602", "w1249912790"):
        if bid in B: _apron(m, B[bid], soft, clip=_box(cell))
    # ---- forecourt in front of the Lidl / KFC block
    fc = shapely.box(4760, -2665, 4797, -2657).intersection(soft)
    if not fc.is_empty: m.drape("concrete", fc, .12, 4, _WORN)


def place(cell):
    S = surfaces(cell); lane = _lane(cell); hs = _inside(cell); cx, cy = _box(cell).centroid.coords[0]
    out = []

    def put(n, x, y, rot=0.0, dz=None, sc=1.0):
        p = Point(x, y)
        if lane.contains(p) or hs.contains(p): return
        z = ground(x, y) + (dz if dz is not None else _DZ.get(_cls(S, x, y), .06))
        out.append((n, round(x, 2), round(y, 2), round(z, 2), round(rot, 1), round(sc, 2)))

    # ---- clinic courtyard: benches round the walls, a board and bins at the door
    for x, y, rot in ((4745, -2774, 0), (4762, -2752, 180), (4779, -2774, 0), (4762, -2764, 90)):
        put("furniture/bench_iron", x, y, rot)
    put("furniture/info_board", 4750, -2777); put("furniture/bin_steel", 4772, -2749)
    put("furniture/bike_rack", 4742, -2752, 90); put("furniture/bike_rack", 4744, -2756, 90)
    # ---- kindergarten: play equipment in court 1, benches and shrubs round both
    put("furniture/swing", 4708, -2686, 0); put("furniture/slide", 4714.5, -2686.5, 180)
    put("furniture/climbing_frame", 4711, -2683, 90)
    put("furniture/bench_iron", 4691, -2686, 0); put("furniture/bin_steel", 4695.5, -2682)
    for k in range(8):
        a = k * math.pi / 4
        put("trees/shrub", 4713 + 6.5 * math.cos(a), -2686 + 4.5 * math.sin(a), k * 29)
    for k in range(6):
        a = k * math.pi / 3
        put("trees/shrub", 4691.5 + 5.5 * math.cos(a), -2686 + 4.0 * math.sin(a), k * 41)
    # ---- shop pavement on Dr. Yordan Josifov: benches, bins, bikes
    for x in (4636, 4660, 4686, 4716, 4750, 4776): put("furniture/bench_iron", x, -2640, 180)
    for x in (4650, 4700, 4760): put("furniture/bin_steel", x, -2639.5)
    for x in (4645, 4745): put("furniture/bike_rack", x, -2639, 90)
    # ---- Lidl forecourt and the bus stop
    put("furniture/bench_iron", 4775, -2660, 180); put("furniture/bin_steel", 4785, -2661)
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell: continue
        dx, dy = cx - p["x"], cy - p["y"]; L = math.hypot(dx, dy) or 1
        put("furniture/bench_iron", p["x"] + 4 * dx / L, p["y"] + 4 * dy / L, math.degrees(math.atan2(dy, dx)) - 90)
        put("furniture/bin_steel", p["x"] + 2.5 * dx / L, p["y"] + 2.5 * dy / L)
    return out
