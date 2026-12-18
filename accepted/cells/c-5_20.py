"""Cell c-5_20: the water-utility yard (Вододайна зона) at the top of the Sukhodol slope.
Old asphalt with slab patches is already laid by the ground module; this file adds the
clutter a working yard has: a couple of work vans parked along the service road in front
of the warehouse row, waste containers and bags by the office and the long hall, a few
oil/damp stains on the asphalt, and keeps everything out of the lanes and footprints."""
import math
import shapely
from shapely.geometry import Polygon, LineString, box as sbox
from ks import D, ground, rng, cell_box
from ks import roads as R

VAN_DZ = 0.02
STAIN_DZ = 0.05         # above the asphalt_old (0.02) / paving_slab (0.04) patches of the yard
STAIN = "#454239"          # oil / damp stain on old asphalt
STAIN2 = "#57534a"         # lighter repaired patch

# work vans: x, y, heading deg (length along heading), kind
VANS = [
    (-2614.0, 2519.0, 168, "ducato"),     # in front of warehouse w167324368, along the service road
    (-2623.5, 2505.6, 45, "ducato"),      # kerb side of warehouse w167324368, under the road
    (-2646.0, 2462.0, 39, "minivan"),     # yard side of the L-hall w167323423
]
# oil / damp stains on the asphalt: centre, radii, rotation
STAINS = [
    (-2624.0, 2512.0, 3.2, 1.6, 20),
    (-2641.0, 2470.0, 2.6, 1.3, -35),
    (-2660.0, 2452.0, 3.6, 1.8, 55),
    (-2694.0, 2420.0, 2.2, 1.2, 10),
    (-2612.0, 2440.0, 2.8, 1.4, -15),
]


def _neighbours(cell):
    s, rest = cell[2:].split("_")
    c, r = int(s), int(rest)
    return [f"c{c + dc}_{r + dr}" for dc, dr in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1))]


def _obstacles(cell):
    """Building footprints (buffered), tree trunks and lane areas - things nothing may stand in."""
    bad = []
    for c in _neighbours(cell):
        for b in D.in_cell("buildings", c):
            bad.append(Polygon(b["ring"]).buffer(0.6))
        for p in D.points.get("tree", []):
            if p.get("cell") == c:
                bad.append(sbox(p["x"] - 0.5, p["y"] - 0.5, p["x"] + 0.5, p["y"] + 0.5))
    return bad


def _free_at(cell, x, y, obs, half=2.6):
    """True where a vehicle-sized object may stand: outside footprints/trees and out of any lane."""
    q = sbox(x - half, y - half, x + half, y + half)
    for o in obs:
        if o.intersects(q):
            return False
    if R.in_lane(x, y, 0.2):
        return False
    return True


def _stain(m, x, y, rx, ry, rot, r):
    """Irregular dark stain: a squashed polygon with a wobbly edge, laid on the asphalt."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    n = 9
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        k = r.uniform(0.75, 1.15)
        dx, dy = rx * k * math.cos(t), ry * k * math.sin(t)
        pts.append((x + dx * ca - dy * sa, y + dx * sa + dy * ca))
    m.drape("asphalt_old", Polygon(pts), STAIN_DZ, 2, r.choice([STAIN, STAIN2]))


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    for x, y, rx, ry, rot in STAINS:
        _stain(m, x, y, rx, ry, rot, r)


def place(cell):
    r = rng(cell, "place")
    obs = _obstacles(cell)
    for x, y, rot, kind in VANS:
        if not _free_at(cell, x, y, obs, 2.8):
            continue
        yield "vehicles/" + kind, x, y, ground(x, y) + VAN_DZ, rot + r.uniform(-4, 4), 1.0
    for kind, x, y, rot in (
        ("furniture/container", -2683.0, 2405.0, 40),        # by the office w167324776
        ("furniture/container_green", -2626.0, 2452.0, 115), # by the long hall w167323977
        ("furniture/trashbag", -2680.5, 2403.0, 0),
        ("furniture/trashbag", -2624.5, 2450.0, 0),
        ("furniture/trashbag", -2686.0, 2410.5, 0),
    ):
        if not _free_at(cell, x, y, obs, 1.2):
            continue
        yield kind, x, y, ground(x, y) + 0.03, rot + r.uniform(-10, 10), 0.9 + 0.2 * r.random()