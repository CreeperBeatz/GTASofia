"""c30_-2 — бл.3А/3Б and бл.5 on the north-west corner, the brick row on Апостол Карамитев,
the supermarket by the stream, and the forest of Ловен парк to the west.
Courtyard life: worn soil paths door-to-bin, clotheslines in the yards, benches by the
sports court and in the forest, the little playground on the forest path."""
import math
import shapely
from shapely.geometry import LineString
from ks import D, ground, rng, surfaces, cell_box

# ---- worn soil paths: stairwell door -> out into the yard -> waste bin (from map data)
PATHS = [
    [(4321.4, -1924.6), (4320.4, -1922.6), (4337.3, -1904.8)],
    [(4365.5, -1861.1), (4364.4, -1859.2), (4344.1, -1848.2)],
    [(4376.0, -1844.8), (4374.8, -1843.0), (4344.1, -1848.2)],
    [(4387.1, -1829.4), (4385.9, -1827.6), (4398.4, -1798.8)],
]
PATH_W = 0.62               # half-width of the worn strip (1.24 m across)
PATH_DZ = 0.09              # above the terrain: over the grass it shows, under pavement it hides

# ---- clotheslines: (x, y, rot_deg) — two steel poles, sagging wire, a bit of laundry
LINES = [
    (4330.0, -1890.0, 30.0),
    (4388.0, -1986.0, 60.0),
]
# sand bed under the point-mapped playground on the forest path
PLAYS = [(4394.5, -1916.5, 4.5)]
SAND_TINTS = ("#e4e7e6", "#dae0df", "#d1d8d7")
LINE_L = 5.6                # pole-to-pole distance
LINE_H = 1.95               # wire height
CLOTH = ["#8fa0ac", "#c0b49a", "#75828d", "#a89878", "#5d6a76", "#b7ae99"]

_DZ = {"pavement": 0.13, "path_paved": 0.13, "path_unpaved": 0.02, "grass": 0.06,
       "yard": 0.06, "wood": 0.06, "playground": 0.06, "pitch": 0.06}


def _clothesline(m, x, y, rot, lod, r):
    """one line: two galvanised poles, a sagging wire and 2-4 pieces of laundry"""
    z = ground(x, y)
    a = math.radians(rot)
    ux, uy = math.cos(a), math.sin(a)
    h = LINE_L / 2
    x0, y0 = x - ux * h, y - uy * h
    x1, y1 = x + ux * h, y + uy * h
    z0 = ground(x0, y0) + LINE_H
    z1 = ground(x1, y1) + LINE_H
    for px, py, pz in ((x0, y0, z0), (x1, y1, z1)):
        m.tube("metal", [(px, py, pz - LINE_H - 0.06), (px, py, pz)], 0.04, 4, "#6d7276")
    pts = []
    for i in range(5):
        t = i / 4.0
        pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                    z0 + (z1 - z0) * t - 0.16 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, 0.02, 4, "#43464a")
    if lod == 0:                                   # small parts only up close
        n = r.randint(2, 4)
        for i in range(n):
            t = r.uniform(0.14, 0.86)
            w = r.uniform(0.40, 0.60)              # width along the wire
            hgt = r.uniform(0.50, 0.80)            # hanging length
            yaw = r.uniform(-0.35, 0.35)           # sheet turned a little off the wire
            cy, sy2 = math.cos(yaw), math.sin(yaw)
            ex = ux * cy - (-uy) * sy2             # width direction after the yaw
            ey = uy * cy - ux * sy2
            drop = r.uniform(0.0, 0.10)            # some hang a little lower
            wx = x0 + (x1 - x0) * t
            wy = y0 + (y1 - y0) * t
            wz = z0 + (z1 - z0) * t - 0.16 * math.sin(math.pi * t) - 0.02
            sway = r.uniform(-0.10, 0.10)          # a breath of wind
            sx, sy = -ey, ex
            m.quad("fabric",
                   (wx - ex * w / 2, wy - ey * w / 2, wz),
                   (wx + ex * w / 2, wy + ey * w / 2, wz),
                   (wx + ex * w / 2 + sx * sway, wy + ey * w / 2 + sy * sway, wz - hgt - drop),
                   (wx - ex * w / 2 + sx * sway, wy - ey * w / 2 + sy * sway, wz - hgt - drop),
                   color=r.choice(CLOTH))


def build(cell, m, lod):
    # worn paths: one union so overlapping strips never z-fight; off the asphalt, inside the cell
    box = cell_box(cell)
    g = shapely.union_all([LineString(p).buffer(PATH_W) for p in PATHS])
    g = g.intersection(box.buffer(-0.6))
    cw = surfaces(cell).get("carriageway")
    if cw is not None and not cw.is_empty:
        g = g.difference(cw.buffer(0.30))
    if not g.is_empty and g.area > 1.5:
        m.drape("soil", g, PATH_DZ, 2.0 if lod == 0 else 4.0)
    # sand bed under the playground, a little above the yard so nothing z-fights;
    # clipped to the cell so no geometry ever crosses the border
    for (px, py, pr) in PLAYS:
        bed = shapely.Point(px, py).buffer(pr, resolution=10).intersection(box)
        m.drape("sand", bed, 0.08, 2.0, rng(px, py, "sand").choice(SAND_TINTS))
    # clotheslines up close only
    if lod == 0:
        for (x, y, rot) in LINES:
            _clothesline(m, x, y, rot, lod, rng(x, y, "line"))


def place(cell):
    sf = surfaces(cell)

    def z(x, y):
        for k, g in sf.items():
            if g is not None and not g.is_empty and g.covers(shapely.Point(x, y)):
                return ground(x, y) + _DZ.get(k, 0.0)
        return ground(x, y) + 0.06                 # bare ground: the playground default

    # the sports court south of Апостол Карамитев: a bench at its north edge
    yield "furniture/bench", 4270.0, -1988.5, z(4270.0, -1988.5), 270.0, 1.0
    # forest bench in a clearing
    yield "furniture/bench", 4232.0, -1858.0, z(4232.0, -1858.0), 40.0, 1.0
    # bench in the yard east of бл.3А
    yield "furniture/bench", 4345.0, -1897.0, z(4345.0, -1897.0), 170.0, 1.0
    # bin by the supermarket entrance
    yield "furniture/bin_steel", 4390.0, -1988.0, z(4390.0, -1988.0), 0.0, 1.0
    # the little playground on the forest path (map node 4394,-1917)
    yield "furniture/swing", 4393.0, -1918.0, ground(4393.0, -1918.0) + 0.08, 45.0, 1.0
    yield "furniture/slide", 4396.2, -1915.0, ground(4396.2, -1915.0) + 0.08, 0.0, 1.0