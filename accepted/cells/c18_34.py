"""c18_34 - bul. Rozen west side: blk. 60 slab, blk. 46 tower, the Nikola Kolev
substation, two shop rows by the tram, the kiosk and the Maxi hypermarket.

Courtyard life: an entrance plaza at the foot of blk. 60 with benches and bike
racks, a worn walk along the slab between the old trees, the fenced substation
yard with its gravel apron, a bollard-edged apron under blk. 46, a small plaza
by the kiosk, and the marked Maxi car park on its west side.
"""
import math

import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box

from ks import ground, rng, surfaces

PAVE = .13   # paved areas sit this much above terrain (the ground grass is at .06)
GRVL = .11
MARK = .18

# ---------------------------------------------------------------- helpers
def _z(cell, x, y):
    """Ground + pad height where a prop stands on one of my paved pads."""
    z = float(ground(x, y))
    pt = Point(x, y)
    for g, dz in _PADS:
        if g.contains(pt):
            return z + dz
    return z


# pad polygons, filled by build(); used by place() for correct prop height
_PADS = []

# ---------------------------------------------------------------- geometry
def build(cell, m, lod):
    r = rng(cell, "c18_34")
    step = 2.0 if lod == 0 else 8.0
    _PADS.clear()

    # --- blk. 60: entrance plaza at the south foot of the slab -------------
    plaza = Polygon([(1819, 5199.5), (1849, 5205.5), (1847.5, 5212.5), (1818, 5206)])
    m.drape("paving_slab", plaza, PAVE, step)
    _PADS.append((plaza, PAVE))

    # walk along the east side of the slab, up towards the tower
    walk = LineString([(1841, 5213), (1844, 5250), (1846, 5290), (1845, 5322), (1842, 5346)])
    m.drape("paving", walk.buffer(1.0, resolution=2), PAVE, step)
    # spur from the walk to the substation gate (the OSM fence w671984708 is already there)
    m.drape("gravel", LineString([(1846, 5278), (1853, 5278)]).buffer(1.0, resolution=2), GRVL, step)

    # --- blk. 46 tower: apron on its south side ----------------------------
    apron = LineString([(1872, 5336), (1899, 5331)]).buffer(2.2, resolution=2)
    m.drape("paving", apron, PAVE, step)
    _PADS.append((apron, PAVE))

    # --- substation: gravel yard inside the fenced perimeter (w671984708) ----
    sub = Polygon([(1860, 5269), (1859, 5260), (1874, 5257), (1875, 5266), (1878, 5266),
                   (1884, 5303), (1873, 5305), (1870, 5286), (1860, 5288), (1857, 5269)])
    m.drape("gravel", sub.buffer(2.2), GRVL, step)

    # --- kiosk plaza, east of the two shop rows ----------------------------
    pad = box(1966, 5204, 1976.5, 5224)
    m.drape("paving", pad, PAVE, step)
    _PADS.append((pad, PAVE))

    # --- Maxi: marked car park on the west side -----------------------------
    A = np.array([1943.5, 5267.])           # west of the OSM property fence w464544995
    B = np.array([1953.5, 5315.])           # (the fence runs (1945,5265)->(1955,5316))
    u = (B - A) / np.linalg.norm(B - A)     # along the facade
    n = np.array([-u[1], u[0]])             # away from the building (west)
    lot = Polygon([A, B, B + 7.5 * n, A + 7.5 * n])
    m.drape("asphalt", lot, GRVL, step)
    # bay divider markings, bays 2.6 m wide, 5 m deep
    for k in range(18):
        t = 2.5 + 2.6 * k
        if t > 48:
            break
        p = A + t * u
        q = p + 5.0 * n
        ca, cb = p - .07 * u, p + .07 * u
        da, db = q - .07 * u, q + .07 * u
        za = float(ground(p[0], p[1])) + MARK
        zb = float(ground(q[0], q[1])) + MARK
        m.quad("marking", (ca[0], ca[1], za), (cb[0], cb[1], za),
               (db[0], db[1], zb), (da[0], da[1], zb))
    _PADS.append((lot, GRVL))

    # a couple of dry-grass patches to break up the yard (deterministic)
    for i in range(6):
        cx = 1806 + r.uniform(0, 186)
        cy = 5206 + r.uniform(0, 188)
        g = Point(cx, cy).buffer(r.uniform(3, 7), resolution=1)
        if not shapely.intersects(g, shapely.union_all([plaza, apron, lot])):
            m.drape("grass_dry", g, .09, step)


