"""c-10_05 Gorna banya east: the fuel stop by бул. Никола Петков and the row of
halls / garages along Д-р Люба Григорова.

Visible here (amenity=fuel "Лукойл" at w226217920, service roads on three
sides): a low flat fuel canopy with two pump islands on the paved apron
south-east of the service building, a price totem at the road, and plain
metal entrance doors on the hall walls that the utility module leaves blank
(doors are cut by the arch but only drawn at v < 1, so halls come out
door-less). Muted plaster and grey metal, nothing shiny."""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from ks import Mesh, Wall, Opening, D, ground, rng, cell_box, surfaces

# ---- fuel canopy, metres above the paved apron ---------------------------
FUEL_X, FUEL_Y, FUEL_ROT = -3684.4, -580.6, 57.2     # centre + axis: canopy parallel to the bou'l
CAN_L, CAN_W, CAN_H = 10.0, 4.6, 4.7                 # slab length, width, underside height
FASCIA = "#4c7d54"                                   # dusty fuel-station green band
PUMP_U = (-2.2, 2.2)                                 # island positions along the axis

HALLS = ("w226217920", "w381374180", "w226219634")   # doors we add ourselves


def _edges(b):
    r = b.ring
    return [Wall(r[i], r[(i + 1) % len(r)], b.z0, b.z1) for i in range(len(r))
            if math.dist(r[i], r[(i + 1) % len(r)]) >= 1.2]


def _best_wall(b, srs, box):
    """Longest wall edge whose outside (2 m out) is walkable open ground."""
    best, bs = None, -1.0
    for w in _edges(b):
        mx, my = (w.p[0] + w.q[0]) / 2, (w.p[1] + w.q[1]) / 2
        px, py = mx + w.n[0] * 2.0, my + w.n[1] * 2.0
        if not (box[0] <= px <= box[2] and box[1] <= py <= box[3]):
            continue
        sc = w.L
        for k, g in srs.items():
            if k in ("pavement", "path_paved", "yard", "industrial") and g.contains(Point(px, py)):
                sc += 60
        if sc > bs:
            bs, best = sc, w
    return best


def _door(m, w, u, wd=1.0, h=2.15, leaf="#6d4f36", frame="#55504a", step=True, hood=False):
    """A door standing ON a wall that has no opening (hall facades)."""
    px, py, _ = w.at(u, 0)
    vg = ground(px, py) - w.z0 + 0.02
    fw = 0.09
    m.quad("door", w.at(u - wd / 2 - fw, vg, .03), w.at(u + wd / 2 + fw, vg, .03),
           w.at(u + wd / 2 + fw, vg + h + fw, .03), w.at(u - wd / 2 - fw, vg + h + fw, .03), color=frame)
    m.quad("door", w.at(u - wd / 2, vg, .05), w.at(u + wd / 2, vg, .05),
           w.at(u + wd / 2, vg + h, .05), w.at(u - wd / 2, vg + h, .05), color=leaf)
    hx, hy, _ = w.at(u + wd / 2 - .12, vg + 1.05, .09)
    m.box("metal_dark", (hx, hy, ground(hx, hy) + 1.05), (.05, .05, .3), rot=w.angle)
    if step:
        cx, cy, _ = w.at(u, 0, .55)
        m.box("concrete", (cx, cy, ground(cx, cy) + .02), (wd + .6, 1.1, .16), rot=w.angle)
    if hood:
        cx, cy, _ = w.at(u, 0, .45)
        zt = ground(cx, cy) + vg + h
        m.box("flat", (cx, cy, zt + .35), (wd + .9, .9, .09), rot=w.angle, color="#8a8378")


def _canopy(m, lod):
    a = math.radians(FUEL_ROT)
    ux, uy = math.sin(a), math.cos(a)          # long axis, ~north
    nx, ny = math.cos(a), -math.sin(a)         # across
    A = 90.0 - FUEL_ROT                        # box rotation that puts sx along the axis
    def P(u, v, z): return (FUEL_X + ux * u + nx * v, FUEL_Y + uy * u + ny * v, z)
    z0 = ground(FUEL_X, FUEL_Y)
    # two steel columns
    for s in (-1, 1):
        m.box("metal", P(s * 3.6, 0, z0 + CAN_H / 2), (.4, .4, CAN_H), rot=FUEL_ROT, color="#b9b6ae")
    # slab
    m.box("flat", P(0, 0, z0 + CAN_H + .18), (CAN_L, CAN_W, .36), rot=A, color="#cfccc3")
    # fascia band: four thin boxes just outside the slab edges (no coplanar faces)
    t, h = .05, .62
    zh = z0 + CAN_H + .20
    for s in (-1, 1):
        cx, cy, _ = P(0, s * (CAN_W / 2 + t), 0)
        m.box("flat", (cx, cy, zh), (CAN_L + 2 * t, .07, h), rot=A, color=FASCIA)
        cx, cy, _ = P(s * (CAN_L / 2 + t), 0, 0)
        m.box("flat", (cx, cy, zh), (.07, CAN_W + 2 * t, h), rot=A, color=FASCIA)
    if lod > 0:
        return
    # pump islands + dispensers
    for u in PUMP_U:
        ix, iy, _ = P(u, 0, 0)
        m.box("concrete", (ix, iy, z0 + .07), (2.1, .55, .14), rot=A, color="#c4c0b6")
        m.box("metal", (ix, iy, z0 + .14 + .72), (.44, .8, 1.44), rot=A, color="#a8a49a")
        m.box("flat", (ix, iy, z0 + .14 + 1.47), (.5, .86, .06), rot=A, color=FASCIA)
    # price totem by the apron edge: white slab, green band on top
    tx, ty, _ = P(-4.6, -2.6, 0)
    m.box("flat", (tx, ty, z0 + 1.5), (.8, .22, 3.0), rot=A, color="#e8e5dc")
    m.box("flat", (tx + nx * .13, ty + ny * .13, z0 + 2.6), (.74, .05, .5), rot=A, color=FASCIA)


def build(cell, m, lod):
    b0 = cell_box(cell).bounds
    _canopy(m, lod)
    if lod > 0:
        return
    srs = surfaces(cell)
    for bid in HALLS:
        b = D.by_id.get(bid)
        if b is None:
            continue
        w = _best_wall(b, srs, b0)
        if w is None:
            continue
        big = bid == "w226217920"
        _door(m, w, w.L / 2, wd=2.4 if big else 1.1, h=2.6 if big else 2.15,
              leaf="#8f8a7e" if big else "#6d4f36", frame="#5c574f", step=True, hood=True)