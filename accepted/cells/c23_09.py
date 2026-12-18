"""Courtyards of cell c23_09 (Lozenets centre: Розова долина / Липа / Крум Попов / Стоян Заимов).

The blocks leave big bare yards between them. What lives there, from the data and from how
Sofia courtyards look: worn desire-line paths across the dry grass, benches under the trees
that are already planted, clothes lines between two house walls, kitchen gardens edged with
tyres and low wire, a sandbox and a picnic table by the old houses. Nothing goes into a
traffic lane; every height comes from ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

DZ = {"carriageway": 0.0, "parking": 0.0, "markings": .015, "tram_bed": 0.0, "pavement": .13,
      "path_paved": .13, "cycleway": .13, "steps": .13, "path_unpaved": .02, "grass": .06,
      "yard": .06, "wood": .06, "playground": .06, "flowerbed": .06, "water": -.6}
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]
CLOTH = ["#cfc9bc", "#9fb0ba", "#c9b896", "#8a8f92", "#b0644a"]
PATH_M = ["soil", "soil", "paving_slab"]                      # worn earth, now and then a slab repair


def _cls(S, x, y):
    for k, g in S.items():
        if g.covers(Point(x, y)): return k
    return None


def _z(S, x, y):
    return ground(x, y) + DZ.get(_cls(S, x, y), .06)


def _free(S, x, y):
    """Open ground: not a lane, not inside a building, not on a path."""
    return (not R.in_lane(x, y, .3)) and _cls(S, x, y) in ("yard", "grass")


def _yards(S, cell, min_area=250):
    cb = cell_box(cell)
    out = []
    for g in shapely.get_parts(S.get("yard", [])):
        g = g.intersection(cb)
        if g.area >= min_area: out.append(g)
    return out


def _path(m, g, r, axis, width):
    """One worn desire line across a yard, following its long axis, with a slight bend."""
    c = g.representative_point()
    d = np.array([1.0, 0.0]) if axis == 0 else np.array([0.0, 1.0])
    line = LineString([(c.x - d[0] * 300, c.y - d[1] * 300), (c.x + d[0] * 300, c.y + d[1] * 300)]).intersection(g)
    if line.is_empty: return
    parts = list(getattr(line, "geoms", [line]))
    part = max(parts, key=lambda p: p.length)
    if part.length < 8: return
    a, b = part.interpolate(1.0), part.interpolate(part.length - 1.0)
    mid = part.interpolate(part.length / 2)
    n = np.array([-(b.y - a.y), b.x - a.x]); n /= (np.hypot(*n) or 1)
    mid = Point(mid.x + n[0] * r.uniform(-1.2, 1.2), mid.y + n[1] * r.uniform(-1.2, 1.2))
    m.ribbon(r.choice(PATH_M), [(a.x, a.y), (mid.x, mid.y), (b.x, b.y)], width,
             lambda xs, ys: ground(xs, ys) + .08)


def _clothesline(m, S, p, rot, r):
    """Two steel posts and a sagging line with a few faded cloths."""
    c, s = math.cos(rot), math.sin(rot)
    L = 7.0
    p0 = (p[0] - c * L / 2, p[1] - s * L / 2)
    p1 = (p[0] + c * L / 2, p[1] + s * L / 2)
    if not (_free(S, *p0) and _free(S, *p1)): return
    z0 = ground(*p0)
    for q in (p0, p1):
        m.tube("metal", [(q[0], q[1], z0 - .1), (q[0], q[1], z0 + 2.3)], .035, 6)
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, z0 + 2.12)
    m.tube("metal_dark", [(p0[0], p0[1], z0 + 2.28), mid, (p1[0], p1[1], z0 + 2.28)], .006, 4, caps=False)
    for k in range(3):
        u = -.3 + k * .3
        x = p[0] + c * L * u; y = p[1] + s * L * u
        w = .8
        a = (x - s * w / 2, y + c * w / 2, z0 + 2.1); b = (x + s * w / 2, y - c * w / 2, z0 + 2.1)
        m.quad("fabric", (a[0], a[1], a[2]), (b[0], b[1], b[2]), (b[0], b[1], b[2] - .95), (a[0], a[1], a[2] - .95), r.choice(CLOTH))


def _garden(m, S, p, rot, r):
    """Kitchen garden: soil bed, low wire fence on posts, one old tyre by the gate."""
    c, s = math.cos(rot), math.sin(rot)
    W, L = 4.0, 6.0
    cor = []
    for u, v in ((-W / 2, -L / 2), (W / 2, -L / 2), (W / 2, L / 2), (-W / 2, L / 2)):
        cor.append((p[0] + c * u - s * v, p[1] + s * u + c * v))
    if not all(_free(S, x, y) for x, y in cor): return
    bed = shapely.geometry.Polygon(cor)
    m.drape("soil", bed, .07, 2)
    z0 = ground(*p)
    for i in range(4):
        a, b = cor[i], cor[(i + 1) % 4]
        n = max(2, int(math.dist(a, b) / 1.7))
        for k in range(n):
            t = k / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            m.tube("metal_dark", [(x, y, z0 - .05), (x, y, z0 + 1.0)], .022, 5)
        for h in (.45, .85):
            m.tube("metal_dark", [(a[0], a[1], z0 + h), (b[0], b[1], z0 + h)], .008, 4, caps=False)
    t = r.uniform(0, 1)
    x, y = cor[0][0] + (cor[1][0] - cor[0][0]) * t, cor[0][1] + (cor[1][1] - cor[0][1]) * t
    ring = [(x + .38 * math.cos(a), y + .38 * math.sin(a), z0 + .1) for a in np.linspace(0, 2 * math.pi, 11)]
    m.tube("rubber", ring, .11, 6, caps=False)


def _sandbox(m, S, p, r):
    """Sandbox: four wooden boards on the ground, sand a little below the top edge."""
    x, y = p
    W = 2.4
    if not all(_free(S, x + a, y + b) for a, b in ((-W / 2, -W / 2), (W / 2, -W / 2), (W / 2, W / 2), (-W / 2, W / 2))): return
    z = ground(x, y) + .06
    for u, v, sx, sy in ((0, -W / 2, W + .1, .08), (0, W / 2, W + .1, .08), (-W / 2, 0, .08, W + .1), (W / 2, 0, .08, W + .1)):
        m.box("wood", (x + u, y + v, z + .17), (sx, sy, .34), color="#8a6a48")
    m.drape("sand", shapely.geometry.box(x - W / 2, y - W / 2, x + W / 2, y + W / 2), .3, 2, "#dfe3e2")


def _clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
        m.tri("plastic", [(x - ca, y - sa, z), (x + ca, y + sa, z), (x + ca, y + sa, z + h),
                          (x - ca, y - sa, z), (x + ca, y + sa, z + h), (x - ca, y - sa, z + h)], None, color)


def build(cell, m, lod):
    S = surfaces(cell)
    r = rng(cell, "yards")
    for g in _yards(S, cell):
        _path(m, g, r, 0 if (g.bounds[2] - g.bounds[0]) >= (g.bounds[3] - g.bounds[1]) else 1, r.uniform(1.2, 1.7))
        if lod == 0 and g.area > 700:
            _path(m, g, r, 1 - (0 if (g.bounds[2] - g.bounds[0]) >= (g.bounds[3] - g.bounds[1]) else 1), r.uniform(1.0, 1.4))
    if lod: return
    # --- life between the blocks: gardens, lines, sandbox, by the old houses
    houses = [b for b in D.in_cell("buildings", cell) if (b.get("levels") or 9) <= 3 and b.get("kind") in ("apartments", "house", "detached", "semidetached_house", "yes")]
    yards = _yards(S, cell, 60)
    for k, b in enumerate(houses[:7]):
        cx, cy = b.poly().centroid.x, b.poly().centroid.y
        near = [g for g in yards if g.distance(Point(cx, cy)) < 40]
        if not near: continue
        g = min(near, key=lambda g: g.distance(Point(cx, cy)))
        gc = g.representative_point()
        u = np.array([gc.x - cx, gc.y - cy]); u /= (np.hypot(*u) or 1)
        p = None
        for dist in (9, 12, 15, 18, 22, 26):
            q = (cx + u[0] * dist, cy + u[1] * dist)
            if g.covers(Point(*q)) and not R.in_lane(*q) and _cls(S, *q) in ("yard", "grass"):
                p = q; break
        if p is None: continue
        e = b.main_edge(); rot = math.atan2(e["normal"][1], e["normal"][0]) + math.pi / 2
        kind = k % 4
        if kind == 0: _garden(m, S, p, rot + .3, r)
        elif kind == 1: _clothesline(m, S, p, rot, r)
        elif kind == 2: _sandbox(m, S, p, r)
        else: _clothesline(m, S, p, rot, r); _garden(m, S, (p[0] + 4.5 * u[0], p[1] + 4.5 * u[1]), rot, r)


def _bench_spots(cell, S):
    """Benches under trees that stand in or beside a courtyard."""
    r = rng(cell, "benches")
    yards = _yards(S, cell, 60)
    out = []
    for t in [p for p in D.points.get("tree", []) if p["cell"] == cell]:
        x, y = t["x"], t["y"]
        near = [g for g in yards if g.distance(Point(x, y)) < 10]
        if not near: continue
        g = min(near, key=lambda g: g.distance(Point(x, y)))
        gc = g.representative_point()
        v = np.array([gc.x - x, gc.y - y]); v /= (np.hypot(*v) or 1)
        bx, by = x + v[0] * 2.2, y + v[1] * 2.2
        if not g.covers(Point(bx, by)) or R.in_lane(bx, by, .3): continue
        if any(math.dist((bx, by), o[:2]) < 8 for o in out): continue
        if r.random() < .35: continue
        out.append((bx, by, math.degrees(math.atan2(y - by, x - bx)) + 180))
        if len(out) >= 5: break
    return out


def place(cell):
    S = surfaces(cell)
    for x, y, rot in _bench_spots(cell, S):
        name = rng(x, y, "seat").choice(["furniture/bench", "furniture/bench_iron", "furniture/bench_iron_flat", "furniture/bench_flat"])
        yield name, x, y, _z(S, x, y), rot, .92 + .16 * rng(x, y, "sc").random()
    houses = [b for b in D.in_cell("buildings", cell) if (b.get("levels") or 9) <= 3 and b.get("kind") in ("apartments", "house", "detached", "semidetached_house", "yes")]
    for b in houses[2:4]:
        cx, cy = b.poly().centroid.x, b.poly().centroid.y
        gc = min([g for g in _yards(S, cell, 60) if g.distance(Point(cx, cy)) < 40], key=lambda g: g.distance(Point(cx, cy)), default=None)
        if gc is None: continue
        p = gc.representative_point()
        if R.in_lane(p.x, p.y, .5) or _cls(S, p.x, p.y) not in ("yard", "grass"): continue
        yield "furniture/picnic_table", p.x, p.y, _z(S, p.x, p.y), rng(p.x, p.y, "rot").uniform(0, 180), 1.0