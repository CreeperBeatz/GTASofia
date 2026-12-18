"""c19_34 - the heavy industry side: Zavod 8-mi mart, Modna kashta Agresia,
the two big warehouses and the small workshops along bul. Rozen's service road.

Details: a gravel truck apron following Zavod 8's south wall with containers
and parked vans, worn dirt paths through the workshop cluster, a gravel pad
around the little 8-storey tower, a bench corner by the old brick building,
bins and shrubs in the strip between Agresia and the low canteen block.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box

from ks import ground, rng, surfaces

GRVL = .05
SOIL = .07

_PADS = []


def _z(cell, x, y):
    z = float(ground(x, y))
    pt = Point(x, y)
    for g, dz in _PADS:
        if g.contains(pt):
            return z + dz
    return z


def build(cell, m, lod):
    r = rng(cell, "c19_34")
    step = 2.0 if lod == 0 else 8.0
    _PADS.clear()

    zavod8 = Polygon([(2058, 5275), (2075, 5268), (2079, 5274), (2100, 5266), (2103, 5255),
                      (2114, 5250), (2118, 5247), (2131, 5239), (2136, 5255), (2148, 5252),
                      (2127, 5211), (2148, 5198), (2199, 5306), (2166, 5316), (2162, 5305),
                      (2146, 5309), (2145, 5304), (2090, 5317), (2069, 5316)])
    w355 = Polygon([(2076, 5387), (2064, 5331), (2110, 5321), (2123, 5376)])
    tower = Polygon([(2037, 5282), (2038, 5291), (2029, 5292), (2028, 5283)])

    # --- truck apron south-west of Zavod 8, between its wall and the strip --
    strip500 = Polygon([(2058, 5189), (2065, 5259), (2057, 5260), (2050, 5190)])
    apron = LineString([(2052, 5268), (2068, 5266)]).buffer(4.5, resolution=2)
    m.drape("gravel", apron.difference(zavod8).difference(strip500), GRVL, step)
    _PADS.append((apron, GRVL))

    # --- gravel pad around the little tower (north of the service road) -----
    tp = box(2019, 5281, 2047, 5299).difference(tower.buffer(.4))
    m.drape("gravel", tp, GRVL, step)
    _PADS.append((box(2019, 5281, 2047, 5299), GRVL))

    # --- worn dirt paths through the workshop cluster ------------------------
    p1 = LineString([(2010, 5262), (2022, 5257), (2032, 5256)])
    p2 = LineString([(2006, 5321), (2030, 5322), (2052, 5321)])
    p3 = LineString([(2018, 5264), (2026, 5271), (2032, 5276)])
    for ln in (p1, p2, p3):
        m.drape("soil", ln.buffer(1.4, resolution=2), SOIL, step)
    _PADS.append((p2.buffer(1.4, resolution=2), SOIL))

    # --- truck manoeuvring strip south of warehouse w208664355 ---------------
    strip = LineString([(2066, 5327), (2092, 5322), (2108, 5319)]).buffer(3.2, resolution=2)
    m.drape("gravel", strip.difference(w355), GRVL, step)

    # dry grass patches to break up the yards
    for i in range(8):
        cx = 2006 + r.uniform(0, 188)
        cy = 5206 + r.uniform(0, 188)
        g = Point(cx, cy).buffer(r.uniform(3, 8), resolution=1)
        if not shapely.intersects(g, shapely.union_all([zavod8, w355, tower, apron, tp])):
            m.drape("grass_dry", g, .03, step)


def place(cell):
    r = rng(cell, "c19_34-props")
    g = ground

    # Zavod 8 apron: vans, containers, bags
    yield "vehicles/ducato", 2062., 5268., g(2062., 5268.) + .02, 250., 1.0
    yield "vehicles/ducato", 2068., 5266., g(2068., 5266.) + .02, 255., 1.0
    yield "furniture/container", 2054., 5266., g(2054., 5266.), 20., 1.0
    yield "furniture/container_green", 2117., 5242.5, g(2117., 5242.5), 30., 1.0
    yield "furniture/trashbag", 2058., 5270., g(2058., 5270.), 40., 1.0
    yield "furniture/bin_steel", 2072., 5268., g(2072., 5268.) + GRVL, 20., 1.0
    yield "furniture/bin_steel", 2099., 5253.5, g(2099., 5253.5), 20., 1.0

    # tower pad
    yield "furniture/bin_steel", 2042.5, 5290., g(2042.5, 5290.) + GRVL, 90., 1.0
    yield "trees/shrub", 2023., 5295.5, g(2023., 5295.5), 0., 1.0
    yield "trees/shrub", 2044.5, 5283.5, g(2044.5, 5283.5), 0., .8
    yield "vehicles/hatch", 2031., 5296.5, g(2031., 5296.5) + .02, 10., 1.0

    # workshop cluster paths
    yield "furniture/trashbag", 2019.5, 5256., g(2019.5, 5256.), 120., 1.0
    yield "trees/shrub", 2025.5, 5258.5, g(2025.5, 5258.5), 0., .9
    yield "vehicles/vaz", 2014., 5264.5, g(2014., 5264.5) + .02, 75., 1.0

    # strip between Agresia and the canteen block
    yield "furniture/bin_steel", 2015., 5321., g(2015., 5321.) + SOIL, 20., 1.0
    yield "furniture/bin_steel", 2040., 5322., g(2040., 5322.) + SOIL, 200., 1.0
    yield "trees/shrub", 2025., 5324.5, g(2025., 5324.5), 0., 1.0
    yield "trees/shrub", 2047.5, 5323., g(2047.5, 5323.), 0., .85
    yield "furniture/trashbag", 2035., 5320., g(2035., 5320.), 40., .9

    # brick building corner (old part of the works)
    yield "furniture/bench", 2003.5, 5249.5, g(2003.5, 5249.5), 20., 1.0
    yield "furniture/bin_steel", 2006.5, 5250.5, g(2006.5, 5250.5), 90., 1.0
    yield "trees/shrub", 2000.5, 5248., g(2000.5, 5248.), 0., .9
    yield "trees/shrub", 2009.5, 5252.5, g(2009.5, 5252.5), 0., 1.0

    # warehouse strip: a parked truck between the trees
    yield "vehicles/ducato", 2090., 5324.5, g(2090., 5324.5) + .02, 165., 1.0
    yield "furniture/bin_steel", 2078., 5326.5, g(2078., 5326.5), 30., 1.0

    # bus shelter by the service road
    yield "furniture/shelter", 2012., 5273.5, g(2012., 5273.5), 15., 1.0
    yield "furniture/bin_steel", 2015.5, 5273., g(2015.5, 5273.), 90., 1.0