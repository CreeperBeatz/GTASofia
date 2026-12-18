"""Cell c29_25 — streets and courtyards (Rayna Knyaginya side, Vladaya river).

An industrial / trade-base corner of the city: garage rows, warehouses and a
big market hall along the service roads on the south-east bank of the Vladaya
river; a row of low commercial buildings (Кожарска 4 / 6) on the north-west
bank. The generic modules leave the yards as flat empty asphalt. This adds the
worn layer people actually use: dirt-and-gravel paths through the yards, from
the garage doors to the roads and from the bridge to the shops, loading
corners with waste containers, a bench where the footbridge lands, and a few
work cars parked out of the lanes. Nothing in traffic lanes, nothing inside
buildings, heights from ground(x, y).
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.geometry import box as SBox

from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ constants
PATH_DZ = 0.11          # worn dirt above the industrial slabs (0.04) and yard (0.06)
PATH_W = 1.4            # half-width of a worn ribbon, metres
WEAR = ("industrial", "yard", "grass")          # surfaces people wear paths into
BLOCKED = ("building", "carriageway", "tram_bed", "water", "pavement",
           "path_paved", "steps", "cycleway", "parking")

# worn paths: (points, width multiplier). They are clipped to WEAR surfaces,
# so they stop at walls, kerbs and water by themselves.
PATHS = [
    # --- south-east bank: market hall courtyard, threading its zigzag notch
    ([(4091, 3430), (4097, 3443), (4103, 3453), (4097, 3463), (4089, 3471)], 1.0),
    ([(4103, 3453), (4112, 3461), (4118, 3468)], 0.8),
    # --- garage row / 4-storey warehouse to the service-road junction
    ([(4038, 3447), (4056, 3441), (4074, 3434), (4090, 3429)], 0.9),
    ([(4033, 3467), (4044, 3460), (4053, 3452), (4058, 3444)], 0.8),   # bridge landing
    ([(4046, 3452), (4050, 3438), (4049, 3428)], 0.7),                 # between 4786 and the garages
    # --- east warehouse cluster: shortcuts between the sheds
    ([(4150, 3523), (4158, 3534), (4164, 3545)], 0.8),
    ([(4164, 3545), (4176, 3551), (4190, 3556)], 0.7),
    ([(4126, 3536), (4138, 3529), (4149, 3524)], 0.7),
    # --- north-west bank: from the bridge landing up to the shop row
    ([(4006, 3489), (4016, 3498), (4026, 3509), (4036, 3522), (4042, 3534)], 0.9),
    ([(4042, 3534), (4050, 3548), (4056, 3560)], 0.8),
]

# containers (name chosen by rng at build time is not possible in place(), so
# the exact names sit here): (name, x, y, rot deg, scale)
CONTAINERS = [
    ("furniture/container", 4097.6, 3441.5, 315, 1.0),      # market-hall court
    ("furniture/container_green", 4100.4, 3444.2, 315, 1.0),
    ("furniture/container", 4043.0, 3448.6, 135, 1.0),      # garage yard
    ("furniture/container", 4157.6, 3530.8, 225, 1.0),      # east sheds
    ("furniture/container_green", 4160.2, 3533.5, 225, 1.0),
    ("furniture/trashbag", 4099.6, 3443.4, 20, 1.0),
    ("furniture/trashbag", 4158.9, 3532.6, 140, .9),
]

# street furniture on the pavements of the commercial row + bridge landing
FURNITURE = [
    ("furniture/bench", 4027.5, 3585.0, 232, .95),          # Кожарска 4, facing the street
    ("furniture/bin_steel", 4033.0, 3582.0, 0, 1.0),
    ("furniture/bench", 4044.5, 3551.5, 225, .95),          # Кожарска 6
    ("furniture/bin_steel", 4047.0, 3548.5, 0, 1.0),
    ("furniture/bench", 4006.0, 3489.5, 148, .95),          # bridge landing, looking at the river
]

# work cars parked in the yards, out of any lane: (name, x, y, rot deg)
CARS = [
    ("vaz", 4051.0, 3436.5, 315),                           # by the 4-storey warehouse
    ("van_delivery", 4094.5, 3436.5, 130),                  # market-hall loading corner
    ("minivan", 4160.0, 3539.0, 225),                       # east sheds
]

# a few shrubs softening the market-hall court corners
SHRUBS = [
    (4089.5, 3469.5, 1.0), (4093.0, 3466.0, .8), (4117.0, 3466.5, .9),
]


def _wear(sf):
    """The surfaces paths may be worn into, minus everything that must stay clear."""
    g = None
    for k in WEAR:
        q = sf.get(k)
        if q is not None and not q.is_empty:
            g = q if g is None else g.union(q)
    for k in BLOCKED:
        q = sf.get(k)
        if q is not None and not q.is_empty:
            g = g.difference(q)
    return g


def _trees():
    return [(p["x"], p["y"]) for p in D.points.get("tree", [])
            if 3990 < p["x"] < 4210 and 3390 < p["y"] < 3610]


def _clear(sf, trees, x, y, rad, on_pave=False):
    """True if a disc at (x, y) is free of buildings, roads, water, trees, lanes."""
    p = Point(x, y).buffer(rad)
    for k in ("building", "carriageway", "water", "steps", "cut", "tram_bed"):
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.intersects(g, p):
            return False
    if not on_pave:
        for k in ("pavement", "path_paved", "parking"):
            g = sf.get(k)
            if g is not None and not g.is_empty and shapely.intersects(g, p):
                return False
    for tx, ty in trees:
        if (tx - x) ** 2 + (ty - y) ** 2 < (rad + 1.2) ** 2:
            return False
    if R.in_lane(x, y, .3):
        return False
    return True


def _z(x, y, sf, pave=False):
    """Prop foot height: on the surface it stands on, never floating."""
    p = Point(x, y)
    if pave:
        for k in ("pavement", "path_paved"):
            g = sf.get(k)
            if g is not None and not g.is_empty and shapely.contains(g, p):
                return ground(x, y) + 0.13
    for k in ("yard", "grass", "wood"):
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.contains(g, p):
            return ground(x, y) + 0.06
    return ground(x, y) + 0.04                     # industrial slabs / bare


def build(cell, m, lod):
    sf = surfaces(cell)
    wear = _wear(sf)
    if wear.is_empty:
        return
    r = rng(cell, "c29_25")

    for pts, wm in PATHS:
        line = LineString(pts).buffer(PATH_W * wm, cap_style=1, join_style=2)
        worn = line.intersection(wear)
        if worn.is_empty or worn.area < 5:
            continue
        mat = "gravel" if r.random() < .45 else "soil"
        tint = None if r.random() < .5 else ("#c9c2b4" if mat == "gravel" else "#b7a894")
        m.drape(mat, worn, PATH_DZ, 4 if lod == 0 else 10, tint)

    if lod:                                        # lod 1: paths only
        return

    # a couple of puddle-worn darker patches at the busiest corners
    for x, y, rad in ((4093, 3432, 2.2), (4036, 3464, 2.0), (4006, 3488, 1.8)):
        if not _clear(sf, _trees(), x, y, rad + .5):
            continue
        disc = SBox(x - rad, y - rad, x + rad, y + rad).buffer(rad * .8)
        patch = disc.intersection(wear)
        if not patch.is_empty and patch.area > 2:
            m.drape("asphalt_old", patch, PATH_DZ + .012, 3, "#7e7668")


def place(cell):
    sf = surfaces(cell)
    trees = _trees()
    for name, x, y, rot, sc in FURNITURE:
        pave = name.startswith("furniture/bench") or name.startswith("furniture/bin")
        if not _clear(sf, trees, x, y, .6, on_pave=pave):
            continue
        yield name, x, y, _z(x, y, sf, pave=pave), rot, sc
    for name, x, y, rot, sc in CONTAINERS:
        if not _clear(sf, trees, x, y, .8):
            continue
        yield name, x, y, _z(x, y, sf), rot, sc
    for x, y, sc in SHRUBS:
        if not _clear(sf, trees, x, y, .8):
            continue
        yield "trees/shrub", x, y, _z(x, y, sf), 0.0, sc
    for name, x, y, rot in CARS:
        if not _clear(sf, trees, x, y, 1.4):
            continue
        if R.prop_blocks_lane("vehicles/" + name, x, y, rot, 1.0):
            continue
        yield name, x, y, _z(x, y, sf), rot, 1.0