"""Cell c49_-5 (Mladost 1 south-east): street life around the three buildings.

The map data gives a restaurant on the service road, a villa with a yard and an
industrial hall; none of them has street furniture, a yard fence, the three
billboards or a bench on the hillside path.  This file adds exactly those,
built from the building outlines so nothing moves when the data changes.
"""
import math
import numpy as np
import shapely
from ks import D, ground, rng

# ---- sizes (metres)
FENCE_H = 1.55          # wire fence height
POST_STEP = 2.6         # fence post spacing
GATE_W = 2.6            # yard gate opening
WIRE_R = .012
POST_R = .08            # billboard post radius
TABLE_OFF = 1.25        # terrace furniture distance from the wall (lane starts at 1.8)
PLANTER = (.6, .6, .55)
APRON0 = 6.8            # warehouse gravel apron widths (lane starts at 7.5 / 5.5)
APRON1 = 4.8
BB_H = 2.3              # billboard panel bottom above ground
BB_T = .14              # panel thickness

METAL = "#6d6f72"
METAL_D = "#55575a"
CONC = "#b3afa4"
WOOD = "#8a7a62"
WOOD_D = "#6f6159"
RUST = "#7a4a3a"
SOIL = "#5a4a3a"


def _g(x, y):
    return float(ground(x, y))


def _edge(b, i):
    """p, unit direction, outward unit normal, length of outline edge i."""
    R = b["ring"]
    p = np.asarray(R[i], float)
    q = np.asarray(R[(i + 1) % len(R)], float)
    d = q - p
    L = float(np.hypot(*d))
    d = d / L
    return p, d, np.array([d[1], -d[0]]), L


def _pt(p, d, n, u, off):
    return p + d * u + n * off


def _isect(p1, d1, p2, d2):
    A = np.column_stack([d1, -d2])
    t = np.linalg.solve(A, p2 - p1)
    return p1 + d1 * t[0]


def _deg(v):
    return math.degrees(math.atan2(v[1], v[0]))


# ------------------------------------------------------------------ fence
def _fence(m, a, b):
    """Wire fence on a straight run a->b (2D): concrete posts, 3 wire runs, uprights."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    L = float(np.hypot(*(b - a)))
    d = (b - a) / L
    n_post = max(1, round(L / POST_STEP))
    for u in np.linspace(0, L, n_post + 1):
        x, y = a + d * u
        z = _g(x, y)
        m.box("concrete", (x, y, z + .85), (.09, .09, 1.75), color=CONC)
    for h in (.4, .9, 1.4):
        pts = [(x, y, _g(x, y) + h) for x, y in (a + d * u for u in np.linspace(0, L, n_post + 1))]
        m.tube("metal_dark", pts, WIRE_R, 4, METAL_D, caps=False)
    for u in np.arange(POST_STEP / 2, L, 1.3):          # uprights between posts
        x, y = a + d * u
        z = _g(x, y)
        m.tube("metal_dark", [(x, y, z + .15), (x, y, z + FENCE_H)], WIRE_R, 4, METAL_D)


def _gate_leaf(m, hinge, ang, w, h, z0):
    """One gate leaf: frame tubes and a diagonal, swung by ang degrees around the hinge."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    d = np.array([ca, sa])
    tip = np.asarray(hinge, float) + d * w
    for zz, rr in ((z0 + .05, .02), (z0 + h, .02), (z0 + h / 2, .016)):
        m.tube("metal", [(hinge[0], hinge[1], zz), (tip[0], tip[1], zz)], rr, 4, METAL)
    for p in (hinge, tip):
        m.tube("metal", [(p[0], p[1], z0), (p[0], p[1], z0 + h)], .02, 4, METAL)
    m.tube("metal", [(hinge[0], hinge[1], z0 + .05), (tip[0], tip[1], z0 + h)], .014, 4, METAL)


