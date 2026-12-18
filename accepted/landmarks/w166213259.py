"""House-museum "Ivan Lazarov", bul. Vasil Levski 56 (w166213259).

A 1912-13 one-family villa (reference photos w166213259_1/3/4/5): three storeys under a
flat roof, pale mint-green plaster over deep horizontal rustication joints, cream trim.
The long north facade (e7) carries two bays per floor and the marble museum plaque; its
west end turns a projecting corner bay (two window faces standing on a smooth stucco
corbel) at cadastre corner A. The entrance (data: edge 5) sits in a recessed court behind
the north-east pier: cream panel field with black stroke letters "ИВАН ЛАЗАРОВ", the
stucco "1912/1913" medallion between two lion-head corbels, an iron-railed balcony over
the grilled dark-green door, the bronze "Mayka" statue on a pedestal beside it. Granite
fence posts with iron railings and a gate front the plot; granite steps rise from the
sidewalk to the porch.

Params: wall_color, trim_color."""
import math
import numpy as np
from ks import Wall, Opening, ground
from parts.windows import window
from parts.clutter import downpipe, wall_lamp, patch, vent

# ------------------------------------------------------------------ palette (sampled from the photos)
WALL = "#cfdac6"        # pale mint-green plaster, sun-faded
LINE = "#b4c2a8"        # rustication joint shadow
TRIM = "#e9e4d0"        # cream: architraves, cornice, panel field
TRIM2 = "#d9d2ba"       # cream in shadow / aprons
SMOOTH = "#e4e1d2"      # smooth stucco of the corner corbel
IRON = "#26282a"
GRAN = "#a29884"        # granite fence posts, steps
GRAN2 = "#8f8674"
DOOR = "#2c3230"        # dark green-black door leaf
DOOR_GL = "#3c464c"     # door upper glass
BRONZE = "#42453e"      # "Mayka" statue
PLAQUE = "#5e2b26"      # museum marble plaque
ROOF = "#67645a"
TERRA = "#a56a4a"
LEAF = "#5d6b46"
GLASS1 = "#5d6b74"

# ------------------------------------------------------------------ levels (metres above the porch floor zg)
GA0, GA1 = 1.35, 3.15     # ground-floor band (grilles)
FA0, FA1 = 4.35, 6.85     # first-floor tall band
SA0, SA1 = 7.15, 8.75     # second-floor band
CORN0, CORN1 = 8.98, 9.34
CROWN0, CROWN1 = 9.26, 9.50
BAY0, BAY1 = 3.50, 4.35     # corner corbel band
PANEL0, PANEL1 = 2.85, 4.55  # cream panel field above the door
SLAB0, SLAB1 = 4.55, 4.82    # balcony slab
RAIL1 = 5.80
FENCE_OFF = 1.15
DOR_U0, DOR_W = 0.55, 1.20   # door opening on e5

# ------------------------------------------------------------------ stroke lettering (bold sans caps + figures)
_G = {
    "И": [((0, 0), (0, 1)), ((.52, 0), (.52, 1)), ((0, 1), (.52, 0))],
    "В": [((0, 0), (0, 1)), ((0, 1), (.42, 1)), ((0, .5), (.42, .5)), ((0, 0), (.42, 0)),
          ((.42, 1), (.42, .5)), ((.42, .5), (.42, 0))],
    "А": [((0, 0), (.26, 1)), ((.26, 1), (.52, 0)), ((.10, .33), (.42, .33))],
    "Н": [((0, 0), (0, 1)), ((.52, 0), (.52, 1)), ((0, .5), (.52, .5))],
    "Л": [((.10, 1), (.0, 0)), ((.10, 1), (.42, 1)), ((.42, 1), (.42, 0)), ((0, 0), (.12, 0))],
    "З": [((.08, 1), (.44, 1)), ((.44, 1), (.44, .5)), ((.14, .5), (.44, .5)), ((.44, .5), (.44, 0)), ((.08, 0), (.44, 0))],
    "Р": [((0, 0), (0, 1)), ((0, 1), (.40, 1)), ((.40, 1), (.40, .55)), ((0, .55), (.40, .55))],
    "О": [((.13, 0), (.39, 0)), ((.39, 0), (.52, .25)), ((.52, .25), (.52, .75)), ((.52, .75), (.39, 1)),
          ((.39, 1), (.13, 1)), ((.13, 1), (0, .75)), ((0, .75), (0, .25)), ((0, .25), (.13, 0))],
    "1": [((.14, .78), (.30, 1)), ((.30, 1), (.30, 0)), ((.10, 0), (.50, 0))],
    "9": [((.06, .55), (.06, 1)), ((.06, 1), (.54, 1)), ((.54, 1), (.54, 0)), ((.54, 0), (.16, 0)),
          ((.16, 0), (.16, .18)), ((.06, .55), (.54, .55))],
    "2": [((.06, 1), (.46, 1)), ((.46, 1), (.46, .62)), ((.46, .62), (.06, 0)), ((.06, 0), (.46, 0))],
    "3": [((.08, 1), (.44, 1)), ((.44, 1), (.44, .5)), ((.16, .5), (.44, .5)), ((.44, .5), (.44, 0)), ((.08, 0), (.44, 0))],
}
GW = .52


