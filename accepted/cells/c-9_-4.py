"""c-9_-4: quiet hill-side houses (Div kesten, Bukara, Mecha polyana, Panoramen pat).
Details the ground modules do not know: an active construction site (soil and gravel
mounds, stacked blocks), the little stream that crosses the cell as a water ribbon
with gravel banks, and a stone seat wall at the panorama bend of Panoramen pat."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng

SITE = [(-3433.8, -2299.8), (-3445.4, -2338.2), (-3437.2, -2341.4), (-3416.9, -2311.4)]
STREAMS = ("w673990397", "w673990398", "w673990396")
SEAT = (-3433.0, -2360.0, -20.0)    # x, y, heading of the panorama seat wall

def _blob(r, cx, cy, rad, n=9, k=.3):
    """irregular mound outline around cx, cy"""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n + r.uniform(-.2, .2)
        q = rad * (1 - k + k * 2 * r.random())
        out.append((cx + q * math.cos(a), cy + q * math.sin(a)))
    return out

def _streams(cell):
    """water polygons of the open streams inside this cell's box"""
    bx = box(*D.cells[cell]["bounds"]).buffer(1.0)
    out = []
    for l in D.lines:
        if l["kind"] != "waterway=stream": continue
        t = l.get("tags") or {}
        if t.get("tunnel") == "yes" or t.get("layer") == "-1": continue
        g = LineString(l["pts"]).intersection(bx)
        if g.is_empty: continue
        for q in (list(g.geoms) if g.geom_type == "MultiLineString" else [g]):
            if q.length > 2: out.append(q)
    return out

def build(cell, m, lod):
    if lod: return
    r = rng(cell, "site")
    g = ground
    # ---- construction site: earth mounds, gravel heap, stacked blocks
    z0 = g(-3436, -2318)
    m.prism("soil", _blob(r, -3436.5, -2317.0, 3.6), z0 - .3, z0 + 1.5)
    m.prism("soil", _blob(r, -3430.0, -2326.5, 2.8), z0 - .3, z0 + 1.1)
    zg = g(-3424, -2314)
    m.prism("gravel", _blob(r, -3424.0, -2314.0, 2.2, 8, .25), zg - .3, zg + .9)
    zb = g(-3427, -2331)
    for i, (dx, dy, h) in enumerate(((0, 0, .6), (1.3, .2, .6), (.5, 1.2, .6), (.6, .1, 1.2))):
        m.box("concrete", (-3427.4 + dx, -2331.4 + dy, zb + h / 2 - .1), (1.2, .8, h), rot=30 + i * 4)
    # ---- the stream: gravel banks under a thin water plane, above the grass drape
    for s in _streams(cell):
        m.drape("gravel", s.buffer(1.05, cap_style=2), .08, 2.0)
        m.drape("water", s.buffer(.65, cap_style=2), .11, 2.0)
    # ---- panorama seat wall on the bend of Panoramen pat
    x, y, hd = SEAT
    m.box("stone", (x, y, g(x, y) + .22), (2.2, .45, .5), rot=hd)

def place(cell):
    g = ground
    for name, x, y, rot, dz in (
        ("furniture/bench", -3432.0, -2359.0, 90, .06),          # panorama bend, looks north
        ("furniture/bench", -3466.5, -2345.5, 135, .06),         # by the Derzhavin / Mecha polyana junction
        ("furniture/bench", -3473.0, -2353.0, 45, .06),
        ("furniture/bin_steel", -3448.0, -2233.0, 0, .06),       # by the Bukara bend
        ("furniture/container", -3431.0, -2322.0, 30, .06),      # construction site
    ):
        yield name, x, y, g(x, y) + dz, rot, 1.0