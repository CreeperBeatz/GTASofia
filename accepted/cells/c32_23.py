"""c32_23 - the Hadzhi Dimitar panel row (bl. 107/107A/107B/108/108A/109/109A/112A),
kindergarten DG 173, basketball pitch and the bus stop on Ul. Vidini kuli.

What the courtyards really look like (photos of the district): worn gravel desire
paths from every stair door towards the service road, concrete aprons under the
doors, a few benches and bike racks by the entrances, transformer cabinets, and
street hoops at the fenced basketball pitch. Colours muted: dusty gravel, grey
concrete, faded steel.

Geometry here is small: entrance aprons + gravel paths (lod 0). The basketball
hoops belong to the ground module (build_pitch), so none here. Props via place():
benches, bike racks, kindergarten play set.
"""
import math
import functools
import numpy as np
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

CX, CY = 4700.0, 3100.0                  # cell centre (4600-4800, 3000-3200)

PATH_W = 1.7                             # worn desire path width
PATH_DZ = .17                            # above terrain: > pavement .13, < checker .2 limit
APRON_L, APRON_D = 3.2, 2.0              # concrete slab in front of a stair door
APRON_DZ = .17                           # apron / path top above terrain
BENCH_OFF = 3.1                          # bench distance from the facade
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
      "pitch": .06, "flowerbed": .06, "yard": .06, "parking": .13,
      "carriageway": .0, "building": .0, "industrial": .02}

@functools.lru_cache(None)
def _polys():
    return [b.poly() for b in D.buildings
            if abs(b["centre"][0] - CX) < 150 and abs(b["centre"][1] - CY) < 150]

def _free(x, y, m=.5):
    """standing spot: out of the traffic lanes and out of any building"""
    if R.in_lane(x, y, m): return False
    p = Point(x, y)
    return not any(g.contains(p) for g in _polys())

def _edge(b, i, at=None, off=0.0):
    """point + edge bearing + outward-normal bearing of outline edge i"""
    ring = b.ring; e = b.edges[i]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
    at = L / 2 if at is None else min(max(at, 0.0), L)
    dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    x, y = p[0] + dx * at, p[1] + dy * at
    nx, ny = dy, -dx                            # CCW ring: outward normal
    return (x + nx * off, y + ny * off), math.degrees(math.atan2(dy, dx)), math.degrees(math.atan2(ny, nx))

def _sf(cell):
    return surfaces(cell)

def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, pt): return k
    return None

def _z(sf, x, y):
    return float(ground(x, y)) + DZ.get(_cls(sf, x, y) or "yard", .06)


def build(cell, m, lod):
    if lod > 0: return                                 # details live in lod 0 only
    bs = D.in_cell("buildings", cell)
    for b in bs:
        for e in b["entrances"]:
            if e["kind"] != "staircase": continue
            (x, y), abearing, nbearing = _edge(b, e["edge"], e["at"], 0.0)
            ar = math.radians(nbearing); nx, ny = math.cos(ar), math.sin(ar)
            er = math.radians(abearing); ex, ey = math.cos(er), math.sin(er)
            # concrete apron under the door, a little out from the wall
            cx, cy = x + nx * (APRON_D / 2 + .1), y + ny * (APRON_D / 2 + .1)
            ring = [(cx + ex * u + nx * v, cy + ey * u + ny * v)
                    for u, v in ((-APRON_L / 2, -APRON_D / 2), (APRON_L / 2, -APRON_D / 2),
                                 (APRON_L / 2, APRON_D / 2), (-APRON_L / 2, APRON_D / 2))]
            m.drape("concrete", shapely.Polygon(ring), APRON_DZ, 2)
            # worn gravel path from the door outwards, stopped before the lanes
            pts = [(x + nx * (APRON_D + .1), y + ny * (APRON_D + .1))]
            t = APRON_D + 1.3
            while t < 15.0:
                px, py = x + nx * t, y + ny * t
                if R.in_lane(px, py, .3): break
                pts.append((px, py)); t += 1.2
            if len(pts) >= 2:
                m.drape("gravel", shapely.LineString(pts).buffer(PATH_W / 2, cap_style=1, join_style=2), PATH_DZ, 2)


def place(cell):
    sf = _sf(cell)
    out = []
    bs = D.in_cell("buildings", cell)
    for b in bs:
        for e in b["entrances"]:
            if e["kind"] != "staircase": continue
            (x, y), abearing, nbearing = _edge(b, e["edge"], e["at"], 0.0)
            ar = math.radians(nbearing); nx, ny = math.cos(ar), math.sin(ar)
            er = math.radians(abearing); ex, ey = math.cos(er), math.sin(er)
            for s in (-2.6, 2.6):
                bx, by = x + nx * BENCH_OFF + ex * s, y + ny * BENCH_OFF + ey * s
                if not _free(bx, by): continue
                out.append(("furniture/bench_iron", bx, by, _z(sf, bx, by), nbearing, .95))
            # one bike rack beside two of the doors
            if rng(b["id"], "rack").random() < .6:
                bx, by = x + nx * 2.2 - ex * 3.4, y + ny * 2.2 - ey * 3.4
                if _free(bx, by):
                    out.append(("furniture/bike_rack", bx, by, _z(sf, bx, by), abearing, 1.0))
    # kindergarten play set: find open ground in the mapped yard, away from the building
    kg = D.by_id.get("w166931009")
    if kg:
        poly = None
        for a in D.areas:
            if a["id"] == "w315693001": poly = shapely.Polygon(a["ring"], a["holes"])
        if poly is not None:
            r = rng("c32_23", "playground")
            spot = None
            gx = np.arange(poly.bounds[0] + 4, poly.bounds[2] - 4, 2.0)
            gy = np.arange(poly.bounds[1] + 4, poly.bounds[3] - 4, 2.0)
            kgp = kg.poly()
            cands = [(float(x), float(y)) for x in gx for y in gy
                     if poly.contains(Point(x, y)) and kgp.distance(Point(x, y)) > 6.0 and _free(x, y, .8)]
            if cands:
                cands.sort(key=lambda p: -kgp.distance(Point(*p)))       # deepest into the yard
                far = [p for p in cands if kgp.distance(Point(*p)) < 22]
                spot = (far or cands)[0]
            if spot:
                sx, sy = spot
                out.append(("furniture/slide", sx, sy, _z(sf, sx, sy), r.uniform(0, 360), 1.0))
                for nm, dd in (("swing", (-3.5, 1.0)), ("climbing_frame", (3.0, -2.0))):
                    px, py = sx + dd[0], sy + dd[1]
                    if _free(px, py, .8) and poly.contains(Point(px, py)):
                        out.append((f"furniture/{nm}", px, py, _z(sf, px, py), r.uniform(0, 360), 1.0))
    return out