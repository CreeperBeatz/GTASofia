"""Cell c03_18 — villa quarter south of Ivan Garvanov, Krasno Selo.

The generic modules draw the houses, the roofs and the garden fences from the
map data; what they cannot know lives here: the worn dirt ribbons between the
front doors and the street, the paths through the side yards to the garages,
a few clothes lines and vegetable plots in the back gardens, and the hard
surface of the T-Market forecourt (gravel apron, paved entrance strip, bins
and bollards).  Everything is draped on the terrain and kept out of the
traffic lanes and the building footprints.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox

from ks import D, ground, rng, surfaces
from ks import roads as RO
from ks.build import arch_of

# ------------------------------------------------------------------ constants
PATH_DZ = 0.09          # worn dirt over yard/grass (both sit at 0.06): 3 cm clear
PATH_W = 0.8            # half-width of the worn ribbon
APRON_DZ = 0.08         # gravel apron over the yard (0.06)
PAV_DZ = 0.10           # paved entrance strip: 3 cm over the apron, below the pavement (0.13)
FENCE_T = 0.05
FENCE_H = 0.5           # low vegetable-plot fence
PLOT_W, PLOT_L = 3.6, 5.0
ROW_H = 0.45
POST_H = 1.9            # clothes-line posts
WIRE_R = 0.012
WIRE_Z = 1.72
SAG = 0.07

TM_BOX = SBox(-1028.2, 2144.5, -1024.6, 2191.5)     # forecourt strip in front of the west facade
TM_ENT = SBox(-1028.2, 2165.4, -1024.5, 2170.7)     # paved strip at the entrance door

# clothes lines: (post a, post b, n posts) — guarded, skipped when not clear
LINES = [
    ((-1013.6, 2068.6), (-1010.4, 2069.4), 3),
    ((-1016.5, 2064.5), (-1013.8, 2063.8), 2),
    ((-1052.5, 2077.5), (-1049.8, 2078.2), 2),
]

# vegetable plots: (centre x, centre y, rotation deg) — guarded
PLOTS = [
    (-1092.0, 2150.0, 0), (-1087.6, 2150.6, 0), (-1083.2, 2151.2, 0),
    (-1090.4, 2143.5, 90),
]

# extra furniture for place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bollard", -1028.5, 2148.0, 0, 1.0),
    ("furniture/bollard", -1028.5, 2156.0, 0, 1.0),
    ("furniture/bollard", -1028.5, 2178.0, 0, 1.0),
    ("furniture/bollard", -1028.5, 2186.0, 0, 1.0),
    ("furniture/bin_steel", -1026.4, 2172.6, 90, 1.0),
    ("furniture/bin_steel", -1026.4, 2163.4, 90, 1.0),
    ("furniture/container_green", -1009.6, 2062.2, 15, 1.0),
    ("furniture/trashbag", -1008.7, 2061.3, 0, 1.0),
    ("furniture/trashbag", -1007.8, 2062.7, 40, 0.9),
    ("furniture/bin_steel", -1045.6, 2079.6, 0, 1.0),
    ("trees/shrub", -1027.2, 2150.5, 0, 0.9),
    ("trees/shrub", -1027.2, 2181.5, 0, 0.9),
    ("trees/shrub", -1051.2, 2051.6, 0, 1.0),
    ("trees/shrub", -1050.2, 2043.6, 0, 0.9),
]

# names that may stand on the pavement (bins, bollards) — still out of the
# carriageway, parking and buildings
_ON_PAVEMENT = {"bollard", "bin_steel"}


def _clear_of(sf, x, y, rad=0.4, on_pavement=False):
    """True if a disc at (x, y) stays out of buildings, roads and parking."""
    p = Point(x, y)
    keys = ("building", "carriageway", "pavement", "parking", "water", "steps")
    if on_pavement:
        keys = tuple(k for k in keys if k != "pavement")
    for k in keys:
        g = sf.get(k)
        if g is None or g.is_empty:
            continue
        if shapely.intersects(g, p.buffer(rad)):
            return False
    return True


def _fences(sf):
    """The garden-fence runs the barriers module draws along pavement-side yard
    edges (same trigger as ground/barriers._gardens), so worn paths can stop
    short of a fence instead of running into it."""
    yard, pav = sf.get("yard"), sf.get("pavement")
    if yard is None or pav is None or yard.is_empty or pav.is_empty:
        return []
    houses = [Polygon(b.ring) for b in D.in_cell("buildings", "c03_18") if arch_of(b) == "house"]
    pb = pav.buffer(0.9)
    out = []
    parts = yard.geoms if yard.geom_type == "MultiPolygon" else [yard]
    for y in parts:
        if y.geom_type != "Polygon" or y.area < 60:
            continue
        if not any(y.distance(h) < 14 for h in houses):
            continue
        cs = list(y.boundary.geoms) if y.boundary.geom_type == "MultiLineString" else [y.boundary]
        for bl in cs:
            if bl.geom_type != "LineString":
                continue
            c = list(bl.coords)
            for p, q in zip(c[:-1], c[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0:
                    out.append(LineString([p, q]))
    return out


def _near_road(x, y, roads):
    """Nearest point on the nearest drivable road line."""
    best, bp = 1e9, None
    for r in roads:
        ls = RO.line(r)
        d = ls.distance(Point(x, y))
        if d < best:
            best, bp = d, ls.interpolate(ls.project(Point(x, y)))
    return bp


def _worn(pts, G, fences, w=1.0):
    """A worn ribbon from a door towards the street, trimmed before any fence."""
    ls = LineString(pts)
    if ls.length < 2.5:
        return None
    cut = ls.length
    for f in fences:
        hit = ls.intersection(f.buffer(0.35))
        if hit.is_empty:
            continue
        parts = getattr(hit, "geoms", [hit])
        for q in parts:
            if q.is_empty:
                continue
            t = ls.project(q.centroid)
            cut = min(cut, t)
    if cut < 1.6:
        return None
    ls = LineString([ls.interpolate(0), ls.interpolate(cut - 0.6)])
    worn = ls.buffer(PATH_W * w, cap_style=2, join_style=2).intersection(G)
    return worn if worn.area >= 3 else None


def build(cell, m, lod):
    sf = surfaces(cell)
    yard, grass = sf.get("yard"), sf.get("grass")
    if yard is None or yard.is_empty:
        return m
    G = yard
    if grass is not None and not grass.is_empty:
        G = shapely.union_all([yard, grass])
    fences = _fences(sf)
    bx = D.cells[cell]["bounds"]
    near = SBox(bx[0] - 30, bx[1] - 30, bx[2] + 30, bx[3] + 30)
    roads = [r for r in RO.drivable() if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]

    # ---- worn dirt ribbons: front door towards the street
    r = rng(cell, "paths")
    n = 0
    for b in sorted(D.in_cell("buildings", cell), key=lambda b: b.id):
        if n >= 16:
            break
        if arch_of(b) != "house":
            continue
        me = b.main_edge()
        if not me or (me.get("road_dist") or 99) > 16:
            continue
        ring = b.ring
        i = me["i"]
        door = ((ring[i][0] + ring[(i + 1) % len(ring)][0]) / 2, (ring[i][1] + ring[(i + 1) % len(ring)][1]) / 2)
        rp = _near_road(door[0], door[1], roads)
        if rp is None:
            continue
        worn = _worn([door, (rp.x, rp.y)], G, fences, r.uniform(.8, 1.1))
        if worn is None:
            continue
        mat = "gravel" if r.random() < 0.5 else "soil"
        tint = None if r.random() < 0.5 else ("#c9c2b4" if mat == "gravel" else "#b7a894")
        m.drape(mat, worn, PATH_DZ, 4 if lod == 0 else 10, tint)
        n += 1

    # ---- side-yard paths: front door towards the nearest garage / shed
    n = 0
    utils = [(b, Polygon(b.ring)) for b in D.in_cell("buildings", cell) if arch_of(b) == "utility"]
    for b in sorted(D.in_cell("buildings", cell), key=lambda b: b.id):
        if n >= 8:
            break
        if arch_of(b) != "house":
            continue
        ring = b.ring
        mid = (sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))
        best, bu = 20.0, None
        for u, poly in utils:
            d = poly.distance(Point(mid))
            if d < best:
                best, bu = d, poly
        if bu is None:
            continue
        t = bu.exterior.interpolate(bu.exterior.project(Point(mid)))
        worn = _worn([mid, (t.x, t.y)], G, [], .8)
        if worn is None:
            continue
        mat = "gravel" if r.random() < 0.5 else "soil"
        m.drape(mat, worn, PATH_DZ, 4 if lod == 0 else 10, "#c2bbae" if mat == "gravel" else None)
        n += 1

    # ---- T-Market forecourt: gravel apron and the paved strip at the door
    apron = TM_BOX.intersection(yard)
    if not apron.is_empty:
        m.drape("gravel", apron, APRON_DZ, 4 if lod == 0 else 8, None)
        ent = TM_ENT.intersection(yard)
        if not ent.is_empty:
            m.drape("paving_slab", ent, PAV_DZ, 2 if lod == 0 else 4, None)

    if lod:                       # lod 1: surfaces only, nothing else
        return m

    # ---- clothes lines: wooden posts + sagging wire
    for (xa, ya), (xb, yb), k in LINES:
        if not all(_clear_of(sf, x, y, .3) for x, y in ((xa, ya), (xb, yb))):
            continue
        if not shapely.contains(yard, Point(xa, ya)) or not shapely.contains(yard, Point(xb, yb)):
            continue
        ts = [i / (k - 1) for i in range(k)] if k > 1 else [0.0, 1.0]
        posts = [(xa + (xb - xa) * t, ya + (yb - ya) * t) for t in ts]
        for x, y in posts:
            z = ground(x, y)
            m.tube("wood", [(x, y, z), (x, y, z + POST_H)], .045, 6, "#8a7458")
        for i in range(len(posts) - 1):
            x0, y0 = posts[i]
            x1, y1 = posts[i + 1]
            z0 = ground(x0, y0) + WIRE_Z
            z1 = ground(x1, y1) + WIRE_Z
            zm = (z0 + z1) / 2 - SAG
            m.tube("metal_dark", [(x0, y0, z0), ((x0 + x1) / 2, (y0 + y1) / 2, zm), (x1, y1, z1)],
                   WIRE_R, 4, "#5c5f63", caps=False)

    # ---- small fenced vegetable plots in the back gardens
    for cx, cy, rot in PLOTS:
        rect = shapely.affinity.rotate(SBox(-PLOT_W / 2, -PLOT_L / 2, PLOT_W / 2, PLOT_L / 2), rot, origin=(0, 0))
        rect = shapely.affinity.translate(rect, cx, cy)
        if not yard.contains(rect):
            continue
        if any(shapely.intersects(sf[k], rect) for k in ("building", "carriageway", "parking", "pavement")
               if sf.get(k) is not None and not sf[k].is_empty):
            continue
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        zs = [ground(cx + ca * dx - sa * dy, cy + sa * dx + ca * dy) for dx, dy in
              ((-PLOT_W / 2, -PLOT_L / 2), (PLOT_W / 2, -PLOT_L / 2),
               (PLOT_W / 2, PLOT_L / 2), (-PLOT_W / 2, PLOT_L / 2))]
        ztop = max(zs) + .09
        ring = [(cx + ca * dx - sa * dy, cy + sa * dx + ca * dy) for dx, dy in
                ((-PLOT_W / 2, -PLOT_L / 2), (PLOT_W / 2, -PLOT_L / 2),
                 (PLOT_W / 2, PLOT_L / 2), (-PLOT_W / 2, PLOT_L / 2))]
        m.polygon("soil", ring, ztop, color="#8a7458")
        for i in range(4):
            p, q = ring[i], ring[(i + 1) % 4]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
            m.box("wood", (mx, my, ztop + FENCE_H / 2 - .05), (L, FENCE_T, FENCE_H), rot=ang, color="#9a8265", bottom=False)
        nrow = 2 + int(r.random() * 3)
        for i in range(nrow):
            dy = -PLOT_L / 2 + (i + .5) * PLOT_L / nrow
            x0, y0 = cx + ca * (-PLOT_W / 2 + .5) - sa * dy, cy + sa * (-PLOT_W / 2 + .5) + ca * dy
            x1, y1 = cx + ca * (PLOT_W / 2 - .5) - sa * dy, cy + sa * (PLOT_W / 2 - .5) + ca * dy
            L = math.hypot(x1 - x0, y1 - y0)
            ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
            tint = (None, "#e8ecd8", "#f2f0dc")[int(r.random() * 3)]
            m.box("grass", ((x0 + x1) / 2, (y0 + y1) / 2, ztop + ROW_H / 2 + .01), (L, .4 + .1 * r.random(), ROW_H),
                  rot=ang, color=tint, bottom=False)
    return m


def place(cell):
    sf = surfaces(cell)
    y = sf.get("yard")
    for name, x, yy, rot, sc in PROPS:
        if not _clear_of(sf, x, yy, .5, name.split("/")[-1] in _ON_PAVEMENT):
            continue
        z = ground(x, yy)
        if y is not None and not y.is_empty and shapely.contains(y, Point(x, yy)):
            z += 0.06
        yield name, x, yy, z, rot, sc