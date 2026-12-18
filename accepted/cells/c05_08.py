"""c05_08: the tram depot's yard, the 63-жкх complex courts and the blk 31-33 courts.

What the generic modules leave empty here: worn dirt paths between the 4-storey brick blocks,
clothes lines in their courts, benches and bins on the 63 complex esplanade, a small playground
in the open ground south-east of the tower, a transformer hut in the depot yard and little
kitchen gardens by the old house at m247.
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

def _sandbox(m, x, y, r=2.1):
    """Sand pit with a low wooden rim."""
    ring = [(x + r * math.cos(t), y + r * math.sin(t)) for t in [i * math.pi / 8 for i in range(17)]]
    gz = float(ground(x, y))
    m.drape("sand", Polygon(ring), .09, step=1.0)
    m.sweep("wood", [(-.06, 0), (.06, 0), (.06, .28), (-.06, .28)], ring, z=gz + .05, closed=True, color="#8a7355")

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
    # ---- courts of the 4-storey brick blocks (бл. 31-33, north-west)
    _path(m, ctx, [(-757, 152), (-762, 143), (-766, 133)])
    _path(m, ctx, [(-766, 133), (-772, 126), (-778, 120)])
    _path(m, ctx, [(-757, 152), (-751, 158), (-746, 163)])
    _clothesline(m, cell, -762.0, 149.8, 42, 6.0, "clA")
    _clothesline(m, cell, -762, 132, 42, 5.5, "clB")
    # ---- esplanade of the 63 complex (tower, panels 63Б-Г, Житница 63И/Ж)
    _path(m, ctx, [(-676, 158), (-668, 166), (-660, 172)])
    _path(m, ctx, [(-660, 172), (-652, 176), (-644, 178)])
    _path(m, ctx, [(-652, 150), (-646, 158), (-641, 165)])
    _path(m, ctx, [(-676, 158), (-684, 152), (-690, 147)])
    _clothesline(m, cell, -655.5, 178.5, 42, 5.5, "clC")
    # ---- playground in the open ground SE of the tower
    _sandbox(m, -641.5, 168.5, 2.0)
    # ---- depot yard: one worn track across it and the transformer hut
    _path(m, ctx, [(-655, 92), (-648, 100), (-641, 108)], w=2.2)
    _tp(m, -654.5, 95.5, 42)
    # ---- little gardens by the old house at m247 and blk 31
    _garden(m, cell, -741.5, 32.5, 42, 4.5, 6.0, "gdA")
    _garden(m, cell, -751.8, 160.9, 42, 4.5, 6.0, "gdB")

def place(cell):
    ctx = _ctx(cell)
    z = lambda x, y: _z(x, y, ctx)
    a = math.degrees
    # benches under the trees in the block courts
    yield "furniture/bench", -763, 138, z(-763, 138), a(math.atan2(133 - 138, -769 + 763)), 1.0
    yield "furniture/bench", -750.8, 159.0, z(-750.8, 159.0), a(math.atan2(164 - 159, -745 + 750.8)), 1.0
    # benches and bins on the 63 esplanade
    yield "furniture/bench_iron", -668.5, 165, z(-668.5, 165), a(math.atan2(172 - 165, -660 + 668.5)), 1.0
    yield "furniture/bench_iron", -650, 174.5, z(-650, 174.5), 20, 1.0
    yield "furniture/bin_steel", -662, 170.5, z(-662, 170.5), 0, 1.0
    yield "furniture/bin_steel", -646.5, 176, z(-646.5, 176), 0, 1.0
    yield "furniture/bin_stone", -680.5, 151.9, z(-680.5, 151.9), 0, 1.0
    # playground gear in the open ground
    yield "furniture/swing", -645.5, 163.5, z(-645.5, 163.5), 200, 1.0
    yield "furniture/slide", -638, 163.5, z(-638, 163.5), 20, 1.0
    yield "furniture/climbing_frame", -645, 172.5, z(-645, 172.5), 300, 1.0
    yield "furniture/bench", -638.5, 171, z(-638.5, 171), 70, 1.0
    # bins by the depot yard and the small house
    yield "furniture/bin_steel", -643.5, 104.5, z(-643.5, 104.5), 0, 1.0
    yield "furniture/bin_steel", -736.4, 25.9, z(-736.4, 25.9), 0, 1.0
    # garden plants
    yield "trees/fruit", -740, 30.5, float(ground(-740, 30.5)) + .05, 0, 1.0
    yield "trees/shrub", -743, 34.5, float(ground(-743, 34.5)) + .05, 0, 1.1
    yield "trees/fruit", -750.5, 159.5, float(ground(-750.5, 159.5)) + .05, 0, .9
    yield "trees/shrub", -754, 162.5, float(ground(-754, 162.5)) + .05, 0, 1.0