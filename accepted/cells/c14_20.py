"""Cell c14_20 — the west end of bul. Александър Стамболийски: tram line, Мост на героите
over the canal, 1930s brick rows to the south, the old low-house quarter west and north,
courtyards and garages between. The map gives trees, poles and one bus stop; this file adds
the small stuff that makes a quarter look lived-in: courtyard and canal-side benches, garden
picnic tables in the old quarter, bags beside the waste containers, planters by the office
and the hotel, two clotheslines and three garden sheds (build())."""
import math
from ks import D, ground, rng, surfaces, roads

# ---- surface lift: same convention as the furniture module -------------------
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}

def _cls(x, y, sf):
    from shapely.geometry import Point
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and g.covers(pt):
            return k
    return None

def place(cell):
    sf = surfaces(cell)
    r = rng("c14_20", "props")
    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(x, y, sf), 0.0)
    out = []
    def add(name, x, y, rot, sc=1.0):
        out.append((f"furniture/{name}", x, y, round(z(x, y), 2), rot, sc))

    # ---- benches: courtyards, old quarter, canal side, bus stop -------------
    add("bench", 1097, 2552, r.uniform(-6, 6))                     # central court, by the parking
    add("bench", 1104, 2557, 270 + r.uniform(-8, 8))               # facing the parking
    add("bench", 1030, 2560, r.uniform(-6, 6))                     # old quarter, faces the street
    add("bench", 1021, 2580, 180 + r.uniform(-10, 10))             # north-west garden
    add("bench", 1080, 2417, 90 + r.uniform(-10, 10))              # south court, faces the block
    add("bench", 1190, 2415, 35 + r.uniform(-6, 6))                # bus stop corner pavement
    add("bench", 1160, 2555, r.uniform(-5, 5))                     # canal side, faces the water
    add("bin_steel", 1191, 2416, r.uniform(0, 360))                # by the bus stop bench

    # ---- picnic tables in the old-quarter gardens ---------------------------
    add("picnic_table", 1035, 2535, r.uniform(0, 360))
    add("picnic_table", 1017, 2578, r.uniform(0, 360))
    add("picnic_table", 1095, 2528, r.uniform(0, 360))             # central court

    # ---- bags that did not fit into the containers (west, by the disposal) --
    add("trashbag", 1024.5, 2478.5, r.uniform(0, 360), r.uniform(.85, 1.1))
    add("trashbag", 1022.8, 2478.2, r.uniform(0, 360), r.uniform(.85, 1.1))

    # ---- concrete planters: office front and the hotel entry ----------------
    add("block", 1150, 2474, r.uniform(0, 360))
    add("block", 1160, 2474, r.uniform(0, 360))
    add("block", 1130, 2590, r.uniform(0, 360))
    add("block", 1150, 2590, r.uniform(0, 360))
    return out

# ===============================================================================
#  built details: clotheslines and garden sheds
# ===============================================================================
_CLOTH = ("#dcd8ce", "#b9c3c9", "#d8cfae", "#c9b8b4", "#aeb6a8", "#e3e0d6", "#c4ccd2")
_SHED_WALL = ("wood", "clinker", "wood")
_SHED_ROOF = ("roof_bitumen", "roof_metal", "roof_bitumen")

def _tube(m, mat, p0, p1, rad, sides=6, color=None):
    m.tube(mat, [p0, p1], rad, sides=sides, color=color)

def _clothesline(m, a, b, n_cloth, seed):
    """Two wooden poles, two sagging wires, laundry hanging between them."""
    r = rng("c14_20", "line", seed)
    za, zb = float(ground(*a)), float(ground(*b))
    H, sag = 2.15, .06
    for (px, py), pz in ((a, za), (b, zb)):
        _tube(m, "wood", (px, py, pz - .12), (px, py, pz + H), .05, 6, "#6f6252")
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy); ux, uy = dx / L, dy / L          # along the line
    nx, ny = -uy, ux                                          # normal (laundry faces)
    for h in (1.95, 1.55):
        pts = []
        for i in range(5):
            t = i / 4
            pts.append((a[0] + dx * t, a[1] + dy * t,
                        za + (zb - za) * t + h - sag * math.sin(math.pi * t)))
        m.tube("metal_dark", pts, .012, sides=4, color="#4a4741")
    for i in range(n_cloth):
        t = .12 + .76 * (i + r.uniform(-.12, .12)) / max(1, n_cloth - 1) if n_cloth > 1 else .5
        t = min(.9, max(.1, t))
        wx = a[0] + dx * t; wy = a[1] + dy * t
        wz = za + (zb - za) * t + 1.55 - sag * math.sin(math.pi * t)   # hangs from the lower wire
        w = r.uniform(.5, .68); hgt = r.uniform(.68, .86)
        col = _CLOTH[r.randrange(len(_CLOTH))]
        for s in (-.015, .015):                               # two-sided, 3 cm apart
            p1 = (wx - ux * w / 2 + nx * s, wy - uy * w / 2 + ny * s, wz - .02)
            p2 = (wx + ux * w / 2 + nx * s, wy + uy * w / 2 + ny * s, wz - .02)
            p3 = (wx + ux * w / 2 + nx * s, wy + uy * w / 2 + ny * s, wz - hgt)
            p4 = (wx - ux * w / 2 + nx * s, wy - uy * w / 2 + ny * s, wz - hgt)
            m.quad("fabric", p1, p2, p3, p4, color=col)

