"""c58_-2: street and courtyards. The Мюнхен side of the Монетен двор yards:
old house cluster at the south-west end with worn footpaths between the plots
and low post-and-rail garden fences, garage and shed rows behind, service-road
spurs to the hall doors, and the yard-gate footway with the usual bench and bin.
Nothing invented: only paths, fences and furniture on ground that is empty."""
import math
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "industrial": 0.06, "bare": 0.06}


def z_at(x, y, sf):
    for c, d in _DZ.items():
        g = sf.get(c)
        if g is not None and g.contains(Point(x, y)):
            return float(ground(x, y)) + d
    return float(ground(x, y)) + 0.06


def worn(m, pts, w, mat="soil", dz=0.085):
    """A dirt footpath people actually take: a soft-edged strip draped on the terrain."""
    line = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, line, dz, 3.0, color="#a89a86")


def fence_run(m, a, b):
    """Post-and-rail yard fence: concrete posts every 2.5 m, three steel rails."""
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
    n = max(1, int(L // 2.5))
    for i in range(n + 1):
        x, y = a[0] + dx * i / n, a[1] + dy * i / n
        m.box("concrete", (x, y, float(ground(x, y)) + 0.55), (0.09, 0.09, 1.2), color="#b2aea5")
    for hgt in (0.45, 0.95, 1.42):
        m.tube("metal", [(a[0], a[1], float(ground(*a)) + hgt), (b[0], b[1], float(ground(*b)) + hgt)], 0.022, sides=4, color="#7d8388")


def build(cell, m, lod):
    if lod > 0:
        return
    # ---- house cluster at the south-west end: worn paths between the plots ----
    worn(m, [(9812, -1821), (9812, -1830), (9812, -1844), (9812, -1852), (9816, -1861), (9826, -1861)], 1.6)
    worn(m, [(9830, -1852), (9836, -1846), (9840, -1844)], 1.4)      # spur to the shed and garage row
    # ---- service-road spurs to the hall doors ----
    worn(m, [(9911.7, -1938.8), (9907, -1932), (9907, -1927)], 2.0)
    worn(m, [(9927.3, -1897.7), (9933, -1894), (9939, -1891)], 2.0)
    worn(m, [(9908.8, -1955.7), (9902, -1956), (9897, -1957)], 2.0)
    worn(m, [(9915.0, -1969.6), (9910, -1976), (9906, -1982)], 2.0)
    # ---- Фьодор Успенски side: Paperland depot door ----
    worn(m, [(9854, -1975), (9840, -1975), (9828, -1975)], 2.2, mat="gravel")
    # ---- yard-gate footway ----
    worn(m, [(9958.4, -1809.8), (9964.5, -1812.3), (9968, -1802.9)], 1.8, mat="soil", dz=0.05)
    # ---- low garden fences: plot A (the small house), plot B (two houses) ----
    fence_run(m, (9799, -1816.5), (9811, -1816.5))
    fence_run(m, (9799, -1816.5), (9799, -1829))
    fence_run(m, (9799, -1829), (9811, -1829))
    fence_run(m, (9814, -1824), (9831, -1824))
    fence_run(m, (9810, -1824), (9810, -1862))
    fence_run(m, (9831, -1824), (9831, -1847))
    fence_run(m, (9831, -1851), (9831, -1862))
    fence_run(m, (9810, -1862), (9831, -1862))


def place(cell):
    sf = surfaces(cell)

    def free(x, y):
        return R.push_out(x, y) or (x, y)
    # bench and bin on the footway by the yard gate
    x, y = free(9962.0, -1806.5)
    yield "furniture/bench_iron", x, y, z_at(x, y, sf), 115.0, 1.0
    x, y = free(9965.5, -1808.0)
    yield "furniture/bin_steel", x, y, z_at(x, y, sf), 0.0, 1.0
    # bench on the house-cluster path, between the two houses
    x, y = free(9812.0, -1844.5)
    yield "furniture/bench", x, y, z_at(x, y, sf), 90.0, 1.0
    x, y = free(9826.0, -1845.0)
    yield "furniture/bin_steel", x, y, z_at(x, y, sf), 0.0, 1.0
    # garden trees and shrubs on the house plots
    for nm, x, y, sc, rot in (("fruit", 9833, -1830, 0.76, 0), ("fruit", 9806, -1834, 0.84, 40),
                              ("shrub", 9820, -1825, 0.9, 0), ("shrub", 9828, -1860.8, 0.8, 90),
                              ("shrub_b", 9803, -1828, 0.9, 0)):
        x, y = free(x, y)
        yield "trees/" + nm, x, y, float(ground(x, y)) + 0.06, rot, sc