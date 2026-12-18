"""c11_32 - the market row and the works yards behind it. The paved strip in front of the
shops is empty: no bollards to keep cars off the frontage, no benches, no bins, no bike
racks, and the yard has no little concrete ТП kiosk with its warning triangle that stands
in every Bulgarian industrial yard. All of that goes here; the rail siding keeps its
distance (it belongs to the ground module).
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

# the service road along the market frontage, as mapped
_FRONT = LineString([(376, 4880), (384, 4885), (391, 4887), (407, 4888), (413, 4887),
                     (438, 4879), (489, 4859), (493, 4860)])
_EAST = LineString([(506, 4884), (510, 4885), (574, 4860), (611, 4846)])

def _kiosk(cell, m, x, y, rot=28.0):
    """A Soviet-successor ТП kiosk: plinth, panel box, cap, louvre door, warning triangle."""
    z = float(ground(x, y))
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    P = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)      # local (along, out)
    m.box("concrete", (x, y, z + .08), (2.5, 1.9, .16), rot=rot, color="#a3a099")
    m.box("concrete_panel", (x, y, z + .16 + 1.12), (2.3, 1.7, 2.24), rot=rot, color="#b6b3a9")
    m.box("concrete", (x, y, z + .16 + 2.24 + .06), (2.55, 1.95, .12), rot=rot, color="#98958d")
    # louvre door on the front (local +v), slightly proud of the wall
    fx, fy = P(0, .87)
    m.box("metal_dark", (fx, fy, z + .16 + 1.0), (.85, .04, 1.95), rot=rot, color="#565a5c")
    for i in range(4):                                              # louvre slats
        lx, ly = P(-.72, .87)
        m.box("metal_dark", (lx, ly, z + 1.5 + i * .18), (.7, .03, .06), rot=rot, color="#4a4e50")
    # warning triangle on the door
    t1, t2, t3 = P(-.18, .90), P(.18, .90), P(0, .90)
    m.tri("sign", [(t1[0], t1[1], z + 1.55), (t2[0], t2[1], z + 1.55), (t3[0], t3[1], z + 1.86)],
          color="#c8a52c")

def build(cell, m, lod):
    """The ТП kiosk in the yard between the hall and the market."""
    if lod > 0: return
    for kx, ky in ((499.0, 4845.0), (478.0, 4836.0), (521.0, 4842.0), (430.0, 4900.0), (452.0, 4903.0)):
        if _ok(cell, kx, ky) and not roads.in_lane(kx, ky, .3):
            _kiosk(cell, m, kx, ky)
            break

def place(cell):
    r = rng(cell, "cells")

    # ---- bollards along the shop frontage: cars stay on the road
    s = 22.0
    while s < 105.0:
        q = _FRONT.interpolate(s)
        a = _FRONT.interpolate(max(0, s - .5)); b = _FRONT.interpolate(min(_FRONT.length, s + .5))
        dx, dy = b.x - a.x, b.y - a.y; n = math.hypot(dx, dy) or 1; dx, dy = dx / n, dy / n
        x, y = q.x + dy * 11.5, q.y - dx * 11.5          # right of travel = south, shop side
        if _ok(cell, x, y) and not roads.in_lane(x, y, .25):
            yield ("furniture/bollard_stone" if r.random() < .45 else "furniture/bollard"), x, y, _z(cell, x, y), 0, 1.0
        s += 3.4

    # ---- benches + bins on the frontage pavement, open side to the shops
    for bx, by in ((428.0, 4868.0), (407.0, 4872.5)):
        if not _ok(cell, bx, by): continue
        q = _FRONT.interpolate(_FRONT.project(Point(bx, by)))
        yield "furniture/bench_iron", bx, by, _z(cell, bx, by), _face(bx, by, q.x, q.y), 1.0
    for bxn, byn in ((431.5, 4867.0), (409.5, 4871.5), (452.0, 4866.0), (392.0, 4877.0)):
        if _ok(cell, bxn, byn):
            yield "furniture/bin_steel", bxn, byn, _z(cell, bxn, byn), r.uniform(0, 360), 1.0

    # ---- bike racks by the two market entrances, post box at the west corner
    for rx, ry, ra in ((455.0, 4867.5, 103.0), (415.0, 4871.0, 103.0)):
        if _ok(cell, rx, ry) and not roads.in_lane(rx, ry, .3):
            yield "furniture/bike_rack", rx, ry, _z(cell, rx, ry), ra, 1.0
    if _ok(cell, 391.0, 4876.0) and not roads.in_lane(391.0, 4876.0, .3):
        q = _FRONT.interpolate(_FRONT.project(Point(391.0, 4876.0)))
        yield "furniture/postbox", 391.0, 4876.0, _z(cell, 391.0, 4876.0), _face(391.0, 4876.0, q.x, q.y), 1.0

    # ---- steel lamps on the east service road (data stops at the west gate)
    for s, side in ((24, 1), (68, -1)):
        q = _EAST.interpolate(s)
        a = _EAST.interpolate(max(0, s - .5)); b = _EAST.interpolate(min(_EAST.length, s + .5))
        dx, dy = b.x - a.x, b.y - a.y; n = math.hypot(dx, dy) or 1; dx, dy = dx / n, dy / n
        x, y = q.x - dy * side * 4.4, q.y + dx * side * 4.4
        if not (_ok(cell, x, y) and not roads.in_lane(x, y, .25)):
            x, y = q.x + dy * side * 4.4, q.y - dx * side * 4.4       # other shoulder
        if _ok(cell, x, y) and not roads.in_lane(x, y, .25):
            yield "lights/lamp_steel", x, y, _z(cell, x, y), math.degrees(math.atan2(q.y - y, q.x - x)), 1.0

    # ---- waste containers in the works yards
    for gx, gy, ang in ((497.0, 4851.0, 20.0), (533.0, 4881.0, 100.0)):
        if not _ok(cell, gx, gy): continue
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for i in range(1 + int(r.random() < .5)):
            x, y = gx + ca * 1.7 * i, gy + sa * 1.7 * i
            if not _ok(cell, x, y) or roads.in_lane(x, y, .3): continue
            yield ("furniture/container_green" if r.random() < .25 else "furniture/container"), x, y, \
                  _z(cell, x, y), ang + r.uniform(-4, 4), 1.0
        for _ in range(r.choice((1, 2, 2))):
            u, v = r.uniform(-1, 1.5), r.choice((-1, 1)) * r.uniform(.8, 1.1)
            x, y = gx + ca * u - sa * v, gy + sa * u + ca * v
            if _ok(cell, x, y) and not roads.in_lane(x, y, .3):
                yield "furniture/trashbag", x, y, _z(cell, x, y), r.uniform(0, 360), r.uniform(.85, 1.15)

    # ---- hydrants
    for hx, hy in ((445.0, 4868.0), (505.0, 4868.0)):
        if _ok(cell, hx, hy) and not roads.in_lane(hx, hy, .3):
            yield "furniture/hydrant", hx, hy, _z(cell, hx, hy), 0, 1.0