def _shed(m, cx, cy, w, d, h, seed):
    """One old-quarter garden shed: plank/brick walls, gable roof, door, small window."""
    r = rng("c14_20", "shed", seed)
    g = [float(ground(cx + sx * w / 2, cy + sy * d / 2)) for sx in (-1, 1) for sy in (-1, 1)]
    gz = sum(g) / 4
    ov, rise = .18, .62
    wall = _SHED_WALL[r.randrange(len(_SHED_WALL))]
    roof = _SHED_ROOF[r.randrange(len(_SHED_ROOF))]
    wc = "#8a7a63" if wall == "wood" else "#96604e"
    rc = "#5d5852" if roof == "roof_bitumen" else "#7e8286"
    ex, ey = w / 2 + ov, d / 2 + ov                          # eave half-extents
    zc0 = min(g) - .12                                       # wall bottoms sink a little
    c = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    bot = [zc0 + (g[i] - min(g)) * .5 for i in range(4)]
    for i in range(4):                                       # wall quads, corners follow ground
        x0, y0 = cx + c[i][0], cy + c[i][1]
        x1, y1 = cx + c[(i + 1) % 4][0], cy + c[(i + 1) % 4][1]
        m.quad(wall, (x0, y0, bot[i]), (x1, y1, bot[(i + 1) % 4]),
               (x1, y1, gz + h), (x0, y0, gz + h), color=wc)
    zr = gz + h + rise                                       # ridge
    m.quad(roof, (cx - ex, cy - ey, gz + h), (cx + ex, cy - ey, gz + h),
           (cx + ex, cy, zr), (cx - ex, cy, zr), color=rc)   # south slope
    m.quad(roof, (cx + ex, cy + ey, gz + h), (cx - ex, cy + ey, gz + h),
           (cx - ex, cy, zr), (cx + ex, cy, zr), color=rc)   # north slope
    for s in (-1, 1):                                        # gable walls + barge boards
        xw = cx + s * w / 2
        m.tri(wall, [(xw, cy - d / 2, gz + h), (xw, cy + d / 2, gz + h), (xw, cy, zr)], color=wc)
        xe = cx + s * ex
        m.tri(roof, [(xe, cy - ey, gz + h), (xe, cy + ey, gz + h), (xe, cy, zr + .02)], color=rc)
    # door on the south face, 2 cm out; small window on the east face
    dw, dh = .8, 1.9
    xd = cx + r.uniform(-w / 6, w / 6)
    m.quad("door", (xd - dw / 2, cy - d / 2 - .02, gz - .05), (xd + dw / 2, cy - d / 2 - .02, gz - .05),
           (xd + dw / 2, cy - d / 2 - .02, gz + dh), (xd - dw / 2, cy - d / 2 - .02, gz + dh), color="#5f5347")
    m.quad("glass", (cx + w / 2 + .02, cy - .3, gz + 1.5), (cx + w / 2 + .02, cy + .3, gz + 1.5),
           (cx + w / 2 + .02, cy + .3, gz + 2.0), (cx + w / 2 + .02, cy - .3, gz + 2.0), color="#9fb0ad")

def build(cell, m, lod):
    _clothesline(m, (1094, 2552), (1105, 2552), 6, 1)        # central court, by the parking
    _clothesline(m, (1045, 2528), (1057, 2528), 5, 2)        # old-quarter garden
    _shed(m, 1016.7, 2527, 2.6, 3.2, 2.3, 1)
    _shed(m, 1042, 2592, 2.4, 2.8, 2.2, 2)
    _shed(m, 1136, 2586, 2.6, 3.2, 2.3, 3)