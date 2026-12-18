"""c32_22 - south half: the 44 SU "Neofit Bozveli" school and its yard, the
kindergarten, the old village rows (Cap. Georgi Mamarchev and side streets) with
their backyards, the optica factory, the big warehouse and bl. 112 on the east.

Details: worn gravel paths at the school / kindergarten / panel doors, a flagpole
in the schoolyard, the kindergarten play set, village clotheslines (two posts and
a wire) in the west backyards, work vans by the warehouse, benches at the school
and at the bus stop on Ul. Panayot Hitov.
"""
import math
import functools
import numpy as np
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

CX, CY = 4700.0, 2900.0                  # cell centre (4600-4800, 2800-3000)

PATH_W = 1.7
PATH_DZ = .17
APRON_L, APRON_D = 3.2, 2.0
APRON_DZ = .17
BENCH_OFF = 3.1
POLE_H = 9.0                             # school flagpole
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
      "pitch": .06, "flowerbed": .06, "yard": .06, "parking": .13,
      "carriageway": .0, "building": .0, "industrial": .02}

@functools.lru_cache(None)
def _polys():
    return [b.poly() for b in D.buildings
            if abs(b["centre"][0] - CX) < 150 and abs(b["centre"][1] - CY) < 150]

def _free(x, y, m=.5):
    if R.in_lane(x, y, m): return False
    p = Point(x, y)
    return not any(g.contains(p) for g in _polys())

def _in(x, y):
    """inside this cell with a margin, so no geometry crosses the boundary"""
    return 4600.5 < x < 4799.5 and 2800.5 < y < 2999.5

def _edge(b, i, at=None, off=0.0):
    ring = b.ring; e = b.edges[i]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
    at = L / 2 if at is None else min(max(at, 0.0), L)
    dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    x, y = p[0] + dx * at, p[1] + dy * at
    nx, ny = dy, -dx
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

def _open_spot(poly, avoid, x0, x1, y0, y1, step=2.0, min_d=6.0, max_d=30.0):
    """the open ground point inside poly, >= min_d from every avoid polygon, deepest away"""
    gx = np.arange(x0, x1, step); gy = np.arange(y0, y1, step)
    cands = [(float(x), float(y)) for x in gx for y in gy
             if poly.contains(Point(x, y)) and min(a.distance(Point(x, y)) for a in avoid) > min_d
             and _free(x, y, .8)]
    if not cands: return None
    cands.sort(key=lambda p: -min(a.distance(Point(*p)) for a in avoid))
    far = [p for p in cands if min(a.distance(Point(*p)) for a in avoid) < max_d]
    return (far or cands)[0]


