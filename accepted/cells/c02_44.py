"""Cell c02_44: the villa-and-garage district south of Акад. Дмитрий Лихачов.

What a real Obelya quarter has that the map data does not carry:
  - worn dirt paths from every house and the garage clusters to the lane
    (soil / gravel, draped on the terrain, never across a carriageway);
  - low plank fences along the yard edge that faces the three named streets,
    with a gap where the drive crosses (the district has no mapped fences);
  - a clothes line or two in the back yards;
  - waste containers by the garage clusters and a bench at each bus stop.
Everything is keyed off rng(b.id, topic): the same every run.
"""
import math
import shapely
from shapely.geometry import Polygon, LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks.data import cell_at
from ks import roads as R

NAMED = ("Акад. Дмитрий Лихачов", "Михаил Герджиков", "11-та")     # the streets people walk
NOHOUSE = ("garage", "garages", "shed", "industrial", "roof", "carport", "construction", "garage_slots")


def _roads(cell, pad=80.):
    """ drivable roads that touch the cell (plus a margin), as (LineString, half width, name)."""
    bx0, by0, bx1, by1 = cell_box(cell).bounds
    q = shapely.box(bx0 - pad, by0 - pad, bx1 + pad, by1 + pad)
    out = []
    for r in D.roads:
        pts = [(p[0], p[1]) for p in r["pts"]]
        if not any(q.contains(Point(x, y)) for x, y in pts): continue
        out.append((LineString(pts), r.get("width", 6.) / 2., r.get("tags", {}).get("name")))
    return out


def _houses(cell):
    for b in D.in_cell("buildings", cell):
        if b.get("kind") in NOHOUSE: continue
        yield b


def _path_polys(cell, roads, S, cb):
    """Worn paths: one wavy dirt trail per house from the yard edge to the lane."""
    out = []
    keep = shapely.union_all([S[k] for k in ("yard", "grass", "bare", "industrial") if k in S and not S[k].is_empty])
    stop = shapely.union_all([S[k] for k in ("carriageway", "pavement", "path_paved", "building", "water", "steps") if k in S and not S[k].is_empty])
    for b in _houses(cell):
        ring = shapely.Polygon(b["ring"])
        r = rng(b["id"], "path")
        near, d = None, 1e9
        for line, hw, nm in roads:
            dd = ring.distance(line)
            if dd < d: near, d = (line, hw, nm), dd
        if near is None or d > 55. or d < 3.: continue
        line, hw, nm = near
        # the wall edge that faces the road
        pts = list(b["ring"]); best, bs, bn = None, 1e9, None
        for e in b["edges"]:
            i = e["i"]; p, q2 = pts[i], pts[(i + 1) % len(pts)]
            mid = ((p[0] + q2[0]) / 2, (p[1] + q2[1]) / 2)
            dd = line.distance(Point(mid))
            if dd < bs: best, bs, bn = e, dd, mid
        if best is None or best["len"] < 1.5: continue
        nx, ny = best["normal"]
        start = (bn[0] + nx * .4, bn[1] + ny * .4)
        tp = line.interpolate(line.project(Point(start)))
        ux, uy = start[0] - tp.x, start[1] - tp.y
        L = math.hypot(ux, uy) or 1.
        end = (tp.x + ux / L * (hw + .9), tp.y + uy / L * (hw + .9))
        # two gentle bends so the trail is not a ruler line
        dx, dy = end[0] - start[0], end[1] - start[1]
        L2 = math.hypot(dx, dy) or 1.
        px, py = -dy / L2, dx / L2
        mids = [(start[0] + dx * f + px * r.uniform(-1.6, 1.6), start[1] + dy * f + py * r.uniform(-1.6, 1.6)) for f in (.38, .72)]
        poly = LineString([start, *mids, end]).buffer(r.uniform(.55, .85), join_style=1).intersection(keep).difference(stop).intersection(cb)
        if poly.is_empty or poly.area < 4.: continue
        out.append(poly)
    return out


