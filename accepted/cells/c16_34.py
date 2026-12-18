"""Details of c16_34 (the Лев Толстой estate side): paved walks from the staircase
doors of бл. 55 / 56 / 68 to the pavement and the car park, worn desire lines across
the big lawn, benches under the trees along the walks, bins by the entrances, and two
flowerbeds at the entrance of the community centre (Общ. Културен институт Надежда).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

WALK_DZ = .15             # 2 cm over the pavement (PAVE_Z .13) so nothing flickers
WALK_W = 1.7
UNPAVE_DZ = .08
BLOCKS = ("w166930612", "w166930633", "w166930862")
CULTURE = "w24844892"


def _z(x, y, sf):
    for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13),
                  ("grass", .06), ("yard", .06), ("wood", .06), ("parking", 0.0)):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return ground(x, y) + dz
    return ground(x, y)


def _face(x, y, toward):
    return math.degrees(math.atan2(toward[1] - y, toward[0] - x))


def _entrance_pts(b):
    """World coordinates of the mapped staircase doors, pushed 0.6 m out of the wall."""
    E = {e["i"]: e for e in b.edges}
    out = []
    for en in b.entrances:
        e = E.get(en.get("edge"))
        if not e: continue
        Rn = b.ring; i = e["i"]
        p0 = np.array(Rn[i]); p1 = np.array(Rn[(i + 1) % len(Rn)])
        L = np.linalg.norm(p1 - p0)
        if L < .1: continue
        t = min(max(en.get("at") or 0, 0), L)
        p = p0 + (p1 - p0) * (t / L) + np.array(e["normal"]) * .6
        out.append(tuple(p))
    return out


def build(cell, m, lod):
    if lod > 0: return
    bx = D.cells[cell]["bounds"]
    clip = sbox(bx[0], bx[1], bx[2], bx[3])
    sf = surfaces(cell)
    car = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .15, cap_style=2)
                             for r in D.roads if r["kind"] in R.DRIVE and not r["tunnel"] and not r["bridge"]])
    hard = shapely.union_all([sf[k] for k in ("path_paved", "pavement", "parking") if k in sf and sf[k] is not None and not sf[k].is_empty])
    r = rng(cell, "details")

    # ---- paved walks: every mapped staircase door -> nearest hard surface
    for bid in BLOCKS:
        b = D.by_id.get(bid)
        if not b or b["cell"] != cell: continue
        for p in _entrance_pts(b):
            pt = Point(*p)
            if hard.distance(pt) < 3 or hard.distance(pt) > 60: continue
            (tp, hp) = nearest_points(pt, hard)
            tp = Point(tp)
            mid = np.array([(tp.x + p[0]) / 2, (tp.y + p[1]) / 2])
            d = np.array([tp.x - p[0], tp.y - p[1]]); d /= (np.linalg.norm(d) + 1e-9)
            mid += np.array([-d[1], d[0]]) * r.uniform(-1.6, 1.6)
            g = LineString([p, tuple(mid), (tp.x, tp.y)]).buffer(WALK_W / 2, cap_style=1, join_style=1)
            g = g.difference(car).intersection(clip)
            if g.is_empty or g.area < 2: continue
            m.drape("paving", g, WALK_DZ, 4, "#b6b2aa")

    # ---- worn desire lines across the big lawn (car park -> paths / shops)
    lawn = sf.get("grass")
    if lawn is not None and not lawn.is_empty:
        for a, bpt in (((1452, 5247), (1476, 5291)), ((1445, 5262), (1424, 5296)), ((1465, 5306), (1492, 5332))):
            pa, pb = Point(*a), Point(*bpt)
            if not (lawn.contains(pa) and lawn.contains(pb)): continue
            mid = np.array([(a[0] + bpt[0]) / 2, (a[1] + bpt[1]) / 2]) + np.array([r.uniform(-2, 2), r.uniform(-2, 2)])
            g = LineString([a, tuple(mid), bpt]).buffer(.7, cap_style=1).intersection(clip)
            if g.is_empty or g.area < 1: continue
            m.drape("gravel", g, UNPAVE_DZ, 2, "#d8d4cc")

    # ---- flowerbeds at the community centre entrance
    b = D.by_id.get(CULTURE)
    if b and b["cell"] == cell and b.entrances:
        E = {e["i"]: e for e in b.edges}
        en = b.entrances[0]; e = E.get(en.get("edge"))
        if e:
            Rn = b.ring; i = e["i"]
            p0 = np.array(Rn[i]); p1 = np.array(Rn[(i + 1) % len(Rn)])
            L = np.linalg.norm(p1 - p0)
            if L > .1:
                t = min(max(en.get("at") or 0, 0), L)
                p = p0 + (p1 - p0) * (t / L) + np.array(e["normal"]) * 3.2
                for s in (-1, 1):
                    c = p + np.array(e["normal"]) * 1.2 + np.array([-(p1 - p0)[1], (p1 - p0)[0]]) / L * s * 3.4
                    g = Point(*c).buffer(1.6, resolution=8).intersection(clip).difference(car)
                    if g.is_empty or g.area < 2: continue
                    m.drape("soil", g, .09, 2, "#dcd8d0")
                    for k in range(7):                       # a few bright flower tufts
                        q = Point(*c).buffer(r.uniform(.2, 1.3)).centroid
                        if not clip.contains(q): continue
                        z = ground(q.x, q.y) + .09
                        m.tube("leaf", [(q.x, q.y, z), (q.x, q.y, z + r.uniform(.25, .5))], .14, 5,
                               r.choice(("#b04a4a", "#c9a13b", "#c96a3b", "#a83a5a")))
    m.cover(cell)


def place(cell):
    sf = surfaces(cell)
    hs = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    hard = shapely.union_all([sf[k] for k in ("path_paved", "pavement") if k in sf and sf[k] is not None and not sf[k].is_empty])
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell and (p.get("crown") or 0) >= 7]
    # benches: under big trees beside the pavement, facing the street side
    n = 0
    for p in trees:
        if n >= 6: break
        x, y = p["x"], p["y"]
        if R.in_lane(x, y, .5) or hs.distance(Point(x, y)) < 1.0: continue
        if not hard.buffer(14).contains(Point(x, y)): continue
        q = Point(x, y).buffer(2.6, resolution=4).exterior.coords[0]
        bx, by = (x + q[0]) / 2, (y + q[1]) / 2
        if R.in_lane(bx, by, .4) or hs.distance(Point(bx, by)) < .7: continue
        n += 1
        yield "furniture/bench", bx, by, _z(bx, by, sf), _face(bx, by, (x, y)) + 180, 1.0
    # bins by the staircase doors
    for bid in BLOCKS:
        b = D.by_id.get(bid)
        if not b or b["cell"] != cell: continue
        for p in _entrance_pts(b)[:2]:
            x, y = p[0] + (p[0] - b.centre[0]) * .02, p[1] + (p[1] - b.centre[1]) * .02
            if R.in_lane(x, y, .4) or hs.distance(Point(x, y)) < .5: continue
            yield "furniture/bin_steel", x, y, _z(x, y, sf), rng(x, y, "bin").uniform(0, 360), 1.0
    # two benches flanking the community centre entrance
    b = D.by_id.get(CULTURE)
    if b and b["cell"] == cell and b.entrances:
        E = {e["i"]: e for e in b.edges}
        en = b.entrances[0]; e = E.get(en.get("edge"))
        if e:
            Rn = b.ring; i = e["i"]
            p0 = np.array(Rn[i]); p1 = np.array(Rn[(i + 1) % len(Rn)])
            L = np.linalg.norm(p1 - p0)
            if L > .1:
                t = min(max(en.get("at") or 0, 0), L)
                p = p0 + (p1 - p0) * (t / L) + np.array(e["normal"]) * 4.5
                for s in (-3.2, 3.2):
                    x, y = p[0] - (p1 - p0)[1] / L * s, p[1] + (p1 - p0)[0] / L * s
                    if R.in_lane(x, y, .4) or hs.distance(Point(x, y)) < .7: continue
                    yield "furniture/bench", x, y, _z(x, y, sf), _face(x, y, tuple(p)) + 180, 1.0