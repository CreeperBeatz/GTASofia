"""c12_14: the two corners of Smolyanska street - the 7-10 floor blocks with shops at the street,
the Troyan prohod / Mokrenski prohod junction with the old 1-floor houses and garages, and the
park strip ("Парк Мокренски проход") with its little playground in the south-west corner.

What the generic modules leave empty: worn paths across the open ground, the two playgrounds the
map marks with nodes, a couple of benches under the street trees, parking booths at the courtyard
entrances, a kitchen garden in the Troyan 22 yard and the apron in front of the ТП.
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

def _garden(m, cell, x, y, ang, w=3.6, d=4.5, seed="gd"):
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

def _sandbox(m, x, y, s=2.4):
    z = float(ground(x, y))
    h = s / 2
    m.drape("sand", box(x - h, y - h, x + h, y + h), .1, step=1.2)
    for dx, dy, w, d in ((0, -h, s + .16, .16), (0, h, s + .16, .16), (-h, 0, .16, s + .16), (h, 0, .16, s + .16)):
        m.box("wood", (x + dx, y + dy, z + .14), (w, d, .22), 0, "#8a6a48")

# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    ctx = _ctx(cell)
    if lod > 0: return
    # ---- worn paths over the open ground
    _path(m, ctx, [(617, 1296), (623, 1302), (630, 1309)])          # car park -> playground -> park strip
    _path(m, ctx, [(612, 1300), (618, 1305), (624, 1310)])          # from the Mokrenski side
    _path(m, ctx, [(656, 1315), (661, 1319), (665, 1322)])          # road -> the ТП apron
    _path(m, ctx, [(628, 1237), (641, 1235), (655, 1240)])          # along the Smolyanska shop row
    _path(m, ctx, [(620, 1263), (626, 1269), (631, 1275)])          # blk 630,1271 court -> garages
    _path(m, ctx, [(700, 1290), (706, 1293), (712, 1294)])          # Hotel Zora corner -> east drive
    # ---- the two little playgrounds the map marks
    _sandbox(m, 624.5, 1303.5, 2.0)
    # ---- kitchen garden in the Troyan 22 yard
    _garden(m, cell, 619.0, 1246.0, 35, 2.8, 3.6, "gdA")
    # ---- parking booths at the courtyard entrances
    for x, y, a, boom in ((626.0, 1292.0, 135, 315), (648.0, 1243.0, 305, 125), (704.0, 1295.0, 135, 315)):
        _booth(m, x, y, math.radians(a), math.radians(boom))

def place(cell):
    ctx = _ctx(cell)
    z = lambda x, y: _z(x, y, ctx)
    # benches under the street trees
    yield "furniture/bench", 652.0, 1266.0, z(652, 1266), 215, 1.0      # tree 649,1268
    yield "furniture/bench", 693.0, 1248.0, z(693, 1248), 130, 1.0      # tree 696,1250
    yield "furniture/bench", 720.0, 1268.0, z(720, 1268), 305, 1.0      # tree 723,1269
    yield "furniture/bench", 634.5, 1306.5, z(634.5, 1306.5), 35, 1.0   # park strip, tree 634,1304
    # playground gear at the two nodes
    yield "furniture/slide", 625.5, 1305.5, float(ground(625.5, 1305.5)) + .06, 300, 1.0
    yield "furniture/swing", 627.0, 1300.0, float(ground(627, 1300)) + .06, 30, 1.0
    yield "furniture/slide", 750.5, 1225.5, float(ground(750.5, 1225.5)) + .06, 130, 1.0
    yield "furniture/swing", 754.0, 1221.5, float(ground(754, 1221.5)) + .06, 310, 1.0
    # garden plants
    yield "trees/shrub", 618.2, 1244.8, float(ground(618.2, 1244.8)) + .05, 0, .9
    yield "trees/shrub", 620.2, 1247.4, float(ground(620.2, 1247.4)) + .05, 0, .8