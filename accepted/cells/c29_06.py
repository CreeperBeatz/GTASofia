"""Cell details for c29_06 — the sports ground of the Sofia Theological Seminary
"St. Ivan Rilski" and the 3-floor seminary building east of бул. Пейо К. Яворов.

The shared modules build the building, the courts, the pitches and the wood;
this file adds what the map data does not carry:

  * a 2.5 m chain-link fence around the two tennis courts (open towards the
    football pitches, gate in the north run towards the walking path),
  * a worn gravel path from the seminary door north to the courts,
  * benches and a bin by the football pitch,
  * a young shade row between the building and the pitch.

Everything is derived from the mapped data; nothing stands in a traffic lane,
on a court or inside a building.
"""
import math
import numpy as np
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box, roads

# ---- named constants (metres) ------------------------------------------------
FENCE_H = 2.5              # chain-link around the tennis courts
POST_STEP = 3.0
PATH_W = 1.3
PATH_DZ = 0.09
GRAVEL = ("#c6bfb0", "#bcb5a6", "#c9c2b3")
METAL = "#7d8288"
METAL_D = "#565b60"
BLOCKED = ("building", "carriageway", "cut", "tram_bed", "water", "pitch", "playground")
OPEN = ("grass", "yard", "bare", "wood", "path_unpaved")
TREE_OK = ("grass", "yard", "bare")
ZS = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
      "wood": .06, "bare": .04, "path_unpaved": .02}
_SF = {}


def _sf(cell):
    if cell not in _SF:
        _SF[cell] = surfaces(cell)
    return _SF[cell]


def _cls(sf, x, y, kinds):
    p = Point(x, y)
    for k in kinds:
        g = sf.get(k)
        if g is not None and g.covers(p):
            return k
    return None


