"""c11_31 - the industrial strip: Ролпласт works, the Артеколор paint row, warehouses.
What the street lacks is street furniture: a real Bulgarian industrial zone has concrete
lamp poles on the shoulder, waste-container cages by the warehouse doors, bollards along
the shop frontage and the odd bench where the bus would stop. All of that goes here.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, roads

# ------------------------------------------------------------------ helpers (standalone)
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "flowerbed": .06, "path_unpaved": .02}

def _sur(cell):
    s = _sur.__dict__.setdefault("c", {})
    if cell not in s:
        sf = surfaces(cell)
        for g in sf.values(): shapely.prepare(g)
        s[cell] = sf
    return s[cell]

def _cls(cell, x, y):
    pt = Point(x, y)
    for k, g in _sur(cell).items():
        if g.contains(pt): return k
    return None

def _ok(cell, x, y):
    return _cls(cell, x, y) not in _BLOCK

def _z(cell, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(cell, x, y), 0.0)

def _face(x, y, tx, ty):
    return math.degrees(math.atan2(ty - y, tx - x))

def _poles(cell, ln, s0, s1, step, off, side, x0=None, x1=None):
    """Lamp positions along a road line, off metres to `side` (+1 = left of travel)."""
    out, s = [], s0
    while s <= s1:
        q = ln.interpolate(s)
        a = ln.interpolate(max(0, s - .5)); b = ln.interpolate(min(ln.length, s + .5))
        dx, dy = b.x - a.x, b.y - a.y; n = math.hypot(dx, dy) or 1; dx, dy = dx / n, dy / n
        x, y = q.x - dy * side * off, q.y + dx * side * off
        if (x0 is None or x0 <= x <= x1) and _ok(cell, x, y) and not roads.in_lane(x, y, .25):
            out.append((x, y, math.degrees(math.atan2(q.y - y, q.x - x))))
        s += step
    return out

# the main road through the cell, as mapped
_MAIN = LineString([(347, 4743), (389, 4730), (399, 4726), (412, 4719), (424, 4715),
                   (488, 4694), (534, 4680), (630, 4649), (679, 4634), (685, 4627), (689, 4618)])
_SERVICE = LineString([(360, 4803), (377, 4798), (467, 4769), (474, 4772), (482, 4771),
                       (502, 4765), (592, 4738), (596, 4739)])

def build(cell, m, lod):
    """Loading apron: concrete wheel stops in front of the Ролпласт loading bay."""
    if lod > 0: return
    for i, x in enumerate((512.0, 518.5, 525.0, 531.5, 538.0)):
        y = 4731.6
        if not _ok(cell, x, y) or roads.in_lane(x, y, .2): continue
        z = float(ground(x, y))
        m.box("concrete", (x, y, z + .06), (1.7, .18, .12), rot=-17, color="#9a978e")

def place(cell):
    r = rng(cell, "cells")

    # ---- concrete lamp poles on the south shoulder of the main road (none mapped!)
    for x, y, rot in _poles(cell, _MAIN, 55, 260, 44, 4.6, -1, x0=404, x1=596):
        yield "lights/lamp_conc", x, y, _z(cell, x, y), rot, .95 + .12 * r.random()
    # ---- two steel lamps at the service-road junction
    for x, y, rot in _poles(cell, _SERVICE, 95, 130, 30, 4.2, 1):
        yield "lights/lamp_steel", x, y, _z(cell, x, y), rot, 1.0

    # ---- waste-container groups by the warehouse doors
    for gx, gy, ang in ((421.0, 4774.5, -17.0), (527.0, 4732.5, 25.0), (587.0, 4742.0, 80.0)):
        if not _ok(cell, gx, gy): continue
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        n = 1 + (r.random() < .5)
        for i in range(int(n)):
            x, y = gx + ca * 1.7 * i, gy + sa * 1.7 * i
            if not _ok(cell, x, y) or roads.in_lane(x, y, .3): continue
            yield ("furniture/container_green" if r.random() < .25 else "furniture/container"), x, y, \
                  _z(cell, x, y), ang + r.uniform(-4, 4), 1.0
        for _ in range(r.choice((1, 2, 2, 3))):
            u, v = r.uniform(-1, 1.5 * n), r.choice((-1, 1)) * r.uniform(.8, 1.1)
            x, y = gx + ca * u - sa * v, gy + sa * u + ca * v
            if _ok(cell, x, y) and not roads.in_lane(x, y, .3):
                yield "furniture/trashbag", x, y, _z(cell, x, y), r.uniform(0, 360), r.uniform(.85, 1.15)

    # ---- bollards between the carriageway and the shop-front apron (north side)
    s = 62.0
    while s < 132.0:
        q = _MAIN.interpolate(s)
        a = _MAIN.interpolate(max(0, s - .5)); b = _MAIN.interpolate(min(_MAIN.length, s + .5))
        dx, dy = b.x - a.x, b.y - a.y; n = math.hypot(dx, dy) or 1; dx, dy = dx / n, dy / n
        x, y = q.x - dy * 5.0, q.y + dx * 5.0          # left of travel = north side
        if _ok(cell, x, y) and not roads.in_lane(x, y, .25):
            yield ("furniture/bollard_stone" if r.random() < .5 else "furniture/bollard"), x, y, _z(cell, x, y), 0, 1.0
        s += 3.6

    # ---- a bench + bin where people wait for the works bus, on the south grass
    for bx, by in ((448.0, 4700.5), (556.0, 4663.5)):
        if not _ok(cell, bx, by): continue
        q = _MAIN.interpolate(_MAIN.project(Point(bx, by)))
        yield "furniture/bench_iron", bx, by, _z(cell, bx, by), _face(bx, by, q.x, q.y), 1.0
        x, y = bx + 2.0, by + .4
        if _ok(cell, x, y):
            yield "furniture/bin_steel", x, y, _z(cell, x, y), r.uniform(0, 360), 1.0

    # ---- hydrants and a bike rack by the Ролпласт gate
    for hx, hy in ((497.0, 4688.0), (594.0, 4731.0)):
        if _ok(cell, hx, hy) and not roads.in_lane(hx, hy, .3):
            yield "furniture/hydrant", hx, hy, _z(cell, hx, hy), 0, 1.0
    if _ok(cell, 516.0, 4733.0) and not roads.in_lane(516.0, 4733.0, .3):
        yield "furniture/bike_rack", 516.0, 4733.0, _z(cell, 516.0, 4733.0), 107.0, 1.0