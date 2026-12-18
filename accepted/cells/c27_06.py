"""c27_06: пл. Велчова завера, Факултет по химия и фармация, редовете нови апартаменти
по Стоян Михайловски и Златовръх, обекти с търговски перваци.
Ръчни детайли: billboard на полето до спирката, vending машини (parking-ticket, кафе)
и ATM до входа, бетонни кашпи с храсти на площада. Standalone: helpers copied in."""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

SKIP = ("carriageway", "building", "tram_bed", "water", "cut")


def _pts(cell, kind):
    return [p for p in D.points.get(kind, ()) if p["cell"] == cell]


def _free(cell):
    """(building union, traffic-lane union): points must stand clear of both. Neighbouring
    buildings whose centre lies in another cell count too, so scan all of them."""
    near = cell_box(cell).buffer(30)
    hs = shapely.union_all([b.poly().buffer(.7) for b in D.buildings if b.poly().intersects(near)])
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
                              if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
    return hs, lane


def _outside(hs, lane, x, y):
    """A mapped point that sits inside a building or a lane: step it out to the first free spot.
    None when there is no free spot within 9 m (deep inside a campus block): skip the object."""
    if not (hs.contains(Point(x, y)) or lane.contains(Point(x, y))):
        return x, y
    for r in np.arange(.6, 9., .6):
        for a in np.arange(0., 2 * math.pi, math.pi / 6):
            xx, yy = x + r * math.cos(a), y + r * math.sin(a)
            if not (hs.contains(Point(xx, yy)) or lane.contains(Point(xx, yy))):
                return xx, yy
    return None


def _cls(sf, x, y):
    for k, g in sf.items():
        if g.contains(Point(x, y)):
            return k
    return None


def _z(sf, x, y):
    dz = {"pavement": .13, "path_paved": .13, "steps": .13, "grass": .06, "yard": .06,
          "wood": .06, "playground": .06, "parking": 0., "carriageway": 0., "tram_bed": 0.}.get(_cls(sf, x, y), .02)
    return float(ground(x, y)) + dz


def _face(rot):
    a = math.radians(rot)
    return math.cos(a), math.sin(a), -math.sin(a), math.cos(a)


# square planters (concrete box + soil): placed by hand on the open ground of пл. Велчова завера
PLANTERS = [(3668.5, -318.5), (3684.0, -306.0), (3689.5, -305.5), (3697.0, -315.0)]


def _planter(m, x, y, z, rot, lod=0):
    m.box("concrete", (x, y, z + .27), (1.3, 1.3, .54), rot, "#a5a094")
    m.box("soil", (x, y, z + .5), (1.1, 1.1, .1), rot, "#5d4f3d")


def _billboard(m, x, y, z, rot, lod=0):
    ux, uy, sx, sy = _face(rot)
    W, H, z0 = 6.0, 3.0, z + 1.3
    for s in (-1, 1):
        px, py = x + sx * s * (W / 2 - .7), y + sy * s * (W / 2 - .7)
        m.tube("metal_dark", [(px, py, z), (px, py, z0 + H)], .09, 6 if lod == 0 else 4, "#5f6265")
    for n, col in ((.05, "#c9c2b0"), (-.09, "#8d887c")):
        a = (x + ux * n - sx * W / 2, y + uy * n - sy * W / 2)
        b = (x + ux * n + sx * W / 2, y + uy * n + sy * W / 2)
        m.quad("flat", (a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z0 + H), (a[0], a[1], z0 + H), col)
        if n > 0:
            m.quad("flat", (a[0], a[1], z0 + H * .5), (b[0], b[1], z0 + H * .5),
                   (b[0], b[1], z0 + H * .92), (a[0], a[1], z0 + H * .92), "#3f5a75")
            m.quad("flat", (a[0] + sx * .4, a[1] + sy * .4, z0 + H * .15), (b[0] - sx * .4, b[1] - sy * .4, z0 + H * .15),
                   (b[0] - sx * .4, b[1] - sy * .4, z0 + H * .36), (a[0] + sx * .4, a[1] + sy * .4, z0 + H * .36), "#c9a24a")


def _vending(m, x, y, z, rot, kind="coffee", lod=0):
    ux, uy, sx, sy = _face(rot)
    W, Dp, H = (.85, .8, 1.9) if kind != "atm" else (1.3, .55, 2.3)
    col = {"coffee": "#7c2f2a", "food": "#3f5a75", "parking": "#5a6b52"}.get(kind, "#4a4d50")
    m.box("metal", (x, y, z + H / 2), (Dp, W, H), rot, col)
    f = (x + ux * (Dp / 2 + .012), y + uy * (Dp / 2 + .012))
    z0, z1 = z + (1.0 if kind == "atm" else .45), z + H - .35
    m.quad("glass_shop", (f[0] - sx * W * .36, f[1] - sy * W * .36, z0), (f[0] + sx * W * .36, f[1] + sy * W * .36, z0),
           (f[0] + sx * W * .36, f[1] + sy * W * .36, z1), (f[0] - sx * W * .36, f[1] - sy * W * .36, z1), "#39424a")
    m.quad("flat", (f[0] - sx * W * .4, f[1] - sy * W * .4, z + H - .3), (f[0] + sx * W * .4, f[1] + sy * W * .4, z + H - .3),
           (f[0] + sx * W * .4, f[1] + sy * W * .4, z + H - .08), (f[0] - sx * W * .4, f[1] - sy * W * .4, z + H - .08), "#d8d4c8")


def build(cell, m, lod):
    sf = surfaces(cell)
    hs, lane = _free(cell)
    for p in _pts(cell, "billboard"):
        q = _outside(hs, lane, p["x"], p["y"])
        if q: _billboard(m, q[0], q[1], _z(sf, *q), 250., lod)
    for p in _pts(cell, "vending_machine"):
        k = (p.get("tags") or {}).get("vending", "")
        kind = {"parking_tickets": "parking", "coffee": "coffee"}.get(k, "food")
        q = _outside(hs, lane, p["x"], p["y"])
        if not q: continue
        rot = 270. if q[1] < -380 else 180.
        _vending(m, q[0], q[1], _z(sf, *q), rot, kind, lod)
    for p in _pts(cell, "atm"):
        q = _outside(hs, lane, p["x"], p["y"])
        if q: _vending(m, q[0], q[1], _z(sf, *q), 90., "atm", lod)
    for x, y in PLANTERS:
        if _cls(sf, x, y) not in SKIP:
            _planter(m, x, y, _z(sf, x, y), 0., lod)


def place(cell):
    sf = surfaces(cell)
    hs, lane = _free(cell)
    for p in _pts(cell, "bicycle_parking"):
        q = _outside(hs, lane, p["x"], p["y"])
        if q: yield "furniture/bike_rack", q[0], q[1], _z(sf, *q), 90., 1.0
    for x, y in PLANTERS:
        if _cls(sf, x, y) not in SKIP:
            yield "trees/shrub", x, y, _z(sf, x, y) + .48, rng(x, y, "shrub").uniform(0, 360), .38