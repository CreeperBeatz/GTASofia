"""c57_-4 (NPZ Iskar SW edge): the empty "Amsterdam Residence" plot gets a proper
construction-site fence with a gate, site containers and rubble bags; the shop row
on Amsterdam gets a line of bollards and a bin. Small, dusty, practical."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, roads

# --- the construction plot, exactly as mapped (landuse=construction "Amsterdam Residence")
# the map already carries barrier=fence lines along the SW and SE edges; we only
# hoard the two edges that are still open (NE and NW)
PLOT_OPEN = [[(9688.7, -2284.2), (9642.4, -2263.7), (9612.9, -2326.8)]]
FENCE_H = 2.05                    # hoarding height
PANEL = 2.4                       # panel width
POST_H = 2.25

def _z(x, y):
    return float(ground(x, y))

def _bld_at(x, y):
    pt = Point(x, y)
    for b in D.buildings:
        if Polygon(b["ring"]).covers(pt): return True
    return False

def _skip(x, y):
    """no hoarding where cars drive or inside a building"""
    if roads.in_lane(x, y, .55): return True
    return _bld_at(x, y)

def _fence(m, runs, h, mat, color, post=True, step=PANEL):
    """vertical panel quads (both faces) along open polylines, skipping _skip() spots"""
    for ring in runs:
        n = len(ring)
        posts = []
        for i in range(n - 1):
            x1, y1 = ring[i]; x2, y2 = ring[i + 1]
            L = math.hypot(x2 - x1, y2 - y1)
            if L < .01: continue
            ns = max(1, int(round(L / step)))
            for k in range(ns + 1):
                t = k / ns
                px, py = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
                if k < ns and not _skip(px, py):
                    tx, ty = x1 + (x2 - x1) * (k + 1) / ns, y1 + (y2 - y1) * (k + 1) / ns
                    if _bld_at(tx, ty): continue
                    z0 = _z(px, py) - .12
                    a, b = (px, py, z0), (tx, ty, _z(tx, ty) - .12)
                    c, d = (tx, ty, z0 + h), (px, py, z0 + h)
                    m.quad(mat, a, b, c, d, color=color)
                    m.quad(mat, b, a, d, c, color=color)
                if post and k % 2 == 0 and not _skip(px, py):
                    posts.append((px, py))
        for px, py in posts:
            m.box("metal_dark", (px, py, _z(px, py) + POST_H / 2 - .1), (.07, .07, POST_H), color="#6b7377")

def build(cell, m, lod):
    r = rng(cell, "site")
    # construction hoarding on the open edges: dusty grey-green sheet
    _fence(m, PLOT_OPEN, FENCE_H, "metal", "#8f979a")
    # soil piles inside the plot's west corner, away from the props
    for i in range(6):
        px, py = 9616.0 + r.uniform(0, 22), -2322.0 + r.uniform(0, 40)
        if _skip(px, py): continue
        m.box("soil", (px, py, _z(px, py) + .35), (r.uniform(1.5, 3.0), r.uniform(1.0, 2.0), .7),
              rot=r.uniform(0, 180), color="#8a7f6a")

def place(cell):
    z = lambda x, y: float(ground(x, y))
    # bollards between the shop row and the Amsterdam service road
    for i, (bx, by) in enumerate([(9747.5, -2376.1), (9750.5, -2381.5), (9756.5, -2375.0),
                                  (9759.0, -2370.0), (9762.0, -2364.5)]):
        yield "furniture/bollard", bx, by, z(bx, by), 65.0, 1.0
    # bins for the shops
    for bx, by in [(9746.0, -2383.0), (9749.0, -2377.0)]:
        yield "furniture/bin_steel", bx, by, z(bx, by), 245.0, 1.0
    # site containers and spoil at the plot
    yield "furniture/container", 9650.0, -2318.0, z(9650.0, -2318.0), 25.0, 1.0
    yield "furniture/container_green", 9655.0, -2305.0, z(9655.0, -2305.0), 20.0, 1.0
    yield "furniture/container", 9662.0, -2296.0, z(9662.0, -2296.0), -15.0, 1.0