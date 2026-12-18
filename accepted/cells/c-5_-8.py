"""c-5_-8 — Boyana NW villas along Саша Попов / Секвоя / Беловодски път: worn dirt
footpaths from every front door to its road, paved aprons at the two shops."""
import math
import numpy as np
from shapely.geometry import LineString, Point, box
from ks import D, Mesh, ground, rng, cell_box

PATH_W, PATH_DZ = 1.2, 0.10       # worn dirt: above grass (0.06), under the 0.2 lane check
APRON_DZ = 0.12                   # paved shop apron
STUB_LEN = 8.0
SHOPS = ("w1202373946", "w1331894291")
BOX = (0, 0, 0, 0)                # cell box + 2 m, set in build()


def _edge_mid(b, e):
    r = b["ring"]; p, q = r[e["i"]], r[(e["i"] + 1) % len(r)]
    return ((p[0] + q[0]) / 2.0, (p[1] + q[1]) / 2.0)


def _ribbon(m, mat, p0, p1, width, dz, bow=0.0):
    """worn strip p0..p1, resampled ~3.5 m, draped on the terrain; quads that would
    cross the cell box (+2 m) are dropped, so nothing ever pokes out"""
    x0, y0 = p0; x1, y1 = p1
    vx, vy = x1 - x0, y1 - y0; L = math.hypot(vx, vy) or 1.0
    nx, ny = -vy / L, vx / L
    n = max(2, int(round(L / 3.5)))
    rp = [(x0 + vx * i / n + nx * (bow * math.sin(math.pi * i / n)),
           y0 + vy * i / n + ny * (bow * math.sin(math.pi * i / n))) for i in range(n + 1)]
    t = Mesh()
    t.ribbon(mat, rp, width, lambda xs, ys: ground(xs, ys) + dz)
    for q, uv, col in t._q.get(mat, []):
        P = np.asarray(q)
        if ((P[:, 0] >= BOX[0]) & (P[:, 0] <= BOX[2]) & (P[:, 1] >= BOX[1]) & (P[:, 1] <= BOX[3])).all():
            m.quad(mat, q[0], q[1], q[2], q[3], col, uv)


def _footpaths(m, cell):
    bx = cell_box(cell).buffer(2.0)
    roads = [(LineString([p[:2] for p in r["pts"]]), r["width"]) for r in D.roads
             if not r.get("tunnel") and not r.get("bridge") and r.get("kind") != "steps"]
    walls = [LineString([p[:2] for p in l["pts"]]) for l in D.lines
             if l["cell"] == cell and (l.get("kind") or "").startswith("barrier=")]
    hoods = [(b["id"], b.poly().buffer(-0.3)) for b in D.in_cell("buildings", cell)]
    for b in D.in_cell("buildings", cell):
        e = b.main_edge()
        if e["party"] > 0.5 or e["len"] < 5.0: continue
        x, y = _edge_mid(b, e)
        if not bx.contains(Point(x, y)): continue
        best = None
        for L, w in roads:
            d = L.distance(Point(x, y))
            if best is None or d < best[0]: best = (d, L, w)
        d, L, w = best
        if d < 55.0:
            ex, ey = L.interpolate(L.project(Point(x, y))).coords[0]
            vx, vy = ex - x, ey - y; ln = math.hypot(vx, vy) or 1.0
            end = (ex - vx / ln * (w / 2 + 0.4), ey - vy / ln * (w / 2 + 0.4))
            ln = math.hypot(end[0] - x, end[1] - y)
            if ln > 18.0: end = (x + (end[0] - x) * 18.0 / ln, y + (end[1] - y) * 18.0 / ln)
        else:
            nx, ny = e["normal"]
            end = (x + nx * STUB_LEN, y + ny * STUB_LEN)
        seg = LineString([(x, y), end]).intersection(bx)
        if seg.is_empty or seg.length < 2.5: continue
        if seg.geom_type != "LineString":
            seg = max(seg.geoms, key=lambda g: g.length)
            if seg.length < 2.5: continue
        stop = seg.length
        obs = [g for i, g in hoods if i != b["id"]] + walls
        for g in obs:
            it = seg.intersection(g)
            if it.is_empty: continue
            if it.geom_type == "Point": t = seg.project(it)
            else:
                geoms = it.geoms if it.geom_type.startswith("Multi") else [it]
                t = min(seg.project(Point(c)) for q in geoms for c in q.coords)
            if t < stop and t > 1.0 and t < seg.length - 2.0: stop = t - 0.6
        if stop < 2.5: continue
        p1 = seg.interpolate(stop).coords[0]
        _ribbon(m, "soil", (x, y), p1, PATH_W, PATH_DZ, bow=0.5)


def _shop_aprons(m, cell):
    for b in D.in_cell("buildings", cell):
        if b["id"] not in SHOPS: continue
        e = b.main_edge()
        r = b["ring"]; p, q = r[e["i"]], r[(e["i"] + 1) % len(r)]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        nx, ny = e["normal"]
        ux, uy = (q[0] - p[0]) / e["len"], (q[1] - p[1]) / e["len"]
        half = min(e["len"], 16.0) / 2
        a = (mid[0] - ux * half + nx * 1.5, mid[1] - uy * half + ny * 1.5)
        c = (mid[0] + ux * half + nx * 1.5, mid[1] + uy * half + ny * 1.5)
        _ribbon(m, "paving", a, c, 3.0, APRON_DZ)


def build(cell, m, lod):
    global BOX
    bb = cell_box(cell).bounds
    BOX = (bb[0] - 2, bb[1] - 2, bb[2] + 2, bb[3] + 2)
    _footpaths(m, cell)
    _shop_aprons(m, cell)


def place(cell):
    # bench and bin in front of the corner shop on Саша Попов
    for b in D.in_cell("buildings", cell):
        if b["id"] != "w1202373946": continue
        e = b.main_edge(); x, y = _edge_mid(b, e); nx, ny = e["normal"]
        bx_, by_ = x + nx * 4.0 + ny * 3.0, y + ny * 4.0 - nx * 3.0
        rot = math.degrees(math.atan2(ny, nx))
        yield "furniture/bench_iron", bx_, by_, float(ground(bx_, by_)), rot, 1.0
        qx, qy = x + nx * 2.4 - ny * 3.2, y + ny * 2.4 + nx * 3.2
        yield "furniture/bin_steel", qx, qy, float(ground(qx, qy)), 0.0, 1.0
