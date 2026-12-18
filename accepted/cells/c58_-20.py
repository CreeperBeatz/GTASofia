"""Cell c58_-20 (Gorublyane Centre): the park and the marketplace get their life back.

The park strip along Самоковско шосе was bare grass, the Пазар Горубляне apron was bare
paving, and the house fronts had no garden edges at all. Added here:
  * a paved park path with a spur to the market, two flowerbeds with low clipped hedges,
  * two rows of market stalls (posts, table, awning) on the marketplace,
  * low hedges along the front gardens of the three named streets,
  * worn gravel desire-paths in the yards between the houses and the garages,
  * benches, bins, an info board and a few bollards on the park and market.
All heights come from ground(); everything stays inside the cell box.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, kit, surfaces
from ks import roads as RO

CELL = "c58_-20"
PARK_ID, MARKET_ID = "w397804010", "w1123939607"

# the park path, shared by build() and place()
PATH_MAIN = [(9800, -5421.0), (9818, -5424.5), (9838, -5422.0), (9856, -5424.0), (9867.5, -5426.5)]
PATH_SPUR = [(9846, -5422.0), (9849, -5436.0), (9851, -5449.0)]
# worn paths in the yards
YARD_PATHS = [[(9966, -5502), (9976, -5512), (9986, -5518)],
              [(9826, -5576), (9834, -5586), (9842, -5594)],
              [(9938, -5448), (9946, -5438), (9952, -5430)]]
HEDGE_STREETS = ("Петър Дипларов", "Деян Попов", "Манол Велев")
HEDGE_OFF = 5.5          # centreline -> hedge, on the garden side of the pavement
HEDGE_BUDGET = (150.0, 110.0)


def _areas(cell):
    out = {}
    for a in D.in_cell("areas", cell):
        out[a["id"]] = Polygon(a["ring"])
    return out


def _road_line(name):
    for r in RO.drivable():
        if (r.get("tags") or {}).get("name") == name and not r.get("tunnel") and not r.get("bridge"):
            return RO.line(r)
    return None


def _z(x, y, sf):
    """standing height: on the paved surface where there is one, on the turf otherwise"""
    for k, dz in (("path_paved", .13), ("pavement", .13)):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return ground(x, y) + dz
    g = sf.get("grass")
    if g is not None and g.contains(Point(x, y)):
        return ground(x, y) + .06
    return ground(x, y)


def build(cell, m, lod):
    if cell != CELL:
        return
    bx = D.cells[cell]["bounds"]
    CB = sbox(bx[0], bx[1], bx[2], bx[3])
    ar = _areas(cell)
    park = ar.get(PARK_ID, Polygon()).intersection(CB)
    mkt = ar.get(MARKET_ID, Polygon()).intersection(CB)

    # ---- park: paved path + spur
    step = 4 if lod == 0 else 8
    for ln, w in ((LineString(PATH_MAIN), 1.15), (LineString(PATH_SPUR), 1.0)):
        m.drape("paving", ln.buffer(w, cap_style=2, join_style=2), .13, step)

    # ---- flowerbeds: soil dish ringed by a low clipped hedge
    for (x0, x1, y0, y1) in ((9822, 9828, -5420.8, -5417.8), (9852, 9857, -5429.5, -5426.5)):
        rect = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        m.drape("soil", Polygon(rect), .12, 2)
        kit.hedge(m, rect, [ground(x, y) for x, y in rect], .45, lod, rng(CELL, "bed", x0))

    # ---- market stalls on two rough rows along the long axis
    if mkt and not mkt.is_empty:
        r = rng(CELL, "market")
        mrr = mkt.minimum_rotated_rectangle
        co = list(mrr.exterior.coords)[:-1]
        i = max(range(4), key=lambda i: math.dist(co[i], co[(i + 1) % 4]))
        u = np.array([co[(i + 1) % 4][0] - co[i][0], co[(i + 1) % 4][1] - co[i][1]], float)
        u /= np.hypot(*u)
        v = np.array([-u[1], u[0]])
        c = mkt.centroid
        inner = mkt.buffer(-2.0)
        shapely.prepare(inner)
        houses = shapely.union_all([b.poly().buffer(.4) for b in D.buildings if b.poly().intersects(CB.buffer(30))])
        spots = []
        for su in np.arange(-13, 13.5, 4.6):
            for sv in (-4.5, 4.5):
                x, y = c.x + u[0] * su + v[0] * sv, c.y + u[1] * su + v[1] * sv
                if not inner.contains(Point(x, y)) or houses.contains(Point(x, y)):
                    continue
                if RO.in_lane(x, y, .6):
                    continue
                spots.append((x, y, math.degrees(math.atan2(u[1], u[0]))))
        spots = spots[:14]
        for x, y, ang in spots:
            _stall(m, x, y, ang, r, lod)

    # ---- low hedges along the three named streets' front gardens
    others = [ln for nm in ("Петър Дипларов", "Деян Попов", "Манол Велев", "Боте Бърборков", "Самоковско шосе")
              for ln in ([_road_line(nm)] if _road_line(nm) else [])]
    houses = shapely.union_all([b.poly().buffer(.5) for b in D.buildings if b.poly().intersects(CB.buffer(30))])
    keep, total = [], 0.0
    for nm in HEDGE_STREETS:
        ln = _road_line(nm)
        if ln is None:
            continue
        for s in (1, -1):
            # offset polyline by hand: normal from the local direction
            P = np.array(ln.coords)
            T = np.gradient(P, axis=0)
            T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
            N = np.stack([-T[:, 1], T[:, 0]], 1) * (HEDGE_OFF * s)
            Q = P + N
            line = LineString([tuple(q) for q in Q])
            for part in _clip_parts(line, houses, others, CB):
                if part.length >= 4:
                    keep.append(part)
                    total += part.length
    keep.sort(key=lambda p: -p.length)
    lim = HEDGE_BUDGET[0 if lod == 0 else 1]
    used = 0.0
    for part in keep:
        if used >= lim:
            break
        used += min(part.length, lim - used)
        P = np.asarray(part.coords)
        z = ground(P[:, 0], P[:, 1])
        kit.hedge(m, P, z, .9 + rng(*map(round, P[0]), "hh").uniform(-.1, .15), lod, rng(*map(round, P[0]), "hh"))

    # ---- worn desire-paths in the yards
    for ln in YARD_PATHS:
        L = LineString(ln)
        if any(RO.in_lane(x, y, .5) for x, y in ln):
            continue
        m.drape("gravel", L.buffer(.7, cap_style=2, join_style=2), .02, step)


def _clip_parts(line, houses, others, CB):
    """the hedge run minus building frontages, minus junctions of other streets, minus outside"""
    g = line.difference(houses)
    for o in others:
        g = g.difference(o.buffer(4.0))
    g = g.intersection(CB)
    out = []
    for part in getattr(g, "geoms", [g]):
        if part.is_empty or part.geom_type != "LineString":
            continue
        out.append(part)
    return out


def _stall(m, x, y, ang, r, lod):
    """one market stall: four posts, a goods table, a striped-ish awning, a back panel"""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    P = lambda dx, dy, z: (x + ca * dx - sa * dy, y + sa * dx + ca * dy, z)
    z = ground(x, y)
    wood = "#7d6244"
    if lod >= 1:
        m.box("wood", P(0, 0, z + 1.1), (3.0, 2.0, 2.2), ang, "#9a7a50", bottom=False)
        return
    for dx, dy in ((-1.35, -.85), (1.35, -.85), (1.35, .85), (-1.35, .85)):
        m.box("wood", P(dx, dy, z + 1.25), (.12, .12, 2.5), ang, wood, bottom=False)
    m.box("wood", P(0, -.35, z + .45), (2.5, .8, .9), ang, wood)                      # table
    awn = r.choice(("#a84a36", "#5d7060", "#7a6a52", "#8a8478"))
    m.quad("fabric", P(-1.6, -1.35, z + 2.1), P(1.6, -1.35, z + 2.1),
           P(1.6, .95, z + 2.6), P(-1.6, .95, z + 2.6), awn)                          # sloped awning
    m.quad("fabric", P(-1.6, -1.35, z + 1.85), P(1.6, -1.35, z + 1.85),
           P(1.6, -1.35, z + 2.1), P(-1.6, -1.35, z + 2.1), awn)                      # valance
    m.quad("wood", P(-1.45, .88, z + .9), P(1.45, .88, z + .9),
           P(1.45, .88, z + 2.3), P(-1.45, .88, z + 2.3), "#bfae8e")                  # back panel


def place(cell):
    if cell != CELL:
        return
    sf = surfaces(cell)
    r = rng(CELL, "place")
    # benches along the park path, on its south side, facing it
    P = np.array(PATH_MAIN)
    for t in (0.18, 0.42, 0.66, 0.86):
        i = min(int(t * (len(P) - 1)), len(P) - 2)
        f = t * (len(P) - 1) - i
        x = P[i][0] + (P[i + 1][0] - P[i][0]) * f
        y = P[i][1] + (P[i + 1][1] - P[i][1]) * f
        ang = math.degrees(math.atan2(P[i + 1][1] - P[i][1], P[i + 1][0] - P[i][0]))
        x, y = x + 0.0, y - 1.8
        if RO.in_lane(x, y, .5):
            continue
        yield "furniture/bench", x, y, _z(x, y, sf) + r.uniform(-.01, .01), ang + 90 + r.uniform(-6, 6), r.uniform(.92, 1.08)
    # two benches on the market apron
    for x, y, rot in ((9816, -5452, 10), (9832, -5446, 190)):
        if not RO.in_lane(x, y, .5):
            yield "furniture/bench_iron", x, y, _z(x, y, sf), rot + r.uniform(-5, 5), 1.0
    # bins at the park entrances and on the market
    for x, y in ((9803, -5423.5), (9865, -5427.0), (9808, -5456), (9834, -5447.5)):
        if not RO.in_lane(x, y, .5):
            yield "furniture/bin_stone" if r.random() < .5 else "furniture/bin_steel", x, y, _z(x, y, sf), r.uniform(0, 360), 1.0
    # info board at the west park entrance, facing along the path
    yield "furniture/info_board", 9806.5, -5424.0, _z(9806.5, -5424.0, sf), r.uniform(-6, 6), 1.0
    # bollards across the market mouth so cars do not drive onto the stalls
    for i in range(5):
        x, y = 9836.5 + i * 1.6, -5449.5 + i * 1.2
        if not RO.in_lane(x, y, .8):
            yield "furniture/bollard", x, y, _z(x, y, sf), 0, 1.0