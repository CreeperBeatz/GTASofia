"""c05_07: the hangar yard by the Цар Борис III boulevard and the old houses behind it.

What the generic modules leave empty here: a worn path across the depot apron, a transformer
hut by the hangar door, clothes lines and a bench in the courts of the old 3-storey houses on
Проф. Божидар Божинов, small fenced kitchen gardens behind the boulevard houses and a footpath
with a bench on the open ground south-east of the tram stop.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng
from ks.data import surfaces

# ------------------------------------------------------------------ site context
def _ctx(cell):
    sf = surfaces(cell)
    blds = shapely.union_all([b.poly().buffer(.4) for b in D.in_cell("buildings", cell)])
    from ks import roads as RO
    bx = box(*D.cells[cell]["bounds"]).buffer(40)
    lanes = shapely.union_all([RO.line(r).buffer(r["width"] / 2 + 1.2, cap_style=2)
                               for r in RO.drivable()
                               if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(bx)]
                              or [Point(1e9, 1e9)])
    hard = shapely.union_all([sf[k] for k in ("pavement", "path_paved", "parking", "steps", "cycleway", "industrial") if k in sf])
    free = shapely.union_all([sf[k] for k in ("yard", "grass", "bare", "path_unpaved", "wood") if k in sf])
    return dict(blds=blds, lanes=lanes, hard=hard, free=free)

def _z(x, y, ctx, pad=.13):
    return float(ground(x, y)) + (pad if ctx["hard"].contains(Point(x, y)) else .05)

# ------------------------------------------------------------------ small pieces
def _path(m, ctx, pts, w=1.4, mat="gravel", color=None):
    """A worn path: laid on the dirt at ground level, on the pavement just above it, never in a lane."""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
    for part, dz in ((g.intersection(ctx["free"]), .035), (g.intersection(ctx["hard"]), .155)):
        part = part.difference(ctx["blds"]).difference(ctx["lanes"])
        if part.is_empty or part.area < 2: continue
        m.drape(mat, part, dz, step=2.0, color=color)

def _clothesline(m, cell, x, y, ang, L=6.5, seed="cl"):
    """Two steel poles and two sagging wires with a few sheets of laundry between them."""
    r = rng(cell, seed)
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    z0 = float(ground(x, y))
    for t in (0.0, L):
        px, py = x + ca * t, y + sa * t
        gz = float(ground(px, py))
        m.tube("metal_dark", [(px, py, gz), (px, py, gz + 2.15)], .032, 6, "#585c60")
    for h in (2.05, 1.7):
        p0 = (x, y, z0 + h); p1 = (x + ca * L * .5, y + sa * L * .5, z0 + h - .1); p2 = (x + ca * L, y + sa * L, z0 + h)
        m.tube("metal_dark", [p0, p1, p2], .008, 4, "#43474b")
    cols = ["#b9c4c9", "#c8b8a0", "#8f9aa5", "#cfc4b2", "#93a08c", "#b0562e"]
    for i in range(r.randrange(2, 6)):
        t = .12 + .76 * (i + .5) / 5 + r.uniform(-.04, .04)
        px, py = x + ca * L * t, y + sa * L * t
        zt = z0 + 1.7 - .1 * math.sin(math.pi * t)
        wl, dl = r.uniform(.45, .8), r.uniform(.55, .8)
        nx, ny = -sa * .25, ca * .25                     # half width across the line
        c = cols[r.randrange(len(cols))]
        m.quad("fabric", (px - nx, py - ny, zt), (px + nx, py + ny, zt),
               (px + nx + .05, py + ny, zt - dl), (px - nx, py - ny, zt - dl), c)

def _garden(m, cell, x, y, ang, w=5.0, d=7.0, seed="gd"):
    """A small kitchen-garden plot: wire fence on posts, dark soil inside."""
    r = rng(cell, seed)
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    C = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    P = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in C]
    zs = [float(ground(px, py)) for px, py in P]
    poly = Polygon(P)
    m.drape("soil", poly, .045, step=1.5)
    n_side = max(2, round(w / 1.9))
    for side in range(4):
        p0, p1 = P[side], P[(side + 1) % 4]
        z0, z1 = zs[side], zs[(side + 1) % 4]
        n = n_side if side in (0, 2) else max(2, round(d / 2.4))
        for k in range(n + 1):
            t = k / n
            px, py = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            gz = z0 + (z1 - z0) * t
            m.tube("metal_dark", [(px, py, gz), (px, py, gz + 1.02)], .024, 5, "#4c4f52")
        for h in (.35, .68, .98):
            m.tube("metal_dark", [(p0[0], p0[1], z0 + h), (p1[0], p1[1], z1 + h)], .007, 4, "#43474b")
    tx, ty = P[0][0] + 1.1 * ca, P[0][1] + 1.1 * sa
    tz = float(ground(tx, ty))
    for dy in (0.0, .24):
        ring = [(tx + .34 * math.cos(t), ty + .34 * math.sin(t), tz + .09 + dy) for t in
                [i * math.pi / 4 for i in range(9)]]
        m.tube("rubber", ring, .1, 6, "#3b3a38")

def _tp(m, x, y, rot=0.0):
    """A grey transformer hut (ТП) with a concrete apron and louvred doors."""
    gz = float(ground(x, y))
    a = math.radians(rot)
    m.box("concrete", (x, y, gz + 1.15), (2.5, 1.7, 2.3), rot, "#a9a69c")
    m.box("concrete", (x, y, gz + .04), (3.2, 2.4, .08), rot, "#9d9a90")
    from ks import Wall
    ux, uy = math.cos(a), math.sin(a)      # long axis (sx = 2.5)
    vx, vy = -math.sin(a), math.cos(a)     # short axis (sy = 1.7)
    def face(dvec, half):
        """Wall plane offset dvec from the box centre, spanning +/- half; normal faces outwards."""
        p0 = (x + dvec[0] - half[0], y + dvec[1] - half[1])
        p1 = (x + dvec[0] + half[0], y + dvec[1] + half[1])
        W = Wall(p0, p1, gz, gz + 2.3)
        if W.n[0] * dvec[0] + W.n[1] * dvec[1] < 0:
            W = Wall(p1, p0, gz, gz + 2.3)
        return W
    # louvred doors on both long faces (offset clear of the wall surface)
    for s in (1, -1):
        W = face((vx * .89 * s, vy * .89 * s), (ux * .83, uy * .83))
        m.panel("metal_dark", W, W.L / 2 - .42, .1, .84, 1.85, .02, "#5d6165")
        for k in range(4):
            m.panel("metal_dark", W, .15, 1.55 + k * .14, W.L - .3, .05, .025, "#4a4e52")
        m.panel("metal_dark", W, .15, .35, W.L - .3, .06, .025, "#4a4e52")
    # small vents on both short faces
    for s in (1, -1):
        W = face((ux * 1.29 * s, uy * 1.29 * s), (vx * .5, vy * .5))
        for k in range(3):
            m.panel("metal_dark", W, .25, 1.7 + k * .14, W.L - .5, .05, .025, "#4a4e52")

# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    ctx = _ctx(cell)
    if lod > 0:
        return
    # ---- courts of the old houses on Проф. Божидар Божинов
    _path(m, ctx, [(-762, -118), (-758, -124), (-754, -130)])
    _path(m, ctx, [(-754, -130), (-748, -136), (-744, -142)])
    _clothesline(m, cell, -749.2, -125.7, 42, 5.5, "clA")
    _clothesline(m, cell, -768.1, -98.8, 42, 5.5, "clB")
    # ---- kitchen gardens behind the boulevard houses
    _garden(m, cell, -639.4, -195.3, 42, 4.5, 6.0, "gdA")
    _garden(m, cell, -662.5, -196.2, 42, 4.5, 6.0, "gdB")
    _garden(m, cell, -645.5, -158.5, 42, 4.0, 5.5, "gdC")
    # ---- depot apron: a worn track to the hangar door and the transformer hut
    _path(m, ctx, [(-745, -147), (-753, -156), (-762, -166)], w=2.2)
    _tp(m, -748.5, -152.5, 42)
    # ---- footpath on the open ground SE of the tram stop
    _path(m, ctx, [(-618, -152), (-610, -160), (-604, -167)])

def place(cell):
    ctx = _ctx(cell)
    z = lambda x, y: _z(x, y, ctx)
    a = math.degrees
    # benches in the house courts (the data points cover the far SW only)
    yield "furniture/bench", -750.7, -122.3, z(-750.7, -122.3), a(math.atan2(-127 + 122.3, -756 + 750.7)), 1.0
    yield "furniture/bench_iron", -765.2, -101.2, z(-765.2, -101.2), a(math.atan2(-96 + 101.2, -770 + 765.2)), 1.0
    # bins by the courts and the depot
    yield "furniture/bin_steel", -746.0, -129.2, z(-746.0, -129.2), 0, 1.0
    yield "furniture/bin_steel", -768.0, -98.4, z(-768.0, -98.4), 0, 1.0
    yield "furniture/bin_stone", -744.5, -144.5, z(-744.5, -144.5), 0, 1.0
    # bench on the open ground SE of the stop
    yield "furniture/bench", -611.5, -158.5, z(-611.5, -158.5), 115, 1.0
    yield "furniture/bin_steel", -607.5, -164, z(-607.5, -164), 0, 1.0
    # garden plants
    yield "trees/fruit", -638.4, -194.2, float(ground(-638.4, -194.2)) + .05, 0, 1.0
    yield "trees/shrub", -638.5, -196.5, float(ground(-638.5, -196.5)) + .05, 0, 1.1
    yield "trees/fruit", -662.8, -193.4, float(ground(-662.8, -193.4)) + .05, 0, .9
    yield "trees/shrub", -661.5, -196.5, float(ground(-661.5, -196.5)) + .05, 0, 1.0
    yield "trees/shrub", -643.5, -156.5, float(ground(-643.5, -156.5)) + .05, 0, 1.0