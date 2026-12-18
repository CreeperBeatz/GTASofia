"""c19_33 - the factory fringe south of bul. Iliyantzi: Valian OOD hall, the
small industrial shops on the west, the pond and its wood at the south-west,
the dormitory at the north-east and the parking by the road.

Details: a gravel footpath along the pond bank with benches, worn dirt lanes
between the factory gates, a gravel truck apron along Valian's south wall with
containers and a parked van, the dormitory yard with a clothesline, marked
bays and parked cars in the road-side parking.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box

from ks import ground, rng, surfaces

PAVE = .12
GRVL = .09
SOIL = .07
MARK = .10

_PADS = []


def _z(cell, x, y):
    z = float(ground(x, y))
    pt = Point(x, y)
    for g, dz in _PADS:
        if g.contains(pt):
            return z + dz
    return z


def _clothesline(m, pts, lod):
    """Wooden posts with two wire lines between them (lod 0 only)."""
    if lod != 0:
        return
    tops = []
    for x, y in pts:
        z = float(ground(x, y))
        m.box("wood", (x, y, z + .9), (.09, .09, 1.8))
        tops.append((x, y, z))
    for (ax, ay, az), (bx, by, bz) in zip(tops, tops[1:]):
        dx, dy = bx - ax, by - ay
        ln = math.hypot(dx, dy)
        rot = math.degrees(math.atan2(dy, dx))
        for h in (1.72, 1.35):
            m.box("metal", ((ax + bx) / 2, (ay + by) / 2, (az + bz) / 2 + h),
                  (ln, .025, .025), rot, bottom=False)


def build(cell, m, lod):
    r = rng(cell, "c19_33")
    step = 2.0 if lod == 0 else 8.0
    _PADS.clear()

    # --- pond footpath along the north bank of the water --------------------
    bank = LineString([(2018, 5050), (2058, 5048), (2092, 5049), (2112, 5046)])
    m.drape("gravel", bank.buffer(1.2, resolution=2), GRVL, step)
    _PADS.append((bank.buffer(1.2, resolution=2), GRVL))

    # --- kiosk by the water: small paved pad on its east side ---------------
    pad = box(2113.5, 5030, 2122.5, 5042)
    m.drape("paving", pad, PAVE, step)
    _PADS.append((pad, PAVE))

    # --- worn dirt lanes between the factory gates --------------------------
    hall = Polygon([(2065, 5265), (2048, 5089), (2067, 5087), (2068, 5078), (2081, 5077),
                    (2094, 5103), (2101, 5127), (2112, 5240), (2107, 5246), (2088, 5248),
                    (2089, 5256), (2078, 5257), (2079, 5264)])
    w1 = LineString([(2042, 5098), (2066, 5088), (2090, 5076), (2102, 5064)])
    w2 = LineString([(2110, 5058), (2124, 5050), (2133, 5047)])
    w3 = LineString([(2050, 5182), (2056, 5185)])
    for ln in (w1, w2, w3):
        m.drape("soil", ln.buffer(1.3, resolution=2).difference(hall), SOIL, step)

    # --- truck apron along Valian's south wall, gravel ----------------------
    apron = LineString([(2076, 5070), (2095, 5068), (2105, 5062)]).buffer(4.0, resolution=2)
    m.drape("gravel", apron.difference(hall), GRVL, step)
    _PADS.append((apron, GRVL))

    # --- dormitory yard: dirt pad south of the building ---------------------
    dorm = Polygon([(2146, 5190), (2139, 5174), (2147, 5169), (2155, 5186)])
    yard = Polygon([(2137.5, 5159), (2148, 5157.5), (2148.5, 5167.5), (2139, 5168)])
    m.drape("soil", yard.difference(dorm), SOIL, step)
    _PADS.append((yard, SOIL))
    _clothesline(m, [(2140, 5163), (2143.5, 5162.5), (2147, 5163.5)], lod)

    # --- parking by the road: bay markings (surface is already paved) -------
    # bays run north-south, 2.6 m wide, along y = 5021 .. 5015
    for k in range(14):
        x = 2162.5 + 2.6 * k
        za = float(ground(x, 5021.5)) + MARK
        zb = float(ground(x, 5015.5)) + MARK
        m.quad("marking", (x - .07, 5021.5, za), (x + .07, 5021.5, za),
               (x + .07, 5015.5, zb), (x - .07, 5015.5, zb))

    # dry grass patches to break up the big yard
    for i in range(7):
        cx = 2010 + r.uniform(0, 180)
        cy = 5060 + r.uniform(0, 130)
        g = Point(cx, cy).buffer(r.uniform(3, 8), resolution=1)
        if not shapely.intersects(g, shapely.union_all([hall, yard])):
            m.drape("grass_dry", g, .03, step)


def place(cell):
    r = rng(cell, "c19_33-props")
    g = ground

    # pond bank: benches facing the water, bins
    yield "furniture/bench", 2078., 5050.5, g(2078., 5050.5) + GRVL, 190., 1.0
    yield "furniture/bench", 2097., 5049.8, g(2097., 5049.8) + GRVL, 185., 1.0
    yield "furniture/bin_steel", 2082.5, 5050.8, g(2082.5, 5050.8) + GRVL, 20., 1.0
    yield "trees/shrub", 2036., 5051.5, g(2036., 5051.5), 0., .9
    yield "trees/shrub", 2065., 5050.5, g(2065., 5050.5), 0., 1.1

    # kiosk pad
    yield "furniture/bench", 2118.2, 5036., g(2118.2, 5036.) + PAVE, 270., 1.0
    yield "furniture/bin_steel", 2119.5, 5032.2, g(2119.5, 5032.2) + PAVE, 90., 1.0
    yield "furniture/info_board", 2115.5, 5040.5, g(2115.5, 5040.5) + PAVE, 90., 1.0

    # Valian yard: containers, bags, a parked van
    yield "furniture/container", 2100.5, 5096., g(2100.5, 5096.), 15., 1.0
    yield "furniture/container_green", 2103.5, 5100.5, g(2103.5, 5100.5), 15., 1.0
    yield "furniture/trashbag", 2098., 5092.5, g(2098., 5092.5), 40., 1.0
    yield "vehicles/ducato", 2099., 5110., g(2099., 5110.) + .02, 25., 1.0
    yield "furniture/bin_steel", 2093.5, 5070.5, g(2093.5, 5070.5) + GRVL, 20., 1.0

    # shop row at the north-west
    yield "furniture/bin_steel", 2032.5, 5180.5, g(2032.5, 5180.5), 30., 1.0
    yield "furniture/bench", 2046.5, 5170.5, g(2046.5, 5170.5), 20., 1.0

    # booth by the rail side
    yield "furniture/bin_steel", 2116.2, 5160., g(2116.2, 5160.), 90., 1.0
    yield "furniture/bike_rack", 2116.5, 5154.5, g(2116.5, 5154.5), 90., 1.0

    # dormitory yard
    yield "furniture/bench", 2141., 5165.5, g(2141., 5165.5) + SOIL, 20., 1.0
    yield "furniture/bin_steel", 2145.5, 5164.5, g(2145.5, 5164.5) + SOIL, 90., 1.0
    yield "trees/shrub", 2139.5, 5166., g(2139.5, 5166.), 0., .9
    yield "trees/shrub", 2147.5, 5165.5, g(2147.5, 5165.5), 0., 1.0

    # road-side parking: cars in the marked bays
    for k in range(14):
        if r.random() < .4:
            continue
        x = 2163.8 + 2.6 * k
        y = 5018.6
        nm = r.choice(("punto", "logan", "hatch", "compact", "saloon", "wagon", "suzuki", "vaz"))
        yield "vehicles/" + nm, x, y, g(x, y) + .02, 178. + r.uniform(-5, 5), 1.0
    yield "furniture/bin_steel", 2160.5, 5023.5, g(2160.5, 5023.5), 30., 1.0
    yield "trees/poplar", 2183., 5020., g(2183., 5020.), 0., 1.05