"""c54_-21 - SW edge of Gorublyane, where the city thins into forest.
One long single-storey warehouse (w256368051) along the asphalt road
"Tsarichina polyana", a row of village houses between the warehouse and the
road, two forest tracks, a fenced yard at the NE corner. Details: gravel
loading apron + walkway to the road, pallets and drums, woodpiles, clotheslines,
two kitchen gardens with post-and-wire fences, yard fence with a gate,
benches and lamps on the pavement, a few parked working vehicles."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely import affinity
from ks import D, ground, rng, surfaces, cell_box

# ---- the warehouse's SE long wall: loading apron hangs on it
WB = (9063.2, -5743.4)                       # ring point B of w256368051
WU = (0.6992, 0.7166)                        # unit vector along B->C
WN = (0.7166, -0.6992)                       # outward normal (SE, toward the road)
APRON_T = (6.0, 62.0)                        # along the wall, metres
APRON_OFF = (0.5, 3.6)                       # out from the wall, metres
APRON_Z = 0.10                               # gravel sheet above terrain
WALK = ((9084.7, -5726.6), (9090.5, -5731.2))   # apron edge -> under the pavement
WALK_W = 2.0

# ---- yard of w219405275 (NE corner): open edges of the yard surface
YARD_FENCES = [((9189.8, -5788.6), (9200.0, -5778.7)),    # forest side, gate in the middle
               ((9200.0, -5778.7), (9200.0, -5786.1)),    # cell edge
               ((9192.3, -5800.0), (9190.0, -5797.9)),
               ((9190.0, -5797.9), (9194.0, -5794.6))]
YARD_GATE = (0.415, 0.585)                    # gap across the first fence, fraction of its length

# ---- clotheslines: (pole a, pole b), verified clear of the houses
LINES = [((9098.0, -5682.6), (9102.4, -5686.8)),      # behind w436160110
         ((9150.6, -5796.2), (9150.2, -5799.4)),      # west of m2915914200
         ((9077.9, -5732.1), (9075.1, -5734.9))]      # yard side of w436160078, over the apron
CLOTH = ("#cfc9ba", "#9db3bd", "#b8b2a4", "#8d9aa5")

# ---- woodpiles: (x, y, rot_deg, base dz); 1-2 on the apron, two by the houses
WOOD = [((9076.0, -5733.4), 45.7, APRON_Z),
        ((9103.0, -5705.4), 45.7, APRON_Z),
        ((9151.0, -5793.5), 12.0, 0.06),
        ((9195.5, -5786.5), 130.0, 0.06)]

# ---- kitchen gardens: (centre x, centre y, L, W, rot_deg, house side to leave open)
GARDENS = [((9118.8, -5692.4), 11.0, 5.0, 45.5, (9113.2, -5686.9)),    # w436160090, road side
           ((9158.8, -5791.6), 10.0, 4.5, 5.6, (9159.2, -5795.2))]     # m2915914200, north side

POST_W = 0.11                                 # fence post section
RAIL_R = 0.034                                # wooden rail radius
WIRE_R = 0.012                                # garden wire radius
FENCE_H = 1.5
GARDEN_H = 1.0
WOOD_COL = "#7a6a55"                          # weathered fence wood
POST_COL = "#84786a"
LOG_COL = "#7d6a52"
SOIL_COL = "#b3a088"                          # tilled earth, darker than the raw soil texture
BED_COL = "#a89478"
GRAVEL_COL = "#c9c9c5"                        # cool grey gravel, not the warm roof tone


def _pt(t, off):
    return (WB[0] + WU[0] * t + WN[0] * off, WB[1] + WU[1] * t + WN[1] * off)


def _fence(m, a, b, r, h=FENCE_H, step=2.4, gap=None):
    """Post-and-rail village fence from a to b; gap = (t0, t1) fractions left open."""
    L = math.dist(a, b)
    if L < 0.8: return
    segs = [(0.0, 1.0)] if not gap else [(0.0, gap[0]), (gap[1], 1.0)]
    for t0, t1 in segs:
        p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
        p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
        n = max(1, round(math.dist(p0, p1) / step))
        tops = []
        for i in range(n + 1):
            x = p0[0] + (p1[0] - p0[0]) * i / n
            y = p0[1] + (p1[1] - p0[1]) * i / n
            z = ground(x, y)
            m.box("wood", (x, y, z + h / 2 - 0.05), (POST_W, POST_W, h), r.uniform(0, 180), POST_COL, bottom=False)
            tops.append((x, y, z + h - 0.12))
        for j, hgt in enumerate((0.62, 1.18)):
            for i in range(len(tops) - 1):
                x0, y0, z0 = tops[i]; x1, y1, z1 = tops[i + 1]
                m.tube("wood", [(x0, y0, z0 - (FENCE_H - hgt - 0.12)), (x1, y1, z1 - (FENCE_H - hgt - 0.12))], RAIL_R, 4, WOOD_COL)
    if gap:                                     # gate: two posts and a cross brace
        p0 = (a[0] + (b[0] - a[0]) * gap[0], a[1] + (b[1] - a[1]) * gap[0])
        p1 = (a[0] + (b[0] - a[0]) * gap[1], a[1] + (b[1] - a[1]) * gap[1])
        for p in (p0, p1):
            z = ground(*p)
            m.box("wood", (p[0], p[1], z + 0.75), (0.11, 0.11, 1.6), 0, POST_COL, bottom=False)
        z0, z1 = ground(*p0) + 1.45, ground(*p1) + 1.45
        m.tube("metal_dark", [(p0[0], p0[1], z0), (p1[0], p1[1], z1)], 0.02, 4, "#6f6a60")
        m.tube("metal_dark", [(p0[0], p0[1], z0 - 0.75), (p1[0], p1[1], z1)], 0.016, 4, "#6f6a60")


def _clothesline(m, a, b, r):
    za, zb = ground(*a), ground(*b)
    for p, z in ((a, za), (b, zb)):
        m.tube("wood", [(p[0], p[1], z - 0.05), (p[0], p[1], z + 2.1)], 0.045, 5, "#8f8068")
    m.tube("metal_dark", [(a[0], a[1], za + 2.02), (b[0], b[1], zb + 2.02)], 0.007, 4, "#5c5850")
    d = math.dist(a, b)
    n = max(2, int(d / 1.6))
    for i in range(n):                          # a few pieces of laundry, muted
        t = (i + 0.5 + r.uniform(-0.15, 0.15)) / n
        if not 0.06 < t < 0.94: continue
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + 2.0 - 0.06
        w = r.uniform(0.9, 1.4) * (1 if r.random() < 0.72 else 0.6)
        h = r.uniform(0.85, 1.35)
        ang = math.atan2(b[1] - a[1], b[0] - a[0]) + r.uniform(-0.3, 0.3)
        ux, uy = math.cos(ang) * w / 2, math.sin(ang) * w / 2
        m.quad("fabric", (x - ux, y - uy, z), (x + ux, y + uy, z),
               (x + ux + r.uniform(-0.12, 0.12), y + uy, z - h), (x - ux + r.uniform(-0.12, 0.12), y - uy, z - h * r.uniform(0.88, 1.05)),
               color=r.choice(CLOTH))


def _woodpile(m, xy, rot, zb, r):
    """Cut firewood stacked log-ends out, 1.1 wide, ~0.95 high."""
    x, y = xy
    z = ground(x, y) + zb
    a = math.radians(rot)
    ux, uy = math.cos(a), math.sin(a)           # along the logs (outward)
    px, py = -uy, ux                            # across the pile
    rows = ((4, 0.115), (3, 0.105), (3, 0.10), (2, 0.095))
    for k, (cnt, rad) in enumerate(rows):
        zz = z + 0.12 + k * 0.21
        for i in range(cnt):
            off = (i - (cnt - 1) / 2) * 0.24
            cx, cy = x + px * off, y + py * off
            L = 0.5 + r.uniform(-0.06, 0.06)
            m.tube("bark", [(cx - ux * L / 2, cy - uy * L / 2, zz), (cx + ux * L / 2, cy + uy * L / 2, zz)], rad, 6, LOG_COL)
    for s in (-1, 1):                           # two side boards keep it tidy
        cx, cy = x + px * s * 0.62, y + py * s * 0.62
        m.box("wood", (cx, cy, z + 0.45), (0.62, 0.05, 0.9), rot, "#7c6c56", bottom=False)


def _pallets(m, xy, rot, r):
    x, y = xy
    z = ground(x, y) + APRON_Z
    for i in range(r.randint(3, 5)):
        m.box("wood", (x + r.uniform(-0.03, 0.03), y + r.uniform(-0.03, 0.03), z + 0.07 + i * 0.15),
              (1.2, 0.8, 0.14), rot + r.uniform(-4, 4), "#9a8468", bottom=False)


def _drum(m, xy, col, r):
    x, y = xy
    m.revolve("metal_dark", [(0.29, 0), (0.29, 0.84), (0.26, 0.86), (0.26, 0.88)], (x, y, ground(x, y) + APRON_Z), 12, col)


def _garden(m, spec, r):
    (cx, cy), L, W, rot, house = spec
    g = affinity.rotate(affinity.translate(sbox(-L / 2, -W / 2, L / 2, W / 2), cx, cy), rot, origin=(cx, cy))
    m.drape("soil", g, 0.10, 2.0, SOIL_COL)
    # three low beds along the long side
    a = math.radians(rot)
    for k in (-1, 0, 1):
        ox, oy = -math.sin(a) * k * 1.35, math.cos(a) * k * 1.35
        bed = affinity.rotate(affinity.translate(sbox(-L / 2 + 1.0, -0.22, L / 2 - 1.0, 0.22), cx + ox, cy + oy), rot, origin=(cx + ox, cy + oy))
        m.drape("soil", bed, 0.22, 2.0, BED_COL)
    # post-and-wire fence on three sides, gate side left open toward the house
    ring = list(g.exterior.coords)[:-1]
    hp = Point(*house)
    sides = []
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        sides.append((shapely.distance(hp, Point(*mid)), p, q))
    skip = min(sides)[0]
    for _, p, q in sides:
        if abs(shapely.distance(hp, Point(*((p[0] + q[0]) / 2, (p[1] + q[1]) / 2))) - skip) < 0.05: continue
        n = max(1, round(math.dist(p, q) / 1.9))
        tops = []
        for i in range(n + 1):
            x, y = p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n
            z = ground(x, y)
            m.tube("metal_dark", [(x, y, z), (x, y, z + GARDEN_H)], 0.024, 5, "#6a655c")
            tops.append((x, y, z + GARDEN_H - 0.12))
        for hgt in (0.42, 0.8):
            for i in range(len(tops) - 1):
                x0, y0, z0 = tops[i]; x1, y1, z1 = tops[i + 1]
                dz = GARDEN_H - 0.12 - hgt
                m.tube("metal_dark", [(x0, y0, z0 - dz), (x1, y1, z1 - dz)], WIRE_R, 4, "#6a655c")


def build(cell, m, lod):
    if lod: return                                # lod 1+: nothing, the props carry the distance
    r = rng(cell)
    sf = surfaces(cell)

    # --- warehouse loading apron, walkway to the road
    apron = affinity.rotate(affinity.translate(sbox(APRON_T[0], -APRON_OFF[1], APRON_T[1], -APRON_OFF[0]),
                                               WB[0], WB[1]),
                            math.degrees(math.atan2(WU[1], WU[0])), origin=(WB[0], WB[1]))
    # rotate about the wall start: the box above is laid along +x, then swung to the wall angle
    m.drape("gravel", apron, APRON_Z, 2.0, GRAVEL_COL)
    walk = LineString([WALK[0], WALK[1]]).buffer(WALK_W / 2, cap_style=2)
    m.drape("gravel", walk, APRON_Z + 0.005, 2.0, GRAVEL_COL)

    # --- pallets and drums on the apron
    _pallets(m, _pt(45.0, 1.3), 45.7, r)
    _pallets(m, _pt(11.0, 1.2), 45.7, r)
    _drum(m, _pt(60.0, 1.0), "#5c6b5a", r)
    _drum(m, _pt(8.5, 0.9), "#6e5a4c", r)

    # --- woodpiles
    for xy, rot, zb in WOOD:
        _woodpile(m, xy, rot, zb, r)

    # --- yard fence at the NE corner
    for i, (a, b) in enumerate(YARD_FENCES):
        _fence(m, a, b, r, gap=YARD_GATE if i == 0 else None)

    # --- clotheslines
    for a, b in LINES:
        _clothesline(m, a, b, r)

    # --- kitchen gardens
    for spec in GARDENS:
        _garden(m, spec, r)


def place(cell):
    g = ground
    # concrete lamps on the SE pavement, arm over the road
    for x, y, rot in ((9107.1, -5726.0, 133.3), (9114.4, -5719.1, 133.3),
                      (9134.7, -5696.4, 140.4), (9159.4, -5665.8, 132.4)):
        yield "lights/lamp_conc", x, y, g(x, y) + 0.13, rot, 1.0
    # bench and bin where the forest tracks meet the road end
    yield "furniture/bench", 9141.0, -5649.5, g(9141.0, -5649.5), 210.0, 1.0
    yield "furniture/bin_steel", 9142.8, -5649.3, g(9142.8, -5649.3), 20.0, 1.0
    # waste container and two bags by the warehouse apron
    yield "furniture/container", 9084.5, -5729.3, g(9084.5, -5729.3), 45.7, 1.0
    yield "furniture/trashbag", 9083.7, -5728.7, g(9083.7, -5728.7), 35.0, 0.95
    yield "furniture/trashbag", 9085.2, -5730.1, g(9085.2, -5730.1), 250.0, 1.1
    # small cabinet at the second track junction
    yield "furniture/cabinet_s", 9138.5, -5695.5, g(9138.5, -5695.5), 140.0, 1.0
    # working vehicles parked along the apron, wheels on the gravel
    for name, x, y in (("punto", 9081.8, -5728.0), ("ducato", 9088.8, -5720.8), ("wagon", 9101.2, -5708.2)):
        yield f"vehicles/{name}", x, y, g(x, y) + APRON_Z, 45.7, 1.0