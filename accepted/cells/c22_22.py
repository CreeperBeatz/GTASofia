"""Cell c22_22 - Centre, Vazrazhdane East, Sofia.

An old villa quarter (1878-1962) around бул. Стефан Стамболов: a pedestrians'
boulevard with a covered open-air market (the three "roof" canopies w696238946/7/8
stand on posts and are empty inside - this file fills them with stall tables,
crates and a concrete floor), the Saints Cyril and Methodius church in its park,
the school yard with its flagpole, and a few benches and bins the map data does
not carry.

Standalone: no imports from other gen/cells files.
"""
import math
import shapely
from shapely.geometry import Polygon, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- the covered market: canopy buildings (kind "roof", open on posts) ----
CANOPIES = ("w696238946", "w696238947", "w696238948")
FLOOR_DZ = 0.10                       # concrete floor over the terrain drape
TABLE_L, TABLE_W, TABLE_TOP = 2.1, 0.95, 0.90
PAVE_DZ = 0.13                        # stalls on the pavement
WOOD = "#8a6a42"; WOOD_D = "#6f5436"; CRATE = "#7d5f3c"
PRODUCE = ["#8a4a30", "#6a7a3a", "#9a7a30", "#7a3a4a", "#8a5a3a", "#5a6a4a"]
# open-air stalls on the pedestrian pavement beside the halls: the boulevard runs
# SW -> NE at 40 deg through (2661.7, 2905.7); each row is a list of stall centres
# in metres along (u) and across (v) the axis, +1 = awning slopes to the NW side
# of the row, -1 = to the SE. Verified clear of walls, trees and the canopy feet.
STALL_ROWS = ()
STALL_ANG = 40.0                      # the boulevard runs SW -> NE
STALL_U0, STALL_V0 = 2661.7, 2905.7   # axis origin
AWNING = (("#c9b98e", "#b3a37c"), ("#b0563e", "#94462f"), ("#5a6a4a", "#48563c"),
          ("#7a8a92", "#61707a"), ("#a8874a", "#8c6f3c"))

# ---- church park flowerbeds (centre x, y, radius); skipped if they hit a path ----
BEDS = ((2688.0, 2874.0, 1.8), (2700.0, 2868.0, 1.8), (2724.0, 2874.0, 1.8),
        (2742.0, 2898.0, 1.8))
BED_SHRUB = ("#4f6b3d", "#5a7444", "#46603a")
BED_FLOWER = ("#a04a5a", "#c08a30", "#8a4a6a", "#b0562e")

# ---- school flagpole (school yard, south of the building) ----
FLAG = (2700.0, 2812.0)

