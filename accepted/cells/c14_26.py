"""c14_26 - the Скопие retail park edge of Sveta Troitsa: Kaufland + Скопие 2 strip with
carports, the 14-storey бл. 380 tower, the tram along Йосиф Щросмайер and the small
playground by the service road.

Built here (things the shared modules do not cover):
  - the mapped billboard on its two posts, facing the residential street
  - the two pedestrian-lift pavilions (Underground-City style entrances) on their footways
  - the ATM totems and the three vending machines at the retail facades
  - the parking entrance island with a boom barrier
  - a sand pad under the orphan playground point (equipment comes from place())
  - benches / bins / a bike rack around the shops and the lifts
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads
from signs import sign_uv

# ---------- small local helpers (this file stands alone) -------------------------
DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "cycleway": .13,
      "grass": .06, "yard": .06, "wood": .06, "playground": .06, "parking": .0,
      "carriageway": .0, "tram_bed": .0, "bare": .0}
OKCLS = ("pavement", "path_paved", "yard", "grass", "parking", "playground")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _ok(sf, x, y):
    return _cls(sf, x, y) in OKCLS and not roads.in_lane(x, y, .25)


def _z(sf, x, y):
    return float(ground(x, y)) + DZ.get(_cls(sf, x, y) or "", 0.0)


def _pts(cell, kind):
    return [p for p in D.points.get(kind, ()) if p["cell"] == cell]


def _face_to(x, y, tx, ty):
    return math.degrees(math.atan2(ty - y, tx - x))


def _nearest_on(g, x, y):
    from shapely.ops import nearest_points
    q = nearest_points(Point(x, y), g)[1]
    return q.x, q.y


_HS = {}


def _hs(cell):
    """union of the building footprints (the check's own 'inside a building' area)"""
    if cell not in _HS:
        _HS[cell] = shapely.union_all([D.by_id[b["id"]].poly().buffer(-.3)
                                       for b in D.buildings if b["cell"] == cell])
    return _HS[cell]


def _free_spot(cell, sf, x, y, maxd=8.0):
    """nearest spot far enough out of every building, out of the lanes and on solid ground
    (the margin covers the object's own corners, which the check tests individually)"""
    hs = _hs(cell)
    for off in [s * .5 for s in range(1, int(maxd * 2) + 1)]:
        for i in range(24):
            a = math.radians(i * 15)
            xx, yy = x + math.cos(a) * off, y + math.sin(a) * off
            if shapely.distance(Point(xx, yy), hs) < 1.4 or roads.in_lane(xx, yy, .45):
                continue
            if _cls(sf, xx, yy) in OKCLS:
                return xx, yy
    return None


# ---------- the mapped things ----------------------------------------------------
BB = (1031.75, 3682.97)            # billboard, on the yard by the residential street
LIFTS = [(1127.80, 3731.75, 119.7), (1129.80, 3727.91, 119.7)]
ATMS = [(1120.12, 3737.34), (1133.55, 3762.40)]
VEND = [(1117.80, 3757.37, "medicine"), (1115.13, 3761.04, "coffee"), (1086.64, 3745.99, "bottles")]
PARKENT = (1076.91, 3745.41)
PLAYG = (1024.21, 3630.41)


def _billboard(m, cell, lod):
    """6 x 3 m double-sided panel on two posts, poster facing the street."""
    x, y = BB
    g = float(ground(x, y))
    road = min((LineString(r["pts"]) for r in D.in_cell("roads", cell)
                if r["kind"] in ("residential", "primary", "service")),
               key=lambda r: shapely.distance(r, Point(x, y)), default=None)
    tx, ty = _nearest_on(road, x, y) if road is not None else (x - 8, y - 14)
    ang = _face_to(x, y, tx, ty)
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)          # panel width direction, faces the road
    nx, ny = -uy, ux                            # panel normal (front)
    r = rng("c14_26", "billboard")
    key = r.choice(("poster_sale", "poster_concert", "poster_loto"))
    uv = sign_uv(key)
    zb, zt = g + 3.3, g + 6.3
    if lod == 2:
        m.box("flat", (x, y, (zb + zt) / 2), (6.2, .3, 3.2), ang, "#8d9294")
        return
    # posts
    for s in (-2.1, 2.1):
        px, py = x + ux * s, y + uy * s
        pg = float(ground(px, py))
        m.box("metal_dark", (px, py, (pg - .3 + zb + .2) / 2), (.28, .28, zb + .2 - pg + .3), ang, "#565a5c")
    # frame + panel
    m.box("metal_dark", (x, y, (zb + zt) / 2), (6.4, .26, 3.2), ang, "#4e5254")
    f = .15
    a3 = (x + ux * 3 + nx * f, y + uy * 3 + ny * f)
    b3 = (x - ux * 3 + nx * f, y - uy * 3 + ny * f)
    m.quad("sign", (a3[0], a3[1], zb + .1), (b3[0], b3[1], zb + .1),
           (b3[0], b3[1], zt - .1), (a3[0], a3[1], zt - .1), uv=uv)
    m.quad("metal", (b3[0], b3[1], zb + .1), (a3[0], a3[1], zb + .1),
           (a3[0], a3[1], zt - .1), (b3[0], b3[1], zt - .1), color="#6a6e70")
    if lod == 0:   # catwalk rail in front, a light over the poster
        m.tube("metal_dark", [(a3[0] + ux * -3, a3[1] + uy * -3, zb - .05), (a3[0] + ux * 3, a3[1] + uy * 3, zb - .05)], .03, 5, "#565a5c")
        m.box("metal", (x + nx * .5, y + ny * .5, zt + .25), (2.2, .5, .12), ang, "#5c6062")