def _text_w(s, h):
    return sum((.30 if c == " " else GW + .07) for c in s) * h - .07 * h


def text(m, mat, w, u, v, h, s, color, n):
    """Stroke lettering on a wall, baseline starting at (u, v)."""
    x = u
    for c in s:
        if c == " ":
            x += .30 * h
            continue
        for a, b in _G.get(c, []):
            dx, dy = (b[0] - a[0]) * h, (b[1] - a[1]) * h
            L = math.hypot(dx, dy) or 1.0
            t = .17 * h
            px, py = -dy / L * t / 2, dx / L * t / 2
            m.quad(mat, w.at(x + a[0] * h - px, v + a[1] * h - py, n), w.at(x + b[0] * h - px, v + b[1] * h - py, n),
                   w.at(x + b[0] * h + px, v + b[1] * h + py, n), w.at(x + a[0] * h + px, v + a[1] * h + py, n), color)
        x += (GW + .07) * h


# ------------------------------------------------------------------ facade helpers
def joints(m, w, vs, opens, color=LINE, t=.016):
    """Rustication joint lines at heights vs, interrupted by the openings."""
    for v in vs:
        blocked = sorted((o[0] - .06, o[0] + o[2] + .06) for o in opens if o[1] - .04 < v < o[1] + o[3] + .04)
        runs, x = [], 0.0
        for a, b in blocked:
            if a > x: runs.append((x, min(a, w.L)))
            x = max(x, b)
        if x < w.L - .1: runs.append((x, w.L))
        for a, b in runs:
            if b - a > .12:
                m.block("plaster", w, a, v - .022, b - a, .045, 0, t, color)


def surround(m, w, u, v, wd, h, band=.13, out=.030, color=TRIM):
    """Flat cream architrave around an opening + shaped apron below the sill."""
    m.quad("plaster", w.at(u - band, v, out), w.at(u, v, out), w.at(u, v + h + band, out), w.at(u - band, v + h + band, out), color)
    m.quad("plaster", w.at(u + wd, v, out), w.at(u + wd + band, v, out), w.at(u + wd + band, v + h + band, out), w.at(u + wd, v + h + band, out), color)
    m.quad("plaster", w.at(u - band, v + h, out), w.at(u + wd + band, v + h, out), w.at(u + wd + band, v + h + band, out), w.at(u - band, v + h + band, out), color)
    m.quad("plaster", w.at(u - .02, v - .07, out - .008), w.at(u + wd + .02, v - .07, out - .008),
           w.at(u + wd * .68, v - .42, out - .008), w.at(u + wd * .32, v - .42, out - .008), TRIM2)


def grille(m, w, u, v, wd, h, n=-.03):
    """Black iron grille: frame, vertical bars, three rails."""
    for (a0, b0, a1, b1) in ((u, v, u + wd, v + .05), (u, v + h - .05, u + wd, v + h),
                             (u, v, u + .05, v + h), (u + wd - .05, v, u + wd, v + h)):
        m.quad("metal_dark", w.at(a0, b0, n), w.at(a1, b0, n), w.at(a1, b1, n), w.at(a0, b1, n), IRON)
    k = max(2, round(wd / .14))
    for i in range(1, k):
        x = u + wd * i / k
        m.quad("metal_dark", w.at(x - .013, v + .04, n), w.at(x + .013, v + .04, n),
               w.at(x + .013, v + h - .04, n), w.at(x - .013, v + h - .04, n), IRON)
    for vv in (v + h * .33, v + h * .5, v + h * .67):
        m.quad("metal_dark", w.at(u + .04, vv - .02, n), w.at(u + wd - .04, vv - .02, n),
               w.at(u + wd - .04, vv + .02, n), w.at(u + .04, vv + .02, n), IRON)


