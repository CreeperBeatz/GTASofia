"""c14_28 - the old south end of Sveta Troitsa: 1920s-60s brick co-op blocks around the
school and two kindergartens, the 1981/1985 panel slabs бл. 218А and бл. 3, and a small
playground in the green by the north edge.

This file adds the worn dirt paths through the school and kindergarten yards and between
the old houses, the sand pad under the orphan playground point, and the benches, bins
and bike racks the school gates need.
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
SCHOOL, KG1, KG2 = "w166927538", "w166930414", "w166920930"
OLD = ("w166928115", "w166929784", "w166930243", "w166930289", "w166930935", "w166930408")
PLAYG = (1154.59, 4025.56)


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


def _door(b):
    """a position + outward normal at the building's main door (entrance or main edge)"""
    ents = b.get("entrances") or []
    if ents:
        e = ents[0]
        R = b["ring"]
        i = e["edge"]
        p, q = np.array(R[i]), np.array(R[(i + 1) % len(R)])
        L = math.hypot(*(q - p))
        at = max(.5, min(L - .5, e.get("at", L / 2)))
        pos = p + (q - p) * (at / L)
        d = q - p
        return pos[0], pos[1], (d[1] / L, -d[0] / L)
    e = b.main_edge()
    i = e["i"]
    R = b["ring"]
    p, q = np.array(R[i]), np.array(R[(i + 1) % len(R)])
    pos = (p + q) / 2
    nx, ny = e["normal"]
    return pos[0], pos[1], (nx, ny)


def _worn(cell, m, lod):
    sf = surfaces(cell)
    soft = sf.get("grass")
    if soft is None:
        return
    soft = shapely.union_all([soft, sf["yard"]]) if sf.get("yard") is not None else soft
    segs = []
    # school and kindergarten gates: paths worn towards the street they face
    for bid, L in ((SCHOOL, 16.0), (KG1, 12.0), (KG2, 10.0)):
        b = _b(bid)
        x, y, (nx, ny) = _door(b)
        r = rng(bid, "path")
        k = r.uniform(-.2, .2)
        mx, my = x + nx * L * .55 - ny * k * L, y + ny * L * .55 + nx * k * L
        segs.append(LineString([(x, y), (mx, my), (x + nx * L, y + ny * L)]).buffer(r.uniform(.8, 1.3), cap_style=2))
    # shortcuts between the old houses and the playground
    r = rng("c14_28", "paths")
    for bid in OLD[:4]:
        b = _b(bid)
        x, y, (nx, ny) = _door(b)
        L = r.uniform(7, 14)
        segs.append(LineString([(x, y), (x + nx * L * .6 - ny * L * .15, y + ny * L * .6 + nx * L * .15),
                                (x + nx * L, y + ny * L)]).buffer(.8, cap_style=2))
    # the long social path: school gate -> playground, with two lazy bends
    sx, sy, _ = _door(_b(SCHOOL))
    mx = (sx + PLAYG[0]) / 2 + 9.0
    my = (sy + PLAYG[1]) / 2 + 4.0
    segs.append(LineString([(sx, sy), (mx, my), PLAYG]).buffer(1.2, cap_style=2))
    paths = shapely.union_all(segs).intersection(soft)
    if paths.is_empty:
        return
    m.drape("soil", paths.simplify(.4), .09, 2.0 if lod == 0 else 8.0)


def build(cell, m, lod):
    if lod == 2:
        return
    _worn(cell, m, lod)
    # sand pad under the orphan playground point
    m.drape("sand", Point(PLAYG[0], PLAYG[1]).buffer(8.0 if lod == 0 else 6.5), .07, 2.0 if lod == 0 else 8.0)


def place(cell):
    sf = surfaces(cell)
    cx, cy = PLAYG
    for name, dx, dy in (("swing", 3.8, .8), ("slide", -3.6, 2.0), ("seesaw", .8, -4.2)):
        x, y = cx + dx, cy + dy
        if not _ok(sf, x, y):
            continue
        yield "furniture/" + name, x, y, float(ground(x, y)) + .07, \
            math.degrees(math.atan2(cy - y, cx - x)), 1.0
    used = []
    plan = []
    for bid, n in ((SCHOOL, 2), (KG1, 1), (KG2, 1)):
        b = _b(bid)
        x, y, (nx, ny) = _door(b)
        for k in range(n):
            off = 3.0 + 2.2 * k
            bx, by = x + nx * off + ny * (2.5 - 5.0 * k), y + ny * off - nx * (2.5 - 5.0 * k)
            plan.append((bx, by, nx, ny))
    for bx, by, nx, ny in plan:
        if not _ok(sf, bx, by) or any(math.dist((bx, by), u) < 4.5 for u in used):
            continue
        used.append((bx, by))
        rot = math.degrees(math.atan2(ny, nx))
        yield "furniture/bench", bx, by, _z(sf, bx, by), rot, 1.0
        sx, sy = bx - ny * 1.3, by + nx * 1.3
        if _ok(sf, sx, sy):
            yield "furniture/bin_steel", sx, sy, _z(sf, sx, sy), rot, 1.0
    # bike rack at the school gate
    b = _b(SCHOOL)
    x, y, (nx, ny) = _door(b)
    rx, ry = x + nx * 6.5 - ny * 4.0, y + ny * 6.5 + nx * 4.0
    if _ok(sf, rx, ry):
        yield "furniture/bike_rack", rx, ry, _z(sf, rx, ry), math.degrees(math.atan2(ny, nx)), 1.0