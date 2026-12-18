"""c26_06: Кампус Лозенец (факултен комплекс до бул. Джеймс Баучер 5) + редът от
хетителни блокове от 60-те по булеварда.
Ръчни детайли, които данните не носят: campus flagpoles with flags, the clock column,
the billboard on the corner, coffee/food vending machines and the ATM by the canteen
block, two memorial plaques, an information board; a bike rack at the mapped parking.
Standalone: helpers copied in, rng(cell/topic) everywhere."""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO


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
    """A mapped point that sits inside a building or a lane: step it out to the first free spot."""
    if not (hs.contains(Point(x, y)) or lane.contains(Point(x, y))):
        return x, y
    for r in np.arange(.6, 9., .6):
        for a in np.arange(0., 2 * math.pi, math.pi / 6):
            xx, yy = x + r * math.cos(a), y + r * math.sin(a)
            if not (hs.contains(Point(xx, yy)) or lane.contains(Point(xx, yy))):
                return xx, yy
    return x, y


def _cls(sf, x, y):
    for k, g in sf.items():
        if g.contains(Point(x, y)):
            return k
    return None


def _z(sf, x, y):
    dz = {"pavement": .13, "path_paved": .13, "steps": .13, "grass": .06, "yard": .06,
          "wood": .06, "playground": .06, "parking": 0., "carriageway": 0., "tram_bed": 0.}.get(_cls(sf, x, y), .02)
    return float(ground(x, y)) + dz


def _face(rot):                                            # facing unit vector + side vector
    a = math.radians(rot)
    return math.cos(a), math.sin(a), -math.sin(a), math.cos(a)


# ---- Bulgarian flag on a pole (white / green / red, hanging a little) ----
FLAG = ("#e9e7e2", "#3d8a5c", "#c3392f")


def _flagpole(m, x, y, z, rot, h=8.0, lod=0):
    m.tube("metal", [(x, y, z), (x, y, z + h)], .055, 6 if lod == 0 else 4, "#b4b7ba")
    m.revolve("metal", [(.09, 0), (.09, .12), (.05, .18)], (x, y, z + h), 8, "#8f9295")
    ux, uy, _, _ = _face(rot)
    L, band = 1.65, .32
    for i, col in enumerate(FLAG):
        z0 = z + h - .15 - (2 - i) * band
        p0 = (x + ux * .06, y + uy * .06, z0)
        pm = (x + ux * L * .55, y + uy * L * .55, z0 - .06)
        p1 = (x + ux * L, y + uy * L, z0 - .22)
        for pa, pb in ((p0, pm), (pm, p1)):
            m.quad("fabric", (pa[0], pa[1], pa[2]), (pb[0], pb[1], pb[2]),
                   (pb[0], pb[1], pb[2] - band), (pa[0], pa[1], pa[2] - band), col)


# ---- pole billboard, panel faces rot ----
def _billboard(m, x, y, z, rot, lod=0):
    ux, uy, sx, sy = _face(rot)
    W, H, z0 = 6.0, 3.0, z + 1.3
    for s in (-1, 1):
        px, py = x + sx * s * (W / 2 - .7), y + sy * s * (W / 2 - .7)
        m.tube("metal_dark", [(px, py, z), (px, py, z0 + H)], .09, 6 if lod == 0 else 4, "#5f6265")
    for n, col in ((.05, "#c9c2b0"), (-.09, "#8d887c")):                 # front ad panel, back panel
        a = (x + ux * n - sx * W / 2, y + uy * n - sy * W / 2)
        b = (x + ux * n + sx * W / 2, y + uy * n + sy * W / 2)
        m.quad("flat", (a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z0 + H), (a[0], a[1], z0 + H), col)
        if n > 0:                                                         # muted ad: two colour bands
            m.quad("flat", (a[0], a[1], z0 + H * .55), (b[0], b[1], z0 + H * .55),
                   (b[0], b[1], z0 + H * .95), (a[0], a[1], z0 + H * .95), "#a85a44")
            m.quad("flat", (a[0] + sx * .5, a[1] + sy * .5, z0 + H * .18), (b[0] - sx * .5, b[1] - sy * .5, z0 + H * .18),
                   (b[0] - sx * .5, b[1] - sy * .5, z0 + H * .42), (a[0] + sx * .5, a[1] + sy * .5, z0 + H * .42), "#5c6165")
    m.tube("metal_dark", [(a0 := x - ux * .04 - sx * (W / 2 + .06), a1 := y - uy * .04 - sy * (W / 2 + .06), z0 + H + .05),
                          (x - ux * .04 + sx * (W / 2 + .06), y - uy * .04 + sy * (W / 2 + .06), z0 + H + .05)], .05, 4, "#4c4f52")


# ---- vending machine / ATM kiosk, front faces rot ----
def _vending(m, x, y, z, rot, kind="coffee", lod=0):
    ux, uy, sx, sy = _face(rot)
    W, Dp, H = (.85, .8, 1.9) if kind != "atm" else (1.3, .55, 2.3)
    col = {"coffee": "#7c2f2a", "food": "#3f5a75", "parking": "#5a6b52"}.get(kind, "#4a4d50")
    m.box("metal", (x, y, z + H / 2), (Dp, W, H), rot, col)
    f = (x + ux * (Dp / 2 + .012), y + uy * (Dp / 2 + .012))              # glass front, 1.2 cm clear of the body
    z0, z1 = z + (1.0 if kind == "atm" else .45), z + H - .35
    m.quad("glass_shop", (f[0] - sx * W * .36, f[1] - sy * W * .36, z0), (f[0] + sx * W * .36, f[1] + sy * W * .36, z0),
           (f[0] + sx * W * .36, f[1] + sy * W * .36, z1), (f[0] - sx * W * .36, f[1] - sy * W * .36, z1), "#39424a")
    m.quad("flat", (f[0] - sx * W * .4, f[1] - sy * W * .4, z + H - .3), (f[0] + sx * W * .4, f[1] + sy * W * .4, z + H - .3),
           (f[0] + sx * W * .4, f[1] + sy * W * .4, z + H - .08), (f[0] - sx * W * .4, f[1] - sy * W * .4, z + H - .08), "#d8d4c8")


