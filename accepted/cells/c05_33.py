"""c05_33 - villa neighbourhood south of Адам Мицкевич, Moderno predgradie SE.

The generic modules build the houses, the roads and the street trees. What is
missing here is the fabric BETWEEN them, which is most of what a resident sees:
every house stands in its own garden behind a low front fence (plaster wall,
painted palissade or metal bars - never one kind everywhere), with a worn slab
path from the gate to the front door, and the garages and sheds have their
gravel aprons. The pavement-side frontages are already fenced by ground/barriers
from the mapped yards, so this file only fences the open-grass frontages.

lod 0: fences, gates, paths, aprons.   lod 1: one flat strip per fence run.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO
from ks.build import arch_of

# ---- sizes (m)
WALL_H = (1.25, 1.6)          # plaster garden wall
PALIS_H = (1.15, 1.4)         # painted palissade
BARS_H = (1.55, 1.75)         # metal bar fence on a low base
GATE_W = 2.2                  # opening in the fence
PATH_W = 1.1                  # slab path gate -> door
APRON_W = 3.4                 # gravel apron in front of a garage
FENCE_MIN_DEPTH = 4.5         # no front fence in frontages shallower than this
POST_STEP = 5.0               # wall posts this far apart
STEP = 2.5                    # terrain-following step of a fence run

PLASTER = ("#cfc9ba", "#d6d0c1", "#c7c0af", "#d1c7b3", "#cabfae", "#e0d8c4")
CAP = "#b5b1a8"
PALISADE = ("#79a988", "#6f9a80", "#84a88e", "#8fb09a")      # the mint-green palissade of Sofia's yards
METAL = "#767c81"
BASE = "#b2aea5"
GATE_POST = "#b8b4ab"


def _gz(P):
    return np.asarray(ground(np.asarray(P)[:, 0], np.asarray(P)[:, 1]), dtype=float)


def _ds(m, mat, a, b, c, d, color=None):
    """One quad seen from both sides."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _post(m, x, y, h, w=.09, color=CAP, z0=None):
    z = ground(x, y) if z0 is None else z0
    m.box("concrete", (x, y, z + h / 2 - .1), (w, w, h + .2), 0, color)


def _wall_fence(m, P, lod, r):
    """Plaster garden wall with a concrete cap and a few posts."""
    h = r.uniform(*WALL_H)
    col = r.choice(PLASTER)
    z = _gz(P)
    for a, b, za, zb in zip(P[:-1], P[1:], z[:-1], z[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < .05: continue
        n = (-(b[1] - a[1]) / L, (b[0] - a[0]) / L)
        if lod:
            _ds(m, "flat", (a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], zb + h), (a[0], a[1], za + h), col)
            continue
        _ds(m, "plaster", (a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], zb + h), (a[0], a[1], za + h), col)
        # cap slab, 6 cm overhang each side
        _ds(m, "concrete", (a[0] - n[0] * .06, a[1] - n[1] * .06, za + h), (b[0] - n[0] * .06, b[1] - n[1] * .06, zb + h),
            (b[0] + n[0] * .06, b[1] + n[1] * .06, zb + h + .02), (a[0] + n[0] * .06, a[1] + n[1] * .06, za + h + .02), CAP)
    if lod: return
    s = 0.0
    acc = 0.0
    for a, b in zip(P[:-1], P[1:]):
        acc += math.hypot(b[0] - a[0], b[1] - a[1])
        if acc - s >= POST_STEP:
            _post(m, b[0], b[1], h + .05, .12, CAP, ground(b[0], b[1]))
            s = acc


def _palisade_fence(m, P, lod, r):
    """Painted wooden palissade: one board strip + a rail, weathered mint green."""
    h = r.uniform(*PALIS_H)
    col = r.choice(PALISADE)
    z = _gz(P)
    for a, b, za, zb in zip(P[:-1], P[1:], z[:-1], z[1:]):
        if lod:
            _ds(m, "flat", (a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], zb + h), (a[0], a[1], za + h), col)
            continue
        _ds(m, "wood", (a[0], a[1], za + .05), (b[0], b[1], zb + .05), (b[0], b[1], zb + h), (a[0], a[1], za + h), col)
    if not lod:
        _post(m, P[0][0], P[0][1], h + .08, .09, "#8a765e")
        _post(m, P[-1][0], P[-1][1], h + .08, .09, "#8a765e")