def _fences(cell, roads, S, cb, paths):
    """Low plank fences along the yard edge facing a named street, with a gap where a drive
    crosses (the district has no mapped fences; Obelya gardens are walled in by them)."""
    named = [(l, hw) for l, hw, nm in roads if nm in NAMED]
    if not named: return []
    quads = []
    posts = {}
    for b in _houses(cell):
        r = rng(b["id"], "fence")
        if r.random() > .6: continue
        ring = shapely.Polygon(b["ring"])
        line = min(named, key=lambda t: ring.distance(t[0]))[0]
        if ring.distance(line) > 34.: continue
        H = r.uniform(.95, 1.25)
        col = r.choice(("#8a7a62", "#9c8f78", "#b9b2a2", "#7d7264", "#c9c2b0"))   # weathered wood, painted white
        for comp in getattr(S.get("yard"), "geoms", []):
            if not comp.intersects(ring.buffer(.8)): continue
            co = list(comp.exterior.coords)
            for a, c in zip(co[:-1], co[1:]):
                L = math.hypot(c[0] - a[0], c[1] - a[1])
                if not 1.5 < L < 10.: continue
                mid = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
                dm = line.distance(Point(mid))
                if not 3. < dm < 26.: continue
                tp = line.interpolate(line.project(Point(mid)))
                ox, oy = (c[1] - a[1]) / L, -(c[0] - a[0]) / L          # outward normal of a CW ring
                if ox * (tp.x - mid[0]) + oy * (tp.y - mid[1]) < .25 * dm: continue
                n = max(1, round(L / 2.2))
                for k in range(n):
                    f0, f1 = k / n, (k + 1) / n
                    p0 = (a[0] + (c[0] - a[0]) * f0, a[1] + (c[1] - a[1]) * f0)
                    p1 = (a[0] + (c[0] - a[0]) * f1, a[1] + (c[1] - a[1]) * f1)
                    m0 = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
                    if not cb.contains(Point(m0)): continue
                    if any(p.buffer(1.4).covers(Point(m0)) for p in paths) or R.in_lane(*m0, .3): continue
                    if R.blocks_lane(m0[0], m0[1], math.degrees(math.atan2(c[1] - a[1], c[0] - a[0])), L / (2 * n), .5): continue
                    z0, z1 = ground(*p0), ground(*p1)
                    quads.append((p0[0], p0[1], z0, p1[0], p1[1], z1, H, col))
                    posts.setdefault((round(a[0], 1), round(a[1], 1)), (a[0], a[1], col, H))
                posts.setdefault((round(c[0], 1), round(c[1], 1)), (c[0], c[1], col, H))
    return quads, list(posts.values())


def _clothes(m, cell, roads, U):
    """A line between two poles in a back yard: the district's daily sight."""
    for b in _houses(cell):
        r = rng(b["id"], "cloth")
        if r.random() > .3: continue
        near = min(roads, key=lambda t: shapely.Polygon(b["ring"]).distance(t[0]))
        pts = list(b["ring"])
        best, bd = None, -1.
        for e in b["edges"]:                                              # the edge furthest from the street
            if e["len"] < 4. or e.get("party", 0) > .2: continue          # never across a neighbour
            i = e["i"]; p, q2 = pts[i], pts[(i + 1) % len(pts)]
            mid = ((p[0] + q2[0]) / 2, (p[1] + q2[1]) / 2)
            d = near[0].distance(Point(mid))
            if d > bd: best, bd = (p, q2, mid, e), d
        if best is None: continue
        p, q2, mid, e = best
        L = math.dist(p, q2); ux, uy = (q2[0] - p[0]) / L, (q2[1] - p[1]) / L
        h = 3.1
        ends = [(mid[0] + ux * s * h, mid[1] + uy * s * h) for s in (-1, 1)]
        if any(R.in_lane(x, y, .3) or U.covers(Point(x, y)) for x, y in ends): continue
        tops = []
        for x, y in ends:
            z = ground(x, y)
            m.tube("wood", [(x, y, z), (x, y, z + 2.05)], .045, sides=5, color="#7a6046")
            tops.append((x, y, z + 1.95))
        line = [tuple(tops[0][i] + (tops[1][i] - tops[0][i]) * f - (0 if i < 2 else .22 * math.sin(math.pi * f)) for i in range(3)) for f in (0, .25, .5, .75, 1.)]
        m.tube("metal_dark", line, .012, sides=4, color="#c9c6bd")


