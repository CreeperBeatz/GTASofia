"""c58_-11 — the heart of бл. 406-420: four rows of panels with courts between.

Hand-made (lod 0 only):
  - worn dirt paths from the staircase doors to the paved network where the
    mapped paths stop short;
  - two clothes lines in the courts (the ones by the west road edge);
Place: two benches and a picnic table by each of the four playgrounds, one
bench by the waste containers, one electric cabinet by бл. 413.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points

from ks import D, ground, rng, surfaces, cell_box

PATH_W = 1.25
PATH_DZ = 0.085
LINE_H = 1.95
SAG = 0.22
LINE_L = 6.4
DRIVE = set("motorway trunk primary secondary tertiary unclassified residential living_street service "
            "motorway_link trunk_link secondary_link tertiary_link busway road".split())
CLOTH = ["#d8d4c8", "#8a99a8", "#a86858", "#7d8a70", "#c9b8a0"]


def _nets(cell):
    sf = surfaces(cell)

    def G(*ks):
        gs = [sf[k] for k in ks if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else None
    paved = G("pavement", "path_paved")
    solid = G("building", "carriageway", "parking", "water", "tram_bed")
    green = G("grass", "yard", "wood")
    lane = shapely.union_all([LineString(r["pts"]).buffer(r["width"] / 2 + .4, cap_style=2)
                              for r in D.roads if r.get("kind") in DRIVE and not r.get("bridge") and not r.get("tunnel")])
    blds = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(cell_box(cell).buffer(30))])
    return paved, solid, green, lane, blds


def _cls(cell, sf, x, y):
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return k
    return None


def _z(cell, sf, x, y):
    cls = _cls(cell, sf, x, y)
    dz = .13 if cls in ("pavement", "path_paved", "cycleway") else .06 if cls in ("grass", "yard", "wood", "flowerbed") else .02
    return ground(x, y) + dz


def _doors(b, out=1.4):
    pts = []
    ring = b["ring"]
    for e in b.get("entrances") or []:
        i = e["edge"] % len(ring)
        p0, p1 = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
        t = min(1.0, max(0.0, e["at"] / max(1e-6, float(np.linalg.norm(p1 - p0)))))
        q = p0 + (p1 - p0) * t + np.array(b["edges"][i]["normal"]) * out
        pts.append((float(q[0]), float(q[1])))
    return pts


def _worn_paths(cell, m, lod):
    if lod:
        return
    paved, solid, green, lane, blds = _nets(cell)
    if paved is None or green is None:
        return
    bx = cell_box(cell)
    made = 0
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "apartments" or made >= 7:
            continue
        r = rng(b["id"], "worn")
        for q in _doors(b):
            if made >= 7 or r.random() > .5:
                continue
            p = Point(*q)
            near = nearest_points(p, paved)[0]
            d = p.distance(near)
            if not 4 < d < 40:
                continue
            line = LineString([q, (near.x, near.y)])
            if line.buffer(1.2).intersection(paved).length / line.length > .4:
                continue
            g = line.buffer(PATH_W / 2, cap_style=2).intersection(bx).intersection(green) \
                  .difference(solid).difference(paved).difference(lane)
            if g.is_empty or g.area < 3:
                continue
            m.drape("soil", g, PATH_DZ, 2)
            made += 1


def _spots(cell, nets, n=2, seed="court", db=7.5, dp=4.0, gap=35.0):
    _paved, _solid, green, lane, blds = nets
    if green is None:
        return []
    bx = cell_box(cell).buffer(-8)
    green = green.intersection(bx)
    x0, y0, x1, y1 = green.bounds
    out = []
    for x in np.arange(x0, x1, 5):
        for y in np.arange(y0, y1, 5):
            p = Point(float(x), float(y))
            if not green.contains(p):
                continue
            if blds.distance(p) < db or lane.distance(p) < 2.0:
                continue
            if _paved is not None and _paved.distance(p) < dp:
                continue
            if any(math.dist((x, y), q) < gap for q in out):
                continue
            out.append((float(x), float(y)))
    r = rng(cell, seed)
    r.shuffle(out)
    return out[:n]


def _clothes(m, x, y, ang, r):
    ux, uy = math.cos(ang), math.sin(ang)
    p0 = (x - ux * LINE_L / 2, y - uy * LINE_L / 2)
    p1 = (x + ux * LINE_L / 2, y + uy * LINE_L / 2)
    z0, z1 = float(ground(*p0)), float(ground(*p1))
    for q, zq in ((p0, z0), (p1, z1)):
        m.tube("metal", [(q[0], q[1], zq), (q[0], q[1], zq + LINE_H)], 0.028, 6, color="#8f9294")
    wire = [(p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t,
             z0 + (z1 - z0) * t + LINE_H - SAG * math.sin(math.pi * t)) for t in np.linspace(0, 1, 7)]
    m.tube("metal_dark", wire, 0.007, 4)
    for t in r.sample([.3, .45, .6, .75], k=r.randint(2, 4)):
        i = int(t * 6)
        wx, wy, wz = wire[i]
        wd, hh = r.uniform(.55, .95), r.uniform(.6, .9)
        sx, sy = -uy * .03, ux * .03
        m.quad("fabric", (wx - sx, wy - sy, wz), (wx + sx * 3 + ux * wd, wy + sy * 3 + uy * wd, wz),
               (wx + sx * 3 + ux * wd, wy + sy * 3 + uy * wd, wz - hh), (wx - sx, wy - sy, wz - hh),
               color=r.choice(CLOTH))


def build(cell, m, lod):
    if lod:
        return
    _worn_paths(cell, m, lod)
    spots = _spots(cell, _nets(cell), n=2, seed="courtyard")
    r = rng(cell, "laundry")
    for x, y in spots:
        _clothes(m, x, y, r.uniform(0, math.pi), rng(x, y, "line"))


def place(cell):
    sf = surfaces(cell)
    paved, solid, green, lane, blds = _nets(cell)
    made = 0
    # ---- benches and a table by the playgrounds
    for p in D.points.get("playground", []):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        r = rng(x, y, "pg")
        for k in range(2):
            a = r.uniform(0, 2 * math.pi)
            bx, by = x + math.cos(a) * 3.4, y + math.sin(a) * 3.4
            if not (green and green.contains(Point(bx, by))) or lane.contains(Point(bx, by)) or blds.contains(Point(bx, by)):
                continue
            rot = math.degrees(math.atan2(y - by, x - bx)) + r.uniform(-8, 8)
            yield "furniture/bench_iron" if r.random() < .5 else "furniture/bench", bx, by, _z(cell, sf, bx, by), rot, 1.0
            made += 1
        tx, ty = x + math.cos(r.uniform(0, 2 * math.pi)) * 5.0, y + math.sin(r.uniform(0, 2 * math.pi)) * 5.0
        if green and green.contains(Point(tx, ty)) and not lane.contains(Point(tx, ty)) and not blds.contains(Point(tx, ty)):
            yield "furniture/picnic_table", tx, ty, _z(cell, sf, tx, ty), r.uniform(0, 360), 1.0
    # ---- a bench by the waste containers (people sort while waiting)
    for p in D.points.get("waste_disposal", []):
        if p.get("cell") != cell or made >= 10:
            continue
        x, y = p["x"], p["y"]
        r = rng(x, y, "wb")
        a = r.uniform(0, 2 * math.pi)
        bx, by = x + math.cos(a) * 2.6, y + math.sin(a) * 2.6
        if not (green and green.contains(Point(bx, by))) or lane.contains(Point(bx, by)) or blds.contains(Point(bx, by)):
            continue
        yield "furniture/bench", bx, by, _z(cell, sf, bx, by), math.degrees(math.atan2(y - by, x - bx)), 1.0
        made += 1
        break
    # ---- electric cabinet by бл. 413
    x, y = 9877.0, -3700.0
    if not lane.contains(Point(x, y)) and not blds.contains(Point(x, y)):
        yield "furniture/cabinet", x, y, _z(cell, sf, x, y), rng(x, y, "cab").uniform(0, 360), 1.0