"""c34_-6: the concrete skate park at the Studentski grad campus, its little shed and
the fitness corner on the east footway.

The mapped pitch (leisure=pitch, sport=skateboard, concrete) comes out of the shared
areas module as a painted blue court, which reads as a swimming pool. Here it is
re-draped as bare worn concrete, given a couple of ledges, banks and a grind bar so
it reads as a skate park, desire lines are cut through the grass where people really
walk (footway to pitch, footway to the shed side), and spectators get benches and a
bin at the east edge. The fitness station keeps its own equipment from props/furniture.
"""
import math
from shapely.geometry import Polygon, LineString
from ks import D, ground, rng, cell_box

# ---- heights above the terrain (the pitch drape of the areas module sits at .02,
# ---- grass at .06, pavement at .13; keep >= 2 cm between surfaces)
CONC_DZ = .09          # bare skate slab over the mapped pitch
WORN_DZ = .095         # worn patches on the slab
LINE_DZ = .097         # the riding line, a shade above the worn patches
DESI_DZ = .09          # desire lines over grass
CONC = "#9a958c"           # sun-faded concrete, the whole slab
CONC_RIM = "#8f8b84"       # the cast edge around the slab, hides the court's blue seam
CONC_WORN = "#77736c"      # patches everybody skates over
CONC_LINE = "#716d66"      # the polished riding line
JOINT = "#67635c"          # saw-cut expansion joints, 3 cm above the slab
JOINT_W = .05
SINK = .15               # sink ramp bases so the terrain step never shows

# ---- the skate park's own obstacles, inside the pitch, clear of the shed
LEDGES = ((5062.0, -2764.0, -12, 7.0, .6, .55),
          (5064.0, -2771.0, -12, 5.0, .5, .45))
BANKS = ((5055.0, -2778.0, 30, 3.2, 3.6, .85),
         (5069.0, -2783.0, -40, 2.6, 2.4, .70))
BAR = (5058.0, -2788.0, 15, 3.0, .5)          # x, y, ang, length, height

# ---- desire lines across the grass: footway -> pitch east edge, and the
# ---- diagonal footway -> pitch north-east corner
DESIRES = (
    (((5080.3, -2791.0), (5079.6, -2770.0), (5080.6, -2748.0), (5082.0, -2736.0)), .8),
    (((5058.0, -2700.0), (5066.0, -2716.0), (5074.0, -2730.0), (5077.0, -2740.0)), .75),
)

# ---- spectators at the east edge: benches and a bin on the grass strip
SEATS = ((5079.9, -2756.0, 180.0),
         (5079.7, -2770.0, 180.0))
BIN = (5079.8, -2763.0)
BOARD = (5086.2, -2717.5, 180.0)      # rules board where the footway turns south


def _area(cell, kind):
    for a in D.in_cell("areas", cell):
        if a["kind"] == kind:
            return Polygon(a["ring"], a.get("holes") or ())
    return None


def _frame(x, y, ang):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return lambda u, v, z: (x + u * ca - v * sa, y + u * sa + v * ca, z)


