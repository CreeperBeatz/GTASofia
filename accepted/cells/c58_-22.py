"""c58_-22 Gorublyane south: place details for the Khan Asparuh / Lazar Plachkov / Krayrechna houses.

The map data has no fences, no yard paths and almost no street furniture (3 lamp poles, no benches,
no bins). Real houses here stand behind their own frontage fence: sheet-metal (faded green, blue,
rust), concrete posts with wire, or a low plaster wall. Each fenced house gets:
  - a front fence parallel to its road-facing edge, 2.0..5.0 m off the wall, gate at the middle,
  - a gravel path gate -> front door and gate -> pavement,
  - 1-3 fruit trees / shrubs in the setback (never inside a building, a lane or outside the cell).
The school on Krayrechna gets a paved forecourt with benches, a bin, a bike rack;
the two parking areas get bins and kerb bollards; Khan Asparuh gets 4 more lamp poles
(the data has none east of the Alen Mak junction).

Every fence and path sample is validated: inside the cell box, out of traffic lanes,
out of other buildings. Standalone file: helpers are copied here, not imported from other cells.
"""
import math
import numpy as np
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, cell_box
from ks.classify import arch
from ks.roads import in_lane

RES = ("house", "brick", "modern", "panel")
SHEET = ["#6e7d6a", "#6e7a84", "#8a5f43", "#96938a", "#5f6a6e", "#7d8274"]   # faded sheet metal
WALLC = ["#cfc8b8", "#d8d2c0", "#c4bda9", "#c8b6a4"]                          # low plaster wall
WOOD = "#8a7a5e"
_polys = {}


def _box(cell):
    return cell_box(cell).buffer(-1.2)


def _pl(cell):
    if cell not in _polys:
        _polys[cell] = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    return _polys[cell]


def _ok(cell, x, y, pad=.25):
    """True where a fence/post/path point may stand."""
    if not _box(cell).contains(Point(x, y)): return False
    if in_lane(x, y, margin=.35): return False
    return not any(p.buffer(pad).contains(Point(x, y)) for p in _pl(cell))


def _unit(v):
    v = np.asarray(v, float); n = np.hypot(*v); return v / n if n > 1e-9 else v


def _tint(c, k):
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{max(0, min(255, round(x * (1 + k)))):02x}" for x in v)