# ------------------------------------------------------------------ billboards
def _billboard(m, x, y, face, w, h, pal):
    """Panel on two posts; face = degrees the poster looks at (towards the road)."""
    g = _g(x, y)
    a = math.radians(face + 90)                       # panel long axis
    d = np.array([math.cos(a), math.sin(a)])
    nrm = np.array([-d[1], d[0]])
    if np.dot(nrm, [math.cos(math.radians(face)), math.sin(math.radians(face))]) < 0:
        nrm = -nrm
    zb, zt = g + BB_H, g + BB_H + h
    for s in (-1, 1):
        p = np.array([x, y]) + d * s * w * .3
        m.tube("metal", [(p[0], p[1], _g(p[0], p[1]) - .1), (p[0], p[1], zt - .25)], POST_R, 6, METAL)
    m.box("metal_dark", (x, y, (zb + zt) / 2), (w, BB_T, h), rot=math.degrees(a), color="#8e9094")
    f = np.array([x, y]) + nrm * (BB_T / 2 + .02)     # poster just in front of the panel
    def P3(u, v, out=0.0):
        return (f[0] + d[0] * u + nrm[0] * out, f[1] + d[1] * u + nrm[1] * out, v)
    def quad(u0, u1, v0, v1, col, out=0.0):
        m.quad("flat", P3(u0, v0, out), P3(u1, v0, out), P3(u1, v1, out), P3(u0, v1, out), col)
    quad(-w / 2 + .06, w / 2 - .06, zb + .06, zt - .06, pal[0])
    quad(-w / 2 + .12, -.05, zb + .25, zt - .2, pal[1], .03)   # colour blocks 3 cm proud, no flicker
    quad(.05, w / 2 - .12, zb + h * .45, zt - .15, pal[2], .03)


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod == 2:
        return
    r = rng(cell, "c49_-5")
    rest = D.by_id["w724502916"]
    house = D.by_id["m2814617571"]
    wh = D.by_id["w166110117"]

    if lod == 1:
        _billboards(m, r)
        _aprons(m, wh)
        return

    _terrace(m, rest)
    _yard(m, house, r)
    _aprons(m, wh)
    _hall_clutter(m, wh)
    _billboards(m, r)
    _hillside(m, r)


def _terrace(m, b):
    """Chairs for the cafe table, planters with shrubs at both ends."""
    p, d, n, L = _edge(b, 0)
    u_t = .5 + (L - 1.0) / 2                          # the module puts one table here
    for s in (-1, 1):
        c = _pt(p, d, n, u_t + s * .8, TABLE_OFF)
        z = _g(c[0], c[1])
        m.box("plastic", (c[0], c[1], z + .24), (.42, .42, .46), rot=_deg(d), color="#c9c5ba")
        bk = c + d * s * .21
        m.box("plastic", (bk[0], bk[1], z + .62), (.05, .42, .38), rot=_deg(d), color="#c9c5ba")
    for u in (1.3, L - 1.3):
        c = _pt(p, d, n, u, 1.05)
        z = _g(c[0], c[1])
        w, dd, h = PLANTER
        m.box("concrete", (c[0], c[1], z + h / 2), (w, dd, h), rot=_deg(n), color=CONC)
        m.box("soil", (c[0], c[1], z + h + .01), (w - .1, dd - .1, .06), color=SOIL)