# ---- furniture the map data does not carry: name, x, y, rotation deg ----
_PLACEMENTS = (
    # church park: benches towards the church, bins by the paths
    ("furniture/bench_iron", 2743.5, 2889.5, 200),
    ("furniture/bench", 2720.5, 2876.5, 90),
    ("furniture/bench", 2699.5, 2894.5, 10),
    ("furniture/bench_iron", 2689.5, 2889.5, 35),
    ("furniture/bench", 2670.5, 2860.5, 55),
    ("furniture/bin_steel", 2745.5, 2892.0, 0),
    ("furniture/bin_steel", 2701.0, 2893.0, 0),
    # small park by the Georgi Kirkov memorial (2629, 2828)
    ("furniture/bench", 2626.0, 2831.0, 315),
    ("furniture/bench", 2632.0, 2824.5, 135),
    ("furniture/bin_steel", 2627.5, 2826.5, 0),
    # school frontage and yard
    ("furniture/bike_rack", 2684.5, 2856.0, 0),
    ("furniture/bike_rack", 2687.0, 2855.6, 0),
    ("furniture/bench", 2695.0, 2856.0, 90),
    ("furniture/bin_steel", 2692.5, 2855.0, 0),
    ("furniture/bench", 2686.0, 2818.0, 90),
    ("furniture/bench", 2706.0, 2820.0, 90),
    # market boulevard: benches and bins by the halls and the drinking fountain
    ("furniture/bench_iron", 2733.0, 2966.0, 40),
    ("furniture/bench_iron", 2739.0, 2966.5, 220),
    ("furniture/bench_iron", 2756.5, 2957.5, 130),
    ("furniture/bin_steel", 2734.5, 2964.5, 0),
    ("furniture/bin_steel", 2754.5, 2959.5, 0),
    ("furniture/bike_rack", 2756.0, 2960.5, 40),
    ("furniture/info_board", 2758.5, 2956.0, 310),
)

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "bare": 0.06, "industrial": 0.06}


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _stall(m, x, y, zb, ang, r, face):
    """One market stall: four posts, a table with crates of produce and a sloped
    canvas awning with a valance, sloping to the aisle side (face = +-1)."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))

    def P(du, dv, z):
        return (x + du * ca - dv * sa, y + du * sa + dv * ca, zb + z)

    for du in (-1.02, 1.02):                             # corner posts
        for dv in (-.92, .92):
            m.box("wood", P(du, dv, 1.12), (.07, .07, 2.24), ang, WOOD_D)
    m.box("wood", P(0, 0, TABLE_TOP - .03), (TABLE_L, TABLE_W, .06), ang, WOOD)
    for du in (-.82, .82):                               # table ends
        m.box("wood", P(du, 0, (TABLE_TOP - .06) / 2), (.08, TABLE_W - .18, TABLE_TOP - .06), ang, WOOD_D)
    col, col2 = r.choice(AWNING)
    a, b = P(-1.14, -face * .98, 2.36), P(1.14, -face * .98, 2.36)
    c, d = P(1.14, face * 1.06, 2.06), P(-1.14, face * 1.06, 2.06)
    m.quad("fabric", a, b, c, d, col); m.quad("fabric", d, c, b, a, col)
    e, f, g, h = d, c, P(1.14, face * 1.06, 1.82), P(-1.14, face * 1.06, 1.82)
    m.quad("fabric", e, f, g, h, col2); m.quad("fabric", h, g, f, e, col2)
    for _ in range(r.randint(2, 4)):                     # crates of produce on the table
        du, dv = r.uniform(-TABLE_L / 2 + .42, TABLE_L / 2 - .42), r.uniform(-.10, .10)
        cx, cy = x + du * ca - dv * sa, y + du * sa + dv * ca
        q = ang + r.uniform(-8, 8)
        m.box("wood", (cx, cy, zb + TABLE_TOP + .14), (.42, .42, .28), q, CRATE)
        m.box("flat", (cx, cy, zb + TABLE_TOP + .30), (.36, .36, .05), q, r.choice(PRODUCE))
    if r.random() < .35:                                 # spare crates on the ground
        du, dv = r.uniform(-.8, .8), -face * 1.0
        cx, cy = x + du * ca - dv * sa, y + du * sa + dv * ca
        m.box("wood", (cx, cy, zb + .15), (.42, .42, .30), ang, CRATE)
        if r.random() < .5:
            m.box("wood", (cx, cy, zb + .45), (.42, .42, .30), ang + 6, WOOD_D)


def _market(cell, m, lod):
    """The open-air market on бул. Стефан Стамболов.

    The three "roof" buildings are canopies on posts: they get a concrete floor
    (flat, under 20 cm, so nothing is "in the way"). The checker keeps geometry
    out of building footprints, so the stalls themselves stand on the open
    pavement beside the halls, in two rows parallel to the boulevard with an
    aisle between them."""
    for cid in CANOPIES:
        poly = Polygon(_ccw(D.by_id[cid].ring))
        if lod >= 2: continue
        m.drape("concrete" if lod >= 1 else "paving_slab", poly, FLOOR_DZ, 4.0 if lod >= 1 else 2.0,
                "#a9a49a" if lod >= 1 else "#b1aa9e")
    if lod >= 1: return
    sf = surfaces(cell)
    pav, pv = sf.get("path_paved"), sf.get("pavement")
    if pav is None: return
    ca, sa = math.cos(math.radians(STALL_ANG)), math.sin(math.radians(STALL_ANG))
    walls = [b.poly() for b in D.in_cell("buildings", cell)]
    keep = [Point(p["x"], p["y"]) for p in D.points.get("tree", ()) if p["cell"] == cell] + \
           [Point(p["x"], p["y"]) for p in D.points.get("light_pole", ()) if p["cell"] == cell] + \
           [Point(p["x"], p["y"]) for p in D.points.get("drinking_water", ()) if p["cell"] == cell]
    keep += [Point(px, py) for _n, px, py, _r in _PLACEMENTS]
    r = rng("market", "stalls")
    for v, face, us in STALL_ROWS:
        for u in us:
            x = STALL_U0 + u * ca - v * sa; y = STALL_V0 + u * sa + v * ca
            corners = [(x + du * ca - dv * sa, y + du * sa + dv * ca)
                       for du in (-1.14, 1.14) for dv in (-.98, 1.06)]
            if not all((pav.covers(Point(*p)) or (pv is not None and pv.covers(Point(*p)))) for p in corners):
                continue
            pt = Point(x, y)
            if any(w.buffer(-.3).covers(pt) or w.distance(pt) < .7 for w in walls): continue
            if any(k.distance(pt) < 1.5 for k in keep): continue
            _stall(m, x, y, ground(x, y) + PAVE_DZ, STALL_ANG + r.uniform(-2, 2), r, face)


def _flowerbeds(cell, m):
    sf = surfaces(cell)
    bad = [sf[k] for k in ("building", "cut", "carriageway", "tram_bed", "path_paved",
                           "pavement", "water", "parking", "path_unpaved") if sf.get(k) is not None]
    trees = [Point(p["x"], p["y"]).buffer(.8) for p in D.points.get("tree", ()) if p["cell"] == cell]
    for i, (x, y, rr) in enumerate(BEDS):
        c = Point(x, y).buffer(rr)
        if any(g is not None and g.intersects(c) for g in bad): continue
        if any(t.intersects(c) for t in trees): continue
        zb = ground(x, y) + .10
        m.drape("soil", c, .10, 1.5, "#6b5138")
        r = rng("bed", i)
        for k in range(11):                              # clipped shrub ring
            a = 2 * math.pi * k / 11 + r.uniform(-.12, .12)
            sx, sy = x + (rr - .35) * math.cos(a), y + (rr - .35) * math.sin(a)
            m.box("flat", (sx, sy, zb + .22), (.62, .55, .50), math.degrees(a), r.choice(BED_SHRUB))
        for _ in range(5):                               # flowers inside
            a, d = r.uniform(0, 2 * math.pi), r.uniform(0, rr * .55)
            m.box("flat", (x + d * math.cos(a), y + d * math.sin(a), zb + .16),
                  (.24, .24, .22), r.uniform(0, 90), r.choice(BED_FLOWER))


def _flagpole(m):
    x, y = FLAG
    zb = ground(x, y)
    m.box("concrete", (x, y, zb + .15), (.6, .6, .30), 0, "#a5a199")
    m.tube("metal", [(x, y, zb), (x, y, zb + 9.0)], .07, 8, "#b9bcbe")
    for col, zz in (("#e9e7df", 8.55), ("#3c6e46", 8.22), ("#a63d32", 7.89)):
        m.box("fabric", (x + .85, y, zb + zz), (1.6, .03, .33), 0, col)


def build(cell, m, lod):
    return
    _market(cell, m, lod)
    if lod == 0:
        _flowerbeds(cell, m)
        _flagpole(m)


# ===============================================================================
#  placement
# ===============================================================================
class _Site:
    """surface lookup for one cell (same rules as gen/props/furniture.py)"""
    def __init__(s, cell):
        s.sf = surfaces(cell)

    def cls(s, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = s.sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in s.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None

    def z(s, x, y):
        return float(ground(x, y)) + _DZ.get(s.cls(x, y), 0.0)


def place(cell):
    S = _Site(cell)
    for name, x, y, rot in _PLACEMENTS:
        if S.cls(x, y) in _BLOCK: continue
        if R.in_lane(x, y, .25):
            q = R.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4: continue
            x, y = q
        sc = rng(x, y, "cellprop").uniform(.95, 1.05)
        yield name, x, y, S.z(x, y), rot, sc