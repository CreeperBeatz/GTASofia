"""Cell c56_-23 (Gorublyane south, by the Околовръстен път / Самоковско шосе):
the old village courts behind the Сърнена гора / Люляк / Детелина houses, the worn
dirt lanes between them, the paved court of the smallDetelina blocks, concrete
aprons in front of the garages and sheds, clothes lines and a sandbox in the court.
Nothing in traffic lanes, nothing inside a building footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

DIRT_Z = 0.10          # worn dirt lane above the 0.06 grass, below the 0.13 pavement
PAVE_Z = 0.13          # paved court / concrete apron
APRON_D = 3.5          # how far an apron sticks out from the wall it serves

# worn dirt lanes between the village houses (polyline, width)
LANES = [
    ([(9400, -6074), (9402, -6066), (9408, -6058), (9418, -6055.5), (9430, -6055),
      (9440, -6054.5), (9452, -6052), (9462, -6050)], 1.8),
    ([(9498, -6076), (9497, -6068), (9498, -6060), (9502, -6052), (9508, -6046),
      (9516, -6042), (9524, -6038)], 1.8),
    ([(9522, -6062), (9530, -6058), (9536, -6052), (9540, -6046)], 1.6),
    ([(9493, -6010), (9498, -6017), (9506, -6022), (9516, -6026), (9526, -6030),
      (9533, -6036)], 1.6),
    ([(9439, -6023), (9448, -6027), (9458, -6030), (9470, -6033), (9482, -6036)], 1.6),
    # court lane between theDetelina blocks and the row of sheds (east of the house tree)
    ([(9489, -6061), (9498, -6062), (9508, -6063), (9518, -6064),
      (9528, -6063)], 2.0),
]
# paved court of the small apartment blocks (Детелина 1), south of the two blocks
PAVED = [
    ([(9502, -6055), (9512, -6055), (9522, -6055)], 2.2),
    ([(9512, -6055), (9512, -6051)], 2.0),
]
# garages / sheds that get a concrete apron on their street side
APRONS = ["w436160088", "w436160116", "w1313234725", "w1491227845", "w436160111"]
# clothes lines: (x0, y0, x1, y1)
LINES = [
    ((9504, -6057), (9504, -6052)),
    ((9445, -6052), (9450, -6053)),
    ((9502.5, -6049), (9502.5, -6044)),
]
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#c9c1b1", "#d0c9bb", "#d7d1c5")
PATCH_LIGHT = ("#e9e3d5", "#f1ebdf")
# worn footpaths from a lane to a house's street-side door: (building id, lane index)
PATHS = [("w176035061", 1), ("w1491227846", 1), ("w436160064", 1), ("w1491227847", 1),
         ("w436160123", 3), ("w436160075", 3)]


def _obs(cell):
    """Everything a worn path must not cover: buildings, roads, water, paved ground."""
    sf = surfaces(cell)
    gs = [sf[k] for k in ("building", "carriageway", "water", "tram_bed", "pavement",
                          "path_paved", "parking", "pitch", "playground", "steps") if k in sf]
    return shapely.union_all(gs) if gs else shapely.GeometryCollection()


def _drape(m, g, dz, step, color=None):
    for q in shapely.get_parts(g):
        if q.geom_type == "Polygon" and q.area > 0.2:
            m.drape("soil" if dz == DIRT_Z else "paving_slab", q, dz, step, color)


def _lane(m, pts, w, obs, r, lod):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).difference(obs)
    _drape(m, g, DIRT_Z, 2)
    if lod: return
    line = LineString(pts)
    for _ in range(max(2, int(line.length / 12))):          # worn / repaired pours on top
        p = line.interpolate(r.random() * line.length)
        s, a = r.uniform(1.0, 2.4), r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.5: continue
        col = r.choice(PATCH_DARK + PATCH_LIGHT)
        for pp in shapely.get_parts(poly):
            if pp.geom_type == "Polygon" and pp.area > 0.4:
                m.drape("soil", pp, DIRT_Z + 0.015, 2, col)


def _apron(m, bid, obs):
    """Concrete slab on the street side of a garage / shed."""
    b = D.by_id.get(bid)
    if not b: return
    ring = b["ring"]
    best = None
    for e in b.get("edges") or []:
        if e.get("road_dist", 99) < 20 and e["len"] >= 3:
            if best is None or e["road_dist"] < best["road_dist"]: best = e
    if best is None: return
    i = best["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy)
    nx, ny = dy / L, -dx / L                               # outward for a ccw ring
    g = shapely.Polygon([p, q, (q[0] + nx * APRON_D, q[1] + ny * APRON_D),
                         (p[0] + nx * APRON_D, p[1] + ny * APRON_D)])
    g = g.difference(obs).intersection(cell_box("c56_-23"))
    for pp in shapely.get_parts(g):
        if pp.geom_type == "Polygon" and pp.area > 0.5:
            m.drape("paving_slab", pp, PAVE_Z, 2, "#c6c2b8")


def _stub(m, bid, lane_pts, obs):
    """A worn dirt footpath from the lane to the house's street-side door."""
    b = D.by_id.get(bid)
    if not b: return
    ring = b["ring"]
    lane = LineString(lane_pts)
    best, bestd = None, 1e9
    for e in b.get("edges") or []:
        if e.get("party", 0) >= 0.5 or e["len"] < 2.5: continue
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        d = lane.distance(shapely.Point((p[0] + q[0]) / 2, (p[1] + q[1]) / 2))
        if d < bestd: best, bestd = e, d
    if best is None or bestd > 9: return
    i = best["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy)
    if L < 0.1: return
    nx, ny = dy / L, -dx / L                               # outward for a ccw ring
    mx, my = (p[0] + q[0]) / 2 + nx * 0.35, (p[1] + q[1]) / 2 + ny * 0.35
    if obs.contains(shapely.Point(mx, my)): return
    lp = lane.interpolate(lane.project(shapely.Point(mx, my)))
    g = LineString([(mx, my), (lp.x, lp.y)]).buffer(0.55, cap_style=1, join_style=1).difference(obs)
    _drape(m, g, DIRT_Z, 1.2)


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    z0 = ground(x0, y0); z1 = ground(x1, y1)
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 2: return
    h = 2.1
    for (x, y, z) in ((x0, y0, z0), (x1, y1, z1)):
        m.tube("metal", [(x, y, z), (x, y, z + h)], 0.035, 6)
    line = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
             z0 + (z1 - z0) * t + h - 0.1 - 0.18 * math.sin(math.pi * t))
            for t in (0.0, 0.33, 0.66, 1.0)]               # sagging line
    m.tube("metal_dark", line, 0.006, 4)
    n = max(2, int(L / 1.6))
    for k in range(n):
        t = (k + 0.7) / (n + 0.4)
        if r.random() < 0.3: continue
        xa, ya = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        za = z0 + h - 0.15 - 0.12 * math.sin(math.pi * t)
        wdt = r.uniform(0.5, 0.9); ln = r.uniform(0.7, 1.2)
        col = r.choice(FABRIC)
        m.quad("fabric", (xa - wdt / 2, ya, za), (xa + wdt / 2, ya, za),
               (xa + wdt / 2, ya + 0.03, za - ln), (xa - wdt / 2, ya + 0.03, za - ln), col)