def _yard(m, b, r):
    """Wire fence with a gate on the street side; garden: shed, beds, clothes line, path."""
    offs = {0: 3.5, 1: 3.5, 2: 3.0, 3: 2.6}
    E = [_edge(b, i) for i in range(4)]
    C = [_isect(E[i][0] + E[i][2] * offs[i], E[i][1],
                E[(i + 1) % 4][0] + E[(i + 1) % 4][2] * offs[(i + 1) % 4], E[(i + 1) % 4][1])
         for i in range(4)]
    # street side (edge 3): fence with a gate gap in the middle
    p3, d3, n3, L3 = E[3]
    gc = _pt(p3, d3, n3, L3 / 2, offs[3])
    a, bb = np.asarray(C[2]), np.asarray(C[3])          # the street-side run
    run = bb - a
    Lrun = float(np.hypot(*run))
    urun = run / Lrun
    ug = float(np.dot(np.asarray(gc) - a, urun))
    g0, g1 = ug - GATE_W / 2, ug + GATE_W / 2
    th = _deg(urun)
    _fence(m, a, a + urun * g0)
    _fence(m, a + urun * g1, bb)
    z0 = _g(gc[0], gc[1])
    _gate_leaf(m, tuple(a + urun * g0), th, GATE_W / 2 - .03, 1.45, z0 + .05)
    _gate_leaf(m, tuple(a + urun * g1), th + 180 - 30, GATE_W / 2 - .03, 1.45, z0 + .05)
    for i in (3, 0, 1):
        _fence(m, C[i], C[(i + 1) % 4])
    # gravel path gate -> front door
    q0 = _pt(p3, d3, n3, L3 / 2 - .8, .3)
    q1 = _pt(p3, d3, n3, L3 / 2 + .8, .3)
    path = shapely.Polygon([tuple(a + urun * g0), tuple(a + urun * g1), tuple(q1), tuple(q0)])
    m.drape("gravel", path, .03, 1.0)
    # shed on the back (NE) strip
    p0e, d0e, n0e, L0e = E[0]
    s = _pt(p0e, d0e, n0e, 2.2, 2.0)
    rot = _deg(d0e)
    z = _g(s[0], s[1])
    m.box("wood", (s[0], s[1], z + 1.0), (2.0, 1.5, 2.0), rot=rot, color=WOOD)
    m.box("roof_metal", (s[0], s[1], z + 2.06), (2.2, 1.7, .12), rot=rot, color="#7d8083")
    f = s + n0e * .78                                # door leaf on the shed front
    m.quad("door", (f[0] - d0e[0] * .45, f[1] - d0e[1] * .45, z + .05), (f[0] + d0e[0] * .45, f[1] + d0e[1] * .45, z + .05),
           (f[0] + d0e[0] * .45, f[1] + d0e[1] * .45, z + 1.85), (f[0] - d0e[0] * .45, f[1] - d0e[1] * .45, z + 1.85))
    # raised beds on the NW (e1) strip
    p1e, d1e, n1e, L1e = E[1]
    for u in (5.5, 8.0):
        c = _pt(p1e, d1e, n1e, u, 2.2)
        z = _g(c[0], c[1])
        rot = _deg(d1e)
        m.box("wood", (c[0], c[1], z + .18), (1.9, .8, .36), rot=rot, color=WOOD_D)
        m.box("soil", (c[0], c[1], z + .37), (1.75, .65, .06), rot=rot, color=SOIL)
    # clothes line on the NE strip
    pa, pb = _pt(p0e, d0e, n0e, 4.0, 2.3), _pt(p0e, d0e, n0e, 5.6, 2.3)
    for c in (pa, pb):
        m.tube("metal", [(c[0], c[1], _g(*c)), (c[0], c[1], _g(*c) + 2.1)], .03, 5, METAL)
    m.tube("metal", [(pa[0], pa[1], _g(*pa) + 2.05), (pb[0], pb[1], _g(*pb) + 2.05)], .008, 4, "#c9c5ba")


def _aprons(m, b):
    """Gravel working apron on the road side and the loading side of the hall."""
    for i, off in ((0, APRON0), (1, APRON1)):
        p, d, n, L = _edge(b, i)
        ring = [_pt(p, d, n, .4, .25), _pt(p, d, n, L - .4, .25), _pt(p, d, n, L - .4, off), _pt(p, d, n, .4, off)]
        m.drape("gravel", shapely.Polygon(ring), .02, 2.0)


