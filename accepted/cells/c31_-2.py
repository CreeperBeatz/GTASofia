"""c31_-2 — the dense courtyard block between Апостол Карамитев and бул. Д-р Г. М. Димитров.
What a resident's eye adds: worn soil paths from every stairwell door to the waste bins,
clotheslines strung across the yards, and the small playgrounds the map marks as points.
All sizes in metres; colours muted; everything deterministic via rng(x, y, topic)."""
import math
import shapely
from shapely.geometry import LineString
from ks import D, ground, rng, surfaces, cell_box

# ---- worn soil paths: stairwell door -> out into the yard -> waste bin (from map data)
PATHS = [
    [(4463.0, -2009.8), (4463.0, -2012.0), (4446.9, -2065.4)],
    [(4442.1, -1954.6), (4441.1, -1952.7), (4419.7, -1950.8)],
    [(4459.9, -1947.4), (4458.8, -1945.5), (4419.7, -1950.8)],
    [(4477.1, -1937.8), (4476.0, -1935.9), (4490.5, -1908.4)],
    [(4491.9, -1925.0), (4490.8, -1923.1), (4490.5, -1908.4)],
    [(4507.1, -1916.6), (4506.0, -1914.6), (4490.5, -1908.4)],
    [(4552.6, -1914.0), (4551.6, -1912.0), (4578.6, -1888.6)],
    [(4568.2, -1905.8), (4567.2, -1903.9), (4578.6, -1888.6)],
    [(4583.9, -1894.8), (4582.9, -1892.8), (4578.6, -1888.6)],
    [(4600.3, -1886.2), (4599.3, -1884.3), (4578.6, -1888.6)],
    [(4616.1, -1878.0), (4615.1, -1876.0), (4619.3, -1858.0)],
    [(4489.2, -1864.4), (4488.2, -1862.4), (4455.8, -1874.5)],
    [(4504.6, -1856.8), (4503.6, -1854.8), (4543.5, -1831.9)],
    [(4452.6, -1858.4), (4453.5, -1860.4), (4455.8, -1874.5)],
    [(4524.4, -1856.2), (4523.4, -1854.2), (4543.5, -1831.9)],
    [(4540.9, -1848.0), (4539.9, -1846.1), (4543.5, -1831.9)],
    [(4557.1, -1840.0), (4556.1, -1838.0), (4543.5, -1831.9)],
    [(4572.1, -1829.9), (4571.2, -1828.0), (4543.5, -1831.9)],
    [(4588.2, -1822.0), (4587.2, -1820.0), (4543.5, -1831.9)],
]
PATH_W = 0.62               # half-width of the worn strip (1.24 m across)
PATH_DZ = 0.09              # above the terrain: over the grass it shows, under pavement it hides

# ---- clotheslines: (x, y, rot_deg) — two steel poles, sagging wire, a bit of laundry
LINES = [
    (4518.0, -1896.0, 90.0),
    (4460.0, -1860.0, 30.0),
    (4552.0, -1868.0, 60.0),
    (4480.0, -1957.0, 20.0),
]
# sand beds under the point-mapped playgrounds (the areas module only draws mapped ones);
# the node at 4405.9,-1850.6 falls inside the little shed, so its bed sits on the grass south of it;
# the node at 4540.2,-1800.3 is on the cell border, so its bed is pulled a little south
PLAYS = [(4404.0, -1841.5, 4.2), (4498.0, -1961.5, 4.5), (4562.5, -1876.5, 3.5), (4540.0, -1802.4, 3.6)]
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
    # sand beds under the playgrounds, a little above the yard so nothing z-fights;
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

    def zp(x, y):                                  # on top of the sand bed built in build()
        return ground(x, y) + 0.08

    # playground on the grass south of the little shed at 4407,-1850
    # (the map node 4405.9,-1850.6 falls inside the shed's footprint)
    yield "furniture/swing", 4403.0, -1840.0, zp(4403.0, -1840.0), 30.0, 1.0
    yield "furniture/slide", 4405.6, -1842.5, zp(4405.6, -1842.5), 0.0, 1.0
    yield "furniture/climbing_frame", 4401.8, -1843.0, zp(4401.8, -1843.0), 0.0, 1.0
    yield "furniture/bench", 4408.5, -1840.0, z(4408.5, -1840.0), 160.0, 1.0
    yield "furniture/bin_steel", 4400.5, -1844.5, z(4400.5, -1844.5), 0.0, 1.0
    # playground in the yard between бл.18А and the 4-storey
    yield "furniture/swing", 4496.5, -1963.0, zp(4496.5, -1963.0), 30.0, 1.0
    yield "furniture/slide", 4499.7, -1960.0, zp(4499.7, -1960.0), 0.0, 1.0
    # playground on the grass by бл.19
    yield "furniture/swing", 4564.5, -1874.0, zp(4564.5, -1874.0), 90.0, 1.0
    yield "furniture/slide", 4561.0, -1879.0, zp(4561.0, -1879.0), 0.0, 1.0
    # playground at the north edge of the cell (map node 4540.2,-1800.3 sits on the border)
    yield "furniture/swing", 4538.8, -1801.6, zp(4538.8, -1801.6), 0.0, 1.0
    yield "furniture/slide", 4541.2, -1802.6, zp(4541.2, -1802.6), 0.0, 1.0