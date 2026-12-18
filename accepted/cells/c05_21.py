"""c05_21 - Zapaden Park: the 1956-76 brick rows and bl.138 with their courtyards.
Worn earth paths from every staircase to the pavement, benches and bins by the
trees, a couple of clothes lines in the grass between the rows."""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

SOIL_TINTS = ("#eae4d8", "#e2dacc", "#ece6da")          # dusty worn earth, very light tints
DZ_PATH = .10                                           # 4 cm over the grass, 3 cm under the pavement


def _door(b, e):
    """(point on the ground 0.6 m outside the door, outward normal) of one entrance"""
    R = b.ring
    p, q = np.array(R[e["edge"]], float), np.array(R[(e["edge"] + 1) % len(R)], float)
    u = (q - p) / (np.linalg.norm(q - p) + 1e-9)
    n = np.array([u[1], -u[0]])
    if np.dot(n, np.array(b.centre) - (p + q) / 2) > 0: n = -n
    return p + u * e["at"] + n * .6, n


def _guards(cell):
    """traffic lanes and building footprints: nothing of mine may stand in them"""
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(30)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                              and RO.line(r).intersects(near)] or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs)
    return lane, hs


def _path(m, r, a, nrm, pav, road, bx, step):
    """a worn earth ribbon from the door straight out to the pavement, if nothing blocks it.
    The target is the first paving reached along the door's outward normal; if there is none
    (the door opens onto the street), the nearest paving is used and the line is checked."""
    d0 = a + nrm * 1.7
    if not (bx[0] + 1 < d0[0] < bx[2] - 1 and bx[1] + 1 < d0[1] < bx[3] - 1): return
    tgt = None
    for t in np.arange(2.0, 70.0, 1.0):                       # ray along the normal
        x, y = d0 + nrm * t
        if not (bx[0] + .6 < x < bx[2] - .6 and bx[1] + .6 < y < bx[3] - .6): break
        pt = Point(x, y)
        if road.covers(pt): continue
        if pav.covers(pt): tgt = (x, y); break
    if tgt is None:
        q = nearest_points(Point(d0), pav)[1]
        tgt = (float(q.x), float(q.y))
    qx, qy = tgt
    L = math.hypot(qx - d0[0], qy - d0[1])
    if L < 4 or L > 170: return
    t = np.linspace(0, 1, max(2, int(L / step) + 1))
    pts = [tuple(np.array(d0) + (np.array([qx, qy]) - np.array(d0)) * s) for s in t]
    for x, y in pts:
        pt = Point(x, y)
        if not (bx[0] + .6 < x < bx[2] - .6 and bx[1] + .6 < y < bx[3] - .6): return
        if road.covers(pt): return
    m.ribbon("soil", pts, 1.35 + r.uniform(-.15, .35), lambda xs, ys: ground(xs, ys) + DZ_PATH,
             color=r.choice(SOIL_TINTS))


def _lines(m, r, sf, lane, hs, bx, n):
    """clothes lines: two posts and two wires on the open grass between the rows"""
    for g in shapely.get_parts(sf.get("grass") or shapely.GeometryCollection()):
        if n <= 0: break
        if g.area < 400: continue
        c = g.representative_point()
        mrr = g.minimum_rotated_rectangle
        cr = list(mrr.exterior.coords)
        p, q, s = np.array(cr[0]), np.array(cr[1]), np.array(cr[2])
        d = (q - p) if np.linalg.norm(q - p) > np.linalg.norm(s - q) else (s - q)
        d /= np.linalg.norm(d)
        half = min(7.0, math.sqrt(g.area) / 3)
        for off in (0.0, 6.0, -6.0, 12.0):
            c2 = np.array([c.x, c.y]) + d * off
            post = [c2 + d * half, c2 - d * half]
            pts = list(post) + [tuple((post[0] + post[1]) / 2)]
            if any(lane.contains(Point(x, y)) or hs.contains(Point(x, y)) for x, y in pts): continue
            if not all(bx[0] + 1 < x < bx[2] - 1 and bx[1] + 1 < y < bx[3] - 1 for x, y in pts): continue
            z0 = ground(post[0][0], post[0][1])
            for pp in post:
                m.tube("metal_dark", [(pp[0], pp[1], ground(pp[0], pp[1]) - .05), (pp[0], pp[1], ground(pp[0], pp[1]) + 2.2)], .045, 6, "#5d5a54")
            for h in (2.15, 1.85):
                a, b2 = post
                m.tube("metal", [(a[0], a[1], ground(a[0], a[1]) + h), (b2[0], b2[1], ground(b2[0], b2[1]) + h - .12)], .012, 5, "#8b8b86")
            n -= 1
            break


def build(cell, m, lod):
    r = rng(cell, "detail")
    sf = surfaces(cell)
    bx = cell_box(cell).bounds
    lane, hs = _guards(cell)
    pav = shapely.union_all([sf[k] for k in ("path_paved", "pavement") if k in sf])
    road = shapely.union_all([sf[k] for k in ("carriageway", "tram_bed") if k in sf])
    step = 2.5 if lod == 0 else 8.0
    for b in D.in_cell("buildings", cell):
        for e in b.get("entrances") or []:
            a, nrm = _door(b, e)
            _path(m, r, a, nrm, pav, road, bx, step)
    if lod == 0:
        _lines(m, r, sf, lane, hs, bx, 3)


_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13, "path_unpaved": .02,
       "grass": .06, "wood": .06, "playground": .06, "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def place(cell):
    sf = surfaces(cell)
    lane, hs = _guards(cell)
    r = rng(cell, "place")
    pav = shapely.union_all([sf[k] for k in ("path_paved", "pavement") if k in sf])

    def z_at(x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt): return float(ground(x, y)) + _DZ.get(k, 0.0)
        for k, g in sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return float(ground(x, y)) + _DZ.get(k, 0.0)
        return float(ground(x, y))

    def ok(x, y):
        pt = Point(x, y)
        return not (lane.contains(pt) or hs.contains(pt))

    out = 0
    # benches and bins in the shade of the courtyard trees, turned towards the path
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    for i, p in enumerate(trees):
        if out >= 16: break
        if i % 6: continue
        x, y = p["x"], p["y"]
        q = nearest_points(Point(x, y), pav)[1]
        if Point(x, y).distance(q) < 3: continue
        d = np.array([q.x - x, q.y - y]); d /= np.linalg.norm(d) + 1e-9
        bx, by = x + d[0] * 2.2, y + d[1] * 2.2
        if not ok(bx, by): continue
        rot = math.degrees(math.atan2(d[1], d[0])) + r.uniform(-6, 6)
        yield "furniture/bench_iron" if r.random() < .5 else "furniture/bench", bx, by, z_at(bx, by), rot, .95 + .1 * r.random()
        out += 1
        sx, sy = bx + 1.1 * d[0] - .7 * d[1], by + 1.1 * d[1] + .7 * d[0]
        if ok(sx, sy):
            yield "furniture/bin_steel", sx, sy, z_at(sx, sy), r.uniform(0, 360), 1.0
            out += 1