def _blob(cx, cy, rad, r, n=10, wob=.4):
    """An irregular worn patch, never a perfect circle."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = rad * (1 + r.uniform(-wob, wob))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return Polygon(pts)


def _mbr(poly):
    """Origin corner + angle of the long side of the min rotated rectangle."""
    co = list(poly.minimum_rotated_rectangle.exterior.coords)
    best, L = 0, -1.0
    for i in range(4):
        d = math.dist(co[i], co[i + 1])
        if d > L:
            best, L = i, d
    dx, dy = co[best + 1][0] - co[best][0], co[best + 1][1] - co[best][1]
    return co[best], math.atan2(dy, dx)


def _ledge(m, x, y, ang, L, w, h, r):
    """A grind ledge: low concrete box, top edge a shade darker."""
    zg = ground(x, y)
    m.box("concrete", (x, y, zg + h / 2 - .05), (L, w, h), ang, "#8e8a82")
    P = _frame(x, y, ang)
    top = zg + h - .05 + .005
    m.quad("concrete", P(-L / 2, -w / 2, top), P(L / 2, -w / 2, top),
           P(L / 2, w / 2, top), P(-L / 2, w / 2, top), r.choice(["#97938b", "#8f8b84"]))


def _bank(m, x, y, ang, w, L, h, color):
    """A bank ramp: high side h at local u=0 sloping down to 0 at u=L."""
    zg = ground(x, y) - SINK
    P = _frame(x, y, ang)
    a, b, c, d = P(0, -w / 2, zg), P(L, -w / 2, zg), P(L, w / 2, zg), P(0, w / 2, zg)
    e, f = P(0, -w / 2, zg + h + SINK), P(0, w / 2, zg + h + SINK)
    m.quad("concrete", b, c, f, e, color)     # the slope, riders come up it
    m.quad("concrete", e, f, d, a, color)     # back face
    m.tri("concrete", [a, b, e], color=color)
    m.tri("concrete", [d, c, f], color=color)


def _bar(m, x, y, ang, L, h):
    """A flat grind bar: two posts and a steel rail."""
    zg = ground(x, y)
    P = _frame(x, y, ang)
    p1, p2 = P(-L / 2, 0, zg - .05), P(L / 2, 0, zg - .05)
    for p in (p1, p2):
        m.tube("metal_dark", [(p[0], p[1], zg - .05), (p[0], p[1], zg + h)], .05, 6, "#5d5347")
    m.tube("metal", [(p1[0], p1[1], zg + h), (p2[0], p2[1], zg + h)], .04, 8, "#8f9294")


def build(cell, m, lod):
    r = rng(cell, "skate")
    pitch = _area(cell, "leisure=pitch")
    if pitch is None:
        return
    pitch = pitch.intersection(cell_box(cell))
    if pitch.is_empty:
        return
    m.drape("concrete", pitch, CONC_DZ, (2, 4, 12)[min(lod, 2)], CONC)
    # the areas module tints the pitch blue and its edge peeks out as a teal line;
    # a low concrete rim over the seam fixes that and reads as the park's edging.
    # Only at lod0: the rim's cost is wasted where the seam is a sub-pixel line.
    if lod == 0:
        rim = pitch.buffer(.25).difference(pitch)
        if not rim.is_empty:
            m.drape("concrete", rim, CONC_DZ, 2, CONC_RIM)
    if lod >= 2:
        return
    # worn patches: the slab is never one flat colour
    cx, cy = pitch.centroid.x, pitch.centroid.y
    for dx, dy, rad in ((-8, -6, 4.0), (6, 3, 3.0), (-2, 10, 2.6), (9, -12, 3.6)):
        p = _blob(cx + dx, cy + dy, rad, r).intersection(pitch)
        if p.area > 8:
            m.drape("concrete", p, WORN_DZ, 3, CONC_WORN)
    # the riding line: darker polished strip through the obstacles
    line = LineString([(5070, -2748), (5064, -2762), (5060, -2772),
                       (5056, -2782), (5062, -2790)]).buffer(.8, cap_style=1, join_style=2).intersection(pitch)
    if not line.is_empty:
        m.drape("concrete", line, LINE_DZ, 3, CONC_LINE)
    # saw-cut expansion joints, ~8 m apart both ways, in the pitch's own frame
    (ox, oy), ang = _mbr(pitch)
    ca, sa = math.cos(ang), math.sin(ang)
    ux, uy, vx, vy = ca, sa, -sa, ca
    P = lambda s, t: (ox + ux * s + vx * t, oy + uy * s + vy * t)
    ss, ts = [], []
    for q in pitch.exterior.coords:
        qx, qy = q[0] - ox, q[1] - oy
        ss.append(qx * ux + qy * uy)
        ts.append(qx * vx + qy * vy)
    s0, s1, t0, t1 = min(ss), max(ss), min(ts), max(ts)
    for s in [s0 + 8 * k for k in range(1, 20) if s0 + 8 * k < s1 - 2]:
        g = LineString([P(s, t0 - 1), P(s, t1 + 1)]).buffer(JOINT_W, cap_style=1).intersection(pitch)
        if not g.is_empty:
            m.drape("concrete", g, CONC_DZ + .03, 2, JOINT)
    for t in [t0 + 8 * k for k in range(1, 20) if t0 + 8 * k < t1 - 2]:
        g = LineString([P(s0 - 1, t), P(s1 + 1, t)]).buffer(JOINT_W, cap_style=1).intersection(pitch)
        if not g.is_empty:
            m.drape("concrete", g, CONC_DZ + .03, 2, JOINT)
    if lod == 1:
        return
    for x, y, ang, L, w, h in LEDGES:
        _ledge(m, x, y, ang, L, w, h, r)
    for x, y, ang, w, L, h in BANKS:
        _bank(m, x, y, ang, w, L, h, r.choice(["#918d86", "#8a867f"]))
    _bar(m, *BAR)
    # desire lines over the grass, kept off the slab and off the pavements
    for pts, w in DESIRES:
        g = LineString(pts).buffer(w, cap_style=1, join_style=2).difference(pitch.buffer(.5))
        if g.is_empty:
            continue
        m.drape("gravel", g, DESI_DZ, 3, "#b8b0a3")


def place(cell):
    for x, y, rot in SEATS:
        yield "furniture/bench_iron", x, y, ground(x, y) + .06, rot, 1.0
    x, y = BIN
    yield "furniture/bin_steel", x, y, ground(x, y) + .06, 40.0, 1.0
    x, y, rot = BOARD
    yield "furniture/info_board", x, y, ground(x, y) + .06, rot, 1.0