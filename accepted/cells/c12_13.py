"""c12_13: zh.k. Lagera - the slab blocks 52-57 along the diagonal service road, the two towers
at the east end and the small streets (Piers O'Mahony, Troyan prohod, Evstati Pelagonijski).

What the generic modules leave empty here: the worn paths people actually take across the grass
courtyards between the slabs, a bench or two under the trees of each court, the two little
playgrounds the map marks with nodes, parking booths at the courtyard entrances, and the
kitchen gardens and clothes lines of the old houses on Troyan prohod 12-14.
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

def _garden(m, cell, x, y, ang, w=4.5, d=6.0, seed="gd"):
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
        t = r.random()
        px = x + ca * r.uniform(-w / 2 + .6, w / 2 - .6) - sa * r.uniform(-d / 2 + .6, d / 2 - .6)
        py = y + sa * r.uniform(-w / 2 + .6, w / 2 - .6) + ca * r.uniform(-d / 2 + .6, d / 2 - .6)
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
        m.box("flat", (x + cb * t0 - sb * .0, y + sb * t0 + ca * .0, z + 1.05), (.6, .09, .1), math.degrees(b), c)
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
    # ---- worn paths across the courts of the slabs (53 | 57 | 55 | road | 56)
    _path(m, ctx, [(636, 1062), (630, 1072), (624, 1082)])          # service road -> blk 57 court
    _path(m, ctx, [(624, 1098), (628, 1108), (632, 1118)])          # blk 57 -> blk 55
    _path(m, ctx, [(619, 1133), (621, 1145), (626, 1157)])          # road -> playground -> blk 56
    _path(m, ctx, [(612, 1141), (628, 1152), (642, 1162)])          # along the 55/56 court
    _path(m, ctx, [(674, 1001), (675, 1013), (676, 1026)])          # service road -> open ground by blk 52
    _path(m, ctx, [(700, 1017), (694, 1028), (688, 1038)])          # blk 52 corner across to blk 53
    _path(m, ctx, [(757, 1052), (756, 1063), (755, 1073)])          # road end -> blk 60
    _path(m, ctx, [(704, 1118), (711, 1118), (717, 1117)])          # Troyan prohod -> old house 12
    _path(m, ctx, [(760, 1088), (766, 1098), (771, 1106)])          # blk 60 -> Piers O'Mahony row
    # ---- the two little playgrounds the map marks
    _sandbox(m, 624.5, 1143.5, 2.2)
    _sandbox(m, 677.5, 1022.0, 2.0)
    # ---- gardens and clothes lines of the old houses
    _garden(m, cell, 710.5, 1128.5, 35, 4.2, 5.5, "gdA")
    _garden(m, cell, 773.0, 1172.0, 122, 3.6, 4.5, "gdB")
    _clothesline(m, cell, 712.0, 1122.0, 35, 5.5, "clA")
    _clothesline(m, cell, 779.0, 1179.0, 122, 4.5, "clB")
    # ---- parking booths at the courtyard entrances
    for x, y, a, boom in ((663.5, 1112.5, 125, 35), (752.0, 1119.0, 305, 218), (774.0, 1174.0, 300, 215)):
        p = R.push_out(x, y, 1.6)
        if p: _booth(m, p[0], p[1], math.radians(a), math.radians(boom))

def place(cell):
    ctx = _ctx(cell)
    z = lambda x, y: _z(x, y, ctx)
    # benches under the trees of the courts
    yield "furniture/bench", 631.0, 1104.5, z(631, 1104.5), 305, 1.0      # court 57/55, tree at 629,1107
    yield "furniture/bench", 651.5, 1119.0, z(651.5, 1119), 305, 1.0      # tree at 649,1121
    yield "furniture/bench", 620.0, 1152.0, z(620, 1152), 210, 1.0        # by the 55/56 playground
    yield "furniture/bench", 692.5, 1047.5, z(692.5, 1047.5), 215, 1.0    # open ground by blk 52, tree 690,1050
    yield "furniture/bench", 682.0, 1053.0, z(682, 1053), 215, 1.0        # tree 677,1062, clear of the lane
    yield "furniture/bench", 772.0, 1069.0, z(772, 1069), 200, 1.0        # blk 60 court, tree 770,1071
    yield "furniture/bench", 782.0, 1139.5, z(782, 1139.5), 305, 1.0      # Piers O'Mahony, tree 784,1137
    # playground gear at the two nodes
    yield "furniture/slide", 622.5, 1148.5, float(ground(622.5, 1148.5)) + .06, 300, 1.0
    yield "furniture/swing", 617.5, 1144.5, float(ground(617.5, 1144.5)) + .06, 30, 1.0
    yield "furniture/slide", 674.0, 1028.0, float(ground(674, 1028)) + .06, 130, 1.0
    yield "furniture/swing", 678.5, 1028.5, float(ground(678.5, 1028.5)) + .06, 310, 1.0
    # garden plants
    yield "trees/fruit", 708.5, 1125.5, float(ground(708.5, 1125.5)) + .05, 0, 1.0
    yield "trees/shrub", 712.5, 1131.5, float(ground(712.5, 1131.5)) + .05, 0, 1.0
    yield "trees/shrub", 771.5, 1169.5, float(ground(771.5, 1169.5)) + .05, 0, .9