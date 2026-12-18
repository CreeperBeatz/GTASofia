"""c39_09 Geo Milev south: the yards between the blocks.

Worn gravel paths where people actually walk (garage court, between the Hubavka and
Lidice rows, the big court under bl. 253, the footway courts east of bl. 261),
benches under the courtyard trees, clothes lines in the garage court, small fenced
kitchen gardens by the few houses, a sandbox and benches at the playground edge,
and café tables for the two restaurants the data names (Мечките, Трафа).
Nothing invented: no huts, no metro, no stalls that the map does not show.
"""
import math
import functools
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces
from ks.mesh import Mesh
from ks import roads as R

CELL = "c39_09"
X0, Y0, X1, Y1 = 6000, 200, 6200, 400

# ------------------------------------------------------------------ free space
@functools.lru_cache(1)
def _near():
    bx = shapely.box(X0 - 30, Y0 - 30, X1 + 30, Y1 + 30)
    bld = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(bx)])
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(bx)])
    shapely.prepare(bld); shapely.prepare(lane)
    return bld, lane

def _free(x, y, m=.35):
    bld, lane = _near()
    p = Point(x, y)
    return not bld.contains(p.buffer(m).representative_point()) and not lane.contains(p.buffer(m))

def _runs(pts, step=.8):
    """split a polyline into runs of points that stand on free ground"""
    p = LineString(pts)
    n = max(2, int(p.length / step))
    s = np.linspace(0, p.length, n)
    q = [p.interpolate(t).coords[0] for t in s]
    ok = [np.array(_free(x, y, .5)) for x, y in q]
    out, run = [], []
    for (x, y), o in zip(q, ok):
        if o:
            run.append((x, y))
        else:
            if len(run) > 2: out.append(run)
            run = []
    if len(run) > 2: out.append(run)
    return out

@functools.lru_cache(1)
def _surf():
    return surfaces(CELL)

_DZ = [("pavement", .13), ("path_paved", .13), ("steps", .13), ("parking", .0),
       ("carriageway", .0), ("playground", .06), ("grass", .06), ("yard", .06),
       ("path_unpaved", .02), ("bare", .02)]

def _z(x, y):
    for k, dz in _DZ:
        g = _surf().get(k)
        if g is not None and g.contains(Point(x, y)): return ground(x, y) + dz
    return ground(x, y) + .06

# ------------------------------------------------------------------ build
_PATH_C = ["#b9b3a4", "#b1a897", "#c1baab", "#aaa291"]

def _worn(m, run, r):
    """A worn gravel footway: jittered centre line, wobbling half-width and a
    darker second pass beside it, so the edges read trodden, not cut with a ruler."""
    p = LineString(run)
    n = max(3, int(p.length / 1.2))
    pts = [np.array(p.interpolate(t).coords[0]) for t in np.linspace(0, p.length, n)]
    w0 = .55 + .3 * r.random()
    col = _PATH_C[r.randrange(len(_PATH_C))]
    for wfac, off in ((1.0, 0.0), (.5, .15)):
        L, R = [], []
        for i, q in enumerate(pts):
            a, b = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
            d = b - a; dl = math.hypot(*d) or 1
            nx, ny = -d[1] / dl, d[0] / dl
            w = w0 * wfac * (.72 + .55 * r.random()) + off
            L.append(q + np.array([nx, ny]) * w); R.append(q - np.array([nx, ny]) * w)
        ring = [tuple(v) for v in L + R[::-1]]
        if not Polygon(ring).is_valid: ring = shapely.buffer(Polygon(ring), 0).exterior.coords[:]
        c = col if wfac == 1.0 else "#a29a89"
        m.drape("gravel", Polygon(ring), dz=.085 + .02 * r.random(), step=1.5, color=c)

