"""Ovcha kupel South 2, cell c-3_02: the blk. 28/29 corner, the Паскал Тодоров row and the Vladayska.

The ground module lays the watered-down Vladayska with its banks and parapet and the mottled yards.
This file adds what a lived-in quarter has on top of that: a gravel footpath along the river where
people walk the dog, a gravel link between бл. 28 and бл. 29 with a concrete pad for the waste
containers, and a paved edge at the private parking. Heights follow ground(x, y); everything is
clipped to the cell box and to open ground.

place() stands the furniture the map data has no points for: iron benches and bins along the river
with picnic tables in the grass, containers and bins in the block yard, bike racks, bollards at the
parking entrance and two green containers in the industrial yard.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_DZ = .07          # gravel a little above the yard patches
PAD_DZ = .08           # concrete pad / paved court


def _open_ground(sf, box):
    parts = [sf[k] for k in ("grass", "yard", "bare", "wood", "path_unpaved") if k in sf and sf[k] is not None]
    return shapely.intersection(shapely.union_all(parts), box) if parts else shapely.Point(1e7, 1e7)


def _edge_point(b, off):
    """(x, y, edge angle) a point `off` m outside the middle of the street-facing edge of b, or None."""
    e = b.main_edge()
    ring = b.ring
    p0, p1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    L = math.dist(p0, p1) or 1
    ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
    nx, ny = -uy, ux
    poly = b.poly()
    for s in (1, -1):
        t = Point(mx + nx * off * s, my + ny * off * s)
        if not poly.covers(t):
            return t.x, t.y, math.degrees(math.atan2(uy, ux))
    return None


def _z(x, y, sf):
    for k in ("pavement", "path_paved", "cycleway"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, Point(x, y)): return float(ground(x, y)) + .13
    return float(ground(x, y)) + .06


def build(cell, m, lod):
    sf = surfaces(cell)
    box = shapely.box(*D.cells[cell]["bounds"])
    step = 3.0 if lod == 0 else 8.0
    open_g = _open_ground(sf, box)

    # ---- gravel footpath along the Vladayska, both banks where they fall in the cell
    water = sf.get("water")
    if water is not None and not water.is_empty:
        ring = water.buffer(3.2, join_style=2).difference(water)
        keep = shapely.union_all([sf[k] for k in ("grass", "wood", "bare", "yard") if k in sf and sf[k] is not None])
        prom = shapely.intersection(ring, keep)
        prom = shapely.difference(prom, shapely.union_all([sf[k] for k in ("carriageway", "building", "pavement", "parking") if k in sf and sf[k] is not None]))
        prom = shapely.intersection(prom, box)
        if not prom.is_empty and prom.area > 20: m.drape("gravel", prom, PATH_DZ, step)

    # ---- gravel link between бл. 28 and бл. 29 across their yard
    b28, b29 = D.by_id.get("w167325600"), D.by_id.get("w167325603")
    if b28 is not None and b29 is not None:
        p, q = b28.poly().centroid, b29.poly().centroid
        link = LineString([(p.x, p.y), (q.x, q.y)]).buffer(1.5, cap_style=2, join_style=2)
        link = shapely.intersection(link, open_g)
        if not link.is_empty and link.area > 10: m.drape("gravel", link, PATH_DZ, step)
        # concrete pad for the waste containers beside the entrance edge of бл. 29
        t = _edge_point(b29, 2.2)
        if t is not None:
            pad = sbox(t[0] - 2.4, t[1] - 1.5, t[0] + 2.4, t[1] + 1.5)
            pad = shapely.intersection(pad, open_g)
            if not pad.is_empty: m.drape("concrete", pad, PAD_DZ, step)


def place(cell):
    sf = surfaces(cell)
    box = shapely.box(*D.cells[cell]["bounds"])
    bs = D.in_cell("buildings", cell)
    hs = shapely.union_all([b.poly().buffer(-.3) for b in bs])
    out = []

    def ok(x, y):
        if not box.buffer(-1).covers(Point(x, y)): return False
        if R.in_lane(x, y, .35): return False
        if hs.contains(Point(x, y)): return False
        return True

    def add(n, x, y, rot=0.0, sc=1.0):
        if ok(x, y): out.append((n, round(x, 2), round(y, 2), round(_z(x, y, sf), 2), round(rot, 1), sc))

    r = rng(cell, "props")
    water = sf.get("water")

    # ---- the river: benches and bins along the water, picnic tables in the grass
    if water is not None and not water.is_empty:
        edge = water.exterior
        n = max(4, int(edge.length / 28))
        last = None
        for i in range(n):
            p = edge.interpolate((i + .5) / n, normalized=True)
            land = None
            for ang in np.arange(0, 360, 22.5):
                a = math.radians(ang)
                for d in (1.8, 2.6, 3.6):
                    x, y = p.x + math.cos(a) * d, p.y + math.sin(a) * d
                    if not ok(x, y): continue
                    for k in ("grass", "wood", "pavement", "yard", "bare"):
                        g = sf.get(k)
                        if g is not None and g.covers(Point(x, y)):
                            land = (x, y); break
                    if land: break
                if land: break
            if land is None: continue
            x, y = land
            if last is not None and math.dist((x, y), last) < 18: continue
            last = (x, y)
            rot = math.degrees(math.atan2(p.y - y, p.x - x))            # bench faces the water
            add("furniture/bench_iron", x, y, rot)
            add("furniture/bin_steel", x - math.cos(math.radians(rot)) * 1.5 - math.sin(math.radians(rot)) * 1.2,
                y - math.sin(math.radians(rot)) * 1.5 + math.cos(math.radians(rot)) * 1.2, r.uniform(0, 360))
        # picnic tables a little back from the water where the grass is open
        grass = sf.get("grass")
        if grass is not None:
            parts = [g for g in shapely.get_parts(grass) if g.area > 120 and water.distance(g) < 25]
            for g in parts[:4]:
                x, y = g.representative_point().coords[0]
                if not ok(x, y): continue
                add("furniture/picnic_table", x, y, r.uniform(0, 360))

    # ---- the block yard: waste point beside the entrance of бл. 29, bins, bike rack, bench
    b28, b29 = D.by_id.get("w167325600"), D.by_id.get("w167325603")
    if b28 is not None and b29 is not None:
        t = _edge_point(b29, 2.2)
        if t is not None:
            x, y, ang = t
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            add("furniture/container", x + ca * 1.1, y + sa * 1.1, ang + r.uniform(-3, 3))
            add("furniture/container", x - ca * 1.1, y - sa * 1.1, ang + r.uniform(-3, 3))
            add("furniture/trashbag", x + ca * 2.4 - sa * .7, y + sa * 2.4 + ca * .7, r.uniform(0, 360), .9)
            add("furniture/bin_steel", x - ca * 2.8 - sa * .9, y - sa * 2.8 + ca * .9, r.uniform(0, 360))
            add("furniture/bike_rack", x - ca * 4.6 + sa * 1.3, y - sa * 4.6 - ca * 1.3, ang + 90)
            bx, by = x + ca * 5.2 - sa * 1.7, y + sa * 5.2 + ca * 1.7
            add("furniture/bench_iron", bx, by, math.degrees(math.atan2(y - by, x - bx)))

    # ---- two green containers in the industrial yard
    ind = sf.get("industrial")
    if ind is not None and not ind.is_empty:
        parts = sorted(shapely.get_parts(ind), key=lambda g: -g.area)
        for g in parts[:2]:
            x, y = g.representative_point().coords[0]
            if ok(x, y): add("furniture/container_green", x, y, r.uniform(0, 180))
    return out