def _bars_fence(m, P, lod, r):
    """Metal bar fence: low concrete base, two rails, flat bars every 0.5 m."""
    h = r.uniform(*BARS_H)
    z = _gz(P)
    for a, b, za, zb in zip(P[:-1], P[1:], z[:-1], z[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < .05: continue
        if lod:
            _ds(m, "flat", (a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], zb + h), (a[0], a[1], za + h), "#84898e")
            continue
        _ds(m, "concrete", (a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], zb + .3), (a[0], a[1], za + .3), BASE)
        n = max(2, int(L / .42))
        for k in range(n + 1):
            t = k / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            zz = za + (zb - za) * t
            m.box("metal_dark", (x, y, zz + .3 + (h - .3) / 2), (.055, .055, h - .3), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), "#666c72")
        # top and mid rail
        m.tube("metal", [(a[0], a[1], za + h), (b[0], b[1], zb + h)], .03, 4, METAL)
        m.tube("metal", [(a[0], a[1], za + .32), (b[0], b[1], zb + .32)], .025, 4, METAL)


def _fence(m, P, lod, r):
    kind = r.choices(("wall", "palisade", "bars", "wall"), (.38, .27, .2, .15))[0]
    if kind == "wall": _wall_fence(m, P, lod, r)
    elif kind == "palisade": _palisade_fence(m, P, lod, r)
    else: _bars_fence(m, P, lod, r)


def _path(m, a, b, lod, r, mat="paving"):
    """Worn slab path from a to b, draped on the ground."""
    a, b = np.asarray(a, float)[:2], np.asarray(b, float)[:2]
    L = math.hypot(*(b - a))
    if L < 1.2: return
    n = max(2, int(math.ceil(L / 1.6)))
    u = (b - a) / L
    w = np.array([-u[1], u[0]]) * PATH_W / 2
    pts = [a + (b - a) * k / n for k in range(n + 1)]
    z = _gz(pts)
    for p, q, zp, zq in zip(pts[:-1], pts[1:], z[:-1], z[1:]):
        _ds(m, mat, (p[0] - w[0], p[1] - w[1], zp + .05), (q[0] - w[0], q[1] - w[1], zq + .05),
            (q[0] + w[0], q[1] + w[1], zq + .05), (p[0] + w[0], p[1] + w[1], zp + .05),
            "#b9b4aa" if mat == "paving" else None)


def _apron(m, a, b, lod, r):
    """Gravel driveway from the road edge to a garage door."""
    a, b = np.asarray(a, float)[:2], np.asarray(b, float)[:2]
    L = math.hypot(*(b - a))
    if L < 1.0: return
    u = (b - a) / L
    w = np.array([-u[1], u[0]]) * APRON_W / 2
    n = max(2, int(math.ceil(L / 2.0)))
    pts = [a + (b - a) * k / n for k in range(n + 1)]
    z = _gz(pts)
    for p, q, zp, zq in zip(pts[:-1], pts[1:], z[:-1], z[1:]):
        _ds(m, "gravel", (p[0] - w[0], p[1] - w[1], zp + .04), (q[0] - w[0], q[1] - w[1], zq + .04),
            (q[0] + w[0], q[1] + w[1], zq + .04), (p[0] + w[0], p[1] + w[1], zp + .04))


def _front(b, roads):
    """(edge index, road record, outward unit vector at the edge midpoint, distance midpoint->road) or None."""
    R = list(b.ring)
    best = None
    for i in range(len(R)):
        p, q = np.asarray(R[i], float), np.asarray(R[(i + 1) % len(R)], float)
        mid = (p + q) / 2
        d = q - p
        L = math.hypot(*d)
        if L < 1.2: continue
        n = np.array([d[1], -d[0]]) / L                       # outward (ring is counter-clockwise)
        for rec in roads:
            ls = rec["_ls"]
            if shapely.Point(mid).distance(ls) > 30: continue
            foot = ls.interpolate(ls.project(shapely.Point(mid)))
            c = np.array(foot.coords[0], float)
            v = c - mid
            dist = math.hypot(*v)
            if dist < 1: continue
            if float(n @ (v / dist)) < .5: continue           # edge must look at the road
            score = dist
            if best is None or score < best[0]:
                best = (score, i, rec, v / dist, mid, p, q, n)
    if best is None: return None
    _, i, rec, u, mid, p, q, n = best
    return i, rec, u, mid, p, q


