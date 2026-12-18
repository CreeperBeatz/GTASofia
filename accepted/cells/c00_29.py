"""c00_29 - courtyards of Lyulin 9/10 (bl. 910-913, 102-103) and the shop row on bul. Луи Пастьор.

What the shared modules leave empty, filled here:
  - worn dirt paths from the staircase entrances across the lawn to the pavement
  - clothes lines (перилки) with laundry between the blocks
  - a concrete TP transformer box by the blocks
  - benches by the entrances and under the courtyard trees
Only lod 0; lod 1 shows nothing extra (the ground module keeps the lawn)."""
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
        q = np.asarray([L.interpolate(L.project(Point(pt.tolist()))).x, L.interpolate(L.project(Point(pt.tolist()))).y])
        v = pt - q; dist = float(np.hypot(*v))
        if dist < 5 or dist > 90:
            continue
        end = q + (v / dist) * (w / 2 + 1.2)
        strip = LineString([pt.tolist(), end.tolist()]).buffer(1.1, cap_style=2).intersection(box).difference(bad).difference(bld)
        if not strip.is_empty and strip.area > 3:
            segs.append(strip)
    if segs:
        m.drape("gravel", shapely.union_all(segs), 0.085, 2.0, "#a89778")


LACE = ["#c8c2b4", "#8fa3b8", "#b8564a", "#d9c98f", "#7a8894", "#c98f6a", "#9db28c", "#e0d8c6"]


def _clotheslines(cell, m):
    r = rng(cell, "lines")
    bs = [b for b in D.in_cell("buildings", cell) if (b.levels or 0) >= 6]
    grass = _g(cell, "grass", "yard")
    roads = _roads(cell)
    blds = [b.poly() for b in D.in_cell("buildings", cell)]
    n = 0
    for i in range(len(bs)):
        for j in range(i + 1, len(bs)):
            if n >= 3:
                return
            pa = np.asarray(bs[i].centre[:2], float); pb = np.asarray(bs[j].centre[:2], float)
            d = float(np.hypot(*(pb - pa)))
            if not (45 < d < 130) or r.random() > .6:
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
                e = mid + u * 4.2 * side
                m.tube("metal_dark", [(e[0], e[1], z), (e[0], e[1], z + 2.25)], .035, 5)
            for hgt, sag in ((2.12, .16), (1.78, .13)):
                pts = []
                for t in np.linspace(0, 1, 5):
                    e = mid + u * (-4.2 + 8.4 * t)
                    pts.append((e[0], e[1], z + hgt - sag * math.sin(math.pi * t)))
                m.tube("metal_dark", pts, .008, 4)
            for t in [r.uniform(.2, .8) for _ in range(3)]:
                e = mid + u * (-4.2 + 8.4 * t)
                wdt, hgt = r.uniform(.55, .8), r.uniform(.7, .95)
                a = np.array([e[0], e[1], z + 1.78 - .13 * math.sin(math.pi * t)])
                bq = a + np.array([u[0] * wdt, u[1] * wdt, 0])
                m.quad("fabric", a, bq, (bq[0], bq[1], bq[2] - hgt), (a[0], a[1], a[2] - hgt),
                       color=r.choice(LACE))
            n += 1


def _tp(cell, m):
    """One small concrete TP box in a courtyard, off the footpaths."""
    r = rng(cell, "tp")
    grass = _g(cell, "grass", "yard")
    roads = _roads(cell)
    blds = [b.poly() for b in D.in_cell("buildings", cell)]
    box = _box(cell, 3)
    for b in D.in_cell("buildings", cell):
        if (b.levels or 0) < 6 or r.random() > .3:
            continue
        c = np.asarray(b.centre[:2], float)
        near = _near_road(Point(c.tolist()), roads, 60)
        if not near:
            continue
        d, L, w = near
        q = np.asarray([L.interpolate(L.project(Point(c.tolist()))).x, L.interpolate(L.project(Point(c.tolist()))).y])
        v = q - c; dist = float(np.hypot(*v))
        if dist < 12:
            continue
        p = c + (v / dist) * min(dist - w / 2 - 3.5, 16)
        P = Point(p)
        if grass is None or not grass.contains(P) or any(bp.buffer(.5).contains(P) for bp in blds):
            continue
        if R.in_lane(p[0], p[1], 1.0):
            continue
        rot = math.degrees(math.atan2(v[1], v[0])) + 90
        z = ground(p[0], p[1])
        m.box("concrete", (p[0], p[1], z + 1.0), (1.7, 1.3, 2.0), rot=rot, color="#b6b2a6")
        m.box("concrete", (p[0], p[1], z + 2.06), (1.8, 1.4, .12), rot=rot, color="#a8a49a")
        ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        m.box("metal_dark", (p[0] - sa * .68, p[1] + ca * .68, z + .95), (.9, .05, 1.7), rot=rot, color="#6e7a72")
        return


def build(cell, m, lod):
    if lod > 0:
        return
    _paths(cell, m)
    _clotheslines(cell, m)
    _tp(cell, m)


def place(cell):
    r = rng(cell, "benches")
    s = surfaces(cell)
    pav = s.get("pavement")
    blds = [b.poly() for b in D.in_cell("buildings", cell)]
    roads = _roads(cell)

    def ok(x, y):
        P = Point(x, y)
        if any(bp.contains(P) for bp in blds):
            return False
        if R.in_lane(x, y, .35):
            return False
        if pav is not None and not pav.is_empty and pav.contains(P):
            return True
        g = _g(cell, "grass", "yard")
        return g is not None and g.contains(P)

    def zt(x, y):
        P = Point(x, y)
        base = ground(x, y)
        if pav is not None and not pav.is_empty and pav.contains(P):
            return base + .13
        return base + .06

    for b, pt, n, u, lv in _entrances(cell):
        if lv < 5 or r.random() > .5:
            continue
        for side in (1, -1):
            q = pt + n * 3.0 * side + u * 1.6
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