"""c25_05 - the university physics cluster: faculty on James Baucher, the Marin Russev
institute, the Pancho Vladigerov museum house, and the 1956-1972 detached-house
neighbourhoods of Minzuhan / Yakudivsa with their garage rows.

Shared modules already place trees, lamps, the mapped benches, bins and the bike parking.
Added here:
  - gravel aprons in front of the two garage rows (cars need to stand on something)
  - worn dirt paths between the detached-house front doors
  - a worn path linking Yakudivsa 2 / 2A across the courtyard
  - a drinking fountain and seat blocks on the faculty plaza, a bike rack at its door,
    a transformer by the garage row, a few parked cars at the garages
"""
import math
from shapely.geometry import LineString, box as sbox
from ks import D, ground, rng
import ks.roads as R

PATH_W = 1.5
DZ = 0.09

# garage rows (centres from the data): apron boxes around them
APRONS = [sbox(3201, -514, 3217, -510), sbox(3376, -599.8, 3390, -596)]
# worn paths between house doors (from the map data)
PATHS = [
    [(3256, -476), (3268, -471), (3280, -469)],          # Minzuhan 10 - 12-14 - Yakudivsa 4
    [(3277, -497), (3284, -491), (3289, -485)],          # Yakudivsa 6 - 4
    [(3237, -484), (3247, -480), (3256, -478)],          # Minzuhan 8 - 10
    [(3245, -444), (3252, -430), (3258, -416)],          # Yakudivsa 2 - 2A courtyard
]


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    for g in APRONS:
        m.drape("gravel", g, DZ, 4, "#c9c4ba")
    if lod > 0:
        return
    for p in PATHS:
        g = LineString(p).buffer(PATH_W / 2, cap_style=1, join_style=1, quad_segs=3)
        m.drape("soil", g, DZ, 4, "#b0a58d" if r.random() < .5 else "#a69b85")


def _ok(x, y):
    return not R.in_lane(x, y, 0.3)


def place(cell):
    # faculty plaza: water, seats, bikes at the door (all on the 0.13 paving)
    bx, by = 3362.0, -440.0
    if _ok(bx, by):
        yield "furniture/drinking_fountain", bx, by, ground(bx, by) + 0.13, 180, 1.0
    for bx, by in ((3354.0, -442.0), (3349.0, -451.0)):
        if _ok(bx, by):
            yield "furniture/block", bx, by, ground(bx, by) + 0.13, rng(bx, by, "blk").uniform(0, 180), 1.0
    bx, by = 3360.0, -445.0
    if _ok(bx, by):
        yield "furniture/bike_rack", bx, by, ground(bx, by) + 0.13, 90, 1.0
    # transformer by the Minzuhan garage row
    bx, by = 3217.5, -511.0
    if _ok(bx, by):
        yield "furniture/cabinet_s", bx, by, ground(bx, by), 90, 1.0
    # cars standing at the garages, on the gravel
    for name, cx, cy, rot in (("compact", 3205.0, -512.0, 5), ("logan", 3211.0, -512.5, 185),
                              ("saloon", 3379.0, -596.5, 25), ("hatch", 3386.0, -598.5, 200)):
        if _ok(cx, cy):
            yield "vehicles/" + name, cx, cy, ground(cx, cy) + DZ, rot + rng(cx, cy, "car").uniform(-4, 4), 1.0