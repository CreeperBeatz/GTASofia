"""c57_08 - the north end of the workshop street: a three-storey warehouse with its loading
yard, two long single-storey workshops on a bend, a bare construction site (w1429938238) and
the dirt football pitch at the south end. What the generic modules leave empty: a gravel
forecourt and a worn dirt track from the mapped gate up to the warehouse yard, gravel and
soil aprons by the two workshops, mud scuff around the construction site, benches and a bin
at the pitch edge, a site container with trash bags, and two street lamps (gate, yard).
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# drape heights: above the terrain patches (.06), grass (.06) and the concrete apron (.08),
# >= 2 cm between layers, below the 0.2 m lane threshold. Cool soil tint = dusty grey earth.
GZ, SZ = .13, .10
SOIL_T, GRAVEL_T = "#a4bcd2", "#d6d4ce"
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "flowerbed": .06, "industrial": .05, "bare": .05, "parking": .05,
       "path_unpaved": .02}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_OPEN = ("yard", "industrial", "grass", "bare", "path_unpaved", "parking", "path_paved")
# worn dirt only on earthy surfaces: soil drapes must not stain the paved footways
_DIRT = ("yard", "industrial", "grass", "bare", "path_unpaved", "parking")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _edge(b, i):
    p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
    L = math.dist(p, q)
    return p, q, L


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell)
    allowed = shapely.union_all([sf[k] for k in _OPEN if k in sf]) if any(k in sf for k in _OPEN) else None
    if allowed is None: return
    dirt = shapely.union_all([sf[k] for k in _DIRT if k in sf]) if any(k in sf for k in _DIRT) else None
    r = rng(cell, "yard")

    def soil(g, step=2):
        g = g.intersection(dirt)
        if not g.is_empty and g.area > 1: m.drape("soil", g, SZ, step, SOIL_T)

    def gravel(g, step=2):
        g = g.intersection(allowed)
        if not g.is_empty and g.area > 2: m.drape("gravel", g, GZ, step, GRAVEL_T)

    def track(pts, w):
        return LineString(pts).buffer(w, cap_style=2, join_style=2)

    # ---- warehouse w339447581: gravel forecourt on the south face, dirt track from the gate
    b = D.by_id["w339447581"]
    p, q, L = _edge(b, 0)                                   # south face, toward the street
    nx, ny = b.edges[0]["normal"]
    depth = 4.2
    fore = Polygon([p, q, (q[0] + nx * depth, q[1] + ny * depth), (p[0] + nx * depth, p[1] + ny * depth)])
    gravel(fore)
    soil(track([(9612.6, 125.5), (9615.0, 133.0), (9618.5, 141.0), (9621.5, 148.5)], 1.2))
    # gravel pad and worn spur on the east side, where the footpath runs
    gravel(Point(9663.0, 172.0).buffer(3.4, 16))
    soil(track([(9646.0, 148.0), (9656.0, 160.0), (9662.0, 169.5)], .8))
    # ---- worn shortcut: gate to the pitch bend, parallel to the mapped footway
    soil(track([(9616.0, 120.0), (9630.0, 102.0), (9646.0, 86.0), (9660.0, 74.0), (9672.0, 66.0)], 1.0))
    # ---- workshop w167327013: forecourt on the street side, worn path to the road north
    b = D.by_id["w167327013"]
    p, q, L = _edge(b, 2)
    nx, ny = b.edges[2]["normal"]
    fore = Polygon([p, q, (q[0] + nx * 3.0, q[1] + ny * 3.0), (p[0] + nx * 3.0, p[1] + ny * 3.0)])
    gravel(fore)
    soil(track([(9619.0, 81.0), (9623.0, 88.0), (9626.0, 95.5)], .8))
    # ---- workshop w167326775: no street edge; worn working aprons on both long sides
    b = D.by_id["w167326775"]
    for i, off, w in ((2, 1.6, 1.1), (0, 1.2, 1.0)):
        p, q, L = _edge(b, i)
        nx, ny = b.edges[i]["normal"]
        soil(track([(p[0] + nx * off, p[1] + ny * off), (q[0] + nx * off, q[1] + ny * off)], w))
    # ---- construction site: mud scuff along the south face and at the north entrance notch
    b = D.by_id["w1429938238"]
    for t, rad in ((.18, 3.0), (.45, 2.4), (.72, 3.2), (.92, 2.2)):
        px = 9651.4 + (9774.1 - 9651.4) * t; py = 45.6 + (6.6 - 45.6) * t
        soil(Point(px - 1.0, py - 3.0).buffer(rad, 12))
    soil(Point(9709.0, 51.0).buffer(2.6, 12))
    soil(Point(9690.0, 50.0).buffer(2.0, 12))


def place(cell):
    sf = surfaces(cell)
    bx = cell_box(cell)
    r = rng(cell, "props")
    out = []

    def ok(x, y):
        if not bx.buffer(-1.).contains(Point(x, y)): return False
        c = _cls(sf, x, y)
        if c in _BLOCK or c is None: return False
        if R.in_lane(x, y, .3): return False
        return True

    def put(name, x, y, rot, dz=None):
        c = _cls(sf, x, y)
        if c in _BLOCK or c is None:
            q = R.push_out(x, y, .55)
            if q is None or not ok(q[0], q[1]): return
            x, y = q; c = _cls(sf, x, y)
        if not ok(x, y): return
        out.append((name, x, y, float(ground(x, y)) + (dz if dz is not None else _DZ.get(c, 0.)), rot + r.uniform(-4, 4), 1.0))

    # ---- construction site office: container, trash bags, bin west of the site corner
    put("furniture/container", 9645.0, 42.0, -18)
    put("furniture/trashbag", 9648.5, 38.0, 0)
    put("furniture/trashbag", 9642.5, 45.5, 0)
    put("furniture/bin_steel", 9647.0, 45.5, -18 + 90)
    # ---- benches and a bin at the edge of the dirt pitch
    put("furniture/bench_iron", 9689.0, 21.0, 0)
    put("furniture/bench_iron", 9686.5, 13.5, -8)
    put("furniture/bin_steel", 9690.0, 17.0, 90)
    # ---- work vans: warehouse forecourt and the workshop by the bend
    put("vehicles/ducato", 9620.0, 148.5, -17)
    put("vehicles/punto", 9616.5, 79.5, 50)
    # ---- street lamps: at the mapped gate and on the warehouse track
    put("lights/lamp_steel", 9610.3, 126.8, 190)
    put("lights/lamp_steel", 9616.5, 139.0, 160)
    yield from out