def _fence(m, p, q, r, lod, cell):
    """Fence line p->q (2D). Returns the gate midpoint or None if the line was refused."""
    d = _unit(np.subtract(q, p)); L = float(np.hypot(*(np.subtract(q, p))))
    n = np.array([d[1], -d[0]])
    # refuse lines that run through a building, a lane or out of the cell
    bad = 0; tot = 0
    for i in range(9):
        x, y = p[0] + d[0] * L * i / 8, p[1] + d[1] * L * i / 8
        tot += 1
        if not _ok(cell, x, y, .15): bad += 1
    if bad > tot * .34: return None
    style = r.choice(["sheet", "sheet", "posts", "wall"])
    h, bay = (1.35, 2.5) if style == "posts" else (1.05, 2.6) if style == "wall" else (1.72, 2.5)
    col = r.choice(SHEET) if style == "sheet" else (r.choice(WALLC) if style == "wall" else None)
    gap = 3.0 if style == "wall" else 2.6
    g0, g1 = (L - gap) / 2, (L + gap) / 2
    nseg = max(1, int(round(L / bay)))
    us = sorted(set([round(i * L / nseg, 3) for i in range(nseg + 1)] + [round(g0, 3), round(g1, 3)]))
    def pt(u):
        x, y = p[0] + d[0] * u, p[1] + d[1] * u
        return x, y, ground(x, y)
    for i in range(len(us) - 1):
        u0, u1 = us[i], us[i + 1]
        if g0 - 1e-6 <= u0 and u1 <= g1 + 1e-6: continue          # the gate opening
        x0, y0, z0 = pt(u0); x1, y1, z1 = pt(u1)
        zz = max(z0, z1)
        if style == "posts":
            if lod < 1:
                m.quad("metal_dark", (x0, y0, z0 + .70), (x1, y1, z1 + .70), (x1, y1, z1 + .76), (x0, y0, z0 + .76))
                m.quad("metal_dark", (x0, y0, z0 + 1.10), (x1, y1, z1 + 1.10), (x1, y1, z1 + 1.16), (x0, y0, z0 + 1.16))
        elif style == "wall":
            m.quad("plaster_rough", (x0, y0, z0 - .05), (x1, y1, z1 - .05), (x1, y1, zz + h), (x0, y0, zz + h), color=col)
            m.quad("plaster_rough", (x1, y1, z0 - .05), (x0, y0, z1 - .05), (x0, y0, zz + h), (x1, y1, zz + h), color=_tint(col, -.06))
            m.quad("concrete", (x0 + n[0] * .14, y0 + n[1] * .14, zz + h), (x1 + n[0] * .14, y1 + n[1] * .14, zz + h),
                   (x1 - n[0] * .14, y1 - n[1] * .14, zz + h), (x0 - n[0] * .14, y0 - n[1] * .14, zz + h))
        else:
            c = col if r.random() < .7 else _tint(col, r.uniform(-.08, .06))
            m.quad("roof_metal", (x0, y0, z0 - .05), (x1, y1, z1 - .05), (x1, y1, zz + h), (x0, y0, zz + h), color=c)
            m.quad("roof_metal", (x1, y1, z0 - .05), (x0, y0, z1 - .05), (x0, y0, zz + h), (x1, y1, zz + h), color=_tint(c, -.1))
            if lod < 1:
                m.quad("roof_metal", (x0, y0, zz + h), (x1, y1, zz + h), (x1 - n[0] * .05, y1 - n[1] * .05, zz + h), (x0 - n[0] * .05, y0 - n[1] * .05, zz + h), color=_tint(col, -.15))
    if lod < 1:
        for u in us:
            x, y, z = pt(u)
            m.box("wood", (x, y, z + .88), (.09, .09, 1.86), rot=math.degrees(math.atan2(d[1], d[0])),
                  color=WOOD if style != "sheet" else _tint(col, -.2))
        for u in (g0, g1):
            x, y, z = pt(u)
            m.box("metal_dark", (x, y, z + .95), (.1, .1, 2.0), rot=math.degrees(math.atan2(d[1], d[0])))
        if style == "sheet":
            x0, y0, z0 = pt(g0 + .06); x1, y1, z1 = pt(g1 - .06)
            zz = max(z0, z1)
            m.quad("roof_metal", (x0, y0, z0), (x1, y1, z1), (x1, y1, zz + h - .12), (x0, y0, zz + h - .12), color=_tint(col, .1))
    return p + d * ((g0 + g1) / 2), d, n


def _path(m, a, b, width, mat, cell, lod=0):
    """Worn strip a->b on the terrain; skipped where a sample is not valid ground."""
    d = _unit(np.subtract(b, a)); L = float(np.hypot(*(np.subtract(b, a))))
    if L < .5: return
    n = np.array([-d[1], d[0]]) * width / 2
    steps = max(2, int(L / 1.6)) if lod < 1 else 1
    pts = []
    for i in range(steps + 1):
        t = i / steps
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        pts.append((x, y, _ok(cell, x, y, 0.0)))
    prev = None
    for i, (x, y, good) in enumerate(pts):
        z = ground(x, y) + .03
        cur = ((x + n[0], y + n[1], z), (x - n[0], y - n[1], z))
        if prev and good and pts[i - 1][2]:
            m.quad(mat, prev[0], cur[0], cur[1], prev[1])
        prev = cur


def _houses(cell):
    """Residential buildings with a road-facing free edge far enough from the road to fence."""
    out = []
    for b in sorted(D.in_cell("buildings", cell), key=lambda b: b["id"]):
        try:
            a = arch(b)
        except Exception:
            continue
        if a not in RES: continue
        cands = [e for e in b["edges"] if e.get("road") and e.get("road_dist", 99) >= 5.5 and e.get("party", 0) < .5]
        if not cands: continue
        e = min(cands, key=lambda e: e["road_dist"])
        i = e["i"]; p = np.array(b["ring"][i], float); q = np.array(b["ring"][(i + 1) % len(b["ring"])], float)
        if float(np.hypot(*(q - p))) < 4.5: continue
        out.append((b, p, q, e["road_dist"]))
    return out


def _fence_geom(b, p, q, road_dist, cell):
    """Fence line offsets: try the comfortable setback, fall back to a tight one."""
    d = _unit(q - p); n = np.array([d[1], -d[0]])
    L = float(np.hypot(*(q - p)))
    for off in (min(5.0, max(2.0, (road_dist - 4.5) * .5)), 2.0):
        a = p + d * (L * .10) + n * off; c = p + d * (L * .90) + n * off
        bad = sum(0 if _ok(cell, *(a + (c - a) * i / 6)[:2], .1) else 1 for i in range(7))
        if bad == 0:
            return a, c, d, n, off
    return None


