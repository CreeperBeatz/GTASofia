"""c11_14: the west half of the Mokrenski prohod park ("Парк Мокренски проход") - open lawn with
the old tree rows, the sport pitch at the south-west, the Mokrenski/Troyan street wall on the east
and the lone Сграда 5 utility hall at the north-west corner.

What the generic modules leave empty: the worn footpaths the park is crossed by, a bench and a bin
where the paths meet the trees, the little kitchen garden and clothes line behind the two-storey
houses of Mokrenski 11-13, and a parking booth at the courtyard entrance of Mokrenski 19.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ------------------------------------------------------------------ site context
def _ctx(cell):
    sf = surfaces(cell)
    blds = shapely.union_all([Polygon(b["ring"]).buffer(.4) for b in D.in_cell("buildings", cell)])
    bx = box(*D.cells[cell]["bounds"]).buffer(40)
    lanes = shapely.union_all([R.line(r).buffer(r["width"] / 2 + 1.2, cap_style=2)
                               for r in R.drivable()
                               if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(bx)]
                              or [Point(1e9, 1e9)])
    hard = shapely.union_all([sf[k] for k in ("pavement", "path_paved", "parking", "steps", "cycleway", "industrial") if k in sf])
    free = shapely.union_all([sf[k] for k in ("yard", "grass", "bare", "path_unpaved", "wood") if k in sf])
    cb = cell_box(cell)
    return dict(blds=blds, lanes=lanes, hard=hard.intersection(cb), free=free.intersection(cb), cb=cb)

def _z(x, y, ctx, pad=.13):
    return float(ground(x, y)) + (pad if ctx["hard"].contains(Point(x, y)) else .05)

# ------------------------------------------------------------------ small pieces
def _path(m, ctx, pts, w=1.4, mat="gravel", color="#b9b2a4"):
    """A worn path: laid on the dirt just above the grass, on the pavement just above it, never in a lane."""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1).intersection(ctx["cb"])
    for part, dz in ((g.intersection(ctx["free"]), .085), (g.intersection(ctx["hard"]), .155)):
        part = part.difference(ctx["blds"]).difference(ctx["lanes"])
        if part.is_empty or part.area < 2: continue
        m.drape(mat, part, dz, step=2.0, color=color)

def _clothesline(m, cell, x, y, ang, L=6.0, seed="cl"):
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

def _garden(m, cell, x, y, ang, w=2.8, d=3.4, seed="gd"):
    """A small kitchen-garden plot: wire fence on posts, dark soil inside, a couple of bushes."""
    r = rng(cell, seed)
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    C = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    P = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in C]
    zs = [float(ground(px, py)) for px, py in P]
    m.drape("soil", Polygon(P), .12, step=1.5, color="#7d6a52")
    for side in range(4):                                # posts + two wires
        p0, p1 = P[side], P[(side + 1) % 4]
        n = max(2, round(shapely.distance(Point(*p0), Point(*p1)) / 1.8))
        for k in range(n + 1):
            t = k / n
            px, py = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            gz = zs[side] + (zs[(side + 1) % 4] - zs[side]) * t
            m.tube("metal_dark", [(px, py, gz), (px, py, gz + 1.1)], .025, 5, "#565a5e")
        for h in (1.05, .6):
            m.tube("metal_dark", [(p0[0], p0[1], zs[side] + h), (p1[0], p1[1], zs[(side + 1) % 4] + h)], .006, 4, "#4a4e52")
    for _ in range(r.randrange(2, 5)):                   # a few rows of vegetables
        px = x + r.uniform(-w / 2 + .5, w / 2 - .5)
        py = y + r.uniform(-d / 2 + .5, d / 2 - .5)
        m.box("leaf", (px, py, float(ground(px, py)) + .18), (.5, .5, .3), r.uniform(0, 180), "#5e7a4a")

def _booth(m, x, y, ang, boom_ang, color="#cfc8b8"):
    """A parking-booth cabin beside the gate with the boom across the drive."""
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + .06), (2.2, 2.2, .12), math.degrees(a))
    m.box("plaster", (x, y, z + 1.3), (1.7, 1.7, 2.4), math.degrees(a), color)
    m.box("metal", (x, y, z + 2.56), (1.95, 1.95, .12), math.degrees(a), "#5f6a6e")
    wx, wy = x + sa * .87, y - ca * .87                  # window faces the drive
    m.box("glass", (wx, wy, z + 1.55), (.9, .05, .8), math.degrees(a), "#39424a")
    b = math.radians(boom_ang); cb, sb = math.cos(b), math.sin(b)
    m.box("metal_dark", (x - sb * .5, y + cb * .5, z + 1.05), (.3, .3, .5), 0, "#6a6e72")   # mechanism
    for i, c in enumerate(("#c8c8c4", "#b0562e", "#c8c8c4", "#b0562e", "#c8c8c4")):
        t0 = .6 + i * .62
        m.box("flat", (x + cb * t0, y + sb * t0, z + 1.05), (.6, .09, .1), math.degrees(b), c)
    m.tube("metal_dark", [(x + cb * 3.8, y + sb * 3.8, z), (x + cb * 3.8, y + sb * 3.8, z + 1.0)], .05, 6, "#565a5e")

# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    ctx = _ctx(cell)
    if lod > 0: return
    # ---- worn footpaths through the park
    _path(m, ctx, [(551, 1304), (535, 1310), (515, 1318), (500, 1330)])   # E bench row -> west lawn
    _path(m, ctx, [(500, 1330), (520, 1325), (540, 1318), (552, 1305)])   # the same, the other side
    _path(m, ctx, [(516, 1276), (508, 1266), (500, 1258)])                # middle -> pitch NE corner
    _path(m, ctx, [(505, 1222), (508, 1235), (503, 1248), (492, 1258)])   # along the pitch NE edge
    _path(m, ctx, [(444, 1382), (446, 1370), (450, 1355)])                # Сграда 5 door -> south
    # ---- kitchen garden + clothes line behind Mokrenski 11-13
    _garden(m, cell, 571.5, 1228.0, 135, 2.6, 3.2, "gdA")
    _clothesline(m, cell, 570.0, 1226.0, 90, 4.5, "clA")
    # ---- parking booth at the Mokrenski 19 courtyard entrance
    _booth(m, 551.0, 1201.0, math.radians(304), math.radians(124))

def place(cell):
    ctx = _ctx(cell)
    z = lambda x, y: _z(x, y, ctx)
    # benches and bins where the paths meet the trees
    yield "furniture/bench", 505.0, 1258.0, z(505, 1258), 200, 1.0       # tree 503,1255, pitch corner
    yield "furniture/bench", 521.0, 1323.0, z(521, 1323), 20, 1.0        # tree 519,1325, centre path
    yield "furniture/bench", 449.0, 1364.0, z(449, 1364), 155, 1.0       # tree 447,1366, Сграда 5 path
    yield "furniture/bin_steel", 507.5, 1256.5, z(507.5, 1256.5), 0, 1.0
    yield "furniture/bin_steel", 523.0, 1322.0, z(523, 1322), 0, 1.0
    # garden plants
    yield "trees/shrub", 570.6, 1227.2, float(ground(570.6, 1227.2)) + .05, 0, .85
    yield "trees/shrub", 572.2, 1229.0, float(ground(572.2, 1229.0)) + .05, 0, .75