"""c45_17 - Hristo Botev NW, the fringe of the quarter: a row of small houses where
509-та meets Mim i Balkanska, then garage rows and the old factory hall and warehouses
north of it along the service road. What the generic modules leave empty here: the worn
dirt paths the residents walk from every door to the road and to the sheds, the gravel
aprons in front of the garage rows, the low garden fences and clothes lines of the house
row, and the hard standing of the factory yard.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ helpers (kept in-file)
_RC = {}


def _road(name):
    """(LineString, width) of a named road near this cell."""
    if name not in _RC:
        for r in D.roads:
            if (r.get("tags") or {}).get("name") == name:
                _RC[name] = (LineString([p[:2] for p in r["pts"]]), r["width"])
                break
    return _RC.get(name)


def _houses():
    return [b for b in D.in_cell("buildings", "c45_17") if b["kind"] in ("house", "yes")]


def _face(b):
    """(midpoint of the street-facing wall, outward normal, road name)."""
    best = None
    for e in b.get("edges") or []:
        if e.get("party", 0) > .5 or not e.get("road"):
            continue
        d = e.get("road_dist", 99)
        if best is None or d < best[0]:
            best = (d, e)
    if best is None:
        return None
    e = best[1]
    i = e["i"]
    a, b2 = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
    mid = ((a[0] + b2[0]) / 2, (a[1] + b2[1]) / 2)
    n = e["normal"]
    return (mid, n, e["road"], (a, b2), e["len"], e.get("road_dist", 99))


_LANE = {}


def _clip(g, S, bx):
    """Keep a yard surface inside the cell, off buildings, pavement and traffic lanes."""
    g = g.intersection(shapely.box(*bx))
    for k in ("building", "carriageway", "pavement"):
        if k in S and S[k] is not None:
            g = g.difference(S[k])
    key = tuple(bx)
    if key not in _LANE:
        _LANE[key] = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                        for r in R.drivable() if not r["tunnel"] and not r["bridge"]])
    return g.difference(_LANE[key].buffer(.3))


def _sheet(m, g, mat, dz, step):
    if g is None or g.is_empty or g.area < .5:
        return
    for part in shapely.get_parts(g):
        if part.geom_type != "Polygon" or part.area < .5:
            continue
        m.drape(mat, part, dz, step)


def _fence(m, a, b, lod, h=1.05, gap=None):
    """Low wire fence with concrete posts; gap = (t0, t1) fraction left open for a gate."""
    a, b = np.array(a, float), np.array(b, float)
    L = np.hypot(*(b - a))
    if L < 1.5:
        return
    ts = [0, 1.0]
    n = max(1, int(L / 2.2))
    ts += [k / n for k in range(1, n)]
    if gap:
        ts = sorted(set([t for t in ts if not (gap[0] <= t <= gap[1])] + [gap[0], gap[1]]))
    for t in ts:
        p = a + (b - a) * t
        m.box("concrete", (p[0], p[1], ground(p[0], p[1]) + h / 2), (.09, .09, h), 0, "#b0aca3")
    if lod:
        return
    spans = [(t0, t1) for t0, t1 in zip(ts[:-1], ts[1:]) if not (gap and gap[0] - 1e-6 <= t0 and t1 <= gap[1] + 1e-6)]
    for t0, t1 in spans:
        p0, p1 = a + (b - a) * t0, a + (b - a) * t1
        z0, z1 = ground(p0[0], p0[1]), ground(p1[0], p1[1])
        for hz in (.45, h - .12):
            m.tube("metal_dark", [(p0[0], p0[1], z0 + hz), (p1[0], p1[1], z1 + hz)], .012, 4, caps=False)


def _clothes(m, a, b, r):
    """Two steel posts, one line, a couple of sheets hanging."""
    a, b = np.array(a, float), np.array(b, float)
    L = np.hypot(*(b - a))
    if L < 3:
        return
    u = (b - a) / L
    for p in (a, b):
        z = ground(p[0], p[1])
        m.tube("metal_dark", [(p[0], p[1], z), (p[0], p[1], z + 1.7)], .03, 6)
    z0, z1 = ground(a[0], a[1]), ground(b[0], b[1])
    m.tube("metal_dark", [(a[0], a[1], z0 + 1.62), (b[0], b[1], z1 + 1.62)], .008, 4, caps=False)
    for t, c in ((.3, "#c8c2b4"), (.55, "#8f9aa5")):
        p = a + (b - a) * t
        z = z0 + (z1 - z0) * t + 1.55
        q = p + u * .45
        w = np.array([-u[1], u[0]]) * .5
        m.quad("fabric", (p[0] - w[0], p[1] - w[1], z), (q[0] - w[0] * .9, q[1] - w[1] * .9, z - .9),
               (q[0] + w[0] * .9, q[1] + w[1] * .9, z - .85), (p[0] + w[0], p[1] + w[1], z), c)


def _apron(m, b, S, bx, dist, step, mat="gravel", dz=.08):
    g = b.poly().buffer(dist, join_style=2)
    _sheet(m, _clip(g, S, bx), mat, dz, step)


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    S = surfaces(cell)
    bx = D.cells[cell]["bounds"]
    r = rng(cell, "yards")
    step = 2.0 if lod == 0 else 6.0
    # worn dirt paths: every house door to the road it faces
    for b in _houses():
        f = _face(b)
        if not f:
            continue
        mid, n, rname, (a, b2), L, rdist = f
        rd = _road(rname)
        if not rd:
            continue
        line, w = rd
        door = np.array(mid) + np.array(n) * .4
        q = line.interpolate(line.project(Point(door[:2])))
        q = np.array([q.x, q.y])
        d = door - q
        dn = np.hypot(*d)
        if dn < w / 2 + 1.2:
            continue
        end = q + d / dn * (w / 2 + .9)
        perp = np.array([-d[1], d[0]]) / dn
        midp = (door + end) / 2 + perp * r.uniform(-1.6, 1.6)
        g = LineString([door, midp, end]).buffer(r.uniform(.7, 1.0), cap_style=1, join_style=1)
        _sheet(m, _clip(g, S, bx), "soil", .09, step)
    # gravel standing in front of the garage rows and round the factory yard buildings
    for bid, dist in (("w473889680", 2.5), ("w473892955", 2.5), ("w391985094", 3.0),
                      ("w166204418", 3.5), ("w391985050", 3.0)):
        b = D.by_id.get(bid)
        if b:
            _apron(m, b, S, bx, dist, step)
    if lod:
        return
    # low garden fences along the street front of two houses, gate gap in the middle
    for bid in ("w473889630", "w473889576"):
        b = D.by_id.get(bid)
        f = _face(b) if b else None
        if not f:
            continue
        mid, n, rname, (a, b2), L, rdist = f
        if rdist < 6.5:
            continue                                                    # house stands on the pavement: no yard in front
        a, b2 = np.array(a), np.array(b2)
        n = np.array(n)
        off = rdist - 4.8                                               # fence just behind the pavement
        p0, p1 = a + n * off, b2 + n * off
        _fence(m, p0, p1, lod, gap=(.42, .58))
    # clothes lines in the gaps of the house row
    for a, b in (((7258.6, 1804.6), (7261.4, 1806.2)), ((7246.5, 1806.5), (7249.0, 1807.6))):
        pa, pb = Point(a), Point(b)
        bad = any(x["cell"] == "c45_17" and (x.poly().buffer(.4).contains(pa) or x.poly().buffer(.4).contains(pb))
                  for x in D.buildings)
        if bad:
            continue
        _clothes(m, a, b, r)


# ------------------------------------------------------------------ place
def place(cell):
    g = ground
    # bench under the tree at the 509-ta / Mim i Balkanska corner
    x, y = 7316.9, 1806.1
    rd = _road("509-та")
    rot = 180.0
    if rd:
        q = rd[0].interpolate(rd[0].project(Point(x, y)))
        rot = math.degrees(math.atan2(q.y - y, q.x - x))
    yield "furniture/bench", x, y, g(x, y), rot, 1.0
    # waste bins by the garage row and by the factory yard
    for x, y in ((7260.6, 1825.5), (7240.6, 1978.0)):
        if not R.in_lane(x, y):
            yield "furniture/bin_steel", x, y, g(x, y), 20.0, 1.0
    # a green container at the warehouse, off the service road
    x, y = 7238.0, 1985.0
    if not R.in_lane(x, y):
        yield "furniture/container_green", x, y, g(x, y), 84.0, 1.0
    # bollards keeping cars off the office entrance front
    b = D.by_id["w166204418"]
    a, b2 = np.array(b["ring"][0]), np.array(b["ring"][1])
    n = np.array(b["edges"][0]["normal"])
    for t in (.18, .4, .62, .84):
        p = a + (b2 - a) * t + n * 1.7
        if not R.in_lane(p[0], p[1]):
            yield "furniture/bollard", p[0], p[1], g(p[0], p[1]), 0.0, 1.0
    # a few cars standing in front of the garages and the warehouse
    for key, x, y, rot in (("vehicles/hatch", 7257.9, 1845.3, 163.0),
                           ("vehicles/logan", 7273.0, 1966.4, 77.0),
                           ("vehicles/wagon", 7258.2, 1969.2, 5.0)):
        if not R.in_lane(x, y) and not any(bb.poly().buffer(-.2).contains(Point(x, y)) for bb in D.buildings if bb["cell"] == "c45_17"):
            yield key, x, y, g(x, y), rot, 1.0