def build(cell, m, lod):
    for b, p, q, rd in _houses(cell):
        r = rng(b["id"], "fence")
        got = _fence_geom(b, p, q, rd, cell)
        if not got: continue
        a, c, d, n, off = got
        gate = _fence(m, a, c, r, lod, cell)
        if gate is None: continue
        g, fd, fn = gate
        proj = p + fd * float(np.dot(np.subtract(g, p), fd))
        _path(m, g, tuple(proj + n * .3), 1.3, "gravel" if r.random() < .6 else "soil", cell, lod)
        to_road = rd - off - 1.2
        if to_road > 1.5:
            _path(m, g, (g[0] + fn[0] * to_road, g[1] + fn[1] * to_road), 1.6, "gravel", cell, lod)
    _school(cell, m, lod)


def _school(cell, m, lod):
    """Paved forecourt at the Krayrechna school entrance (w436635058)."""
    b = D.by_id.get("w436635058")
    if not b: return
    p = np.array(b["ring"][3], float); q = np.array(b["ring"][2], float)   # road-facing edge
    d = _unit(q - p); n = np.array([d[1], -d[0]])
    a1, a2 = p + n * .25, p + n * 2.1
    b1, b2 = q - d * 1.0 + n * .25, q - d * 1.0 + n * 2.1
    def Q(A, B, C, E):
        m.quad("paving_slab", (A[0], A[1], ground(*A) + .13), (B[0], B[1], ground(*B) + .13),
               (C[0], C[1], ground(*C) + .13), (E[0], E[1], ground(*E) + .13))
    if lod < 1:
        steps = 8
        for i in range(steps):
            t0, t1 = i / steps, (i + 1) / steps
            Q(a1 + (b1 - a1) * t0, a1 + (b1 - a1) * t1, a2 + (b2 - a2) * t1, a2 + (b2 - a2) * t0)
    else:
        Q(a1, a2, b2, b1)


LAMPS = [(9855.9, -5830.6), (9832.0, -5824.2), (9904.1, -5843.3), (9929.1, -5849.9)]
BENCH = (9919.2, -5895.2); BIN = (9919.6, -5895.3); RACK = (9918.6, -5897.6)
BOLLARDS = [(9842.9, -5802.2), (9834.4, -5801.4)]
PARKBIN = [(9845.2, -5803.4)]


def place(cell):
    r = rng(cell, "place")
    for b, p, q, rd in _houses(cell):
        got = _fence_geom(b, p, q, rd, cell)
        if not got: continue
        a, c, d, n, off = got
        L = float(np.hypot(*(c - a)))
        for _ in range(r.randint(1, 3)):
            for _try in range(8):
                u = r.uniform(.15, .85) * L; o = r.uniform(.9, max(1.0, off - .6))
                x, y = a[0] + d[0] * u + n[0] * o, a[1] + d[1] * u + n[1] * o
                if not _ok(cell, x, y, 2.0) or rd - o < 3.0: continue
                name = "trees/fruit" if r.random() < .55 else "trees/shrub"
                h = r.uniform(3.6, 5.2) if name.endswith("fruit") else r.uniform(1.5, 2.6)
                nom = 5.5 if name.endswith("fruit") else 2.0
                yield name, round(x, 2), round(y, 2), round(float(ground(x, y)) + .06, 2), round(r.uniform(0, 360), 1), round(h / nom, 3)
                break
    for x, y in LAMPS:
        yield "lights/lamp_steel", x, y, round(float(ground(x, y)) + .06, 2), 0.0, 1.0
    yield "furniture/bench", BENCH[0], BENCH[1], round(float(ground(*BENCH)) + .13, 2), 180.0, 1.0
    yield "furniture/bin_steel", BIN[0], BIN[1], round(float(ground(*BIN)) + .13, 2), 0.0, 1.0
    yield "furniture/bike_rack", RACK[0], RACK[1], round(float(ground(*RACK)) + .13, 2), 115.0, 1.0
    for x, y in BOLLARDS:
        yield "furniture/bollard", x, y, round(float(ground(x, y)) + .06, 2), 0.0, 1.0
    for x, y in PARKBIN:
        yield "furniture/bin_steel", x, y, round(float(ground(x, y)) + .06, 2), 0.0, 1.0