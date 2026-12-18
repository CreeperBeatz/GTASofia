"""c59_-12 — the school by the park edge, бл. 510 and the shops at the crossroads.

Hand-made (lod 0 only):
  - the school yard: worn dirt paths from the classroom doors to the footways,
    a few bare patches where the whole class walks to the gate;
  - one clothes line in the yard of бл. 510 and its worn door paths;
  - worn shortcuts the park visitors cut across the grass between the mapped
    winding paths.
Place: benches and bike racks at the school gate, benches along the park paths,
two benches in the block 510 yard, a bin by the restaurant.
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


def _wear(m, line, paved, solid, green, lane, bx, w=PATH_W):
    g = line.buffer(w / 2, cap_style=2).intersection(bx).intersection(green) \
          .difference(solid).difference(paved).difference(lane)
    if g.is_empty or g.area < 3:
        return False
    m.drape("soil", g, PATH_DZ, 2)
    return True


def _worn(cell, m, lod):
    """School doors and block-510 doors to the nearest paving; park shortcuts."""
    if lod:
        return
    paved, solid, green, lane, blds = _nets(cell)
    if paved is None or green is None:
        return
    bx = cell_box(cell)
    made = 0
    # school: no mapped entrances - take points along the free edges facing the yard/road
    for b in D.in_cell("buildings", cell):
        if b["kind"] == "school" and made < 3:
            r = rng(b["id"], "schoolworn")
            cands = []
            for i, e in enumerate(b["edges"]):
                if e["party"] > .5 or e["len"] < 8:
                    continue
                ring = b["ring"]
                p0, p1 = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
                mid = (p0 + p1) / 2 + np.array(e["normal"]) * 2.0
                if _cls(cell, surfaces(cell), *mid) in ("yard", "grass"):
                    cands.append((float(mid[0]), float(mid[1])))
            r.shuffle(cands)
            for q in cands[:5]:
                if made >= 3:
                    break
                p = Point(*q)
                near = nearest_points(p, paved)[0]
                d = p.distance(near)
                if not 6 < d < 60:
                    continue
                if _wear(m, LineString([q, (near.x, near.y)]), paved, solid, green, lane, bx):
                    made += 1
        if b["kind"] == "apartments":
            r = rng(b["id"], "worn")
            ring = b["ring"]
            for e in b.get("entrances") or []:
                if made >= 5 or r.random() > .5:
                    continue
                i = e["edge"] % len(ring)
                p0, p1 = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
                t = min(1.0, max(0.0, e["at"] / max(1e-6, float(np.linalg.norm(p1 - p0)))))
                q = p0 + (p1 - p0) * t + np.array(b["edges"][i]["normal"]) * 1.4
                q = (float(q[0]), float(q[1]))
                p = Point(*q)
                near = nearest_points(p, paved)[0]
                if not 4 < p.distance(near) < 45:
                    continue
                line = LineString([q, (near.x, near.y)])
                if line.buffer(1.2).intersection(paved).length / line.length > .4:
                    continue
                if _wear(m, line, paved, solid, green, lane, bx):
                    made += 1
    # park shortcuts: straight lines between two mapped path points where grass lies between
    paths = [r for r in D.in_cell("roads", cell) if r["kind"] == "path" and len(r["pts"]) > 1]
    r = rng(cell, "shortcut")
    made = 0
    tries = 0
    while made < 2 and tries < 60 and paths:
        tries += 1
        a, b2 = r.choice(paths)["pts"], r.choice(paths)["pts"]
        pa, pb = a[r.randrange(len(a))], b2[r.randrange(len(b2))]
        line = LineString([pa[:2], pb[:2]])
        if not 15 < line.length < 70:
            continue
        mid = line.interpolate(.5, normalized=True)
        if green.contains(mid) and green.distance(blds) > 3 and not lane.contains(mid):
            if _wear(m, line, paved, solid, green, lane, bx, w=1.0):
                made += 1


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
    for t in r.sample([.3, .45, .6, .75], k=r.randint(2, 3)):
        i = int(t * 6)
        wx, wy, wz = wire[i]
        wd, hh = r.uniform(.55, .9), r.uniform(.6, .9)
        sx, sy = -uy * .03, ux * .03
        m.quad("fabric", (wx - sx, wy - sy, wz), (wx + sx * 3 + ux * wd, wy + sy * 3 + uy * wd, wz),
               (wx + sx * 3 + ux * wd, wy + sy * 3 + uy * wd, wz - hh), (wx - sx, wy - sy, wz - hh),
               color=r.choice(CLOTH))


def build(cell, m, lod):
    if lod:
        return
    _worn(cell, m, lod)
    _nets_ = _nets(cell)
    paved, solid, green, lane, blds = _nets_
    # one clothes line in the block 510 yard: open grass near that block
    blk = D.by_id.get("w167327216")
    if green is not None and blk is not None:
        bx = cell_box(cell).buffer(-8)
        g2 = green.intersection(bx)
        ctr = np.array(blk["centre"])
        best, bd = None, 1e9
        for x in np.arange(g2.bounds[0], g2.bounds[2], 5):
            for y in np.arange(g2.bounds[1], g2.bounds[3], 5):
                p = Point(float(x), float(y))
                if not g2.contains(p):
                    continue
                if blds.distance(p) < 9 or lane.distance(p) < 2.5:
                    continue
                if paved is not None and paved.distance(p) < 4.5:
                    continue
                d = float(np.linalg.norm(p.coords[0] - ctr))
                if d < bd:
                    best, bd = (float(x), float(y)), d
        if best and bd < 40:
            r = rng(cell, "laundry")
            _clothes(m, best[0], best[1], r.uniform(0, math.pi), rng(*best, "line"))


def place(cell):
    sf = surfaces(cell)
    paved, solid, green, lane, blds = _nets(cell)
    r = rng(cell, "place")
    _taken = []
    # ---- school gate: benches and bike racks on the yard side (north, toward the road)
    made = 0
    for x, y in ((10096, -3816), (10088, -3813), (10103, -3818)):
        if lane.contains(Point(x, y)) or blds.contains(Point(x, y)):
            continue
        yield "furniture/bench_iron", x, y, _z(cell, sf, x, y), r.uniform(150, 210), 1.0
        made += 1
    for x, y, a in ((10092, -3811, 20), (10099, -3812, -15)):
        if not lane.contains(Point(x, y)) and not blds.contains(Point(x, y)):
            yield "furniture/bike_rack", x, y, _z(cell, sf, x, y), a, 1.0
    # ---- benches along the park paths, sitter looking at the path
    paths = [q for q in D.in_cell("roads", cell) if q["kind"] == "path" and len(q["pts"]) > 2]
    made = 0
    for q in paths:
        pts = q["pts"]
        for i in range(1, len(pts) - 1, 6):
            if made >= 6:
                break
            px, py = pts[i][:2]
            dx, dy = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
            L = math.hypot(dx, dy) or 1
            nx, ny = -dy / L, dx / L                     # left of the path
            for s in (1, -1):
                bx, by = px + nx * s * 2.0, py + ny * s * 2.0
                if not (green and green.contains(Point(bx, by))):
                    continue
                if lane.contains(Point(bx, by)) or blds.contains(Point(bx, by)):
                    continue
                if any(math.dist((bx, by), (ox, oy)) < 12 for ox, oy in _taken):
                    continue
                rot = math.degrees(math.atan2(py - by, px - bx))
                yield "furniture/bench", bx, by, _z(cell, sf, bx, by), rot, 1.0
                _taken.append((bx, by))
                made += 1
                break
    # ---- block 510 yard: two benches under the trees
    made = 0
    for x, y in ((10176, -3926), (10179, -3915)):
        if green and green.contains(Point(x, y)) and not lane.contains(Point(x, y)) and not blds.contains(Point(x, y)):
            yield "furniture/bench", x, y, _z(cell, sf, x, y), r.uniform(0, 360), 1.0
    # ---- bin by the restaurant corner
    x, y = 10182.5, -3812.0
    if not lane.contains(Point(x, y)) and not blds.contains(Point(x, y)):
        yield "furniture/bin_steel", x, y, _z(cell, sf, x, y), r.uniform(0, 360), 1.0