def _hall_clutter(m, b):
    """Pallets and drums by the loading doors (edge 1)."""
    p, d, n, L = _edge(b, 1)
    for u, off, stack in ((3.0, 1.3, 2), (6.2, 1.2, 1), (9.5, 1.4, 1)):
        c = _pt(p, d, n, u, off)
        z = _g(c[0], c[1])
        rot = _deg(d)
        for k in range(stack):
            m.box("wood", (c[0], c[1], z + .07 + k * .11), (1.2, .8, .1), rot=rot, color="#9a8465")
    for u, off in ((12.5, 1.1), (13.2, 1.5)):
        c = _pt(p, d, n, u, off)
        z = _g(c[0], c[1])
        m.revolve("metal", [(0, 0), (.29, 0), (.29, .85), (.26, .85), (.26, .05), (0, .05)], (c[0], c[1], z), 10, RUST)


def _billboards(m, r):
    specs = ((8123.9, -2536.0, -139.1, 5.5, 2.6, ("#d8d2c4", "#4a6a8a", "#b08a3a")),
             (8067.7, -2477.4, -134.9, 4.0, 2.5, ("#d5cfc0", "#9a4a3a", "#4a6a5a")),
             (8189.4, -2542.7, -139.1, 4.0, 2.5, ("#cfd0c8", "#b08a3a", "#4a5a7a")))
    for x, y, face, w, h, pal in specs:
        _billboard(m, x, y, face, w, h, pal)


def _hillside(m, r):
    """Rocks on the slope; the benches and shrubs come from place()."""
    for x, y, s in ((8016.5, -2583.5, .5), (8031.0, -2582.8, .4), (8044.0, -2584.5, .6)):
        z = _g(x, y)
        m.box("stone", (x, y, z + .1), (s * 1.4, s, s * .8), rot=r.uniform(0, 360), color="#8a8782")
    # a dry-grass patch on the bare lot south of the villa, to break the flat dirt
    m.drape("grass_dry", shapely.Point(8133, -2416).buffer(9, quad_segs=8), .03, 4.0)


# ------------------------------------------------------------------ place
def place(cell):
    house = D.by_id["m2814617571"]
    rest = D.by_id["w724502916"]
    p1, d1, n1, L1 = _edge(house, 1)
    c = _pt(p1, d1, n1, 8.6, 2.1)
    yield "trees/fruit", c[0], c[1], _g(*c), 0, 1.0
    for u, off in ((2.6, 2.7), (4.4, 2.9), (6.6, 2.7), (10.2, 2.8)):
        c = _pt(p1, d1, n1, u, off)
        yield "trees/shrub", c[0], c[1], _g(*c), 0, 1.0
    p3, d3, n3, L3 = _edge(house, 3)
    for s in (-1, 1):
        c = _pt(p3, d3, n3, L3 / 2 + s * 2.6, 1.7)
        yield "trees/shrub_b", c[0], c[1], _g(*c), 0, 1.0
    # shrubs in the restaurant planters
    p0, d0, n0, L0 = _edge(rest, 0)
    for u in (1.3, L0 - 1.3):
        c = _pt(p0, d0, n0, u, 1.05)
        yield "trees/shrub", c[0], c[1], _g(*c) + PLANTER[2], 0, .8
    # hillside: two benches by the path, a few shrubs
    yield "furniture/bench_iron", 8012.0, -2584.6, _g(8012, -2584.6), 90, 1.0
    yield "furniture/bench_iron", 8044.0, -2584.2, _g(8044, -2584.2), 90, 1.0
    for x, y in ((8008.0, -2583.0), (8024.0, -2582.5), (8052.0, -2585.0)):
        yield "trees/shrub", x, y, _g(x, y), 0, 1.0
    # bins
    c = _pt(p0, d0, n0, L0 - .6, 1.3)
    yield "furniture/bin_steel", c[0], c[1], _g(*c), 0, 1.0
    pw, dw, nw, Lw = _edge(D.by_id["w166110117"], 1)
    c = _pt(pw, dw, nw, 14.5, 1.2)
    yield "furniture/bin_steel", c[0], c[1], _g(*c), 0, 1.0