"""c40_18: the old mahala edge of Suhata reka - one-floor dwelling rows of the 1960-80s
between two north-south streets, the railway yard to the south, a construction site to the west.
Worn dirt paths along the rows, clothes lines in the yards, a bench and waste containers."""
import math
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R


def _wear(m, pts, width=1.1, dz=0.10, color=None):
    """Worn dirt path draped on the terrain, a little above the grass/yard drape."""
    if len(pts) < 2: return
    m.ribbon("soil", pts, width, z=lambda xs, ys: ground(xs, ys) + dz, color=color)


def _free(x, y, pad=0.3):
    return not R.in_lane(x, y, pad)


def _inside_building(x, y):
    for b in D.in_cell("buildings", "c40_18"):
        if b.poly().covers(Point(x, y)): return True
    return False


def _clothes(m, x, y, ang, length=7.0, h=2.0, r=None):
    """Two wooden posts and a sagging wire: the village clothes line."""
    c, s = math.cos(ang), math.sin(ang)
    z = ground(x, y)
    for u in (-length / 2, length / 2):
        px, py = x + u * c, y + u * s
        if not _free(px, py): return
        m.box("wood", (px, py, z + h / 2 - 0.1), (0.09, 0.09, h), math.degrees(ang), "#8b765e", bottom=False)
    m.tube("metal_dark", [(x - length / 2 * c, y - length / 2 * s, z + h - 0.05),
                          (x, y, z + h - 0.22),
                          (x + length / 2 * c, y + length / 2 * s, z + h - 0.05)], 0.012, 4, "#5a5f63")


def _long_edges(b):
    ring = [tuple(p) for p in b.ring]
    n = len(ring)
    es = []
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        L = math.dist(p, q)
        if L > 1e-6: es.append((L, p, q))
    es.sort(key=lambda e: -e[0])
    return es


def _row(m, b, r):
    """Worn path along both long facades + a clothes line in the south yard."""
    for L, p, q in _long_edges(b)[:2]:
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = dy, -dx                                   # outward with a ccw ring
        a = (p[0] + dx * 1.5 + nx * 1.8, p[1] + dy * 1.5 + ny * 1.8)
        c = (q[0] - dx * 1.5 + nx * 1.8, q[1] - dy * 1.5 + ny * 1.8)
        _wear(m, [a, c], 1.2)
    # clothes line in the yard on the outward side of one long facade (never through the row)
    r2 = rng(b.id, "row2")
    for L, p, q in _long_edges(b)[:2]:
        if r2.random() < 0.5: continue
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = dy, -dx                                   # outward with a ccw ring
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        x, y = mx + nx * 4.5, my + ny * 4.5
        if _inside_building(x, y): continue
        if all(_free(x + u * dx * 3.5, y + u * dy * 3.5) and not _inside_building(x + u * dx * 3.5, y + u * dy * 3.5) for u in (-1, 0, 1)):
            _clothes(m, x, y, math.atan2(dy, dx), 7.0, 2.0 + 0.2 * r2.random(), r2)
            break


def build(cell, m, lod):
    if lod: return
    rows = [D.by_id[i] for i in ("w166205872", "w166205907", "w166205964", "w166204862",
                                 "w166204907", "w166204945", "w166204978")]
    for k, b in enumerate(rows):
        _row(m, b, rng(b.id, "row"))
    # worn crossings between neighbouring rows, where people cut across the yards
    for a, b_ in (("w166204907", "w166204945"), ("w166204945", "w166204978"), ("w166205907", "w166205964")):
        ba, bb = D.by_id[a], D.by_id[b_]
        pa, pb = ba.poly(), bb.poly()
        p0 = pb.representative_point()
        p1 = pa.representative_point()
        e = pa.exterior.interpolate(pa.exterior.project(p0))                 # point of a's wall towards b
        f = pb.exterior.interpolate(pb.exterior.project(p1))                 # point of b's wall towards a
        n = 8
        pts = [(e.x + (f.x - e.x) * i / n, e.y + (f.y - e.y) * i / n) for i in range(n + 1)]
        if all(_free(x, y, 0.4) and not _inside_building(x, y) for x, y in pts):
            _wear(m, pts, 0.9)


def place(cell):
    sf = surfaces(cell)
    pav = sf.get("pavement")
    for x, y in ((6321, 2140), (6352, 2160), (6322, 2170)):
        if not _free(x, y, 0.5): continue
        if pav is not None and not pav.is_empty and pav.contains(Point(x, y)): continue
        z = ground(x, y) + 0.06
        yield "furniture/bench", x, y, z, 90.0, 1.0
    for x, y in ((6316, 2122), (6395, 2176)):
        if not _free(x, y, 0.5): continue
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, 0.0, 1.0