def build(cell, m, lod):
    if lod > 0: return
    bs = D.in_cell("buildings", cell)
    for b in bs:
        for e in b["entrances"]:
            if e["kind"] != "staircase": continue
            (x, y), abearing, nbearing = _edge(b, e["edge"], e["at"], 0.0)
            if not _in(x, y): continue                       # door on the cell rim: leave it to the neighbour
            ar = math.radians(nbearing); nx, ny = math.cos(ar), math.sin(ar)
            er = math.radians(abearing); ex, ey = math.cos(er), math.sin(er)
            cx, cy = x + nx * (APRON_D / 2 + .1), y + ny * (APRON_D / 2 + .1)
            ring = [(cx + ex * u + nx * v, cy + ey * u + ny * v)
                    for u, v in ((-APRON_L / 2, -APRON_D / 2), (APRON_L / 2, -APRON_D / 2),
                                 (APRON_L / 2, APRON_D / 2), (-APRON_L / 2, APRON_D / 2))]
            m.drape("concrete", shapely.Polygon(ring), APRON_DZ, 2)
            pts = [(x + nx * (APRON_D + .1), y + ny * (APRON_D + .1))]
            t = APRON_D + 1.3
            while t < 14.0:
                px, py = x + nx * t, y + ny * t
                if R.in_lane(px, py, .3) or not _in(px, py): break
                pts.append((px, py)); t += 1.2
            if len(pts) >= 2:
                m.drape("gravel", shapely.LineString(pts).buffer(PATH_W / 2, cap_style=1, join_style=2), PATH_DZ, 2)
    # school and kindergarten: worn path from the street-facing side
    for bid in ("w166930708", "w303511008"):
        b = D.by_id.get(bid)
        if b is None: continue
        e = b.main_edge()
        (x, y), abearing, nbearing = _edge(b, e["i"], None, 0.0)
        ar = math.radians(nbearing); nx, ny = math.cos(ar), math.sin(ar)
        pts = [(x + nx * .3, y + ny * .3)]
        t = 1.5
        while t < 13.0:
            px, py = x + nx * t, y + ny * t
            if R.in_lane(px, py, .3) or not _in(px, py): break
            pts.append((px, py)); t += 1.2
        if len(pts) >= 2:
            m.drape("gravel", shapely.LineString(pts).buffer(PATH_W / 2, cap_style=1, join_style=2), PATH_DZ, 2)
    # flagpole in the schoolyard, in front of the main facade
    sch = D.by_id.get("w166930708")
    if sch is not None:
        e = sch.main_edge()
        (x, y), abearing, nbearing = _edge(sch, e["i"], None, 0.0)
        ar = math.radians(nbearing); nx, ny = math.cos(ar), math.sin(ar)
        spot = None
        for dd in (9.0, 11.0, 7.0, 13.0):
            fx, fy = x + nx * dd, y + ny * dd
            if _in(fx, fy) and _free(fx, fy, .8):
                spot = (fx, fy); break
        if spot is None:                       # fallback: nearest open ground within 18 m
            area = None
            for a in D.areas:
                if a["id"] == "w315693002": area = shapely.Polygon(a["ring"], a["holes"])
            if area is not None:
                cands = [(float(px), float(py)) for px in np.arange(4605, 4795, 2.0) for py in np.arange(2946, 2994, 2.0)
                         if area.contains(Point(px, py)) and sch.poly().distance(Point(px, py)) > 6.0 and _free(px, py, .8)]
                if cands:
                    cands.sort(key=lambda p: sch.poly().distance(Point(*p)))
                    spot = cands[0]
        if spot:
            fx, fy = spot
            fz = float(ground(fx, fy))
            m.tube("metal", [(fx, fy, fz), (fx, fy, fz + POLE_H)], .06, 6)
            m.drape("concrete", shapely.box(fx - .5, fy - .5, fx + .5, fy + .5), .15, 2)
            # Bulgarian tricolor, hung limp along +x from the pole top
            fa = math.radians(rng("c32_22", "flag").uniform(-25, 25))
            dx, dy = math.cos(fa), math.sin(fa)
            L, H = 2.2, 1.4
            for k, (col, zz0, zz1) in enumerate((("#e9e7df", 0, H / 3), ("#2f4d7e", H / 3, 2 * H / 3), ("#b8433f", 2 * H / 3, H))):
                x0, y0 = fx + dx * .08, fy + dy * .08
                m.quad("fabric", (x0 - dy * 0, y0, fz + POLE_H - .15 - zz1),
                       (x0 + dx * L, y0 + dy * L, fz + POLE_H - .35 - zz1),
                       (x0 + dx * L, y0 + dy * L, fz + POLE_H - .35 - zz0),
                       (x0, y0, fz + POLE_H - .15 - zz0), col)
    # village clotheslines in the west backyards (two posts + one wire each)
    r = rng("c32_22", "lines")
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "house" or not (2795 < b["centre"][1] < 2885) or b["centre"][0] > 4705: continue
        if r.random() > .55: continue
        e = b.main_edge()
        (x, y), abearing, nbearing = _edge(b, e["i"], None, 0.0)
        ar = math.radians(nbearing); nx, ny = math.cos(ar), math.sin(ar)
        er = math.radians(abearing); ex, ey = math.cos(er), math.sin(er)
        ln = r.uniform(5.0, 7.5)
        p0 = (x + nx * 3.0 - ex * ln / 2, y + ny * 3.0 - ey * ln / 2)
        p1 = (x + nx * 3.0 + ex * ln / 2, y + ny * 3.0 + ey * ln / 2)
        if not (_free(*p0, .3) and _free(*p1, .3)): continue
        z0, z1 = float(ground(*p0)), float(ground(*p1))
        for (px, py), pz in ((p0, z0), (p1, z1)):
            m.tube("metal_dark", [(px, py, pz), (px, py, pz + 2.0)], .035, 5)
        m.tube("rail", [(p0[0], p0[1], z0 + 1.9), (p1[0], p1[1], z1 + 1.9)], .012, 4)