def win(m, w, u, v, wd, h, r, lod, grille_too=False):
    """Opening already cut: frame + glass + sill, cream surround, optional grille."""
    surround(m, w, u, v, wd, h)
    window(m, w, u, v, wd, h, lod=0, style="old", r=r)
    if grille_too:
        grille(m, w, u - .02, v - .02, wd + .04, h + .04)


def _flat(b, m, P, roofline):
    """lod2: one flat-coloured mass, material 'flat' only."""
    wall_c = P.get("wall_color") or WALL
    from shapely.geometry import Polygon
    base = Polygon(roofline)
    m.prism("flat", roofline, b.z0, b.z1, color=wall_c)
    m.prism("flat", list(base.buffer(.14).exterior.coords)[:-1], b.z0 + (b.z1 - b.zg) + 8.98 - (b.z1 - b.zg) + (b.zg - b.z0) - (b.zg - b.z0), b.z1,
            top=False, color=P.get("trim_color") or TRIM) if False else None
    zc = b.z1 - (b.z1 - b.zg) + 0  # placeholder, real values below
    m2 = m
    # cornice band
    hz = b.zg + 9.0
    m.prism("flat", list(base.buffer(.14).exterior.coords)[:-1], hz, b.z1, top=False, bottom=True, color=P.get("trim_color") or TRIM)


