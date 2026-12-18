"""c53_03: bl.24 courtyard, the playground + car park by China Mall, bus stop street.
Worn paths from the staircases over to the playground and the parking, benches,
waste containers, a bike rack by the supermarket. Nothing in the traffic lanes."""
import math
import numpy as np
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as RO


def _facade(cell):
    out = []
    for b in D.buildings:
        if b["cell"] != cell or b.get("kind") != "apartments" or (b.get("levels") or 0) < 6:
            continue
        ents = b.get("entrances") or []
        if not ents:
            continue
        ring = b["ring"]
        pts = []
        for e in sorted(ents, key=lambda e: e["at"]):
            i = e["edge"]; p = ring[i]; q = ring[(i + 1) % len(ring)]
            L = math.dist(p, q)
            if L < 1:
                continue
            t = min(max(e["at"] / L, 0), 1)
            pts.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        if len(pts) < 2:
            continue
        dx, dy = pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]
        L = math.hypot(dx, dy)
        out.append(dict(id=b["id"], a=pts[0], z=pts[-1], n=(dy / L, -dx / L), L=L, d=(dx / L, dy / L)))
    return out


def _clip(pts, box):
    g = shapely.LineString(pts).intersection(box)
    parts = [l for l in getattr(g, "geoms", [g]) if l.geom_type == "LineString"]
    if not parts:
        return []
    return list(max(parts, key=lambda l: l.length).coords)


def _path(m, pts, w=1.7, color="#d3cbba"):
    z = lambda xs, ys: ground(xs, ys) + 0.17
    m.ribbon("gravel", pts, w, z, color)


def build(cell, m, lod):
    r = rng(cell, "court")
    bx = D.cells[cell]["bounds"]
    box = shapely.box(bx[0] + 2.5, bx[1] + 2.5, bx[2] - 2.5, bx[3] - 2.5)
    paths = []
    for f in _facade(cell):
        a, z, n = f["a"], f["z"], f["n"]
        nseg = max(3, int(f["L"] / 12))
        pts = []
        for i in range(nseg + 1):
            t = i / nseg
            off = 12.0 + r.uniform(-0.8, 0.8)
            pts.append((a[0] + (z[0] - a[0]) * t + n[0] * off, a[1] + (z[1] - a[1]) * t + n[1] * off))
        pts = _clip(pts, box)
        if len(pts) < 2:
            continue
        _path(m, pts)
        paths.append((f, pts))
    # the playground and the car park next to it: a path between them and to the block
    park = play = None
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=playground":
            play = shapely.Polygon(a["ring"])
        elif a["kind"] == "amenity=parking":
            park = shapely.Polygon(a["ring"])
    if play:
        tgt = play.buffer(-4).representative_point()
        best, bp = 1e9, None
        for f, pts in paths:
            for p in pts:
                d = math.dist(p, (tgt.x, tgt.y))
                if d < best:
                    best, bp = d, p
        if bp and best < 60:
            _path(m, _clip([bp, (tgt.x, tgt.y)], box), 1.5)
        if park:
            pc = park.buffer(-3).representative_point()
            edge = play.exterior.interpolate(play.exterior.project(shapely.Point(pc)))
            _path(m, _clip([(edge.x, edge.y), (pc.x, pc.y)], box), 1.5)
        if lod == 0:
            # flower bed ring in the middle of the playground
            c = play.centroid
            ring = [(c.x + 2.2 * math.cos(t), c.y + 2.2 * math.sin(t)) for t in [i * math.pi / 6 for i in range(12)]]
            m.polygon("soil", ring, ground(c.x, c.y) + 0.16)
            m.prism("kerb", ring, ground(c.x, c.y) + 0.02, ground(c.x, c.y) + 0.3, top=False)
    # worn patch at the head of each path
    for f, pts in paths:
        if lod == 0:
            p = pts[0]
            m.polygon("soil", [(p[0] - 1.2, p[1] - 0.8), (p[0] + 1.6, p[1] - 1.1), (p[0] + 1.8, p[1] + 1.2), (p[0] - 1.0, p[1] + 1.4)], ground(p[0], p[1]) + 0.145)


def place(cell):
    r = rng(cell, "place")
    bx = D.cells[cell]["bounds"]
    box = shapely.box(bx[0] + 2.5, bx[1] + 2.5, bx[2] - 2.5, bx[3] - 2.5)
    for f in _facade(cell):
        a, z, n, d = f["a"], f["z"], f["n"], f["d"]
        for t in (0.25, 0.6):
            px, py = a[0] + (z[0] - a[0]) * t + n[0] * 14.0, a[1] + (z[1] - a[1]) * t + n[1] * 14.0
            if not box.contains(shapely.Point(px, py)) or RO.in_lane(px, py, 0.3):
                continue
            rot = math.degrees(math.atan2(-n[1], -n[0]))
            yield ("furniture/bench_iron" if r.random() < 0.6 else "furniture/bench"), px, py, ground(px, py) + 0.06, rot + r.uniform(-6, 6), 1.0
        cx, cy = a[0] + (z[0] - a[0]) * 0.1 + n[0] * 6.2, a[1] + (z[1] - a[1]) * 0.1 + n[1] * 6.2
        if box.contains(shapely.Point(cx, cy)) and not RO.in_lane(cx, cy, 0.4):
            ang = math.degrees(math.atan2(d[1], d[0]))
            for i in range(2):
                yield "furniture/container", cx + d[0] * i * 1.7, cy + d[1] * i * 1.7, ground(cx, cy) + 0.06, ang + r.uniform(-4, 4), 1.0
    # benches at the playground and a bike rack by the supermarket
    for a in D.in_cell("areas", cell):
        if a["kind"] != "leisure=playground":
            continue
        play = shapely.Polygon(a["ring"])
        for t in (0.2, 0.7):
            p = play.exterior.interpolate(play.exterior.length * t)
            c = play.centroid
            q = (p.x + (c.x - p.x) * 0.12, p.y + (c.y - p.y) * 0.12)
            if box.contains(shapely.Point(q)) and not RO.in_lane(q[0], q[1], 0.3):
                rot = math.degrees(math.atan2(c.y - q[1], c.x - q[0]))
                yield "furniture/bench_iron", q[0], q[1], ground(q[0], q[1]) + 0.06, rot, 1.0
    mall = D.by_id.get("w16300124")
    if mall:
        e = mall.poly().exterior
        p = e.interpolate(e.length * 0.35)
        c = mall.poly().centroid
        q = (p.x + (p.x - c.x) * 0.08, p.y + (p.y - c.y) * 0.08)
        if box.contains(shapely.Point(q)) and not RO.in_lane(q[0], q[1], 0.4):
            yield "furniture/bike_rack", q[0], q[1], ground(q[0], q[1]) + 0.13, math.degrees(math.atan2(c.y - q[1], c.x - q[0])) + 90, 1.0