def place(cell):
    r = rng(cell, "c18_34-props")
    g = ground

    # blk. 60 plaza
    yield "furniture/bench", 1825., 5204.2, g(1825., 5204.2) + PAVE, 15., 1.0
    yield "furniture/bench", 1836., 5207.5, g(1836., 5207.5) + PAVE, 340., 1.0
    yield "furniture/bin_steel", 1830.5, 5207.5, g(1830.5, 5207.5) + PAVE, 20., 1.0
    yield "furniture/bin_steel", 1841.5, 5205.8, g(1841.5, 5205.8) + PAVE, 200., 1.0
    yield "furniture/bike_rack", 1822., 5204., g(1822., 5204.) + PAVE, 80., 1.0
    yield "furniture/bike_rack", 1824.3, 5204.6, g(1824.3, 5204.6) + PAVE, 80., 1.0
    yield "trees/shrub", 1834., 5210.5, g(1834., 5210.5) + PAVE, 0., .8
    yield "trees/shrub", 1846.2, 5210., g(1846.2, 5210.), 0., .9

    # walk along the slab
    yield "furniture/bin_steel", 1844.5, 5252., g(1844.5, 5252.) + PAVE, 30., 1.0
    yield "furniture/bench", 1847.6, 5301., g(1847.6, 5301.), 270., 1.0
    yield "furniture/trashbag", 1852.5, 5276., g(1852.5, 5276.), 40., 1.0

    # blk. 46 apron: bollards on the outer edge, benches under the trees
    for i in range(8):
        t = i / 7.
        x = 1871.5 + t * 26.5
        y = 5329.8 - t * 4.0
        yield "furniture/bollard", x, y, g(x, y), 0., 1.0
    yield "furniture/bench", 1878., 5331.5, g(1878., 5331.5) + PAVE, 10., 1.0
    yield "furniture/bench", 1890., 5330.2, g(1890., 5330.2) + PAVE, 350., 1.0
    yield "furniture/bin_steel", 1884., 5330.8, g(1884., 5330.8) + PAVE, 90., 1.0

    # kiosk plaza
    yield "furniture/bench", 1970.2, 5213., g(1970.2, 5213.) + PAVE, 270., 1.0
    yield "furniture/bin_steel", 1971.5, 5207.5, g(1971.5, 5207.5) + PAVE, 90., 1.0
    yield "furniture/info_board", 1968.6, 5221.5, g(1968.6, 5221.5) + PAVE, 180., 1.0
    yield "furniture/bike_rack", 1973.5, 5217.5, g(1973.5, 5217.5) + PAVE, 90., 1.0
    yield "furniture/postbox", 1967.9, 5206.2, g(1967.9, 5206.2) + PAVE, 270., 1.0

    # Maxi car park: mostly full, a few gaps
    A = np.array([1943.5, 5267.]); B = np.array([1953.5, 5315.])
    u = (B - A) / np.linalg.norm(B - A)
    n = np.array([-u[1], u[0]])
    cars = ("punto", "logan", "hatch", "compact", "saloon", "wagon", "q7", "tucson",
            "suzuki", "vaz", "minivan", "merc", "hatch5", "ducato")
    for k in range(18):
        t = 2.5 + 2.6 * k + 1.3
        if t > 48 or r.random() < .35:
            continue
        p = A + t * u + 2.7 * n
        yield "vehicles/" + r.choice(cars), p[0], p[1], g(p[0], p[1]) + .12, \
            math.degrees(math.atan2(u[1], u[0])) + 180. + r.uniform(-4, 4), 1.0
    yield "furniture/bin_steel", 1949.5, 5311.5, g(1949.5, 5311.5) + GRVL, 90., 1.0

    # service yard east of Maxi
    yield "furniture/container", 1992.5, 5305.5, g(1992.5, 5305.5), 95., 1.0
    yield "furniture/container_green", 1996.2, 5309.5, g(1996.2, 5309.5), 95., 1.0
    yield "furniture/trashbag", 1994.5, 5301.5, g(1994.5, 5301.5), 40., 1.0