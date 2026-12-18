"""c01_01 - Buxton North: streets and courtyards.

The shared modules leave three things empty here:
  * the leisure=playground node at (-1522.4, -1367.6) has NO mapped area, so the
    furniture module never equips it: this cell drapes a gravel pad (lod 0) and
    places a small set on it;
  * no bench nodes are mapped on the two main streets: five benches go on the
    pavements / yard edges of Vihren and Golyam Bratan;
  * the clinic (Golyam Bratan 8) entrance gets a bike rack.
All positions verified against surfaces(), building footprints and road lanes.
"""
import math
from shapely.geometry import Point, box as sbox, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c01_01"
PLAY_X, PLAY_Y = -1522.4, -1367.6      # the unmapped playground node
PAD_W, PAD_H = 15.0, 11.0              # gravel pad extents, m
PAD_Z = 0.08                           # 2 cm over the yard drape (0.06)

# benches: x, y, rotation (deg, facing the road), surface kind for the z offset
BENCHES = (
    ("bench_iron", -1509.67, -1226.20, -113.0, "pavement"),   # Vihren north, by the playground footway
    ("bench",      -1507.78, -1236.52,   67.0, "yard"),       # Vihren south side
    ("bench_iron", -1451.04, -1248.17, -110.0, "pavement"),   # Vihren east, near the market lanes
    ("bench",      -1451.11, -1302.69,  -67.0, "yard"),       # Golyam Bratan, mid-street
    ("bench",      -1479.40, -1314.68,  -67.0, "yard"),       # Golyam Bratan, by the clinic
)
RACK = ("bike_rack", -1499.40, -1323.65, -54.0, "pavement")   # clinic entrance, Golyam Bratan 8

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06,
       "playground": 0.06, "wood": 0.06}


def build(cell, m, lod):
    if lod > 0:
        return
    # gravel pad under the unmapped playground node
    m.drape("gravel", sbox(PLAY_X - PAD_W / 2, PLAY_Y - PAD_H / 2,
                           PLAY_X + PAD_W / 2, PLAY_Y + PAD_H / 2), PAD_Z, step=3.0)
    # worn dirt where people cut from the street to the pad
    r = rng(CELL, "worn")
    for _ in range(3):
        cx = PLAY_X + r.uniform(-4.5, 4.5)
        cy = PLAY_Y - PAD_H / 2 - r.uniform(1.2, 3.5)
        m.drape("soil", Point(cx, cy).buffer(r.uniform(0.7, 1.2)), PAD_Z, step=1.2)


def place(cell):
    S = surfaces(cell)
    foot = [Polygon(b["ring"]) for b in D.buildings if b.get("cell") == cell]

    def free(x, y, clr=0.3):
        p = Point(x, y)
        return not any(g.covers(p) for g in foot) and not R.in_lane(x, y, clr)

    def z_on(x, y, kind):
        return ground(x, y) + _DZ.get(kind, 0.06)

    # --- the small playground set on the gravel pad
    r = rng(CELL, "play")
    for nm, dx, dy, rot in (("furniture/swing", -3.2, 1.5, 20.0), ("furniture/slide", 3.0, -1.0, 200.0),
                            ("furniture/spring_rider", 0.5, 3.0, 90.0), ("furniture/seesaw", -0.5, -3.2, 0.0)):
        x = PLAY_X + dx + r.uniform(-0.4, 0.4)
        y = PLAY_Y + dy + r.uniform(-0.4, 0.4)
        if not free(x, y, 0.2):
            continue
        yield nm, x, y, ground(x, y) + PAD_Z, rot + r.uniform(-8, 8), 1.0

    # --- benches and the clinic bike rack
    for kind, x, y, rot, surf in (*BENCHES, RACK):
        kind = "furniture/" + kind
        if not free(x, y, 0.35 if kind.endswith("bike_rack") else 0.25):
            continue
        rb = rng(x, y, "cellbench")
        yield kind, x, y, z_on(x, y, surf), rot + rb.uniform(-4, 4), 0.95 + 0.1 * rb.random()