# ---- clock column ----
def _clock(m, x, y, z, rot, lod=0):
    m.box("concrete", (x, y, z + .18), (.42, .42, .36), rot, "#a29a89")
    m.tube("metal_dark", [(x, y, z + .3), (x, y, z + 3.1)], .065, 6 if lod == 0 else 4, "#4c4f52")
    ux, uy, sx, sy = _face(rot)
    m.box("flat", (x, y, z + 3.3), (.16, .52, .52), rot, "#3f4245")
    for s in (1, -1):
        cx, cy = x + ux * .09 * s, y + uy * .09 * s
        m.quad("flat", (cx - sx * .2, cy - sy * .2, z + 3.1), (cx + sx * .2, cy + sy * .2, z + 3.1),
               (cx + sx * .2, cy + sy * .2, z + 3.5), (cx - sx * .2, cy - sy * .2, z + 3.5), "#e6e3d6")
        if lod == 0:
            m.tube("flat", [(cx, cy, z + 3.3), (cx + ux * .01 * s, cy + uy * .01 * s, z + 3.44)], .012, 4, "#2c2e30")
            m.tube("flat", [(cx, cy, z + 3.3), (cx - uy * .12 * s, cy + ux * .12 * s, z + 3.36)], .012, 4, "#2c2e30")


# ---- memorial plaque on a stone pedestal ----
def _plaque(m, x, y, z, rot, lod=0):
    m.box("stone", (x, y, z + .5), (.72, .3, 1.0), rot, "#a99d87")
    m.box("stone", (x, y, z + 1.04), (.8, .38, .08), rot, "#b3a78f")
    ux, uy, sx, sy = _face(rot)
    m.quad("flat", (x + ux * .16 - sx * .26, y + uy * .16 - sy * .26, z + .62), (x + ux * .16 + sx * .26, y + uy * .16 + sy * .26, z + .62),
           (x + ux * .16 + sx * .26, y + uy * .16 + sy * .26, z + .95), (x + ux * .16 - sx * .26, y + uy * .16 - sy * .26, z + .95), "#6f5b41")


# ---- campus information board ----
def _board(m, x, y, z, rot, lod=0):
    ux, uy, sx, sy = _face(rot)
    for s in (-1, 1):
        px, py = x + sx * s * .9, y + sy * s * .9
        m.tube("wood", [(px, py, z), (px, py, z + 2.15)], .06, 4, "#7a6a52")
    a = (x - sx * 1.05, y - sy * 1.05)
    b = (x + sx * 1.05, y + sy * 1.05)
    m.quad("flat", (a[0], a[1], z + .8), (b[0], b[1], z + .8), (b[0], b[1], z + 2.0), (a[0], a[1], z + 2.0), "#ddd6c2")
    m.quad("flat", (a[0] - ux * .03, a[1] - uy * .03, z + .8), (b[0] - ux * .03, b[1] - uy * .03, z + .8),
           (b[0] - ux * .03, b[1] - uy * .03, z + 2.0), (a[0] - ux * .03, a[1] - uy * .03, z + 2.0), "#8d887c")
    m.box("roof_metal", (x, y, z + 2.1), (2.3, .5, .06), rot, "#6b6e72")


def build(cell, m, lod):
    sf = surfaces(cell)
    hs, lane = _free(cell)
    def spot(x, y):
        x, y = _outside(hs, lane, x, y)
        return x, y, _z(sf, x, y)
    for p in _pts(cell, "flagpole"):
        x, y, z = spot(p["x"], p["y"])
        _flagpole(m, x, y, z, 200.0 + 40 * rng(cell, "flag", p["x"]).random(), lod=lod)
    for p in _pts(cell, "billboard"):
        x, y, z = spot(p["x"], p["y"])
        _billboard(m, x, y, z, float((p.get("tags") or {}).get("direction", 65)) + 180, lod=lod)
    for p in _pts(cell, "vending_machine"):
        k = (p.get("tags") or {}).get("vending", "coffee")
        x, y, z = spot(p["x"], p["y"])
        _vending(m, x, y, z, {"coffee": 270., "food": 270.}.get(k, 250.), k, lod)
    for p in _pts(cell, "atm"):
        x, y, z = spot(p["x"], p["y"])
        _vending(m, x, y, z, 20., "atm", lod)
    for p in _pts(cell, "memorial"):
        x, y, z = spot(p["x"], p["y"])
        _plaque(m, x, y, z, 160., lod)
    for p in _pts(cell, "clock"):
        x, y, z = spot(p["x"], p["y"])
        _clock(m, x, y, z, 25., lod)
    for p in _pts(cell, "board"):
        x, y, z = spot(p["x"], p["y"])
        _board(m, x, y, z, 250., lod)


def place(cell):
    sf = surfaces(cell)
    hs, lane = _free(cell)
    for p in _pts(cell, "bicycle_parking"):
        x, y = _outside(hs, lane, p["x"], p["y"])
        yield "furniture/bike_rack", x, y, _z(sf, x, y), 160., 1.0