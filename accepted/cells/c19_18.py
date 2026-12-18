"""c19_18: Krasno Selo North — the administrative strip east of pl. Vasrazhdane.

Tall 70s-90s blocks around a tram square, the ПГПСТТ school with a big worn
yard and basketball pitch, a clinic behind a fence, and the ministry block
r2215195 with an open inner courtyard. This module lays the worn footpaths
through the school yard and clinic gate, gravels the ministry courtyard and
its gates, adds planters there, and places the benches/bins the map data has
no points for (the square, the school and clinic gates, the ATM corner).
"""
import math
from shapely.geometry import Point
from ks import ground, rng
from props.furniture import _Site


def _track(m, pts, w=1.6, dz=.09, color="#b9c2cb"):
    """A worn dirt footpath following the terrain (above the yard patches, <= .06)."""
    m.ribbon("soil", pts, w, lambda xs, ys: ground(xs, ys) + dz, color)


def _planter(m, x, y, rot, w=1.2, d=1.2, h=.55):
    """Concrete planter box with a small kit shrub (no invented logos)."""
    from ks import kit
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + h / 2), (w, d, h), rot, "#9b968a")
    kit.add(m, "tree/shrub", 0, pos=(x, y, z + h - .15), rot=rot, scale=.38)


def build(cell, m, lod):
    r = rng(cell, "cells")
    # ---- school (ПГПСТТ) yard: worn paths gate -> gate, along the pitch edge
    _track(m, [(2031, 2174), (2032, 2182), (2035, 2189), (2039, 2194)], 1.6)   # west gate up
    _track(m, [(2039, 2194), (2046, 2188), (2055, 2186), (2065, 2184), (2070, 2184)], 1.6)   # along the pitch edge
    _track(m, [(2086, 2166), (2087, 2176), (2087, 2188), (2088, 2198)], 1.5)   # east gate strip
    # ---- clinic gate: short worn path in the fenced yard
    _track(m, [(2069, 2080), (2070, 2084), (2069, 2089)], 1.4, color="#b3bcc6")
    if lod == 0:
        # gravel aprons at the three gates and the clinic gate
        for x, y in [(2070, 2084), (2085.6, 2166), (2031, 2174), (2088, 2198)]:
            m.drape("gravel", Point(x, y).buffer(1.9, 8), .10, 2.0)
        # ---- ministry courtyard (open hole inside the r2215195 block)
        m.drape("gravel", Point(2121, 2053).buffer(4.0, 10), .08, 2.0)
        _track(m, [(2114, 2054), (2116, 2062), (2124, 2065), (2132, 2065), (2138, 2060), (2138, 2052)],
               1.8, dz=.07, color="#9db0c2")
        for x, y, rot in [(2113, 2058, 20), (2136, 2050, 200), (2122, 2046, 90), (2128, 2062, 265)]:
            _planter(m, x, y, rot + r.uniform(-8, 8))


def place(cell):
    S = _Site(cell)
    def z(x, y, c=None):
        c = c or S.cls(x, y)
        return S.z(x, y, c)

    # ---- tram square / clinic stop: bench + bin on the pavement, facing the road
    x, y = 2074.0, 2064.3
    yield "furniture/bench_iron", x, y, z(x, y), S.face(x, y), 1.0
    yield "furniture/bin_steel", x - 1.7, y + .1, z(x - 1.7, y + .1), 0, 1.0
    # ---- clinic yard gate: bin inside the fence
    yield "furniture/bin_steel", 2072.0, 2084.6, z(2072.0, 2084.6), 130, 1.0
    # ---- school east gate: bench on the pavement by the gate
    x, y = 2087.2, 2163.4
    yield "furniture/bench_iron", x, y, z(x, y), S.face(x, y, ("yard",)), 1.0
    yield "furniture/bin_steel", 2085.8, 2165.4, z(2085.8, 2165.4, "yard"), 300, 1.0
    # ---- ATM / square corner: bench on the pavement
    x, y = 2133.0, 2195.2
    yield "furniture/bench", x, y, z(x, y), S.face(x, y), 1.0
    # ---- ministry courtyard: two benches facing each other across the gravel
    for bx, by, fx, fy in [(2116, 2050, 2125, 2055), (2134, 2058, 2125, 2053)]:
        rot = math.degrees(math.atan2(fy - by, fx - bx))
        yield "furniture/bench", bx, by, float(ground(bx, by)) + .05, rot, 1.0