def build(cell, m, lod):
    if lod: return                                        # near view only: the far view keeps the map surfaces
    cb = cell_box(cell)
    S = surfaces(cell)
    roads = _roads(cell)
    bx0, by0, bx1, by1 = cb.bounds
    U = shapely.union_all([b.poly() for b in D.buildings if shapely.box(bx0 - 30, by0 - 30, bx1 + 30, by1 + 30).intersects(b.poly())])
    paths = _path_polys(cell, roads, S, cb)
    for p in paths:
        m.drape("soil" if rng(round(p.centroid.x), round(p.centroid.y), "pmat").random() < .72 else "gravel", p, .07, 4.)
    quads, posts = _fences(cell, roads, S, cb, paths)
    for x0, y0, z0, x1, y1, z1, H, col in quads:            # a plank fence reads from both sides
        m.quad("wood", (x0, y0, z0), (x1, y1, z1), (x1, y1, z1 + H), (x0, y0, z0 + H), color=col)
        m.quad("wood", (x1, y1, z1), (x0, y0, z0), (x0, y0, z0 + H), (x1, y1, z1 + H), color=col)
    for x, y, col, H in posts:
        m.box("wood", (x, y, ground(x, y) + H / 2 - .06), (.13, .13, H), color=col)
    _clothes(m, cell, roads, U)


def place(cell):
    """Containers beside the garage clusters, a bench at each bus stop."""
    roads = _roads(cell)
    bx0, by0, bx1, by1 = cell_box(cell).bounds
    U = shapely.union_all([b.poly() for b in D.buildings if shapely.box(bx0 - 30, by0 - 30, bx1 + 30, by1 + 30).intersects(b.poly())])
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("garages", "garage") or b.get("area", 0) < 40.: continue
        r = rng(b["id"], "bin")
        if r.random() > .55: continue
        ring = shapely.Polygon(b["ring"]); c = ring.centroid
        near = min(roads, key=lambda t: ring.distance(t[0]))
        tp = near[0].interpolate(near[0].project(c))
        ux, uy = tp.x - c.x, tp.y - c.y
        L = math.hypot(ux, uy) or 1.
        x, y = c.x + ux / L * max(2.5, L - near[1] - 2.2), c.y + uy / L * max(2.5, L - near[1] - 2.2)
        if U.covers(Point(x, y)) or R.in_lane(x, y, .5): continue
        yield ("furniture/container_green" if r.random() < .3 else "furniture/container"), x, y, ground(x, y), \
            math.degrees(math.atan2(uy, ux)) + r.uniform(-6, 6), 1.0
    for p in D.points.get("bus_stop", []):
        if cell_at(p["x"], p["y"]) != cell: continue
        near = min(roads, key=lambda t: t[0].distance(Point(p["x"], p["y"])))
        line = near[0]; t = line.project(Point(p["x"], p["y"]))
        for s in (3.2, -3.2, 6.4, -6.4):
            x, y = line.interpolate(min(line.length, max(0., t + s))).coords[0]
            q = R.push_out(x, y, .8)
            if q is None or U.covers(Point(*q)) or R.in_lane(*q, .3): continue
            x, y = q
            tp = line.interpolate(line.project(Point(x, y)))
            yield "furniture/bench_iron", x, y, ground(x, y) + .06, math.degrees(math.atan2(tp.y - y, tp.x - x)), 1.0
            break