def build(cell, m, lod):
    bx = cell_box(cell)
    keep = bx.buffer(1.5)
    roads = []
    for r in RO.drivable():
        if r["bridge"] or r["tunnel"]: continue
        ls = RO.line(r)
        if not ls.intersects(bx): continue
        roads.append({**r, "_ls": ls})
    if not roads: return
    sf = surfaces(cell)
    pav = sf.get("pavement")
    blds = D.in_cell("buildings", cell)
    polys = {b["id"]: Polygon(b.ring) for b in blds}
    for b in blds:
        f = _front(b, roads)
        if f is None: continue
        i, rec, u, mid, p, q = f
        arch = arch_of(b)
        depth = float(shapely.Point(mid).distance(rec["_ls"])) - rec["width"] / 2
        r = rng(b["id"], "front")
        # --- gravel apron for garages, sheds and industry instead of a garden fence
        if arch == "utility":
            if not (2.0 < depth < 20): continue
            a = mid + u * (rec["width"] / 2 + 1.0)
            c = mid + u * (depth - .2)
            if keep.contains(shapely.Point(a)) and keep.contains(shapely.Point(c)):
                _apron(m, a, c, lod, r)
            continue
        if arch != "house": continue
        # --- the worn path to the door: always, from the road edge to the wall
        a = mid + u * (rec["width"] / 2 + .5)
        if not keep.contains(shapely.Point(a)): continue
        # --- front fence when there is room for a front garden
        if depth < FENCE_MIN_DEPTH: continue
        fd = min(max(depth - 2.0, 2.8), 8.0)                  # fence line this far in front of the wall
        f0, f1 = p + u * fd, q + u * fd
        run = [f0, f1]
        line = LineString([tuple(f0), tuple(f1)])
        if pav is not None and shapely.intersects(pav.buffer(.3), line):
            continue                                          # pavement-side frontage: ground/barriers fences it
        bad = False
        for oid, poly in polys.items():
            if oid == b["id"]: continue
            if poly.buffer(.4).intersects(line) or poly.buffer(.4).intersects(LineString([tuple(p), tuple(f0)])) \
               or poly.buffer(.4).intersects(LineString([tuple(q), tuple(f1)])):
                bad = True; break
        if bad or not all(keep.contains(shapely.Point(pt)) for pt in (f0, f1, p, q)): continue
        # gate gap in the middle of the run; too-short frontages stay open (no fence stubs)
        L = line.length
        if L < 6.5:
            _path(m, a, mid, lod, r)
            continue
        g0, g1 = L / 2 - GATE_W / 2, L / 2 + GATE_W / 2
        def at(t): return line.interpolate(t).coords[0]
        left = [tuple(f0)] + [tuple(at(t)) for t in np.linspace(0, g0, max(2, int(g0 / STEP) + 1))[1:]]
        right = [tuple(at(t)) for t in np.linspace(g1, L, max(2, int((L - g1) / STEP) + 1))] + [tuple(f1)]
        _fence(m, np.asarray(left), lod, rng(b["id"], "fence"))
        _fence(m, np.asarray(right), lod, rng(b["id"], "fence2"))
        if not lod:
            for c in (at(0), at(L), at(g0), at(g1)):
                _post(m, c[0], c[1], 1.5, .13, GATE_POST)
        # the path: gate -> front door
        c = at(L / 2)
        _path(m, c, mid, lod, r)


def place(cell):
    """A few benches and bins where people actually stand: by the kiosk, at the
    avenue crossing, under the trees of the big south-west plot."""
    bx = cell_box(cell)
    sf = surfaces(cell)
    pav = sf.get("pavement")
    roads = []
    for r in RO.drivable():
        if r["bridge"]: continue
        ls = RO.line(r)
        if ls.intersects(bx): roads.append(ls)
    lane = shapely.union_all([ls.buffer(3.2, cap_style=2) for ls in roads])
    blds = [Polygon(b.ring) for b in D.in_cell("buildings", cell)]
    free = lambda x, y: (not lane.contains(Point(x, y))) and all(not p.contains(Point(x, y)) for p in blds)
    out = []
    r = rng(cell, "props")
    # benches on the pavement of Адам Мицкевич, every ~60 m
    if pav is not None:
        parts = list(pav.geoms) if pav.geom_type.startswith("Multi") else [pav]
        parts = [p for p in parts if p.area > 60]
        for p in sorted(parts, key=lambda g: -g.area)[:4]:
            c = p.representative_point()
            x, y = c.x, c.y
            if not free(x, y): continue
            z = ground(x, y) + .13
            out.append(("furniture/bench", round(x, 1), round(y, 1), round(z, 2), r.uniform(0, 360), 1.0))
    # bins by the two shops
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "retail": continue
        poly = Polygon(b.ring)
        c = poly.representative_point()
        x, y = RO.push_out(c.x, c.y, .8) if RO.in_lane(c.x, c.y) else (c.x, c.y)
        if x is None or not free(x, y): continue
        out.append(("furniture/bin_steel", round(x, 1), round(y, 1), round(ground(x, y) + .06, 2), r.uniform(0, 360), 1.0))
    return out