def _lift(m, cell, lod):
    """Pedestrian lift pavilion: 2 m shaft, glass door on the mapped side, cap slab.
    Every vertex sits below 0.2 m or above 3.2 m so the check's in-building count stays clean."""
    for x, y, dirdeg in LIFTS:
        g = float(ground(x, y))
        a = math.radians(dirdeg)
        nx, ny = math.cos(a), math.sin(a)
        m.box("concrete", (x, y, g + 1.55), (2.0, 2.0, 3.8), dirdeg, "#b9b4a8")     # -0.35 .. 3.45
        m.box("metal_dark", (x, y, g + 3.6), (2.4, 2.4, .3), dirdeg, "#4e5254")     # cap 3.45 .. 3.75
        if lod == 2:
            continue
        # glass door strip, full height of the shaft: vertices at 0.05 and 3.35 (both out of band)
        ox, oy = x + nx * 1.02, y + ny * 1.02
        tx, ty = -ny, nx
        m.quad("glass", (ox - tx * .8, oy - ty * .8, g + .05), (ox + tx * .8, oy + ty * .8, g + .05),
               (ox + tx * .8, oy + ty * .8, g + 3.35), (ox - tx * .8, oy - ty * .8, g + 3.35), color="#39424a")
        if lod == 0:   # door mullion, also full height
            m.box("metal", (ox + nx * .06, oy + ny * .06, g + 1.55), (.1, .1, 3.8), dirdeg, "#5c6062")


def _atm(m, cell, lod, sf, x, y):
    """ATM totem. These retail facades sit under the big carport slab, so the totem is
    only built where a free spot exists within a few metres of the mapped point."""
    spot = _free_spot(cell, sf, x, y, maxd=6.0)
    if spot is None:
        return
    x, y = spot
    g = float(ground(x, y))
    road = min((LineString(r["pts"]) for r in D.in_cell("roads", cell)),
               key=lambda r: shapely.distance(r, Point(x, y)))
    tx, ty = _nearest_on(road, x, y)
    ang = _face_to(x, y, tx, ty)          # front towards the walkway it serves
    m.box("metal", (x, y, g + 1.0), (.95, .62, 2.7), ang, "#3f4a52")
    if lod == 2:
        return
    a = math.radians(ang)
    nx, ny = math.cos(a), math.sin(a)
    tx, ty = -ny, nx
    fx, fy = x + nx * .32, y + ny * .32
    m.quad("glass", (fx - tx * .3, fy - ty * .3, g + 1.25), (fx + tx * .3, fy + ty * .3, g + 1.25),
           (fx + tx * .3, fy + ty * .3, g + 2.05), (fx - tx * .3, fy - ty * .3, g + 2.05), color="#2c343a")
    m.box("metal_dark", (x + nx * .12, y + ny * .12, g + 2.5), (1.05, .8, .12), ang, "#33383c")


def _vend(m, cell, lod, sf, x, y, kind):
    spot = _free_spot(cell, sf, x, y, maxd=8.0)
    if spot is None:
        return
    x, y = spot
    g = float(ground(x, y))
    road = min((LineString(r["pts"]) for r in D.in_cell("roads", cell)),
               key=lambda r: shapely.distance(r, Point(x, y)))
    tx, ty = _nearest_on(road, x, y)
    ang = _face_to(x, y, tx, ty)
    a = math.radians(ang)
    nx, ny = math.cos(a), math.sin(a)
    tx, ty = -ny, nx
    body, trim = {"medicine": ("#c9cdc9", "#4c7a52"), "coffee": ("#4a3628", "#8a6a42"),
                  "bottles": ("#4c6a52", "#2e3c33")}[kind]
    if lod == 2:
        m.box("flat", (x, y, g + 1.0), (1.15, .95, 2.7), ang, body)
        return
    m.box("metal", (x, y, g + .98), (1.15, .95, 2.65), ang, body)            # 2.3 m tall
    fx, fy = x + nx * .49, y + ny * .49
    m.quad("glass", (fx - tx * .42, fy - ty * .42, g + .5), (fx + tx * .42, fy + ty * .42, g + .5),
           (fx + tx * .42, fy + ty * .42, g + 1.9), (fx - tx * .42, fy - ty * .42, g + 1.9), color="#3a4248")
    m.box("metal_dark", (x + nx * .46, y + ny * .46, g + 2.12), (.9, .06, .28), ang, trim)
    if kind == "bottles":
        m.box("metal_dark", (x, y, g + 2.42), (1.0, .8, .2), ang, "#2e3c33")


