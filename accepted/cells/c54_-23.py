"""c54_-23 ring-road edge of Progledets: gravel shoulders on the service spurs, worn paths,
low fences and clotheslines at the Прогледец houses, firewood by the sheds, beehives at the orchard."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

_BASE = (("pavement", .13), ("path_paved", .13), ("path_unpaved", .02),
         ("wood", .06), ("grass", .06), ("yard", .06), ("bare", 0.), ("industrial", 0.))

def _base(x, y, S):
    p = Point(x, y)
    for k, o in _BASE:
        g = S.get(k)
        if g is not None and g.contains(p):
            return o
    return .06

def _strip(m, S, a, b, w, color, mat="soil", lift=.025, rr=None):
    """terrain-following strip, a little uneven so it does not look machined"""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < .6:
        return
    n = max(2, round(L / 2))
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, ny = -uy, ux
    rows = []
    for i in range(n + 1):
        t = i / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        ww = w / 2 * (.82 + .36 * rr.random()) if rr else w / 2
        zl = ground(x + nx * ww, y + ny * ww) + _base(x, y, S) + lift
        zr = ground(x - nx * ww, y - ny * ww) + _base(x, y, S) + lift
        rows.append(((x - nx * ww, y - ny * ww, zr), (x + nx * ww, y + ny * ww, zl)))
    for i in range(n):
        r0, l0 = rows[i]; r1, l1 = rows[i + 1]
        m.quad(mat, r0, r1, l1, l0, color)

def _hedge(m, a, b, rr):
    L = math.dist(a, b)
    if L < .8:
        return
    n = max(1, round(L / 1.1))
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        x0, y0 = a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0
        x1, y1 = a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1
        h = .7 + .35 * rr.random()
        m.box("hedge", ((x0 + x1) / 2, (y0 + y1) / 2, ground((x0 + x1) / 2, (y0 + y1) / 2) + h / 2),
              (math.dist((x0, y0), (x1, y1)) + .15, .5 + .12 * rr.random(), h), rot=ang,
              color=["#5f6b4a", "#66714f", "#57654a"][i % 3], bottom=False)

def _wire(m, a, b, rr):
    L = math.dist(a, b)
    if L < .8:
        return
    n = max(1, round(L / 2.4))
    for i in range(n + 1):
        t = i / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        m.box("wood", (x, y, ground(x, y) + .55), (.08, .08, 1.1), color="#7c7263", bottom=False)
    za, zb = ground(a[0], a[1]), ground(b[0], b[1])
    for h in (.45, .8, 1.05):
        m.tube("metal_dark", [(a[0], a[1], za + h), (b[0], b[1], zb + h)], .012, 4, color="#6e6a64")

def _line(m, S, a, b, rr, lane):
    """clothesline with a few hanging cloths; only over grass / yard, out of the lane"""
    for t in (0, .5, 1):
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        if lane.buffer(.35).contains(Point(x, y)) or _base(x, y, S) not in (.06,):
            return
    za, zb = ground(a[0], a[1]), ground(b[0], b[1])
    m.box("wood", (a[0], a[1], za + .8), (.07, .07, 1.6), color="#8a7d68", bottom=False)
    m.box("wood", (b[0], b[1], zb + .8), (.07, .07, 1.6), color="#8a7d68", bottom=False)
    m.tube("metal_dark", [(a[0], a[1], za + 1.55), (b[0], b[1], zb + 1.55)], .008, 4, color="#7a766e")
    L = math.dist(a, b)
    n = max(2, int(L / 1.2))
    cols = ["#c9c2b2", "#a9b2ba", "#b3a091", "#8f9aa5", "#c4b28e", "#b5bfc0"]
    for i in range(n):
        if rr.random() < .45:
            continue
        t = (i + .5) / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        h = .55 + .3 * rr.random()
        m.box("fabric", (x, y, ground(x, y) + 1.5 - h / 2), (.12, .55, h),
              rot=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) + rr.uniform(-14, 14),
              color=cols[i % len(cols)], bottom=False)

def _wood_pile(m, x, y, rr):
    ang = rr.uniform(0, 180)
    for k, (w, d, h) in enumerate(((1.2, .55, .38), (1.1, .5, .34), (.7, .45, .3))):
        m.box("wood", (x, y, ground(x, y) + h / 2 + k * .34), (w, d, h), rot=ang + k * 9,
              color=["#7b6248", "#8a7050", "#6d573f"][k], bottom=False)

def _hive(m, x, y, col):
    z = ground(x, y)
    m.box("wood", (x, y, z + .09), (.62, .62, .18), color="#6d573f")
    m.box("pvc", (x, y, z + .46), (.5, .5, .56), color=col)
    m.box("wood", (x, y, z + .79), (.55, .55, .1), color="#8a7050")

def build(cell, m, lod):
    S = surfaces(cell)
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                              and R.line(r).intersects(near)] or [Point(1e7, 1e7)])
    shapely.prepare(lane)
    bps = [b.poly() for b in D.buildings if b.poly().intersects(near)]
    rw = {}
    for r in D.in_cell("roads", cell):
        rw[r["tags"].get("name")] = r["width"]

    def stop(x, y):
        p = Point(x, y)
        if not (bx[0] - 1.5 < x < bx[2] + 1.5 and bx[1] - 1.5 < y < bx[3] + 1.5):
            return True
        return lane.contains(p) or any(b.buffer(.15).contains(p) for b in bps)

    rr = rng(cell, "shoulder23")
    # gravel shoulders along the service spurs between the ring road and the sheds
    for a, b, w in (((9075.5, -6074.8), (9073.7, -6060), 5.5), ((9095.9, -6075.7), (9094.6, -6047.4), 5.5),
                    ((9095.1, -6057), (9084.5, -6048.6), 4.5)):
        _strip(m, S, a, b, w, "#a9a396", "gravel", .02, rr)
    _strip(m, S, (9100, -6046), (9116, -6046), 4.0, "#a9a396", "gravel", .02, rr)

    for b in D.in_cell("buildings", cell):
        rr = rng(b["id"], "yard23")
        ring = b["ring"]
        if (b.get("levels") or 1) <= 2 and rr.random() < .5:
            x = b["centre"][0] + rr.uniform(-6, 6)
            y = b["centre"][1] - (b["box"][1] / 2 + 2.5)
            if bx[0] + 1 < x < bx[2] - 1 and bx[1] + 1 < y < bx[3] - 1 and _base(x, y, S) in (.06,) \
               and not lane.buffer(.6).contains(Point(x, y)) and not any(bp.buffer(1.2).contains(Point(x, y)) for bp in bps):
                _wood_pile(m, x, y, rr)
        for e in b.get("edges") or []:
            if not e.get("road") or (e.get("party") or 0) >= .5 or e["len"] < 3:
                continue
            p0, p1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            nx, ny = e["normal"]
            mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
            pts = [(mx + nx * .3, my + ny * .3)]
            x, y = pts[0]
            for i in range(14):
                x += nx * 1.6; y += ny * 1.6
                if stop(x, y):
                    break
                pts.append((x, y))
            for i in range(len(pts) - 1):
                _strip(m, S, pts[i], pts[i + 1], 1.1 + .5 * rr.random(), "#b4a68c", "soil", rr=rr)
            if lod:
                continue
            rd = e.get("road_dist") or 99
            half = (rw.get(e["road"]) or 6) / 2
            if rd - half < 3.6:
                continue
            u = rr.random()
            if u > .78:
                continue
            off = min(rd - half - 1.0, 2.0)
            if off < 1.0:
                continue
            if not any(bp.buffer(.3).contains(Point(mx - nx * .5, my - ny * .5)) for bp in bps):
                continue                                    # the normal does not look at the house
            L = e["len"]
            n = max(1, round(L / (1.2 if u < .45 else 2.4)))
            nodes = []
            for i in range(n + 1):
                t = i / n
                x = p0[0] + (p1[0] - p0[0]) * t + nx * off
                y = p0[1] + (p1[1] - p0[1]) * t + ny * off
                if not (bx[0] + 1.8 < x < bx[2] - 1.8 and bx[1] + 1.8 < y < bx[3] - 1.8) or lane.buffer(.35).contains(Point(x, y)) or any(bp.buffer(.2).contains(Point(x, y)) for bp in bps) or abs(t * L - L / 2) < 1.2:
                    nodes.append(None)
                else:
                    nodes.append((x, y))
            for i in range(n):
                a, b2 = nodes[i], nodes[i + 1]
                if not a or not b2:
                    continue
                if u < .45:
                    _hedge(m, a, b2, rr)
                else:
                    _wire(m, a, b2, rr)
            a2 = (mx + nx * (off - .9), my + ny * (off - .9))
            b2 = (a2[0] - ny * 3.6, a2[1] + nx * 3.6)
            if (bx[0] + 2 < a2[0] < bx[2] - 2 and bx[0] + 2 < b2[0] < bx[2] - 2
                    and bx[1] + 2 < a2[1] < bx[3] - 2 and bx[1] + 2 < b2[1] < bx[3] - 2
                    and rng(b["id"], "line23").random() < .35):
                _line(m, S, a2, b2, rng(b["id"], "cloth23"), lane)

    # firewood by the big shed, beehives at the orchard edge
    _wood_pile(m, 9104, -6047, rng("9104", "fw23"))
    _wood_pile(m, 9106.5, -6048.5, rng("9106", "fw23"))
    for x, y, col in ((9118, -6129, "#d8d4c8"), (9120.5, -6129.6, "#cfc8b8"),
                      (9122, -6130, "#d5cfc0"), (9124, -6131, "#c9c2b2")):
        _hive(m, x, y, col)

def place(cell):
    yield "furniture/container_green", 9098, -6052, ground(9098, -6052) + .02, 15, 1
    yield "vehicles/vaz", 9090, -6036, ground(9090, -6036), 95, 1