def build(b, m, lod, r, P):
    wall_c = P.get("wall_color") or WALL
    trim_c = P.get("trim_color") or TRIM
    R = [np.array(p, float) for p in b["ring"]]
    z0, zg, z1 = b.z0, b.zg, b.z1
    V = lambda h: h + (zg - z0)                      # metres above zg -> wall v (from z0)

    # ---- corner bay at cadastre corner A (vertex 0), between e7 and e0
    A = R[0]
    d7 = (R[7] - A) / np.linalg.norm(R[7] - A)       # A -> vertex 7 (east-northeast)
    d0 = (R[1] - A) / np.linalg.norm(R[1] - A)       # A -> vertex 1 (south-southeast)
    n7 = np.array([-d7[1], d7[0]])                   # outward normal of e7 (north-northwest)
    n0 = np.array([d0[1], -d0[0]])                   # outward normal of e0 (west-southwest)
    nb = n7 / np.linalg.norm(n7) + n0 / np.linalg.norm(n0)
    nb /= np.linalg.norm(nb)
    T7 = A + d7 * 2.0
    T0 = A + d0 * 2.0
    PB = A + nb * 1.15                               # bay apex, projecting past the corner
    roofline = [tuple(T7), tuple(PB), tuple(T0)] + [tuple(p) for p in R[1:7]] + [tuple(R[7])]

    if lod == 2:
        from shapely.geometry import Polygon
        base = Polygon(roofline)
        m.prism("flat", roofline, z0, z1, color=wall_c)
        m.prism("flat", list(base.buffer(.14).exterior.coords)[:-1], z0 + V(9.0), z1, top=False, bottom=True, color=trim_c)
        return

    # ------------------------------------------------------------------ main walls
    # the corner stays flush to the ground (as in the photo); the bay only projects
    # above the corbel, so no wall is trimmed at T7/T0
    edges = {}
    for i in range(8):
        p, q = R[i], R[(i + 1) % 8]
        edges[i] = Wall(p, q, z0, z1)
    e7, e6, e5, e4, e3, e2, e1, e0 = (edges[i] for i in (7, 6, 5, 4, 3, 2, 1, 0))

    sch = {   # wall -> [(u centre, v0, v1, width, grilled)]
        7: [(4.6, V(GA0), V(GA1), 1.05, True), (6.9, V(GA0), V(GA1), 1.05, True),
            (4.6, V(FA0), V(FA1), 1.30, False), (6.9, V(FA0), V(FA1), 1.30, False),
            (4.6, V(SA0), V(SA1), 1.15, False), (6.9, V(SA0), V(SA1), 1.15, False)],
        4: [(2.0, V(GA0), V(GA1), 1.05, True), (5.2, V(GA0), V(GA1), 1.05, True),
            (2.0, V(FA0), V(FA1), 1.25, False), (5.2, V(FA0), V(FA1), 1.25, False),
            (2.0, V(SA0), V(SA1), 1.10, False), (5.2, V(SA0), V(SA1), 1.10, False)],
        3: [(2.2, V(GA0), V(GA1), 1.05, True), (5.4, V(GA0), V(GA1), 1.05, True),
            (2.2, V(FA0), V(FA1), 1.25, False), (5.4, V(FA0), V(FA1), 1.25, False),
            (2.2, V(SA0), V(SA1), 1.10, False), (5.4, V(SA0), V(SA1), 1.10, False)],
        1: [(2.4, V(GA0), V(GA1), 1.05, True), (2.4, V(FA0), V(FA1), 1.20, False), (2.4, V(SA0), V(SA1), 1.05, False)],
        5: [],
    }
    dor = (DOR_U0, V(.02), DOR_W, V(2.62) - V(.02))
    frn = (0.45, V(SLAB1), 1.30, V(FA1) - V(SLAB1))
    e5w = (0.65, V(SA0), 0.90, V(SA1) - V(SA0))

    for i, w in edges.items():
        specs = [(u - wd / 2, v0, wd, v1 - v0) for (u, v0, v1, wd, gr) in sch.get(i, [])]
        if i == 5:
            specs += [dor, frn, e5w]
        if w.L < 1.2 or not specs:
            m.wall("plaster", w, color=wall_c)
            if lod == 0:
                joints(m, w, np.arange(.55, w.H - .5, .55), [])
            continue
        m.wall("plaster", w, [Opening(u, v, wd, h, depth=.24) for (u, v, wd, h) in specs], color=wall_c)
        if lod == 0:
            joints(m, w, np.arange(.55, w.H - .5, .55), specs)
        if lod:
            for (u, v, wd, h) in specs:
                m.panel("glass", w, u, v, wd, h, .02, GLASS1)
            continue
        for (u, v0, v1, wd, gr) in sch.get(i, []):
            win(m, w, u - wd / 2, v0, wd, v1 - v0, r, lod, grille_too=gr)
        if i == 5:
            m.panel("door", w, dor[0], dor[1], dor[2], 1.05, -.16, DOOR)
            m.panel("glass", w, dor[0], dor[1] + 1.05, dor[2], dor[3] - 1.05, -.16, DOOR_GL)
            grille(m, w, dor[0] - .02, dor[1], dor[2] + .04, dor[3])
            surround(m, w, dor[0], dor[1], dor[2], dor[3], band=.15, out=.034)
            win(m, w, frn[0], frn[1], frn[2], frn[3], r, lod)
            win(m, w, e5w[0], e5w[1], e5w[2], e5w[3], r, lod)

    # ---- corner bay: two window faces above a rounded stucco corbel (photo 4)
    bw7 = Wall(T7, PB, z0 + V(BAY1), z1)
    bw0 = Wall(PB, T0, z0 + V(BAY1), z1)
    bay_specs = [(1.46, .05, 1.25, 2.50), (1.46, 2.80, 1.10, 1.60)]   # u centre, v from wall base, w, h
    for w in (bw7, bw0):
        specs = [(u - wd / 2, v, wd, h) for (u, v, wd, h) in bay_specs]
        m.wall("plaster", w, [Opening(*s, depth=.24) for s in specs], color=SMOOTH)
        if lod:
            for (u, v, wd, h) in specs:
                m.panel("glass", w, u, v, wd, h, .02, GLASS1)
        else:
            for (u, v, wd, h) in bay_specs:
                win(m, w, u - wd / 2, v, wd, h, r, lod)
        # smooth pilaster strips at the bay ends, floor to cornice
        for pu in (.12, w.L - .12):
            m.block("plaster", w, pu - .09, 0, .18, w.H, 0, .035, TRIM)
    # rounded corbel: filleted triangle plan, two stacked prisms so the underside tucks in
    from shapely.geometry import Polygon as SPoly
    q7 = T7 + n7 / np.linalg.norm(n7) * .10
    q0 = T0 + n0 / np.linalg.norm(n0) * .10
    qp = PB + nb * .30
    tri = SPoly([tuple(q7), tuple(qp), tuple(q0)])
    plan = list(tri.buffer(-.42).buffer(.42).exterior.coords)[:-1]     # filleted corners
    plan_lo = list(tri.buffer(-.95).exterior.coords)[:-1]              # smaller, tucked underside
    m.prism("plaster", plan, z0 + V(BAY0) + .5, z0 + V(BAY1), top=False, color=SMOOTH)
    m.prism("plaster", plan_lo, z0 + V(BAY0), z0 + V(BAY0) + .5, top=False, color=SMOOTH)
    m.polygon("plaster", plan_lo, z0 + V(BAY0), color="#d3cfbe", up=False)   # corbel soffit
    m.polygon("plaster", plan, z0 + V(BAY1), color=TRIM2)                     # shelf under the bay
    # drip band on top of the corbel
    m.prism("plaster", list(tri.buffer(-.36).buffer(.48).exterior.coords)[:-1],
            z0 + V(BAY1) - .16, z0 + V(BAY1), top=False, color="#efe9d6")

    # ------------------------------------------------------------------ roof, cornice
    from shapely.geometry import Polygon
    base = Polygon(roofline)
    m.prism("concrete", list(base.buffer(.11).exterior.coords)[:-1], z0 + V(CORN0), z0 + V(CORN1),
            top=False, bottom=True, color=trim_c)
    m.prism("concrete", list(base.buffer(.17).exterior.coords)[:-1], z0 + V(CROWN0), z0 + V(CROWN1),
            top=False, bottom=True, color="#efeada" if lod == 0 else trim_c)
    m.polygon("roof_bitumen", roofline, z1, color=ROOF)
    if lod == 0:
        for w, vb in ((e7, 0.0), (e4, 0.0), (e6, 0.0), (e5, 0.0), (bw7, V(BAY1)), (bw0, V(BAY1))):
            n = max(2, int(w.L / .30))
            for i in range(n):
                u = w.L * (i + .5) / n
                vc = V(CORN0) - vb
                m.quad("concrete", w.at(u - .07, vc - .12, .085), w.at(u + .07, vc - .12, .085),
                       w.at(u + .07, vc, .085), w.at(u - .07, vc, .085), TRIM2)
                m.quad("concrete", w.at(u - .07, vc - .12, 0), w.at(u + .07, vc - .12, 0),
                       w.at(u + .07, vc - .12, .085), w.at(u - .07, vc - .12, .085), "#c9c2ac")
        cx, cy = base.centroid.x, base.centroid.y
        vent(m, cx - 3, cy + 2, z1, r=r)
        vent(m, cx + 4, cy - 3, z1, r=r)

    # ------------------------------------------------------------------ entrance court (e5)
    m.block("plaster", e5, .12, V(PANEL0), 1.96, V(PANEL1) - V(PANEL0), 0, .030, trim_c)
    if lod == 0:
        h = .235
        W = _text_w("ИВАН ЛАЗАРОВ", h)
        text(m, "plastic", e5, 1.1 - W / 2, V(3.00), h, "ИВАН ЛАЗАРОВ", "#1d1f21", .045)
        cU, cV = 1.1, V(3.95)
        for (rx, rz, nn, col) in ((.66, .46, .038, TRIM2), (.58, .39, .052, TRIM)):
            pts = [(cU + rx * math.cos(t), cV + rz * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
            P3 = [e5.at(uu, vv, nn) for (uu, vv) in pts]
            m.tri("plaster", np.array([[P3[0], P3[i], P3[(i + 1) % 14]] for i in range(1, 13)]).reshape(-1, 3), color=col)
        m.block("plaster", e5, cU - .05, cV - .30, .10, .62, 0, .062, TRIM)          # monogram bar
        m.block("plaster", e5, cU - .16, cV - .02, .32, .05, 0, .062, TRIM)
        text(m, "plastic", e5, cU - .52, cV - .065, .13, "1912", "#6b6154", .060)
        text(m, "plastic", e5, cU + .17, cV - .065, .13, "1913", "#6b6154", .060)
        m.block("plaster", e5, cU - .09, cV + .40, .18, .16, 0, .058, TRIM2)         # crest
        m.block("plaster", e5, cU - .05, cV - .58, .10, .16, 0, .05, TRIM2)          # tassel
        for cu in (.30, 1.90):                                                        # lion-head corbels
            m.block("plaster", e5, cu - .17, V(3.62), .34, V(4.55) - V(3.62), 0, .15, TRIM)
            m.block("plaster", e5, cu - .20, V(4.14), .40, V(4.55) - V(4.14), 0, .27, "#efe9d6")
            m.block("plaster", e5, cu - .09, V(4.22), .18, .14, 0, .36, TRIM2)
            m.block("plaster", e5, cu - .11, V(3.42), .22, .20, 0, .09, TRIM2)
        wall_lamp(m, e5, 1.99, V(3.10), r=r)
    else:
        m.panel("plastic", e5, .55, V(3.00), 1.1, .24, .045, "#1d1f21")
        m.block("plaster", e5, .44, V(3.55), 1.32, V(4.55) - V(3.55), 0, .15, TRIM)
    m.block("concrete", e5, -.15, V(SLAB0), 2.50, V(SLAB1) - V(SLAB0), 0, 1.02, "#d3d0c4")
    m.block("concrete", e5, -.15, V(SLAB0) - .02, 2.50, .06, 1.02, 1.06, "#c4c1b4")
    if lod == 0:
        n = max(2, int(2.5 / .12))
        for i in range(n + 1):
            u = -.12 + 2.44 * i / n
            m.quad("metal_dark", e5.at(u - .011, V(SLAB1), 1.00), e5.at(u + .011, V(SLAB1), 1.00),
                   e5.at(u + .011, V(RAIL1), 1.00), e5.at(u - .011, V(RAIL1), 1.00), IRON)
        for vv, hh in ((V(RAIL1) - .05, .05), (V(SLAB1) + .10, .035)):
            m.block("metal_dark", e5, -.15, vv, 2.50, hh, .98, 1.02, IRON)
        for su in (-.13, 2.33):
            for i in range(1, 9):
                nN = 1.00 * i / 9
                m.quad("metal_dark", e5.at(su - .011, V(SLAB1), nN), e5.at(su + .011, V(SLAB1), nN),
                       e5.at(su + .011, V(RAIL1), nN), e5.at(su - .011, V(RAIL1), nN), IRON)
            m.block("metal_dark", e5, su - .02, V(RAIL1) - .05, .04, .05, 0, 1.02, IRON)
    else:
        m.block("metal", e5, -.15, V(SLAB1), 2.50, V(RAIL1) - V(SLAB1), .98, 1.02, "#3a3d40")

    # ------------------------------------------------------------------ statue, pots, steps
    dpos = e5.at(1.98, -.85)
    gt = ground(dpos[0], dpos[1])
    ang = math.degrees(math.atan2(e5.d[1], e5.d[0]))
    if lod == 0:
        m.box("stone", (dpos[0], dpos[1], gt + .26), (.52, .52, .52), ang, GRAN2)
        m.box("plaster", (dpos[0], dpos[1], gt + .545), (.56, .56, .05), ang, GRAN)
        fw = np.array([e5.n[0], e5.n[1]])
        sd = np.array([e5.d[0], e5.d[1]])
        C = lambda a, f, z: (dpos[0] + sd[0] * a + fw[0] * f, dpos[1] + sd[1] * a + fw[1] * f, z)
        m.box("metal", C(0, .02, gt + .70), (.40, .42, .26), ang, BRONZE)            # hips
        m.box("metal", C(0, .10, gt + 1.05), (.36, .30, .46), ang - 4, BRONZE)       # torso
        m.box("metal", C(0, .30, gt + .73), (.34, .40, .22), ang, BRONZE)            # thighs
        m.box("metal", C(0, .46, gt + .35), (.30, .16, .70), ang, BRONZE)            # shins to the ground
        m.box("metal", C(.02, .16, gt + 1.39), (.20, .20, .24), ang + 6, BRONZE)     # head, bowed
        m.box("metal", C(-.14, .22, gt + 1.09), (.10, .12, .34), ang, BRONZE)        # arm to the chin
    else:
        m.box("stone", (dpos[0], dpos[1], gt + .30), (.52, .52, .60), ang, GRAN2)
        m.box("metal", (dpos[0], dpos[1], gt + .95), (.40, .42, .75), ang, BRONZE)
    for pu in (.22, 2.02):
        pp = e5.at(pu, .55)
        gtp = ground(pp[0], pp[1])
        if lod == 0:
            m.revolve("plaster", [(.10, 0), (.15, .02), (.17, .30), (.155, .32), (.155, .36), (.13, .36)],
                      (pp[0], pp[1], gtp), sides=10, color=TERRA)
            for k in range(3):
                t = k * 2.1 + pu
                m.quad("leaf", (pp[0] - .16 * math.cos(t), pp[1] - .16 * math.sin(t), gtp + .34),
                       (pp[0] + .16 * math.cos(t), pp[1] + .16 * math.sin(t), gtp + .34),
                       (pp[0] + .10 * math.cos(t), pp[1] + .10 * math.sin(t), gtp + .72),
                       (pp[0] - .10 * math.cos(t), pp[1] - .10 * math.sin(t), gtp + .72), LEAF)
        else:
            m.box("plaster", (pp[0], pp[1], gtp + .18), (.30, .30, .36), 0, TERRA)
    dp = e5.at(1.15, .10)
    gtd = ground(dp[0], dp[1])
    rise = zg - gtd
    if rise > .12:
        ns = max(2, int(round(rise / .18)))
        a, b_ = e5.at(.30, 0), e5.at(2.00, 0)
        for k in range(ns):
            top = zg - rise * k / ns
            n0_, n1_ = .06 + k * .30, .06 + (k + 1) * .30
            poly = [tuple(np.array(a[:2]) + e5.n * n0_), tuple(np.array(b_[:2]) + e5.n * n0_),
                    tuple(np.array(b_[:2]) + e5.n * n1_), tuple(np.array(a[:2]) + e5.n * n1_)]
            m.prism("stone", poly, gtd - .05, top, top=True, color=GRAN if k % 2 == 0 else GRAN2)

    # ------------------------------------------------------------------ plaque, patches, pipes
    if lod == 0:
        m.block("plaster", e7, 1.30, V(1.50), .62, .46, 0, .030, PLAQUE)
        for k in range(3):
            m.quad("plastic", e7.at(1.38, V(1.50) + .30 - k * .10, .034), e7.at(1.84, V(1.50) + .30 - k * .10, .034),
                   e7.at(1.84, V(1.50) + .26 - k * .10, .034), e7.at(1.38, V(1.50) + .26 - k * .10, .034), "#c9bfae")
        patch(m, e7, .3, 1.9, V(6.2), V(8.4), "#c4cdb7", t=.02)
        patch(m, e7, 5.6, 6.6, V(.6), V(1.2), "#c8cfba", t=.02)
        patch(m, e4, 6.4, 7.9, V(4.6), V(6.4), "#c3cab6", t=.02)
        patch(m, e1, .4, 1.3, V(7.3), V(8.5), "#c6ccb9", t=.02)
        downpipe(m, e6, 2.55, V(.2), V(CORN0))
        downpipe(m, e0, .5, V(.2), V(CORN0))
        downpipe(m, e4, 7.9, V(.2), V(CORN0))

    # ------------------------------------------------------------------ granite fence with iron railings
    # straight along the boulevard, in front of the whole e7 street frontage; the gate
    # sits where the walkway from the plot meets the recessed entrance (just past v7)
    f0a = R[0] + n7 * FENCE_OFF - d7 * .4
    f1a = R[0] + n7 * FENCE_OFF + d7 * 13.0
    Lf = float(np.hypot(*(f1a - f0a)))
    udf = (f1a - f0a) / Lf
    nft = np.array([udf[1], -udf[0]])
    if nft @ n7 < 0: nft = -nft
    angf = math.degrees(math.atan2(udf[1], udf[0]))
    door_axis = e5.at(1.15, 0)
    gate_c = float(np.dot(np.array(door_axis[:2]) - f0a, udf))
    xs = sorted({round(x, 2) for x in (.15, Lf - .15, gate_c - 1.0, gate_c + 1.0,
                                       *[1.3 + 2.4 * k for k in range(int(Lf / 2.4) + 1)])
                 if .05 < x < Lf - .05})
    keep = []
    for x in xs:
        if not keep or x - keep[-1] > .85: keep.append(x)
    xs = keep
    if lod == 0:
        def bar(p0, p1, zz0, zz1, wd2=.026):
            m.quad("metal_dark", (p0[0] - udf[0] * wd2 / 2, p0[1] - udf[1] * wd2 / 2, zz0),
                   (p0[0] + udf[0] * wd2 / 2, p0[1] + udf[1] * wd2 / 2, zz0),
                   (p0[0] + udf[0] * wd2 / 2, p0[1] + udf[1] * wd2 / 2, zz1),
                   (p0[0] - udf[0] * wd2 / 2, p0[1] - udf[1] * wd2 / 2, zz1), IRON)
            m.quad("metal_dark", (p0[0] + udf[0] * wd2 / 2, p0[1] + udf[1] * wd2 / 2, zz0),
                   (p0[0] - udf[0] * wd2 / 2, p0[1] - udf[1] * wd2 / 2, zz0),
                   (p0[0] - udf[0] * wd2 / 2, p0[1] - udf[1] * wd2 / 2, zz1),
                   (p0[0] + udf[0] * wd2 / 2, p0[1] + udf[1] * wd2 / 2, zz1), IRON)
        for x in xs:
            p = f0a + udf * x
            g = ground(p[0], p[1])
            m.box("stone", (p[0], p[1], g + .85), (.40, .40, 1.70), angf, GRAN)
            m.box("stone", (p[0], p[1], g + 1.76), (.50, .50, .14), angf, GRAN2)
            m.box("stone", (p[0], p[1], g + 1.87), (.30, .30, .10), angf, GRAN)
        for a, bnd in zip(xs[:-1], xs[1:]):
            mid = (a + bnd) / 2
            pa, pb = f0a + udf * (a + .20), f0a + udf * (bnd - .20)
            ga = ground(*(f0a + udf * mid))
            if abs(mid - gate_c) < 1.0:
                continue                                    # gate opening: leaves below
            if bnd - a - .4 > .3:
                m.box("stone", ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2, ga + .27), (bnd - a - .4, .26, .54), angf, GRAN2)
                for i in range(int((bnd - a - .4) / .13) + 1):
                    u2 = a + .26 + i * .13
                    if u2 > bnd - .24: break
                    bar(f0a + udf * u2, None, ga + .54, ga + 1.58)
                for zz in (.58, 1.10, 1.54):
                    m.quad("metal_dark", (pa[0], pa[1], ga + zz), (pb[0], pb[1], ga + zz),
                           (pb[0], pb[1], ga + zz + .045), (pa[0], pa[1], ga + zz + .045), IRON)
                    m.quad("metal_dark", (pb[0], pb[1], ga + zz), (pa[0], pa[1], ga + zz),
                           (pa[0], pa[1], ga + zz + .045), (pb[0], pb[1], ga + zz + .045), IRON)
        # gate leaves, ajar
        for sgn in (-1, 1):
            g0 = f0a + udf * (gate_c + sgn * .98)
            gz = ground(g0[0], g0[1])
            tip = g0 - udf * sgn * .95 - nft * .22
            for i in range(7):
                t = (i + .5) / 7
                pp2 = g0 + (tip - g0) * t
                bar(pp2, None, gz + .12, gz + 1.52, .024)
            m.quad("metal_dark", (g0[0], g0[1], gz + 1.46), (tip[0], tip[1], gz + 1.46),
                   (tip[0], tip[1], gz + 1.52), (g0[0], g0[1], gz + 1.52), IRON)
            m.quad("metal_dark", (tip[0], tip[1], gz + 1.46), (g0[0], g0[1], gz + 1.46),
                   (g0[0], g0[1], gz + 1.52), (tip[0], tip[1], gz + 1.52), IRON)
    else:
        for x in xs:
            p = f0a + udf * x
            g = ground(p[0], p[1])
            m.box("stone", (p[0], p[1], g + .95), (.42, .42, 1.90), angf, GRAN)