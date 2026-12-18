"""c52_03: Druzhba 1 bl.20-23 courtyards + the shop row on Shesti aviopolk.
Worn gravel paths along the entrance sides of the slabs, spurs to the playground,
benches and waste containers by the staircases, clothes lines between the trees,
a transformer cabinet near the staircases. Nothing in the traffic lanes."""
import math
import numpy as np
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as RO


def _facade(cell):
    """For every 6-floor slab with staircases: the line of its entrances, shifted 8 m
    out (over the service road) into the courtyard grass. Returns list of dicts."""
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
        nx, ny = dy / L, -dx / L                      # outward normal of the entrance wall
        out.append(dict(id=b["id"], a=pts[0], z=pts[-1], n=(nx, ny), L=L,
                        d=(dx / L, dy / L)))
    return out


def _shift(p, n, o):
    return (p[0] + n[0] * o, p[1] + n[1] * o)


def _path(m, pts, w=1.7, color="#d3cbba"):
    z = lambda xs, ys: ground(xs, ys) + 0.17
    m.ribbon("gravel", pts, w, z, color)


def _clip(pts, box):
    """longest piece of the polyline that stays inside the box"""
    g = shapely.LineString(pts).intersection(box)
    parts = [l for l in getattr(g, "geoms", [g]) if l.geom_type == "LineString"]
    if not parts:
        return []
    return list(max(parts, key=lambda l: l.length).coords)


def build(cell, m, lod):
    r = rng(cell, "court")
    bx = D.cells[cell]["bounds"]
    box = shapely.box(bx[0] + 2.5, bx[1] + 2.5, bx[2] - 2.5, bx[3] - 2.5)
    fac = _facade(cell)
    paths = []
    for f in fac:
        a, z, n = f["a"], f["z"], f["n"]
        # main worn path down the courtyard, a little wandering
        nseg = max(3, int(f["L"] / 12))
        pts = []
        for i in range(nseg + 1):
            t = i / nseg
            off = 12.0 + r.uniform(-0.8, 0.8)
            p = (a[0] + (z[0] - a[0]) * t + n[0] * off, a[1] + (z[1] - a[1]) * t + n[1] * off)
            pts.append(p)
        pts = _clip(pts, box)
        if len(pts) < 2:
            continue
        _path(m, pts)
        paths.append((f, pts))
        if lod == 0:
            # clothes line between two posts in the grass, further out
            t0 = r.uniform(0.15, 0.4)
            c0 = (a[0] + (z[0] - a[0]) * t0 + n[0] * 15.0, a[1] + (z[1] - a[1]) * t0 + n[1] * 15.0)
            c1 = (c0[0] + f["d"][0] * 9.0, c0[1] + f["d"][1] * 9.0)
            if box.contains(shapely.Point(c0)) and box.contains(shapely.Point(c1)):
                for c in (c0, c1):
                    gz = ground(*c)
                    m.tube("metal_dark", [(c[0], c[1], gz), (c[0], c[1], gz + 2.6)], 0.035, 5)
                gz0, gz1 = ground(*c0), ground(*c1)
                mid = ((c0[0] + c1[0]) / 2, (c0[1] + c1[1]) / 2, (gz0 + gz1) / 2 + 2.45)
                m.tube("metal_dark", [(c0[0], c0[1], gz0 + 2.5), mid, (c1[0], c1[1], gz1 + 2.5)], 0.012, 4)
                m.tube("metal_dark", [(c0[0], c0[1], gz0 + 2.1), (mid[0], mid[1], mid[2] - 0.35), (c1[0], c1[1], gz1 + 2.1)], 0.012, 4)
                # a couple of faded cloths on the line
                for k in (0.3, 0.55):
                    cx = c0[0] + (c1[0] - c0[0]) * k
                    cy = c0[1] + (c1[1] - c0[1]) * k
                    cz = gz0 + (gz1 - gz0) * k + 2.1 - 0.3
                    col = r.choice(["#b9c4cc", "#c9b8a8", "#8fa3b0", "#d0c8b8"])
                    m.quad("fabric", (cx - 0.35, cy, cz), (cx + 0.35, cy, cz), (cx + 0.3, cy + 0.06, cz - 0.8), (cx - 0.3, cy + 0.06, cz - 0.8), col)
    # spur from the courtyard path to the playground
    for a in D.in_cell("areas", cell):
        if a["kind"] != "leisure=playground":
            continue
        poly = shapely.Polygon(a["ring"])
        tgt = poly.buffer(-4).representative_point()
        best, bp = 1e9, None
        for f, pts in paths:
            for p in pts:
                d = math.dist(p, (tgt.x, tgt.y))
                if d < best:
                    best, bp = d, p
        if bp and best < 45:
            _path(m, [bp, (tgt.x, tgt.y)], 1.5, "#d3cbba")
    # worn patches where the path meets the service road (people cut the corner)
    for f, pts in paths:
        if lod == 0 and r.random() < 0.8:
            p = pts[0]
            m.polygon("soil", [(p[0] - 1.2, p[1] - 0.8), (p[0] + 1.6, p[1] - 1.1), (p[0] + 1.8, p[1] + 1.2), (p[0] - 1.0, p[1] + 1.4)], ground(p[0], p[1]) + 0.145)


def place(cell):
    r = rng(cell, "place")
    bx = D.cells[cell]["bounds"]
    box = shapely.box(bx[0] + 2.5, bx[1] + 2.5, bx[2] - 2.5, bx[3] - 2.5)
    for f in _facade(cell):
        a, z, n, d = f["a"], f["z"], f["n"], f["d"]
        # benches along the worn path, facing it
        for t in (0.22, 0.5, 0.78):
            px, py = a[0] + (z[0] - a[0]) * t + n[0] * 13.8, a[1] + (z[1] - a[1]) * t + n[1] * 13.8
            if not box.contains(shapely.Point(px, py)) or RO.in_lane(px, py, 0.3):
                continue
            rot = math.degrees(math.atan2(-n[1], -n[0]))           # +x towards the path
            yield ("furniture/bench_iron" if r.random() < 0.6 else "furniture/bench"), px, py, ground(px, py) + 0.06, rot + r.uniform(-6, 6), 1.0
        # waste containers between the road and the path
        cx, cy = a[0] + (z[0] - a[0]) * 0.12 + n[0] * 6.2, a[1] + (z[1] - a[1]) * 0.12 + n[1] * 6.2
        if box.contains(shapely.Point(cx, cy)) and not RO.in_lane(cx, cy, 0.4):
            ang = math.degrees(math.atan2(d[1], d[0]))
            for i in range(2):
                yield "furniture/container", cx + d[0] * i * 1.7, cy + d[1] * i * 1.7, ground(cx, cy) + 0.06, ang + r.uniform(-4, 4), 1.0
        # transformer cabinet near a staircase
        bx2, by2 = a[0] + (z[0] - a[0]) * 0.9 + n[0] * 5.5, a[1] + (z[1] - a[1]) * 0.9 + n[1] * 5.5
        if box.contains(shapely.Point(bx2, by2)) and not RO.in_lane(bx2, by2, 0.4):
            yield "furniture/cabinet", bx2, by2, ground(bx2, by2) + 0.06, math.degrees(math.atan2(-n[1], -n[0])), 1.2