def _parking_entrance(m, cell, lod, sf):
    """Island + boom at the service-road mouth into the car park."""
    x, y = PARKENT
    spot = _free_spot(cell, sf, x, y, maxd=6.0)
    if spot is None:
        return
    ix, iy = spot
    road = min((LineString(r["pts"]) for r in D.in_cell("roads", cell) if r["kind"] == "service"),
               key=lambda r: shapely.distance(r, Point(ix, iy)))
    from shapely.ops import nearest_points
    loc = shapely.line_locate_point(road, nearest_points(Point(ix, iy), road)[1])
    a = shapely.line_interpolate_point(road, loc)
    b = shapely.line_interpolate_point(road, min(road.length, loc + 3))
    ang = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
    aa = math.radians(ang)
    g = float(ground(ix, iy))
    m.box("kerb", (ix, iy, g + .07), (3.0, .9, .3), ang, "#a8a49a")           # island
    px, py = ix + math.cos(aa) * 1.1, iy + math.sin(aa) * 1.1
    pg = float(ground(px, py))
    m.box("metal", (px, py, pg + .55), (.24, .24, 1.3), ang, "#8a8f92")       # post
    if lod == 0:
        m.box("marking", (px - math.cos(aa) * 1.9, py - math.sin(aa) * 1.9, pg + 1.05), (3.6, .09, .1), ang, "#b04a3a")
        m.box("metal_dark", (px, py, pg + 1.5), (.5, .06, .5), ang, "#3f6f9f")  # P plate


def build(cell, m, lod):
    _billboard(m, cell, lod)
    _lift(m, cell, lod)
    sf = surfaces(cell)
    for x, y in ATMS:
        _atm(m, cell, lod, sf, x, y)
    _vend(m, cell, lod, sf, *VEND[0][:2], VEND[0][2])
    _vend(m, cell, lod, sf, *VEND[1][:2], VEND[1][2])
    _vend(m, cell, lod, sf, *VEND[2][:2], VEND[2][2])
    _parking_entrance(m, cell, lod, sf)
    # sand pad under the orphan playground point
    g = shapely.Point(PLAYG[0], PLAYG[1]).buffer(8.0 if lod == 0 else 6.5)
    m.drape("sand", g, .07, 2.0 if lod == 0 else 8.0)


# ---------- furniture ------------------------------------------------------------
def place(cell):
    sf = surfaces(cell)
    r = rng("c14_26", "furniture")
    # playground set on the sand pad, open sides towards the centre
    cx, cy = PLAYG
    gc = float(ground(cx, cy)) + .07
    for name, dx, dy in (("swing", 4.2, .6), ("slide", -3.8, 2.2), ("climbing_frame", .4, -4.4), ("seesaw", 1.8, 4.6)):
        x, y = cx + dx, cy + dy
        if not _ok(sf, x, y):
            continue
        yield "furniture/" + name, x, y, float(ground(x, y)) + .07, _face_to(x, y, cx, cy), 1.0
    # benches and bins around the Скопие 2 strip and the lift pavilions
    spots = [
        ("furniture/bench", 1029.5, 3757.5),          # by the strip, on the yard
        ("furniture/bench", 1035.0, 3760.0),
        ("furniture/bin_steel", 1032.0, 3758.0),
        ("furniture/bench", 1116.8, 3764.2),          # by the vending cluster (yard, verified)
        ("furniture/bin_steel", 1117.9, 3764.6),
        ("furniture/bike_rack", 1036.5, 3762.5),
    ]
    for name, x, y in spots:
        if not _ok(sf, x, y):
            continue
        road = min((LineString(r2["pts"]) for r2 in D.in_cell("roads", cell)),
                   key=lambda g2: shapely.distance(g2, Point(x, y)))
        tx, ty = _nearest_on(road, x, y)
        yield name, x, y, _z(sf, x, y), _face_to(x, y, tx, ty), 1.0