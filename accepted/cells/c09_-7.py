"""c09_-7: the commercial strip where Околовръстен път meets 420-та: petrol forecourt,
worn yard tracks between the warehouse, the shop rows and the sheds, bins and parked vans.
The buildings come from the shared archetypes; this file only fills the empty ground."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, Mesh
from ks import roads as R

CANOPY = "w322810514"        # Shell petrol canopy (amenity=fuel in the data)
SERVICE = "w174966486"       # the service road the forecourt opens onto
ROAD420 = "w477157488"       # 420-та, in front of the shop rows
PAV_DZ = 0.05                # concrete forecourt slab above terrain
PATH_DZ = 0.08               # worn gravel track above grass
CANOPY_ROT = 29.4            # long axis of the canopy, degrees

def _rect(cx, cy, L, Wd, rot):
    r = math.radians(rot); C, S = math.cos(r), math.sin(r)
    return [(cx + u * C - v * S, cy + u * S + v * C) for u, v in
            ((-L / 2, -Wd / 2), (L / 2, -Wd / 2), (L / 2, Wd / 2), (-L / 2, Wd / 2))]

def _road(rid):
    for r in D.roads:
        if r["id"] == rid: return LineString([p[:2] for p in r["pts"]]), r["width"]
    raise KeyError(rid)

def build(cell, m, lod):
    g = lambda x, y: ground(x, y)
    bx = D.cells[cell]["bounds"]
    half = shapely.box(*bx)                # the petrol canopy straddles the cell border at y=-3000
    ring = D.by_id[CANOPY].ring
    cx = sum(p[0] for p in ring) / len(ring); cy = sum(p[1] for p in ring) / len(ring)
    ax, ay = math.cos(math.radians(CANOPY_ROT)), math.sin(math.radians(CANOPY_ROT))
    def pieces(geom):
        if geom.is_empty: return []
        return list(geom.geoms) if geom.geom_type.startswith("Multi") else [geom]
    # concrete forecourt under and around the canopy, clipped to this cell
    for q in pieces(shapely.intersection(Polygon(_rect(cx - 3 * ax, cy - 3 * ay, 36, 17, CANOPY_ROT)), half)):
        m.drape("concrete", q, PAV_DZ, 4)
    if lod == 0:
        # pump islands under the deck: painted pads only - anything taller inside the
        # canopy footprint counts as geometry standing in a building
        for s in (-6.5, 6.5):
            px, py = cx + s * ax, cy + s * ay
            for q in pieces(shapely.intersection(Polygon(_rect(px, py, 3.4, 1.3, CANOPY_ROT)), half)):
                m.drape("concrete", q, PAV_DZ + 0.02, 2, color="#96928a")
        # painted drive line along the canopy axis, clipped to this cell
        cut = shapely.intersection(LineString([(cx - 9 * ax, cy - 9 * ay), (cx + 9 * ax, cy + 9 * ay)]), half)
        for part in pieces(cut):
            if part.length > 0.5:
                m.ribbon("marking", list(part.coords), 0.12, lambda xs, ys: ground(xs, ys) + PAV_DZ + 0.015)
    # worn track from the service road down to the forecourt, clipped to this cell
    line, w = _road(SERVICE)
    tgt = Point(cx - 3 * ax, cy - 3 * ay)
    p = line.interpolate(line.project(tgt))
    d = tgt - p
    L = d.length
    d = Point(d.x / L, d.y / L) if L > 1e-6 else Point(-ay, ax)
    a = Point(p.x + d.x * (w / 2 + 0.1), p.y + d.y * (w / 2 + 0.1))
    cut = shapely.intersection(LineString([a, tgt]), half)
    if not cut.is_empty and cut.length > 1:
        m.ribbon("gravel", list(cut.coords), 2.4, lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#b7ac97")
    # worn track linking warehouse yard with the shop rows
    m.ribbon("gravel", [(97.5, -2876.0), (92.0, -2868.0), (86.5, -2856.0), (84.0, -2848.0)], 2.2,
              lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#b7ac97")
    # worn track along the shop-row frontage
    m.ribbon("gravel", [(112.0, -2873.0), (100.0, -2862.0), (88.0, -2851.0)], 1.6,
              lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#b7ac97")

def place(cell):
    g = lambda x, y: ground(x, y)
    ring = D.by_id[CANOPY].ring
    cx = sum(p[0] for p in ring) / len(ring); cy = sum(p[1] for p in ring) / len(ring)
    ax, ay = math.cos(math.radians(CANOPY_ROT)), math.sin(math.radians(CANOPY_ROT))
    yield "furniture/bin_steel", cx + 14 * ax, cy + 14 * ay, g(cx + 14 * ax, cy + 14 * ay) + 0.06, 20, 1
    yield "furniture/bin_steel", 93.0, -2993.0, g(93.0, -2993.0) + 0.06, 200, 1
    # waste containers by the warehouse, on the yard side
    for x, y in ((101.5, -2875.5), (103.5, -2873.0)):
        yield "furniture/container_green", x, y, g(x, y) + 0.05, 40, 1
    # a few bins at the shop rows
    for x, y in ((83.0, -2864.0), (102.0, -2845.0), (95.0, -2839.5)):
        yield "furniture/bin_steel", x, y, g(x, y) + 0.06, 40, 1
    # parked vans and cars in the yards (not in any lane)
    yield "vehicles/ducato", 100.0, -2879.0, g(100.0, -2879.0) + 0.05, 215, 1
    yield "vehicles/ducato", 96.0, -2884.0, g(96.0, -2884.0) + 0.05, 215, 1
    yield "vehicles/punto", 83.0, -2843.0, g(83.0, -2843.0) + 0.06, 40, 1
    yield "vehicles/hatch", 98.0, -2874.0, g(98.0, -2874.0) + 0.06, 250, 1
    yield "vehicles/saloon", 105.0, -2881.0, g(105.0, -2881.0) + 0.06, 215, 1