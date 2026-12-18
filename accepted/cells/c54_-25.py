"""c54_-25 warehouse edge of the ring road: gravel aprons in front of the halls, corrugated
yard fence, substation hut, pipe/brick stacks, clothesline at the two houses, worn path to the track."""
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

def _line(m, S, a, b, rr, lane):
    """clothesline with a few hanging cloths; only over grass / yard, out of the lane"""
    for t in (0, .5, 1):
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        if lane.contains(Point(x, y)) or _base(x, y, S) not in (.06,):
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

def _sheet_fence(m, a, b, gap, rr):
    """corrugated metal yard fence: posts + sheets, one gap for the gate"""
    L = math.dist(a, b)
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    n = max(1, round(L / 2.4))
    for i in range(n):
        t = (i + .5) / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        if gap[0] < y < gap[1]:
            continue
        h = 1.5 + .1 * rr.random()
        m.box("metal", (x, y, ground(x, y) + h / 2), (2.32, .05, h), rot=ang,
              color=["#9aa0a0", "#8d9494", "#a09a8e"][i % 3], bottom=False)
    for i in range(n + 1):
        t = i / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        if gap[0] - .2 < y < gap[1] + .2:
            continue
        m.box("metal_dark", (x, y, ground(x, y) + .8), (.09, .09, 1.6), color="#6b675f", bottom=False)

def build(cell, m, lod):
    S = surfaces(cell)
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                              and R.line(r).intersects(near)] or [Point(1e7, 1e7)])
    shapely.prepare(lane)
    bps = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]

    def stop(x, y):
        p = Point(x, y)
        return lane.contains(p) or any(b.buffer(.15).contains(p) for b in bps)

    rr = rng(cell, "yard25")
    # gravel aprons in front of the halls
    for a, b, w in (((9119, -6495), (9163, -6495), 6.0), ((9130, -6547), (9158, -6547), 5.0),
                    ((9028, -6541), (9062, -6541), 5.0), ((9058, -6597), (9072, -6597), 4.0)):
        _strip(m, S, a, b, w, "#a9a396", "gravel", .02, rr)
    # worn paths: the two houses and the small warehouse to the track
    for a, b in (((9046, -6591), (9045, -6580)), ((9045, -6580), (9047, -6560)),
                 ((9065, -6583), (9065, -6565))):
        pts = [a]
        x, y = a
        L = math.dist(a, b); n = max(2, round(L / 2))
        for i in range(1, n + 1):
            x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
            if stop(x, y):
                break
            pts.append((x, y))
        for i in range(len(pts) - 1):
            _strip(m, S, pts[i], pts[i + 1], 1.2 + .4 * rr.random(), "#b4a68c", "soil", rr=rr)
    if lod:
        return
    # corrugated fence closing the yard on the west, gate gap at the houses
    _sheet_fence(m, (9112, -6480), (9112, -6546), (-6516.5, -6513), rr)
    # substation hut on a gravel pad, with a small warning sign
    x, y = 9155, -6566
    z = ground(x, y)
    _strip(m, S, (x - 1.6, y), (x + 1.6, y), 3.0, "#a9a396", "gravel", .02, rr)
    m.box("concrete", (x, y, z + 1.1), (2.4, 1.8, 2.2), color="#b8b4a8", bottom=False)
    m.box("concrete", (x, y, z + 2.28), (2.6, 2.0, .16), color="#9b978c", bottom=False)
    m.box("sign", (x - 1.5, y, z + .9), (.06, .5, .4), color="#e8e4da", bottom=False)
    m.box("metal_dark", (x - 1.5, y, z + .5), (.06, .06, 1.0), color="#6b675f", bottom=False)
    # pipe and brick stacks by the small warehouse
    x, y = 9075.5, -6587
    zt = ground(x, y) + .28
    for k in range(3):
        m.tube("concrete", [(x - 1 + k * .66, y - 1, zt), (x - 1 + k * .66, y + 1, zt)], .28, 8, color="#a8a294")
    m.box("brick", (x + 1.6, y, ground(x + 1.6, y) + .35), (1.1, .8, .7), rot=8, color="#9e755c", bottom=False)
    # clothesline and firewood at the two houses
    _line(m, S, (9050, -6594), (9053.5, -6595.5), rng("9050", "cloth25"), lane)
    _wood_pile(m, 9053, -6593, rng("9053", "fw25"))
    _wood_pile(m, 9049.5, -6597.5, rng("9049", "fw25"))

def place(cell):
    yield "furniture/container", 9150, -6550, ground(9150, -6550) + .02, 5, 1
    yield "vehicles/vaz", 9153.5, -6553.5, ground(9153.5, -6553.5), 115, 1
    yield "vehicles/ducato", 9135, -6500, ground(9135, -6500), 90, 1
    yield "vehicles/compact", 9046, -6588, ground(9046, -6588), 65, 1