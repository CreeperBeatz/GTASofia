"""c29_12: the park end of Alea Dimitar Voev - the summer stage (Лятна сцена) with
its fan-shaped canopy, the ticket kiosk, the line of musician busts along the alea
and the parking alley.

Hand-made here: the stage itself under the mapped canopy (deck, backdrop wall with
battens, steps on the audience side - the canopy is a roof-only archetype and would
otherwise stand as a bare slab), street lamps on the 44 mapped street_lamp points
and the mapped bust of Pancho Vladigerov, which the shared furniture module skips
because its artwork_type is "bust".
"""
import math
import numpy as np
from shapely.geometry import Point
from ks import D, ground, rng, cell_box
from ks import roads as R
from ks import Wall

STAGE = "w315362847"
DECK_H = 0.55                          # stage platform above the ground
WALL_H = 2.2                           # backdrop wall above the deck


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return list(ring) if a > 0 else list(ring)[::-1]


def _face_road(x, y, fallback):
    """Azimuth (deg) from (x, y) to the nearest road centre line - a lamp arm points over the road."""
    try:
        Ri, Li, Ti = R._index()
        p = Point(x, y)
        best = None
        for i in Ti.query(p.buffer(32)):
            r = Ri[i][1]
            if r.get("bridge"):
                continue
            ln = Li[i]
            d = ln.distance(p)
            if best is None or d < best[0]:
                q = ln.interpolate(ln.project(p))
                best = (d, q.x, q.y)
        if best and best[0] < 32:
            return math.degrees(math.atan2(best[2] - y, best[1] - x))
    except Exception:
        pass
    return fallback


def build(cell, m, lod):
    b = D.by_id.get(STAGE)
    if not b:
        return
    ring = _ccw(b["ring"])
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)
    zg = ground(cx, cy)
    top = zg + DECK_H
    # --- the deck: a wooden platform on the whole fan, standing proud of the grass
    m.prism("wood", ring, zg - 0.5, top, [], top_mat="wood", top_color="#9c8462", color="#8a7355")
    # --- backdrop wall on the far side: the arc and the closing chord stand on the
    # exact roof ring line - no inset, or their vertices fall inside the mapped
    # building footprint and the check calls them inside a building. The canopy
    # overhangs +0.3 m beyond the line, so the wall is still under the roof.
    n = len(ring)
    arc = [ring[i] for i in range(2, n)] + [ring[0]]      # C ... arc ... east point ... A
    r = rng(STAGE, "stage")
    for i in range(len(arc) - 1):
        p, q = arc[i], arc[i + 1]
        L = math.dist(p, q)
        if L < 0.3:
            continue
        # solid 12 cm board so the backdrop reads from both sides - a single
        # m.wall face is culled from the audience and you see through the stage
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, top + WALL_H / 2),
              (L, 0.12, WALL_H), ang, r.choice(["#6f675a", "#766e60", "#696154"]))
    # --- steps on the audience side: the straight edge B-C faces the path
    e0, e1 = ring[1], ring[2]
    mx, my = (e0[0] + e1[0]) / 2, (e0[1] + e1[1]) / 2
    dx, dy = cx - mx, cy - my
    d = math.hypot(dx, dy) or 1.0
    nx, ny = -dx / d, -dy / d                            # outwards, towards the path
    ex, ey = (e1[0] - e0[0]) / (math.dist(e0, e1) or 1), (e1[1] - e0[1]) / (math.dist(e0, e1) or 1)
    ang = math.degrees(math.atan2(ey, ex))
    step = 0.185
    for k in range(3):
        off = 0.34 * (k + 0.5)
        zt = top - step * (k + 1)
        zb = zg - 0.2
        m.box("concrete", (mx + nx * off, my + ny * off, (zt + zb) / 2),
              (2.4, 0.34, zt - zb), ang, "#a09a8c" if k % 2 == 0 else "#989284", bottom=False)
    if lod:
        return
    # --- handrail posts either side of the steps
    for s in (1.3, -1.3):
        px = mx + ex * s + nx * 0.5
        py = my + ey * s + ny * 0.5
        m.tube("metal_dark", [(px, py, zg), (px, py, zg + 0.9)], 0.03, 5, "#565a5c")


def place(cell):
    cb = cell_box(cell)
    try:                                                # lamps dodge the parked cars
        from props import vehicles as V
        cars = [(c[1], c[2]) for c in V.place(cell)]
    except Exception:
        cars = []
    # --- street lamps on the mapped street_lamp points
    for p in D.points.get("street_lamp", []):
        if p.get("cell") != cell or not cb.buffer(4).contains(Point(p["x"], p["y"])):
            continue
        x, y = p["x"], p["y"]
        if R.in_lane(x, y, 0.4):
            q = R.push_out(x, y, 0.6)
            if not q:
                continue
            x, y = q
        if any((x - c[0]) ** 2 + (y - c[1]) ** 2 < 1.7 ** 2 for c in cars):
            continue                                    # a lamp inside a parked car
        if p.get("road_dist", 99) <= 15:
            rot = _face_road(x, y, (p.get("road_dir") or 0) + 90)
            yield "lights/lamp_steel", x, y, ground(x, y) + 0.06, rot, 1.0
        else:
            yield "lights/lamp_park", x, y, ground(x, y) + 0.06, 0.0, 1.0
    # --- the mapped bust of Pancho Vladigerov by the stage (furniture skips "bust")
    for p in D.points.get("artwork", []):
        if p.get("cell") != cell or p.get("tags", {}).get("artwork_type") != "bust":
            continue
        x, y = p["x"], p["y"]
        if not cb.contains(Point(x, y)):
            continue
        yield "furniture/statue", x, y, ground(x, y) + 0.06, 210.0, 0.9