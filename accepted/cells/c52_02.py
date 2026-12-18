"""c52_02: Druzhba 1 bl.16-18 courtyards, the shop row on Ivan Arabadjiyata,
and the yard of DG 36 "Peperuda": worn paths, benches, containers, a sand box
with a timber edge and a path from the pavement gate to the kindergarten door."""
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
        if lod == 0 and r.random() < 0.8:
            p = pts[0]
            m.polygon("soil", [(p[0] - 1.2, p[1] - 0.8), (p[0] + 1.6, p[1] - 1.1), (p[0] + 1.8, p[1] + 1.2), (p[0] - 1.0, p[1] + 1.4)], ground(p[0], p[1]) + 0.145)
    # ---- kindergarten yard: sand box, path from the gate to the door, benches
    yard = None
    for a in D.in_cell("areas", cell):
        if a["kind"] == "amenity=kindergarten":
            yard = shapely.Polygon(a["ring"])
    kid = D.by_id.get("w167327008")
    if yard and kid:
        kp = kid.poly()
        free = (yard.buffer(-12) - kp.buffer(6)).intersection(box)
        if not free.is_empty:
            # sand box: a free spot at least 15 m from the building
            sb = free if free.geom_type == "Polygon" else max(free.geoms, key=lambda g: g.area)
            c = sb.representative_point()
            if lod == 0 and c.distance(kp) > 9:
                a0, b0 = 4.2, 3.0
                ring = [(c.x - a0 / 2, c.y - b0 / 2), (c.x + a0 / 2, c.y - b0 / 2), (c.x + a0 / 2, c.y + b0 / 2), (c.x - a0 / 2, c.y + b0 / 2)]
                gz = ground(c.x, c.y)
                m.polygon("sand", ring, gz + 0.15, color="#d8c9a3")
                m.prism("wood", ring, gz, gz + 0.30, holes=[[(c.x - a0 / 2 + .12, c.y - b0 / 2 + .12), (c.x + a0 / 2 - .12, c.y - b0 / 2 + .12), (c.x + a0 / 2 - .12, c.y + b0 / 2 - .12), (c.x - a0 / 2 + .12, c.y + b0 / 2 - .12)]], top=False, color="#8a6f52")
            # path from the pavement on the north-east side to the kindergarten door side
            gate = None
            for rr in D.in_cell("roads", cell):
                if rr["kind"] == "footway":
                    g = shapely.LineString(rr["pts"])
                    if g.intersects(yard):
                        q = g.intersection(yard)
                        q = q if q.geom_type == "LineString" else max(q.geoms, key=lambda l: l.length)
                        gate = q.interpolate(0.5, normalized=True)
                        break
            if gate is None:
                gate = yard.exterior.interpolate(0.25)
            door = kp.exterior.interpolate(kp.exterior.project(gate))
            _path(m, _clip([(gate.x, gate.y), (door.x, door.y)], box), 1.6)
            if lod == 0:
                for t in (0.35, 0.7):
                    p = shapely.LineString([(gate.x, gate.y), (door.x, door.y)]).interpolate(t)
                    m.polygon("soil", [(p.x - 1.0, p.y - 0.7), (p.x + 1.2, p.y - 0.9), (p.x + 1.4, p.y + 0.9), (p.x - 0.9, p.y + 1.1)], ground(p.x, p.y) + 0.145)


def place(cell):
    r = rng(cell, "place")
    bx = D.cells[cell]["bounds"]
    box = shapely.box(bx[0] + 2.5, bx[1] + 2.5, bx[2] - 2.5, bx[3] - 2.5)
    for f in _facade(cell):
        a, z, n, d = f["a"], f["z"], f["n"], f["d"]
        for t in (0.22, 0.5, 0.78):
            px, py = a[0] + (z[0] - a[0]) * t + n[0] * 13.8, a[1] + (z[1] - a[1]) * t + n[1] * 13.8
            if not box.contains(shapely.Point(px, py)) or RO.in_lane(px, py, 0.3):
                continue
            rot = math.degrees(math.atan2(-n[1], -n[0]))
            yield ("furniture/bench_iron" if r.random() < 0.6 else "furniture/bench"), px, py, ground(px, py) + 0.06, rot + r.uniform(-6, 6), 1.0
        cx, cy = a[0] + (z[0] - a[0]) * 0.12 + n[0] * 6.2, a[1] + (z[1] - a[1]) * 0.12 + n[1] * 6.2
        if box.contains(shapely.Point(cx, cy)) and not RO.in_lane(cx, cy, 0.4):
            ang = math.degrees(math.atan2(d[1], d[0]))
            for i in range(2):
                yield "furniture/container", cx + d[0] * i * 1.7, cy + d[1] * i * 1.7, ground(cx, cy) + 0.06, ang + r.uniform(-4, 4), 1.0
        bx2, by2 = a[0] + (z[0] - a[0]) * 0.9 + n[0] * 5.5, a[1] + (z[1] - a[1]) * 0.9 + n[1] * 5.5
        if box.contains(shapely.Point(bx2, by2)) and not RO.in_lane(bx2, by2, 0.4):
            yield "furniture/cabinet", bx2, by2, ground(bx2, by2) + 0.06, math.degrees(math.atan2(-n[1], -n[0])), 1.2
    # two benches in the kindergarten yard
    for a in D.in_cell("areas", cell):
        if a["kind"] != "amenity=kindergarten":
            continue
        yard = shapely.Polygon(a["ring"])
        kid = D.by_id.get("w167327008")
        free = (yard.buffer(-10) - (kid.poly() if kid else shapely.Point(1e7, 1e7)).buffer(8)).intersection(box)
        if free.is_empty:
            continue
        for g in getattr(free, "geoms", [free]):
            c = g.representative_point()
            if RO.in_lane(c.x, c.y, 0.3):
                continue
            yield "furniture/bench", c.x, c.y, ground(c.x, c.y) + 0.06, rng(c.x, c.y, "kb").uniform(0, 360), 1.0
            break
        # a small play group by the sand box: slide and swings
        kp = kid.poly() if kid else None
        free2 = (yard.buffer(-12) - kp.buffer(6)).intersection(box) if kp else shapely.GeometryCollection()
        if not free2.is_empty:
            sb = free2 if free2.geom_type == "Polygon" else max(free2.geoms, key=lambda g: g.area)
            c2 = sb.representative_point()
            if c2.distance(kp) > 9:
                r2 = rng(cell, "kidplay")
                for name, dx, dy in (("slide", -3.6, 1.6), ("swing", 3.4, -1.2)):
                    px, py = c2.x + dx, c2.y + dy
                    if box.contains(shapely.Point(px, py)) and not RO.in_lane(px, py, 0.6) and not kp.buffer(2).contains(shapely.Point(px, py)):
                        yield "furniture/" + name, px, py, ground(px, py) + 0.06, r2.uniform(0, 360), 1.0