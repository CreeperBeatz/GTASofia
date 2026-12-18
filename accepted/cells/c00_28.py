"""c00_28 - the point blocks 158/159 (towers, 1991), the long slab бл. 101 and бл. 104Б,
with the car park and the old houses at the edge.

Filled here: worn paths from the entrances across the lawns, round flower beds with a kerb
ring at the tower entrances, benches, one clothes line in the courtyard of 104Б."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R


def _box(cell, pad=1.0):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return sbox(x0 + pad, y0 + pad, x1 - pad, y1 - pad)


def _g(cell, *classes):
    s = surfaces(cell)
    gs = [s[k] for k in classes if s.get(k) is not None and not s[k].is_empty]
    return shapely.union_all(gs) if gs else None


def _roads(cell):
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in ("footway", "steps", "cycleway", "rail_tram", "rail_subway"):
            continue
        pts = [p[:2] for p in r["pts"]]
        if len(pts) >= 2:
            out.append((LineString(pts), r.get("width") or 6.0))
    return out


def _near_road(pt, roads, rad=90.0):
    best = None
    for L, w in roads:
        d = L.distance(pt)
        if d < rad and (best is None or d < best[0]):
            best = (d, L, w)
    return best


def _entrances(cell):
    out = []
    for b in D.in_cell("buildings", cell):
        ring = b.ring
        for e in b.entrances or []:
            i = e["edge"]
            if i >= len(ring):
                continue
            p = np.asarray(ring[i][:2], float); q = np.asarray(ring[(i + 1) % len(ring)][:2], float)
            d = q - p; L = float(np.hypot(*d))
            if L < 1e-6:
                continue
            u = d / L; n = np.array([u[1], -u[0]])
            out.append((b, p + u * min(float(e.get("at") or 0), L), n, u, b.levels or 1))
    return out


def _paths(cell, m):
    box = _box(cell)
    free = _g(cell, "grass", "yard")
    if free is None:
        return
    roads = _roads(cell)
    bad = _g(cell, "carriageway", "pavement", "path_paved", "path_unpaved", "tram_bed", "parking",
             "water", "playground", "pitch", "cycleway") or sbox(-1e9, -1e9, 1e9, 1e9)
    bld = shapely.union_all([b.poly().buffer(.4) for b in D.in_cell("buildings", cell)])
    segs = []
    for b, pt, n, u, lv in _entrances(cell):
        if lv < 4:
            continue
        near = _near_road(Point(pt.tolist()), roads)
        if not near:
            continue
        d, L, w = near
        s = L.project(Point(pt.tolist()))
        q = np.asarray([L.interpolate(s).x, L.interpolate(s).y])
        v = pt - q; dist = float(np.hypot(*v))
        if dist < 5 or dist > 90:
            continue
        end = q + (v / dist) * (w / 2 + 1.2)
        strip = LineString([pt.tolist(), end.tolist()]).buffer(1.1, cap_style=2).intersection(box).difference(bad).difference(bld)
        if not strip.is_empty and strip.area > 3:
            segs.append(strip)
    if segs:
        m.drape("gravel", shapely.union_all(segs), 0.085, 2.0, "#a89778")


def _beds(cell, m):
    """Round flower bed with a low kerb ring, 7 m out from a tower entrance."""
    r = rng(cell, "beds")
    grass = _g(cell, "grass", "yard")
    roads = _roads(cell)
    blds = [b.poly() for b in D.in_cell("buildings", cell)]
    box = _box(cell, 3)
    n = 0
    for b, pt, nn, u, lv in _entrances(cell):
        if lv < 8 or n >= 3:
            continue
        c = pt + nn * 7.0
        P = Point(c)
        if grass is None or not grass.contains(P) or any(bp.buffer(1).contains(P) for bp in blds):
            continue
        if any(L.distance(P) < w / 2 + 3 for L, w in roads) or R.in_lane(c[0], c[1], 1.0):
            continue
        rad = 2.4
        bed = Point(c).buffer(rad).intersection(box)
        if bed.is_empty:
            continue
        m.drape("soil", bed, .12, 2.0, "#8f7f63")
        ring = [(c[0] + rad * math.cos(t), c[1] + rad * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)]
        zz = [ground(x, y) for x, y in ring]
        m.sweep("kerb", [(-.11, -.12), (.11, -.12), (.11, .17), (-.11, .17)], ring, z=zz, closed=True, color="#c9c5ba")
        for t in np.linspace(0, 2 * math.pi, 6, endpoint=False):
            x, y = c[0] + rad * .55 * math.cos(t + r.uniform(-.3, .3)), c[1] + rad * .55 * math.sin(t + r.uniform(-.3, .3))
            m.drape("grass", Point(x, y).buffer(r.uniform(.5, .8)).intersection(bed), .30, 2.0, "#7ba05f")
        n += 1


LACE = ["#c8c2b4", "#8fa3b8", "#b8564a", "#d9c98f"]


def _clotheslines(cell, m):
    r = rng(cell, "lines")
    bs = [b for b in D.in_cell("buildings", cell) if (b.levels or 0) >= 6]
    grass = _g(cell, "grass", "yard")
    roads = _roads(cell)
    blds = [b.poly() for b in D.in_cell("buildings", cell)]
    n = 0
    for i in range(len(bs)):
        for j in range(i + 1, len(bs)):
            if n >= 1:
                return
            pa = np.asarray(bs[i].centre[:2], float); pb = np.asarray(bs[j].centre[:2], float)
            d = float(np.hypot(*(pb - pa)))
            if not (40 < d < 110) or r.random() > .5:
                continue
            mid = (pa + pb) / 2
            P = Point(mid)
            if grass is None or not grass.contains(P):
                continue
            if any(bp.contains(P) for bp in blds):
                continue
            if any(L.distance(P) < w / 2 + 4 for L, w in roads):
                continue
            u = (pb - pa) / d
            z = ground(mid[0], mid[1])
            for side in (1, -1):
                e = mid + u * 4.0 * side
                m.tube("metal_dark", [(e[0], e[1], z), (e[0], e[1], z + 2.2)], .035, 5)
            for hgt, sag in ((2.08, .15), (1.75, .12)):
                pts = [(mid[0] + u[0] * (-4.0 + 8.0 * t), mid[1] + u[1] * (-4.0 + 8.0 * t), z + hgt - sag * math.sin(math.pi * t)) for t in np.linspace(0, 1, 5)]
                m.tube("metal_dark", pts, .008, 4)
            for t in [r.uniform(.25, .75) for _ in range(2)]:
                e = mid + u * (-4.0 + 8.0 * t)
                a = np.array([e[0], e[1], z + 1.75 - .12 * math.sin(math.pi * t)])
                bq = a + np.array([u[0] * .6, u[1] * .6, 0])
                m.quad("fabric", a, bq, (bq[0], bq[1], bq[2] - .8), (a[0], a[1], a[2] - .8), color=r.choice(LACE))
            n += 1


def build(cell, m, lod):
    if lod > 0:
        return
    _paths(cell, m)
    _beds(cell, m)
    _clotheslines(cell, m)


def place(cell):
    r = rng(cell, "benches")
    s = surfaces(cell)
    pav = s.get("pavement")
    grass = _g(cell, "grass", "yard")
    blds = [b.poly() for b in D.in_cell("buildings", cell)]

    def ok(x, y):
        P = Point(x, y)
        if any(bp.contains(P) for bp in blds):
            return False
        if R.in_lane(x, y, .35):
            return False
        if pav is not None and not pav.is_empty and pav.contains(P):
            return True
        return grass is not None and grass.contains(P)

    def zt(x, y):
        P = Point(x, y)
        base = ground(x, y)
        if pav is not None and not pav.is_empty and pav.contains(P):
            return base + .13
        return base + .06

    for b, pt, n, u, lv in _entrances(cell):
        if lv < 5 or r.random() > .55:
            continue
        for side in (1, -1):
            q = pt + n * 3.2 * side + u * 1.6
            if not ok(q[0], q[1]):
                continue
            rot = math.degrees(math.atan2(n[1] * side, n[0] * side))
            yield "furniture/bench_iron" if r.random() < .5 else "furniture/bench", q[0], q[1], zt(*q), rot, .95 + .1 * r.random()
            break
    for t in D.points.get("tree", []):
        if t.get("cell") != cell or t.get("leaf") != "broad" or r.random() > .07:
            continue
        a = r.uniform(0, 2 * math.pi)
        x, y = t["x"] + 2.2 * math.cos(a), t["y"] + 2.2 * math.sin(a)
        if not ok(x, y):
            continue
        yield "furniture/bench_iron", x, y, zt(x, y), math.degrees(a) + 180, 1.0