def build(cell, m, lod):
    if lod > 0: return                                    # lod 1: nothing, the props carry the distance
    r = rng(cell, "yard")

    # worn gravel paths ------------------------------------------------------
    paths = [
        # garage court: the paved wedge between the garage row, bl. Hubavka and the house
        [(6023, 262), (6027, 269), (6031, 276), (6036, 283), (6040, 289)],
        # west court: from the Hubavka pavement between the blocks
        [(6038, 262), (6030, 262), (6024, 268), (6020, 278), (6022, 290)],
        # the big court under bl. 253: parking -> bl. 253 entrance -> playground
        [(6062, 336), (6066, 344), (6072, 350), (6082, 352), (6094, 352), (6106, 352)],
        [(6082, 352), (6082, 358), (6084, 364)],
        # court between the surface parking and bl. 253
        [(6120, 340), (6126, 346), (6132, 352), (6140, 356)],
        # east courts along the footway between bl. 261 / 40 / 42
        [(6160, 236), (6166, 246), (6170, 258), (6172, 270)],
        [(6158, 296), (6164, 304), (6170, 312), (6178, 318)],
        # playground approaches from the north pavement
        [(6060, 350), (6062, 356), (6066, 360)],
        [(6120, 350), (6124, 356), (6128, 360)],
        # shop front court at the retail pavilion west of bl. 253
        [(6030, 344), (6036, 348), (6042, 352), (6048, 356)],
    ]
    for pl in paths:
        for run in _runs(pl):
            if len(run) < 3: continue
            _worn(m, run, r)

    # concrete slabs at a few entrances (stepping stones to the paths) -------
    for (x, y, rot) in [(6036, 262, 90), (6062, 336, 0), (6120, 340, 45), (6160, 236, 60)]:
        if not _free(x, y, .6): continue
        a = math.radians(rot)
        for k in range(4):
            cx, cy = x + math.cos(a) * k * 1.1, y + math.sin(a) * k * 1.1
            if not _free(cx, cy, .6): continue
            s = .45
            c, sn = math.cos(a), math.sin(a)
            ring = [(cx + u * c - v * sn, cy + u * sn + v * c) for u, v in ((-s, -.4), (s, -.4), (s, .4), (-s, .4))]
            z = ground(cx, cy) + .10
            m.polygon("paving_slab", ring, z, color="#b7b1a6")

    # clothes lines in the garage court, on the paved wedge east of the garages
    for (a, b) in [((6023, 264), (6028, 270)), ((6026, 272), (6030, 277)), ((6031, 278), (6035, 283))]:
        _clothes(m, a, b, r)

    # small fenced kitchen gardens by the houses ------------------------------
    for (gx0, gy0, gx1, gy1) in [(6033, 263, 6039, 271), (6041, 296, 6050, 301), (6017, 347, 6027, 353)]:
        _garden(m, gx0, gy0, gx1, gy1, r)

    # paved terrace in front of the two restaurants the data names -------------
    for bid in ("w444627714", "w106700349"):
        b = D.by_id.get(bid)
        if not b: continue
        for p in (b.get("pois") or []):
            if "restaurant" not in (p.get("kind") or ""): continue
            ring = b["ring"]; i = p["edge"]
            px, py = ring[i]; qx, qy = ring[(i + 1) % len(ring)]
            L = math.hypot(qx - px, qy - py) or 1
            dx, dy = (qx - px) / L, (qy - py) / L
            nx, ny = dy, -dx                       # outward, as the data normal
            tx, ty = px + dx * p["at"], py + dy * p["at"]
            c = []
            for u, v in ((-3.4, .6), (3.4, .6), (3.4, 4.3), (-3.4, 4.3)):
                c.append((tx + dx * u + nx * v, ty + dy * u + ny * v))
            if any(not _free(x, y, .4) for x, y in c): continue
            m.drape("paving", Polygon(c), dz=.07, step=2, color="#b6b1a6")

    # sandbox + bench at the playground edge ---------------------------------
    _sandbox(m, 6054, 357, r)
    _sandbox(m, 6134, 356, r)

def _clothes(m, a, b, r):
    x1, y1 = a; x2, y2 = b
    for t in np.linspace(0, 1, 9):                    # the whole line, not just the poles
        if not _free(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, .3): return
    z1, z2 = ground(*a), ground(*b)
    hgt = 2.0 + .2 * r.random()
    m.tube("wood", [(x1, y1, z1), (x1, y1, z1 + hgt)], .045, 5, color="#7a6149")
    m.tube("wood", [(x2, y2, z2), (x2, y2, z2 + hgt)], .045, 5, color="#7a6149")
    for h in (hgt - .12, hgt - .5):
        m.tube("metal_dark", [(x1, y1, z1 + h), (x2, y2, z2 + h)], .012, 4)
    # a few bits of washing, muted, hanging square to the line
    ux, uy = (x2 - x1), (y2 - y1)
    ul = math.hypot(ux, uy) or 1
    ux, uy = ux / ul, uy / ul
    for k in range(3 + int(r.random() * 3)):
        t = .15 + .7 * r.random()
        x, y = x1 + ux * ul * t, y1 + uy * ul * t
        z = z1 + (z2 - z1) * t
        wd = .45 + .25 * r.random(); hd = .55 + .2 * r.random()
        col = r.choice(["#d9d5cc", "#a8b4c0", "#c07a6a", "#8fa3b8", "#e0dcd2"])
        ax, ay = x - ux * wd / 2, y - uy * wd / 2
        bx, by = x + ux * wd / 2, y + uy * wd / 2
        m.quad("fabric", (ax, ay, z + hgt - .5), (bx, by, z + hgt - .5), (bx, by, z + hgt - .5 - hd), (ax, ay, z + hgt - .5 - hd), color=col)

