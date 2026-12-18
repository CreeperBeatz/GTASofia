"""Cell c57_-23 (Gorublyane south, east part): the Царица / Малина village courts,
worn dirt lanes between the house clusters, concrete aprons in front of the
warehouse and garage rows by the Околовръстен път, clothes lines, a transformer
hut at the village edge. Nothing in traffic lanes, nothing inside a footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

DIRT_Z = 0.10          # worn dirt lane above the 0.06 grass, below the 0.13 pavement
PAVE_Z = 0.13          # concrete apron
APRON_D = 4.0          # how far an apron sticks out from the wall it serves

# worn dirt lanes between the village houses (polyline, width)
LANES = [
    # Царица street, east-west through the village
    ([(9612, -6044), (9622, -6041), (9634, -6037), (9648, -6033), (9662, -6031),
      (9676, -6032), (9690, -6034), (9704, -6034), (9718, -6033), (9732, -6034),
      (9746, -6033), (9762, -6034)], 1.8),
    # north-south lane Царица 12..14
    ([(9691, -6004), (9698, -6010), (9706, -6016), (9716, -6020), (9726, -6024),
      (9736, -6028), (9746, -6031)], 1.6),
    ([(9765, -6013), (9772, -6020), (9778, -6027), (9782, -6033)], 1.6),
    # Малина cluster loop
    ([(9758, -6188), (9768, -6181), (9778, -6174), (9788, -6170), (9794, -6162),
      (9790, -6153), (9780, -6151)], 1.6),
    ([(9703, -6188), (9708, -6180), (9706, -6172), (9700, -6166), (9694, -6167)], 1.5),
    # lane past the sheds to the warehouses
    ([(9657, -6093), (9660, -6086), (9658, -6080)], 1.6),
]
# garages / warehouses that get a concrete apron on their street side
APRONS = ["w176032260", "w436478886", "w219402550", "w436478890", "w436635064",
          "w436478891", "w208376348", "w1300311716", "w176032212"]
# clothes lines: (x0, y0, x1, y1)
LINES = [
    ((9726, -6022), (9731, -6023)),
    ((9753, -6018), (9759, -6018)),
    ((9782, -6165), (9787, -6164)),
]
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#c9c1b1", "#d0c9bb", "#d7d1c5")
PATCH_LIGHT = ("#e9e3d5", "#f1ebdf")
# shop on Царица gets a concrete forecourt on its lane side: (building, edge, depth)
SHOP_FRONT = [("w1494553467", 0, 2.5)]


def _obs(cell):
    """Everything a worn path must not cover: buildings, roads, water, paved ground."""
    sf = surfaces(cell)
    gs = [sf[k] for k in ("building", "carriageway", "water", "tram_bed", "pavement",
                          "path_paved", "parking", "pitch", "playground", "steps") if k in sf]
    return shapely.union_all(gs) if gs else shapely.GeometryCollection()


def _drape(m, g, mat, dz, step, color=None):
    for q in shapely.get_parts(g):
        if q.geom_type == "Polygon" and q.area > 0.2:
            m.drape(mat, q, dz, step, color)


def _lane(m, pts, w, obs, r, lod):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).difference(obs)
    _drape(m, g, "soil", DIRT_Z, 2)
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
        _drape(m, poly, "soil", DIRT_Z + 0.015, 2, col)


def _apron(m, bid, obs, box):
    """Concrete slab on the street side of a garage / warehouse."""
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
    g = g.difference(obs).intersection(box)
    _drape(m, g, "paving_slab", PAVE_Z, 2, "#c6c2b8")


def _slab_edge(m, bid, ei, depth, obs, box, color="#c9c5bb"):
    """Concrete forecourt along one edge of a building, toward the street."""
    b = D.by_id.get(bid)
    if not b: return
    ring = b["ring"]
    p, q = ring[ei], ring[(ei + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy)
    if L < 0.1: return
    nx, ny = dy / L, -dx / L                               # outward for a ccw ring
    g = shapely.Polygon([p, q, (q[0] + nx * depth, q[1] + ny * depth),
                         (p[0] + nx * depth, p[1] + ny * depth)])
    g = g.difference(obs).intersection(box)
    _drape(m, g, "paving_slab", PAVE_Z, 2, color)


def _hut(m, x, y):
    """Transformer hut: small concrete box, door, vent grille, hazard plate."""
    z = ground(x, y)
    m.box("concrete", (x, y, z + 1.1), (2.0, 1.4, 2.2), color="#b0aca0")
    m.box("concrete", (x, y, z + 2.26), (2.2, 1.6, 0.12), color="#9d9a92")
    m.quad("metal_dark", (x - 0.4, y - 0.71, z + 0.1), (x + 0.4, y - 0.71, z + 0.1),
           (x + 0.4, y - 0.71, z + 1.9), (x - 0.4, y - 0.71, z + 1.9), "#7d5a40")
    for k in range(4):
        m.quad("metal_dark", (x + 0.55, y - 0.71, z + 1.2 + k * 0.12),
               (x + 0.95, y - 0.71, z + 1.2 + k * 0.12),
               (x + 0.95, y - 0.71, z + 1.26 + k * 0.12), (x + 0.55, y - 0.71, z + 1.26 + k * 0.12),
               "#3a3d40")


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
    box = cell_box(cell)
    for pts, w in LANES:
        _lane(m, pts, w, obs, r, lod)
    for bid in APRONS:
        _apron(m, bid, obs, box)
    for bid, ei, depth in SHOP_FRONT:
        _slab_edge(m, bid, ei, depth, obs, box)
    if not lod:
        for p0, p1 in LINES:
            _clothesline(m, p0, p1, r)
        hx, hy = 9668.0, -6040.0
        if not obs.contains(shapely.Point(hx, hy)) and not R.in_lane(hx, hy):
            _hut(m, hx, hy)


def _dz(cell, x, y):
    """Surface height above terrain where a prop stands: paved 0.13, soft ground 0.06."""
    sf = surfaces(cell)
    for k in ("pavement", "path_paved", "parking"):
        if k in sf and sf[k].contains(shapely.Point(x, y)): return 0.13
    return 0.06


def place(cell):
    obs = _obs(cell)
    spots = [                                    # name, x, y, rot
        ("furniture/bench", 9724.0, -6026.0, 180.0),
        ("furniture/bench", 9770.0, -6160.0, 90.0),
        ("trees/lime", 9680.0, -6027.0, 0.0),
        ("trees/maple", 9745.0, -6017.0, 0.0),
        ("trees/oak", 9700.0, -6176.0, 0.0),
        ("vehicles/ducato", 9645.0, -6082.0, 90.0),
    ]
    for name, x, y, rot in spots:
        if R.in_lane(x, y, 0.5): continue
        if obs.contains(shapely.Point(x, y)): continue
        yield name, x, y, ground(x, y) + _dz(cell, x, y), rot, 1.0