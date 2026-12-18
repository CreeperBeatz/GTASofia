"""c25_27 - the rugby stadium corner: pitch edge, two sports halls, the Ratola
Service workshop block and the gravel yard by бул. История Славянобългарска.

Place details the generic modules leave empty:
  - a players' dugout and a small scoreboard on the pitch's east touchline,
  - benches and bins along the path between the pitch and the shops,
  - bins, bollards and a bike rack at the workshop frontage.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, Mesh, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "wood": .06, "yard": .06, "bare": .0, "pitch": .06, "parking": .0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_OK = ("grass", "yard", "bare", "path_paved", "pavement", "path_unpaved", "pitch")
CELL = (3200.0, 3800.0, 3400.0, 4000.0)

POST = "#45484b"
ROOF = "#8f9498"
WOOD = "#8a6e4f"


class _S:
    def __init__(self, cell):
        self.sf = surfaces(cell)
        for g in self.sf.values():
            if g is not None: shapely.prepare(g)
        self.trees = [(p["x"], p["y"]) for p in D.points.get("tree", ()) if p.get("cell") == cell]

    def cls(self, x, y):
        p = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and g.covers(p): return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and g.covers(p): return k
        return None

    def z(self, x, y, c=None):
        return float(ground(x, y)) + _DZ.get(c or self.cls(x, y), .06)

    def free(self, x, y, tree_gap=1.2):
        if not (CELL[0] < x < CELL[2] and CELL[1] < y < CELL[3]): return False
        if self.cls(x, y) not in _OK or R.in_lane(x, y, .35): return False
        for tx, ty in self.trees:
            if (tx - x) ** 2 + (ty - y) ** 2 < tree_gap * tree_gap: return False
        return True


def _dugout():
    """5 m long, 1.8 m deep shelter, open to local -y; origin at floor centre.
    Four corner posts carry a light canopy; half-height side panels only at the
    back half, wooden bench against the back wall - reads as a dugout from any
    side, never as a closed slab."""
    o = Mesh()
    hl, hd = 2.5, .9                      # half length / half depth
    HB, HF = 2.1, 1.85                    # back / front roof height
    PANEL = "#989da0"                     # sun-faded light grey panels
    EDGE = "#5a5e62"
    # corner posts
    for u, v in ((-hl, hd), (hl, hd), (hl, -hd), (-hl, -hd)):
        o.quad("metal_dark", (u - .05, v - .05, 0), (u + .05, v - .05, 0),
               (u + .05, v - .05, HB), (u - .05, v - .05, HB), EDGE)
        o.quad("metal_dark", (u - .05, v + .05, 0), (u + .05, v + .05, 0),
               (u + .05, v + .05, HB), (u - .05, v + .05, HB), EDGE)
        o.quad("metal_dark", (u + .05, v - .05, 0), (u + .05, v + .05, 0),
               (u + .05, v + .05, HB), (u + .05, v - .05, HB), EDGE)
        o.quad("metal_dark", (u - .05, v + .05, 0), (u - .05, v - .05, 0),
               (u - .05, v - .05, HB), (u - .05, v + .05, HB), EDGE)
    # back wall (full height), inner face towards the open front
    o.quad("metal", (-hl, hd, 0), (hl, hd, 0), (hl, hd, HB), (-hl, hd, HB), PANEL)
    # side panels: only the back half (from v=hd back to v=0), sloping with roof
    o.quad("metal", (hl, hd, 0), (hl, 0, 0), (hl, 0, HF + .12), (hl, hd, HB), PANEL)
    o.quad("metal", (-hl, 0, 0), (-hl, hd, 0), (-hl, hd, HB), (-hl, 0, HF + .12), PANEL)
    # canopy: slopes down towards the open front, small overhang all round
    o.quad("metal", (-hl - .25, -hd - .3, HF), (hl + .25, -hd - .3, HF),
           (hl + .25, hd + .15, HB + .08), (-hl - .25, hd + .15, HB + .08), "#a9aeb1")
    # fascia board on the front edge + thin edge beams under the canopy
    o.quad("metal_dark", (-hl - .25, -hd - .3, HF), (hl + .25, -hd - .3, HF),
           (hl + .25, -hd - .3, HF - .12), (-hl - .25, -hd - .3, HF - .12), EDGE)
    o.quad("metal_dark", (hl + .25, -hd - .3, HF), (hl + .25, hd + .15, HB + .08),
           (hl + .25, hd + .15, HB - .04), (hl + .25, -hd - .3, HF - .12), EDGE)
    o.quad("metal_dark", (-hl - .25, hd + .15, HB + .08), (-hl - .25, -hd - .3, HF),
           (-hl - .25, -hd - .3, HF - .12), (-hl - .25, hd + .15, HB - .04), EDGE)
    # wooden bench against the back wall + its two legs
    o.quad("wood", (-2.3, .3, .45), (2.3, .3, .45), (2.3, .78, .45), (-2.3, .78, .45), WOOD)
    o.quad("wood", (-2.3, .3, .06), (2.3, .3, .06), (2.3, .3, .45), (-2.3, .3, .45), "#7d6247")
    o.quad("wood", (-2.3, .78, .45), (-2.3, .78, .06), (-2.3, .78, .06), (-2.3, .78, .45), "#7d6247")
    for u in (-1.8, 0, 1.8):
        o.quad("metal_dark", (u - .04, .66, 0), (u + .04, .66, 0), (u + .04, .66, .45), (u - .04, .66, .45), "#3f4245")
    return o


def _scoreboard():
    """3 x 1.3 board on two posts, visible face towards local -y."""
    o = Mesh()
    z0, z1 = 2.0, 3.3
    for u in (-1.1, 1.1):
        o.tube("metal_dark", [(u, 0, 0), (u, 0, z0 + .1)], .06, 6, "#4a4d50")
    o.quad("flat", (-1.5, 0, z0), (1.5, 0, z0), (1.5, 0, z1), (-1.5, 0, z1), "#e4e2d8")
    o.quad("metal_dark", (-1.5, .03, z0 - .06), (1.5, .03, z0 - .06), (1.5, .03, z1 + .06), (-1.5, .03, z1 + .06), "#4a4d50")
    o.quad("flat", (-1.35, -.02, z0 + .15), (1.35, -.02, z0 + .15), (1.35, -.02, z1 - .15), (-1.35, -.02, z1 - .15), "#dcdad0")
    for k in range(4):                       # abstract score rows, no letters
        o.quad("flat", (-1.2 + k * .62, -.03, z0 + .3), (-.78 + k * .62, -.03, z0 + .3),
               (-.78 + k * .62, -.03, z0 + .72), (-1.2 + k * .62, -.03, z0 + .72), "#5a5e63")
    return o


def build(cell, m, lod):
    if lod > 2: return
    S = _S(cell)
    # ---- dugout on the east touchline of the pitch, open to the field (west)
    p0, p1 = (3294.22, 3926.16), (3291.05, 3906.52)              # touchline, N -> S
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy); s = (dx / L, dy / L); n = (-s[1], s[0])       # n points east, off the pitch
    t = .52
    cx, cy = p0[0] + s[0] * L * t + n[0] * 1.25, p0[1] + s[1] * L * t + n[1] * 1.25
    zb = float(ground(cx, cy)) - .04
    rot = math.degrees(math.atan2(s[1], s[0]))                 # local +x along the touchline
    if lod <= 1:
        m.add(_dugout(), pos=(cx, cy, zb), rot=rot)
    else:
        m.box("flat", (cx, cy, zb + 1.02), (5.2, 2, 2.04), rot, "#8f9497")
    # ---- scoreboard at the pitch's north-east corner, looking over the field
    sx, sy = 3288.5, 3940.6
    if S.cls(sx, sy) not in _BLOCK:
        m.add(_scoreboard(), pos=(sx, sy, float(ground(sx, sy)) + .02), rot=-74)


def place(cell):
    S = _S(cell)
    r = rng(cell, "kit")
    out = []

    def put(name, x, y, rot, sc=1.0):
        if not S.free(x, y): return
        out.append(("furniture/" + name, x, y, S.z(x, y), rot + r.uniform(-5, 5), round(sc * r.uniform(.95, 1.05), 3)))

    # benches on the pitch touchline, facing the field (west)
    put("bench_iron", 3292.9, 3922.5, 184)
    put("bench_iron", 3290.9, 3910.5, 178)
    put("bin_steel", 3293.6, 3917.0, 0)
    # path between pitch and shops: a bench and a bin where the path bends
    put("bench", 3296.5, 3898.0, 350)
    put("bin_steel", 3297.6, 3893.5, 0)
    # between the two sports halls
    put("bin_stone", 3283.0, 3963.0, 0)
    # workshop frontage (edge 3 of w166926467, POI "Ratola Service" at 27 m along):
    # facade from (3384.63,3819.45) to (3343.25,3861.52), outward normal (.713,.701)
    fx, fy, nx, ny = 3384.63, 3819.45, .713, .701
    tx, ty = -nx, -ny                                            # along the facade
    for u in (8, 14, 20, 33, 40):
        put("bollard", fx + tx * u + nx * 1.0, fy + ty * u + ny * 1.0, 0)
    put("bike_rack", fx + tx * 27 + nx * 1.7, fy + ty * 27 + ny * 1.7, 215)
    put("bin_steel", fx + tx * 30 + nx * 1.3, fy + ty * 30 + ny * 1.3, 0)
    put("bin_stone", fx + tx * 46 + nx * 1.3, fy + ty * 46 + ny * 1.3, 0)
    # gravel yard by the road, under the trees
    put("bench", 3350.0, 3872.0, 120)
    put("bin_steel", 3352.5, 3875.0, 0)
    return out