"""c26_07: кварталът north of бул. Джеймс Баучер - brick blocks of 1950-78, the small
row houses on the boulevard, 107. ОУ „Хан Крум“ with its yard, garages, old trees.
Ръчни детайли: gravel path and flag pole in the school yard, memorial plaque,
clothes lines in the courtyards, a few benches and bike racks the data does not carry.
Standalone: helpers copied in, everything from rng(cell, topic)."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

SCHOOL = "w169566252"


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
    for r in np.arange(.8, 9., .8):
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
          "wood": .06, "playground": .06, "pitch": .06, "parking": 0., "carriageway": 0.}.get(_cls(sf, x, y), .02)
    return float(ground(x, y)) + dz


def _face(rot):
    a = math.radians(rot)
    return math.cos(a), math.sin(a), -math.sin(a), math.cos(a)


def _school_area(cell):
    for a in D.in_cell("areas", cell):
        if "Хан Крум" in str((a.get("tags") or {}).get("name", "")):
            return Polygon(a["ring"])
    return None


def _school_path(cell):
    """(start, end) of the worn gravel path from the school door into the yard."""
    g = _school_area(cell)
    b = D.by_id.get(SCHOOL)
    if g is None or b is None:
        return None
    ring = LineString(b["ring"] + [b["ring"][0]])
    c = g.representative_point()
    s = ring.interpolate(ring.project(c))
    return (s.x, s.y), (c.x, c.y)


def _flagpole(m, x, y, z, rot, h=7.0, lod=0):
    m.tube("metal", [(x, y, z), (x, y, z + h)], .055, 6 if lod == 0 else 4, "#b4b7ba")
    ux, uy, _, _ = _face(rot)
    L, band = 1.5, .3
    cols = ("#e9e7e2", "#3d8a5c", "#c3392f")
    for i, col in enumerate(cols):
        z0 = z + h - .15 - (2 - i) * band
        p0 = (x + ux * .06, y + uy * .06, z0)
        pm = (x + ux * L * .55, y + uy * L * .55, z0 - .06)
        p1 = (x + ux * L, y + uy * L, z0 - .2)
        for pa, pb in ((p0, pm), (pm, p1)):
            m.quad("fabric", (pa[0], pa[1], pa[2]), (pb[0], pb[1], pb[2]),
                   (pb[0], pb[1], pb[2] - band), (pa[0], pa[1], pa[2] - band), col)


def _plaque(m, x, y, z, rot, lod=0):
    m.box("stone", (x, y, z + .5), (.72, .3, 1.0), rot, "#a99d87")
    m.box("stone", (x, y, z + 1.04), (.8, .38, .08), rot, "#b3a78f")
    ux, uy, sx, sy = _face(rot)
    m.quad("flat", (x + ux * .16 - sx * .26, y + uy * .16 - sy * .26, z + .62), (x + ux * .16 + sx * .26, y + uy * .16 + sy * .26, z + .62),
           (x + ux * .16 + sx * .26, y + uy * .16 + sy * .26, z + .95), (x + ux * .16 - sx * .26, y + uy * .16 - sy * .26, z + .95), "#6f5b41")


CLOTH = ("#b9c4c9", "#c9b8a8", "#a8b0b9", "#c4c0b2")


def _clothesline(m, x, y, z, ang, lod=0):
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for s in (-1, 1):                                          # sturdy wooden posts, visible at distance
        m.tube("wood", [(x + ux * 3.0 * s, y + uy * 3.0 * s, z), (x + ux * 3.0 * s, y + uy * 3.0 * s, z + 2.0)], .055, 5, "#6d5c44")
    m.tube("metal", [(x - ux * 3.0, y - uy * 3.0, z + 1.95), (x + ux * 3.0, y + uy * 3.0, z + 1.95)], .012, 4, "#5c5f62")
    r = rng(round(x), round(y), "cloth")
    for t in r.sample([.25, .5, .75], k=r.randrange(2, 4)):
        cx, cy = x + ux * 6.0 * (t - .5), y + uy * 6.0 * (t - .5)
        w = r.uniform(.9, 1.4)
        m.quad("fabric", (cx - uy * w / 2, cy + ux * w / 2, z + 1.93), (cx + uy * w / 2, cy - ux * w / 2, z + 1.93),
               (cx + uy * w / 2, cy - ux * w / 2, z + .95), (cx - uy * w / 2, cy + ux * w / 2, z + .95), r.choice(CLOTH))


def _open_spots(cell, cls_ok, min_bld, step, n_max, min_gap, topic):
    """Deterministic grid of open ground points between the blocks."""
    sf = surfaces(cell)
    bx = cell_box(cell)
    x0, y0, x1, y1 = bx.bounds
    hs = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    out = []
    for gx in np.arange(x0 + 12, x1 - 12, step):
        for gy in np.arange(y0 + 12, y1 - 12, step):
            if len(out) >= n_max * 3:
                break
            x, y = gx + 3.5, gy + 2.5                                        # fixed jitter, not random
            if _cls(sf, x, y) not in cls_ok: continue
            if hs.distance(Point(x, y)) < min_bld: continue
            if any(math.hypot(x - q[0], y - q[1]) < min_gap for q in out): continue
            out.append((x, y))
    r = rng(cell, topic)
    r.shuffle(out)
    return out[:n_max]


def build(cell, m, lod):
    sf = surfaces(cell)
    hs, lane = _free(cell)
    for p in _pts(cell, "memorial"):
        x, y = _outside(hs, lane, p["x"], p["y"])
        _plaque(m, x, y, _z(sf, x, y), 115., lod)
    sp = _school_path(cell)
    if sp:
        (x0, y0), (x1, y1) = sp
        m.ribbon("gravel", [(x0, y0), ((x0 + x1) / 2 + 2.5, (y0 + y1) / 2), (x1, y1)], 2.4,
                 lambda xs, ys: ground(xs, ys) + .09, color="#9a8f7c")
        a = math.atan2(y1 - y0, x1 - x0)
        fx, fy = x0 + math.cos(a) * 9 - math.sin(a) * 5, y0 + math.sin(a) * 9 + math.cos(a) * 5
        if _cls(sf, fx, fy) not in ("carriageway", "building", "tram_bed"):
            _flagpole(m, fx, fy, _z(sf, fx, fy), math.degrees(a) + 180, lod=lod)
    for x, y in _open_spots(cell, ("yard", "grass", "bare"), 4.5, 14., 8, 18., "clothes"):
        r = rng(cell, "clothing", round(x), round(y))
        _clothesline(m, x, y, _z(sf, x, y), r.uniform(0, 180), lod)
        if r.random() < .5:                                   # a picnic table beside every second line
            m.box("wood", (x + 2.2, y + 1.4, _z(sf, x + 2.2, y + 1.4) + .38), (1.5, .72, .05), r.uniform(0, 180), "#8a7455")
            for dx, dy in ((-.6, -.25), (.6, -.25), (-.6, .25), (.6, .25)):
                m.tube("wood", [(x + 2.2 + dx, y + 1.4 + dy, _z(sf, x, y)), (x + 2.2 + dx, y + 1.4 + dy, _z(sf, x, y) + .36)], .03, 4, "#6d5c44")


def place(cell):
    sf = surfaces(cell)
    hs, lane = _free(cell)
    sp = _school_path(cell)
    if sp:
        (x0, y0), (x1, y1) = sp
        for t in (.4, .65, .9):
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            a = math.atan2(y1 - y0, x1 - x0) + math.pi / 2
            x, y = x + math.cos(a) * 2.6, y + math.sin(a) * 2.6
            if _cls(sf, x, y) in ("yard", "grass", "pitch", "bare") and not (hs.contains(Point(x, y)) or lane.contains(Point(x, y))):
                yield "furniture/bench", x, y, _z(sf, x, y), math.degrees(a) + 180, 1.0
        bx, by = x0 + 4., y0 + 3.
        if not (hs.contains(Point(bx, by)) or lane.contains(Point(bx, by))):
            yield "furniture/bike_rack", bx, by, _z(sf, bx, by), 20., 1.0
    for x, y in _open_spots(cell, ("yard", "grass"), 4.5, 22., 7, 24., "seat"):
        if hs.contains(Point(x, y)) or lane.contains(Point(x, y)): continue
        yield "furniture/bench_iron", x, y, _z(sf, x, y), rng(cell, "seatang", round(x), round(y)).uniform(0, 360), .95 + .1 * rng(x, y, "sc").random()