"""c14_27 - the Фондови жилища panel estate (бл. 4, 207, 215, 215А, 217) between the tram
and the Скопие shops. The blocks themselves are arch/panel; this file adds what only a
human eye notices here: the worn dirt shortcuts the residents have cut from every
staircase door towards the shops and the tram, and the benches, bins and bike racks
that belong at the staircase doors.

Nothing is invented: paths start exactly at mapped entrances, furniture exactly
beside them, all outside the traffic lanes.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads

DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "cycleway": .13,
      "grass": .06, "yard": .06, "wood": .06, "playground": .06, "parking": .0,
      "carriageway": .0, "tram_bed": .0, "bare": .0}
OKCLS = ("pavement", "path_paved", "yard", "grass", "parking", "playground")
PANELS = ("w166930279", "w166929120", "w166929275", "w166929258", "w166929278")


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


def _b(bid):
    return D.by_id[bid]


def _edge_normal(b, i):
    """outward normal of ring edge i (rings are counter-clockwise)"""
    R = b["ring"]
    p, q = np.array(R[i]), np.array(R[(i + 1) % len(R)])
    d = q - p
    L = math.hypot(*d)
    return (d[1] / L, -d[0] / L)          # CCW -> outward is (dy, -dx)


def _entrance_pos(b, e):
    R = b["ring"]
    i = e["edge"]
    p, q = np.array(R[i]), np.array(R[(i + 1) % len(R)])
    L = math.hypot(*(q - p))
    at = max(.5, min(L - .5, e.get("at", L / 2)))
    pos = p + (q - p) * (at / L)
    return pos[0], pos[1], _edge_normal(b, i)


def _worn_paths(cell, m, lod):
    """dirt shortcuts from every staircase door, worn into the grass over the years"""
    sf = surfaces(cell)
    soft = sf.get("grass")
    if soft is None:
        return
    soft = shapely.union_all([soft, sf["yard"]]) if sf.get("yard") is not None else soft
    segs = []
    for bid in PANELS:
        b = _b(bid)
        r = rng(bid, "paths")
        ents = b.get("entrances") or []
        # only the doors that actually see daylight; spacing keeps the yard readable
        for e in ents:
            x, y, (nx, ny) = _entrance_pos(b, e)
            L = r.uniform(11, 26)
            # two kinks: real shortcuts are never straight and widen at the door
            k = r.uniform(-.3, .3)
            k2 = r.uniform(-.2, .2)
            mx, my = x + nx * L * .5 - ny * k * L, y + ny * L * .5 + nx * k * L
            qx, qy = x + nx * L * .82 - ny * k2 * L, y + ny * L * .82 + nx * k2 * L
            segs.append(LineString([(x, y), (mx, my), (qx, qy),
                                    (x + nx * L, y + ny * L)]).buffer(r.uniform(.9, 1.5), cap_style=2))
    if not segs:
        return
    paths = shapely.union_all(segs).intersection(soft)
    if paths.is_empty:
        return
    paths = paths.simplify(.4)
    m.drape("soil", paths, .09, 2.0 if lod == 0 else 8.0)


def build(cell, m, lod):
    if lod == 2:
        return
    _worn_paths(cell, m, lod)


def place(cell):
    sf = surfaces(cell)
    used = []
    for bid in PANELS:
        b = _b(bid)
        r = rng(bid, "furn")
        ents = b.get("entrances") or []
        # one bench + bin at every second staircase door, more at the shop block
        step = 2 if bid != "w166929278" else 1
        n = 0
        for e in ents[::step]:
            x, y, (nx, ny) = _entrance_pos(b, e)
            off = r.uniform(2.4, 3.6)
            bx, by = x + nx * off, y + ny * off
            if not _ok(sf, bx, by) or any(math.dist((bx, by), u) < 5 for u in used):
                continue
            used.append((bx, by))
            rot = math.degrees(math.atan2(-ny, -nx))       # bench looks back at the door? no: out to the yard
            rot = math.degrees(math.atan2(ny, nx))
            yield "furniture/bench", bx, by, _z(sf, bx, by), rot, 1.0
            # bin a step to the side of the bench
            sx, sy = bx - ny * 1.3, by + nx * 1.3
            if _ok(sf, sx, sy):
                yield "furniture/bin_steel", sx, sy, _z(sf, sx, sy), rot, 1.0
            n += 1
            if n >= 3:
                break
    # bike racks at the shop block бл. 217 and at Скопие 4
    for bid, dx, dy in (("w166929278", 6.0, 4.0), ("w259852208", -8.0, 6.0)):
        b = _b(bid)
        e = (b.get("entrances") or [None])[0]
        if e is None:
            continue
        x, y, (nx, ny) = _entrance_pos(b, e)
        rx, ry = x + nx * dx, y + ny * dy
        if _ok(sf, rx, ry):
            yield "furniture/bike_rack", rx, ry, _z(sf, rx, ry), math.degrees(math.atan2(ny, nx)), 1.0