def _ds(m, mat, a, b, c, d, color=None):
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _fence_run(m, pts, h, lod, r, gate=None):
    """Chain-link fence along a 2D polyline: posts, top rail, one X per sub-panel.
    gate: (u0, u1) distances along the run left open."""
    P = np.asarray(pts, dtype=float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    L = float(s[-1])

    def at(u):
        i = int(np.searchsorted(s, u, "right")) - 1
        i = min(max(i, 0), len(P) - 2)
        t = (u - s[i]) / max(1e-9, s[i + 1] - s[i])
        return np.array([P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t, P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t])

    def gz(u):
        x, y = at(u)
        return float(ground(x, y))

    us = [L * k / max(1, int(round(L / POST_STEP))) for k in range(int(round(L / POST_STEP)) + 1)]
    for u in us:
        if gate and gate[0] - .1 <= u <= gate[1] + .1:
            continue
        x, y = at(u)
        m.box("metal", (x, y, gz(u) + h / 2 - .05), (.06, .06, h), color=METAL, bottom=False)
    runs = [(0.0, L)] if not gate else [(0.0, gate[0]), (gate[1], L)]
    for u0, u1 in runs:
        if u1 - u0 < .3:
            continue
        n = max(2, int((u1 - u0) / 1.0))
        seg = [at(u0 + (u1 - u0) * k / n) for k in range(n + 1)]
        zz = [gz(u0 + (u1 - u0) * k / n) for k in range(n + 1)]
        for i in range(n):                                # top rail
            a = (seg[i][0], seg[i][1], zz[i] + h - .03)
            b = (seg[i + 1][0], seg[i + 1][1], zz[i + 1] + h - .03)
            c = (b[0], b[1], b[2] + .06)
            d = (a[0], a[1], a[2] + .06)
            _ds(m, "metal", a, b, c, d, METAL)
        sub = max(1, int(round((u1 - u0) / 1.2)))
        for k in range(sub):                              # lattice X per sub-panel
            a0, a1 = at(u0 + (u1 - u0) * k / sub), at(u0 + (u1 - u0) * (k + 1) / sub)
            z0, z1 = gz(u0 + (u1 - u0) * k / sub), gz(u0 + (u1 - u0) * (k + 1) / sub)
            A = np.array([a0[0], a0[1], z0 + .08]); B = np.array([a1[0], a1[1], z1 + h - .04])
            C = np.array([a1[0], a1[1], z1 + .08]); Dd = np.array([a0[0], a0[1], z0 + h - .04])
            for (E, F) in ((A, B), (Dd, C)):
                d3 = F - E
                l3 = np.linalg.norm(d3)
                if l3 < 1e-6:
                    continue
                t2 = np.array([d3[0], d3[1], 0.0]); t2 /= np.linalg.norm(t2) or 1
                npl = np.array([-t2[1], t2[0], 0.0])
                perp = np.cross(npl, d3 / l3) * .011
                _ds(m, "metal_dark", tuple(E - perp), tuple(F - perp), tuple(F + perp), tuple(E + perp), "#82888e")


def build(cell, m, lod):
    sf = _sf(cell)
    box = cell_box(cell).buffer(-.4)
    r = rng(cell, "fence")

    # ---- chain-link around the two tennis courts (union bbox, clipped to the cell)
    courts = [Polygon(a["ring"]) for a in D.in_cell("areas", cell) if (a.get("tags") or {}).get("sport") == "tennis"]
    if courts and lod == 0:
        from shapely.ops import unary_union
        u = unary_union(courts).bounds               # (x0, y0, x1, y1)
        mrg = 1.2
        x0, y0, x1, y1 = u[0] - mrg, u[1] - mrg, u[2] + mrg, u[3] + mrg
        xc = max(x0, box.bounds[0] + .3)             # keep inside the cell
        yN, yS, xE = y1, y0, min(x1, box.bounds[2] - .3)
        # north run with a gate in the middle, east run, no south run (open to the pitch)
        g0, g1 = (xc + xE) / 2 - 1.1, (xc + xE) / 2 + 1.1
        _fence_run(m, [(xc, yN), (xE, yN)], FENCE_H, lod, r, gate=(g0 - xc, g1 - xc))
        _fence_run(m, [(xE, yS), (xE, yN)], FENCE_H, lod, r)

    # ---- worn path: seminary door -> tennis courts
    b = D.by_id["w166217692"]
    R = [tuple(p[:2]) for p in b["ring"]]
    north = max(R, key=lambda p: p[1])
    sx, sy = north[0], north[1] + 1.0
    route = [(sx, sy), (sx + 1.5, sy + 12), (sx + 3.0, sy + 26), (sx + 2.0, sy + 40)]
    pts = []
    ok = True
    for p in route:
        if not box.covers(Point(p)) or _cls(sf, p[0], p[1], BLOCKED):
            ok = False
        pts.append(p)
    if ok:
        ls = LineString(route)
        n = max(2, int(ls.length / 1.5))
        wp = [(ls.interpolate(ls.length * k / n).x + r.uniform(-.4, .4),
               ls.interpolate(ls.length * k / n).y + r.uniform(-.4, .4)) for k in range(n + 1)]
        m.ribbon("gravel", wp, PATH_W, lambda xs, ys: ground(xs, ys) + PATH_DZ, r.choice(GRAVEL))


def place(cell):
    sf = _sf(cell)
    box = cell_box(cell).buffer(-2.0)
    r = rng(cell, "props")
    b = D.by_id["w166217692"]
    bpoly = Polygon([tuple(p[:2]) for p in b["ring"]])

    def ok(x, y, kinds=OPEN, gap=1.0):
        if not box.covers(Point(x, y)) or bpoly.buffer(gap).covers(Point(x, y)):
            return False
        if _cls(sf, x, y, kinds) is None:
            return False
        return not roads.in_lane(x, y, .4)

    def z_at(x, y):
        return float(ground(x, y)) + ZS.get(_cls(sf, x, y, tuple(ZS)) or "", .02)

    # ---- benches + bin by the football pitch (east side, facing the pitch)
    for bx, by in ((4036.0, -268.0), (4036.0, -284.0)):
        if ok(bx, by, ("pavement", "path_paved", "grass", "yard"), 1.2):
            yield "furniture/bench_iron", bx, by, z_at(bx, by), 180.0, 1.0
    x, y = 4035.0, -276.0
    if ok(x, y, ("pavement", "path_paved", "grass", "yard"), 1.2):
        yield "furniture/bin_steel", x, y, z_at(x, y), 0.0, 1.0

    # ---- young shade row between the building and the pitch
    for x in np.arange(3994, 4030, 11.0):
        y = -298.5 + r.uniform(-.6, .6)
        if ok(x, y, TREE_OK, 2.0):
            n = r.choice(("trees/lime", "trees/maple"))
            yield n, x, y, z_at(x, y), r.uniform(0, 360), r.uniform(.7, .95)