def place(cell):
    sf = _sf(cell)
    out = []
    for b in D.in_cell("buildings", cell):
        for e in b["entrances"]:
            if e["kind"] != "staircase": continue
            (x, y), abearing, nbearing = _edge(b, e["edge"], e["at"], 0.0)
            if not _in(x, y): continue                       # door on the cell rim: leave it to the neighbour
            ar = math.radians(nbearing); nx, ny = math.cos(ar), math.sin(ar)
            er = math.radians(abearing); ex, ey = math.cos(er), math.sin(er)
            for s in (-2.6, 2.6):
                bx, by = x + nx * BENCH_OFF + ex * s, y + ny * BENCH_OFF + ey * s
                if _free(bx, by):
                    out.append(("furniture/bench_iron", bx, by, _z(sf, bx, by), nbearing, .95))
    # benches at the bus stop on Ul. Panayot Hitov
    for p in D.points["bus_stop"]:
        if p["cell"] != "c32_22": continue
        x, y = p["x"], p["y"]
        for s in (-1.4, 1.4):
            bx, by = x - 2.6, y + s
            if _free(bx, by):
                out.append(("furniture/bench", bx, by, _z(sf, bx, by), 0.0, 1.0))
    # kindergarten play set on the front lawn, close to the building
    kg = D.by_id.get("w303511008")
    if kg is not None:
        r = rng("c32_22", "playground")
        kgp = kg.poly()
        ax, ay = kg["centre"][0] - 7.0, kg["centre"][1] - 22.0      # the front lawn to the south-west
        cands = [(float(px), float(py)) for px in np.arange(4605, 4695, 1.0) for py in np.arange(2948, 2998, 1.0)
                 if 7.0 < kgp.distance(Point(px, py)) < 17.0 and _free(px, py, .8)]
        spot = min(cands, key=lambda p: math.hypot(p[0] - ax, p[1] - ay)) if cands else None
        if spot:
            sx, sy = spot
            out.append(("furniture/slide", sx, sy, _z(sf, sx, sy), r.uniform(0, 360), 1.0))
            for nm, dd in (("swing", (-3.5, 1.0)), ("climbing_frame", (3.2, -1.6))):
                px, py = sx + dd[0], sy + dd[1]
                if _free(px, py, .8):
                    out.append((f"furniture/{nm}", px, py, _z(sf, px, py), r.uniform(0, 360), 1.0))
    # work vans by the warehouse
    wh = D.by_id.get("w166928913")
    if wh is not None:
        r = rng("c32_22", "vans")
        spot = _open_spot(shapely.box(4600, 2900, 4700, 2975), [wh.poly()], 4602, 4698, 2902, 2973, min_d=4.0, max_d=18.0)
        if spot:
            vx, vy = spot
            ang = r.uniform(0, 180)
            out.append(("vehicles/ducato", vx, vy, float(ground(vx, vy)) + .02, ang, 1.0))
            out.append(("vehicles/ducato", vx + 3.0, vy + 1.2, float(ground(vx + 3.0, vy + 1.2)) + .02, ang + r.uniform(-8, 8), 1.0))
    return out