def build(cell, m, lod):
    r = rng(cell, "paths")
    obs = _obs(cell)
    for pts, w in LANES:
        _lane(m, pts, w, obs, r, lod)
    for bid, li in PATHS:
        _stub(m, bid, LANES[li][0], obs)
    for pts, w in PAVED:
        g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).difference(obs)
        _drape(m, g, PAVE_Z, 2, "#c9c5bb")
    for bid in APRONS:
        _apron(m, bid, obs)
    if not lod:
        for p0, p1 in LINES:
            _clothesline(m, p0, p1, r)
        # a sandbox in theDetelina court
        m.box("wood", (9518.0, -6053.0, ground(9518, -6053) + 0.25), (1.6, 1.6, 0.5), color="#a8946f")
        m.polygon("sand", [(9517.3, -6053.7), (9518.7, -6053.7), (9518.7, -6052.3), (9517.3, -6052.3)],
                  ground(9518, -6053) + 0.42)


def place(cell):
    r = rng(cell, "place")
    sf = surfaces(cell)
    obs = _obs(cell)
    spots = [                                    # name, x, y, rot, dz above terrain
        ("furniture/bench", 9508.0, -6055.5, 180.0, 0.13),
        ("furniture/bench", 9470.0, -6051.0, 20.0, 0.10),
        ("trees/lime", 9446.0, -6049.0, 0.0, 0.06),
        ("trees/oak", 9524.0, -6055.0, 0.0, 0.06),
        ("trees/fruit", 9414.0, -6052.0, 0.0, 0.06),
    ]
    for name, x, y, rot, dz in spots:
        if R.in_lane(x, y, 0.5): continue
        if obs.contains(shapely.Point(x, y)): continue
        yield name, x, y, ground(x, y) + dz, rot, 1.0
    # note: the bench in theDetelina court stands on the paved court (0.13)