def _garden(m, gx0, gy0, gx1, gy1, r):
    cs = [(gx0, gy0), (gx1, gy0), (gx1, gy1), (gx0, gy1)]
    for c in cs:
        if not _free(c[0], c[1], .3): return
    gate = r.randrange(4)
    for i in range(4):
        p, q = cs[i], cs[(i + 1) % 4]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        n = max(2, int(L / 1.8))
        for k in range(n + 1):
            if i == gate and k in (n // 2,): continue
            t = k / n
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            z = ground(x, y)
            m.box("wood", (x, y, z + .45), (.07, .07, .9), rot=r.uniform(0, 90), color="#7a6149", bottom=False)
        if i == gate: continue
        z0, z1 = ground(p[0], p[1]), ground(q[0], q[1])
        for h in (.5, .85):
            m.tube("metal_dark", [(p[0], p[1], z0 + h), (q[0], q[1], z1 + h)], .005, 4)
    # two soil beds
    for k in range(2):
        bx = gx0 + 1 + k * (gx1 - gx0 - 2.6)
        by = (gy0 + gy1) / 2
        if not _free(bx + 1.1, by, .5): continue
        z = ground(bx + 1.1, by)
        m.box("soil", (bx + 1.1, by, z + .1), (2.2, 1.1, .2), color="#6b5a44")

def _sandbox(m, x, y, r):
    if not _free(x, y, 1.2): return
    z = ground(x, y) + .06
    s = 1.1
    m.box("wood", (x, y, z + .16), (2 * s + .2, 2 * s + .2, .32), color="#8a6d4d", bottom=False)
    m.polygon("sand", [(x - s, y - s), (x + s, y - s), (x + s, y + s), (x - s, y + s)], z + .3, color="#d8cfae")

# ------------------------------------------------------------------ place
def place(cell):
    r = rng(cell, "props")
    # benches under the courtyard trees (north court and east courts)
    for (x, y, rot) in [(6098, 368, 180), (6113, 374, 170), (6124, 371, 190),
                        (6168, 271, 90), (6175, 275, 80), (6166, 227, 90),
                        (6070, 356, 0), (6090, 356, 0), (6120, 356, 0)]:
        x += r.uniform(-1, 1); y += r.uniform(-1, 1)
        if not _free(x, y, .6): continue
        nm = "furniture/bench_iron" if r.random() < .5 else "furniture/bench"
        yield nm, x, y, _z(x, y) + .02, rot + r.uniform(-6, 6), 1.0

    # café tables: the two restaurants the data names
    for bid in ("w444627714", "w106700349"):
        b = D.by_id.get(bid)
        if not b: continue
        for p in (b.get("pois") or []):
            if "restaurant" not in (p.get("kind") or ""): continue
            e = b["edges"][p["edge"]]
            ring = b["ring"]; i = p["edge"]
            px, py = ring[i]; qx, qy = ring[(i + 1) % len(ring)]
            L = math.hypot(qx - px, qy - py) or 1
            dx, dy = (qx - px) / L, (qy - py) / L
            nx, ny = dy, -dx
            tx, ty = px + dx * p["at"], py + dy * p["at"]
            for k, off in ((0, 2.0), (1, 2.0), (2, 3.2)):
                x, y = tx + nx * off + dx * (k - 1) * 1.6, ty + ny * off + dy * (k - 1) * 1.6
                if R.in_lane(x, y, .4) or not _free(x, y, .8):
                    q = R.push_out(x, y, .8)
                    if not q: continue
                    x, y = q
                yield "furniture/picnic_table", x, y, _z(x, y) + .02, r.uniform(0, 180), 1.0