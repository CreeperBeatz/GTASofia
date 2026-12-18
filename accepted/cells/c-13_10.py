"""Village details of c-13_10 (Gorna banya: streets Gladiola / Гръстниче / Еделвайс and the
open orchard above them).

The generic modules give houses, roads, lawns, mapped trees and the low garden fences.
Filled in here: worn dirt paths from the lanes to the porches and down to the sheds,
kitchen gardens with board edges and crop rows, clothes lines, firewood, and a couple
of worn footpaths with a bench into the orchard north of Gladiola.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, kit
from ks import roads as R
from ks.build import arch_of

CLOTH = ["#c9c3b5", "#aeb6bd", "#b7a48d", "#c4bfa8", "#9fb0ac"]     # faded sheets on the line
WOODP = ["#8b765e", "#98826a", "#7c6a54"]
SOIL = ["#8a7358", "#7f6a52", "#93795c"]


# ---------------------------------------------------------------- helpers (copied into every cell file)

def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _fence_lines(cell):
    """The runs ground/barriers.py fences (its _gardens selection), so our paths never cross a fence."""
    sf = surfaces(cell)
    yards, pav = sf.get("yard"), sf.get("pavement")
    if yards is None or pav is None: return []
    houses = [b for b in D.in_cell("buildings", cell) if arch_of(b) == "house"]
    hp = [Polygon(b.ring) for b in houses]
    pb = pav.buffer(0.9)
    out = []
    for y in _polys(yards):
        if y.geom_type != "Polygon" or y.area < 60: continue
        if not any(y.distance(h) < 14 for h in hp): continue
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString": continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0:
                    out.append(LineString([p, q]))
    return out


def _dz(x, y, sf):
    """Height above the terrain for something standing on the ground there."""
    for cls, dz in (("pavement", .15), ("path_paved", .15), ("cycleway", .15), ("parking", .03),
                    ("carriageway", .03), ("yard", .09), ("grass", .09)):
        g = sf.get(cls)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return dz
    return .09


def _ribbon(m, pts, width, r, sf):
    """Worn dirt strip along a polyline; every quad lies on the terrain."""
    P = np.asarray(pts, float)
    for a, b in zip(P[:-1], P[1:]):
        d = b - a; L = float(np.hypot(*d))
        if L < 1e-6: continue
        n = np.array([-d[1], d[0]]) / L * width / 2 * r.uniform(.85, 1.15)
        q = [a - n, b - n, b + n, a + n]
        z = [_dz(p[0], p[1], sf) + ground(p[0], p[1]) for p in q]
        m.quad("soil", (q[0][0], q[0][1], z[0]), (q[1][0], q[1][1], z[1]),
               (q[2][0], q[2][1], z[2]), (q[3][0], q[3][1], z[3]), r.choice(SOIL))


def _valid(x, y, lane, hs, fences, margin=.4):
    pt = Point(x, y)
    if lane.contains(pt) or hs.contains(pt): return False
    return all(f.distance(pt) >= margin for f in fences)


def _walk(line, step, r, jit=.25):
    """Points along a line, each a little off the straight, like a path people made."""
    t = np.linspace(0, 1, max(2, int(line.length / step) + 1))
    return [(line.interpolate(v, normalized=True).x + r.uniform(-jit, jit),
             line.interpolate(v, normalized=True).y + r.uniform(-jit, jit)) for v in t]


# ---------------------------------------------------------------- the pieces

def _front_paths(m, cell, lane, hs, fences, sf, r):
    """Worn dirt from the street shoulder to each porch; skipped where a garden fence is in the way."""
    drawn = []
    clip = sbox(*D.cells[cell]["bounds"])          # a path must never run into the next cell
    for b in D.in_cell("buildings", cell):
        if b.get("kind") in ("garage", "shed") or (b.get("use") or "") in ("garage", "shed", "roof"): continue
        p = b.poly()
        rp = p.representative_point()
        best = None
        for rd in R.drivable():
            L = R.line(rd)
            d = L.distance(rp)
            if best is None or d < best[0]: best = (d, rd)
        d, rd = best
        L = R.line(rd)
        c = L.interpolate(L.project(rp))
        out = np.array([rp.x, rp.y]) - np.array([c.x, c.y])
        out /= float(np.hypot(*out)) or 1
        start = np.array([c.x, c.y]) + out * (rd["width"] / 2 + .25)
        eq = p.exterior.interpolate(p.exterior.project(Point(start)))
        end = np.array([eq.x, eq.y])
        end = end + (start - end) / (float(np.hypot(*(start - end))) or 1) * .5
        line = LineString([tuple(start), tuple(end)])
        if line.length < 5: continue
        segs = [q for g in _polys(line.difference(lane)) if g.geom_type == "LineString" and g.length >= 2.5
                for q in _polys(g.intersection(clip)) if q.geom_type == "LineString" and q.length >= 2.5]
        if not segs: continue
        if any(f.distance(g) < .7 for g in segs for f in fences): continue            # fence in the way
        if any(hs.contains(g.interpolate(.5, normalized=True)) for g in segs): continue
        pu = sf.get("path_unpaved")
        if pu is not None and not pu.is_empty and pu.contains(line.interpolate(.5, normalized=True)): continue
        for g in segs:
            _ribbon(m, _walk(g, 1.4, r), r.uniform(.8, 1.15), r, sf)
            drawn.append(LineString([g.coords[0], g.coords[-1]]))
    return drawn


def _back_paths(m, cell, houses, lane, hs, sf, r):
    """Dirt from a house round to its shed or garage in the same yard."""
    clip = sbox(*D.cells[cell]["bounds"])
    sheds = [(o["id"], o.poly()) for o in D.in_cell("buildings", cell)
             if o.get("kind") in ("yes", "garage", "shed", "service")]
    for b in houses:
        p = b.poly()
        best = None
        for _id, q in sheds:
            if _id == b["id"]: continue
            d = p.distance(q)
            if d > 40: continue
            if best is None or d < best[0]: best = (d, q)
        if not best: continue
        d, q = best
        a = p.exterior.interpolate(p.exterior.project(q.representative_point()))
        z = q.exterior.interpolate(q.exterior.project(Point(a)))
        line = LineString([(a.x, a.y), (z.x, z.y)])
        if line.length < 4: continue
        segs = [q for g in _polys(line.difference(lane)) if g.geom_type == "LineString" and g.length >= 2.0
                for q in _polys(g.intersection(clip)) if q.geom_type == "LineString" and q.length >= 2.0]
        if not segs: continue
        if any(hs.contains(g.interpolate(.5, normalized=True)) for g in segs): continue
        for g in segs:
            _ribbon(m, _walk(g, 1.5, r, .3), r.uniform(.7, 1.0), r, sf)


def _orchard_paths(m, cell, lane, hs, sf, r):
    """Worn footpaths from the houses of 758-ма up into the open orchard, with a slow bend."""
    clip = sbox(*D.cells[cell]["bounds"])
    starts = [(-4358, 566), (-4342, 578), (-4318, 596), (-4296, 592)]
    ends = [(-4334, 545), (-4306, 552), (-4288, 560), (-4262, 548)]
    for (sx, sy), (ex, ey) in zip(starts, ends):
        # start on the shoulder of the nearest lane, not in it
        pt = Point(sx, sy)
        if lane.contains(pt):
            q = R.push_out(sx, sy, .6)
            if q is None: continue
            sx, sy = q
        mid1 = (sx + (ex - sx) * .35 + r.uniform(-4, 4), sy + (ey - sy) * .35 + r.uniform(-4, 4))
        mid2 = (sx + (ex - sx) * .7 + r.uniform(-4, 4), sy + (ey - sy) * .7 + r.uniform(-4, 4))
        line = LineString([(sx, sy), mid1, mid2, (ex, ey)]).simplify(2.0)
        segs = [q for g in _polys(line.difference(lane)) if g.geom_type == "LineString" and g.length >= 3.0
                for q in _polys(g.intersection(clip)) if q.geom_type == "LineString" and q.length >= 3.0]
        if sum(g.length for g in segs) < line.length * .55: continue
        pu = sf.get("path_unpaved")
        for g in segs:
            if pu is not None and not pu.is_empty and pu.contains(g.interpolate(.5, normalized=True)): continue
            _ribbon(m, _walk(g, 1.6, r, .35), r.uniform(.8, 1.0), r, sf)


def _gardens(m, cell, lane, hs, fences, sf, paths, r):
    """Kitchen gardens: soil bed, board edges, rows of crops, in the open yard space."""
    open_g = unary_union([g for g in (sf.get("yard"), sf.get("grass")) if g is not None and not g.is_empty])
    taken = []
    clip = sbox(*D.cells[cell]["bounds"])
    hs2 = hs.buffer(.2)                        # breathing room: no board may touch a wall
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    for gx in np.arange(x0 + 10, x1 - 10, 7.0):
        for gy in np.arange(y0 + 10, y1 - 10, 7.0):
            if len(taken) >= 6: break
            x = gx + r.uniform(-2.5, 2.5); y = gy + r.uniform(-2.5, 2.5)
            if r.random() < .45: continue
            if y > 520 and r.random() < .6: continue                       # keep the orchard mostly clear
            pt = Point(x, y)
            if not open_g.contains(pt.buffer(2.4)): continue
            if not _valid(x, y, lane, hs, fences, 1.6): continue
            if any(p.distance(pt) < 3.0 for p in paths): continue
            if any(math.hypot(x - tx, y - ty) < 12 for tx, ty in taken): continue
            lng = r.uniform(6.0, 9.0); wid = r.uniform(3.4, 4.4)
            a = math.radians(r.choice([0, 90]) + r.uniform(-6, 6))
            U = np.array([math.cos(a), math.sin(a)]); V = np.array([-U[1], U[0]])
            ring = [tuple(np.array([x, y]) + U * su * lng / 2 + V * sv * wid / 2) for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            R4 = [np.array(q) for q in ring]
            rows = [(np.array([x, y]) + U * (-lng / 2 + .8) + V * ((k - 1) * wid / 3.2),
                     np.array([x, y]) + U * (lng / 2 - .8) + V * ((k - 1) * wid / 3.2))
                    for k in range(r.choice([2, 3]))]
            if any((not clip.contains(Point(*q))) or hs2.contains(Point(*q)) or lane.contains(Point(*q))
                   for q in R4 + [(R4[i] + R4[(i + 1) % 4]) / 2 for i in range(4)] + [p for row in rows for p in row]):
                continue                                              # the whole bed must stand in the open
            taken.append((x, y))
            m.polygon("soil", ring, lambda xs, ys: ground(xs, ys) + .05, color=r.choice(SOIL))
            for i, j in ((0, 1), (1, 2), (2, 3), (3, 0)):                          # board edge, one side often open
                if r.random() < .22: continue
                p0, p1 = np.array(ring[i]), np.array(ring[j])
                mid = (p0 + p1) / 2; L = float(np.hypot(*(p1 - p0)))
                m.box("wood", (mid[0], mid[1], ground(*mid) + .12), (L, .07, .26),
                      math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0])), r.choice(WOODP))
            for p0, p1 in rows:                                                    # crop rows
                P = np.array([p0, (p0 + p1) / 2, p1])
                kit.hedge(m, P, ground(P[:, 0], P[:, 1]), r.uniform(.4, .55), 0, r, .3)


def _clotheslines(m, cell, houses, lane, hs, fences, sf, r):
    for b in houses:
        if r.random() < .7: continue
        p = b.poly(); c = np.array(p.representative_point().coords[0])
        for _ in range(6):
            a = r.uniform(0, 2 * math.pi); d = r.uniform(4.5, 8.0)
            x, y = c[0] + math.cos(a) * d, c[1] + math.sin(a) * d
            g = sf.get("grass")
            if g is None or g.is_empty or not g.contains(Point(x, y)): break
            if not _valid(x, y, lane, hs, fences, 1.0): continue
            ar = math.radians(r.uniform(0, 180))
            U = np.array([math.cos(ar), math.sin(ar)])
            p0 = np.array([x, y]) - U * 1.7; p1 = np.array([x, y]) + U * 1.7
            if not all(g.contains(Point(*q)) and _valid(q[0], q[1], lane, hs, fences, 1.0)
                       for q in (p0, (x, y), p1)): continue          # posts and wire ends must all stay clear
            z0, z1 = ground(*p0), ground(*p1)
            for q, zz in ((p0, z0), (p1, z1)):
                m.tube("metal", [[q[0], q[1], zz], [q[0], q[1], zz + 2.25]], .035, 5, "#8b8f92")
            m.tube("metal", [[p0[0], p0[1], z0 + 2.2], [p1[0], p1[1], z1 + 2.2]], .012, 4, "#565a5c")
            for k in range(r.choice([1, 2])):
                t = r.uniform(.25, .75)
                q = p0 + (p1 - p0) * t; zz = z0 + (z1 - z0) * t + 2.18
                wdt = r.uniform(.55, .8); hgt = r.uniform(.7, 1.0)
                N = np.array([-U[1], U[0]]) * .06
                m.quad("fabric", (q[0] - U[0] * wdt / 2, q[1] - U[1] * wdt / 2, zz),
                       (q[0] + U[0] * wdt / 2, q[1] + U[1] * wdt / 2, zz),
                       (q[0] + U[0] * wdt / 2 + N[0], q[1] + U[1] * wdt / 2 + N[1], zz - hgt),
                       (q[0] - U[0] * wdt / 2 + N[0], q[1] - U[1] * wdt / 2 + N[1], zz - hgt), r.choice(CLOTH))
            break


def _wood_piles(m, cell, lane, hs, fences, r):
    clip = sbox(*D.cells[cell]["bounds"])
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("yes", "shed") or r.random() < .45: continue
        p = b.poly()
        if p.area > 130: continue
        ext = p.exterior
        i = r.randrange(max(1, len(ext.coords) - 1))
        a = np.array(ext.coords[i]); bb = np.array(ext.coords[i + 1])
        mid = (a + bb) / 2; d = bb - a
        nrm = np.array([d[1], -d[0]]); nrm /= float(np.hypot(*nrm)) or 1
        if p.contains(Point(*(mid + nrm * .5))): nrm = -nrm
        x, y = mid + nrm * .55
        if not _valid(x, y, lane, hs, fences, .3): continue
        ang = math.degrees(math.atan2(d[1], d[0]))
        U = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
        V = np.array([-U[1], U[0]])
        corners = [np.array([x, y]) + U * su * .62 + V * sv * .36 for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if any((not clip.contains(Point(*q))) or hs.buffer(.15).contains(Point(*q)) or lane.contains(Point(*q)) for q in corners):
            continue                                              # the whole stack must fit in the open
        zz = ground(x, y)
        m.box("wood", (x, y, zz + .16), (1.15, .62, .32), ang, r.choice(WOODP))
        if r.random() < .6:
            m.box("wood", (x, y, zz + .46), (1.0, .55, .28), ang + r.uniform(-4, 4), r.choice(WOODP))


# ---------------------------------------------------------------- entry points

def build(cell, m, lod):
    if lod: return                                                  # far away: the yard reads as lawn anyway
    r = rng(cell, "details")
    sf = surfaces(cell)
    bx = sbox(*D.cells[cell]["bounds"])
    near = bx.buffer(30)
    lane = unary_union([R.line(rd).buffer(rd["width"] / 2 - .1, cap_style=2) for rd in R.drivable()
                        if not rd["tunnel"] and not rd["bridge"] and R.line(rd).intersects(near)] or [Point(1e7, 1e7)])
    hs = unary_union([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    fences = _fence_lines(cell)
    houses = [b for b in D.in_cell("buildings", cell) if arch_of(b) == "house"]
    paths = _front_paths(m, cell, lane, hs, fences, sf, r)
    _back_paths(m, cell, houses, lane, hs, sf, r)
    _orchard_paths(m, cell, lane, hs, sf, r)
    _gardens(m, cell, lane, hs, fences, sf, paths, r)
    _clotheslines(m, cell, houses, lane, hs, fences, sf, r)
    _wood_piles(m, cell, lane, hs, fences, r)


def place(cell):
    """A picnic table and a bench in the orchard, bins where the houses meet."""
    r = rng(cell, "place")
    sf = surfaces(cell)
    near = sbox(*D.cells[cell]["bounds"]).buffer(30)
    lane = unary_union([R.line(rd).buffer(rd["width"] / 2 - .1, cap_style=2) for rd in R.drivable()
                        if not rd["tunnel"] and not rd["bridge"] and R.line(rd).intersects(near)] or [Point(1e7, 1e7)])
    blds = [b.poly() for b in D.buildings if b.poly().intersects(near)]

    def z(x, y):
        for cls, dz in (("pavement", .13), ("path_paved", .13), ("grass", .06), ("yard", .06)):
            g = sf.get(cls)
            if g is not None and not g.is_empty and g.contains(Point(x, y)): return ground(x, y) + dz
        return ground(x, y) + .06

    def free(x, y, gap=.6):
        """Off the carriageway and clear of every wall."""
        pt = Point(x, y)
        if lane.contains(pt): return False
        return all(not q.buffer(gap).contains(pt) for q in blds)

    for x, y, rot in ((-4326, 551, 20), (-4300, 556, 100)):
        if not free(x, y): continue
        yield "furniture/picnic_table", x, y, z(x, y), rot, 1.0
        bx, by = x + 2.2, y + .6
        if free(bx, by):
            yield "furniture/bench", bx, by, z(bx, by), rot + 90, 1.0
    for x, y in ((-4290, 462), (-4352, 560), (-4247, 415)):
        spot = next(((x + dx, y + dy) for dx, dy in ((0, 0), (2, 0), (-2, 0), (0, 2), (0, -2),
                                                     (2.5, 2.5), (-2.5, -2.5), (2.5, -2.5), (-2.5, 2.5))
                     if free(x + dx, y + dy)), None)
        if spot is None: continue
        yield "furniture/bin_steel", spot[0], spot[1], z(*spot), r.uniform(0, 360), 1.0