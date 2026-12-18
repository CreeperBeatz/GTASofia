"""c00_14: wooded park slope above Mesetchinka + two industrial halls at the
south-west corner where the road bends.

Adds: fence and gravel apron at the industrial corner (the data has no mapped
fences here), benches and a picnic table along the paved forest path, and a
garden path from the gate of the corner house to the pavement.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

HALLS = {"w1324133836", "w259434654"}
SHEET = ["#8d8578", "#7f5638", "#6e7d84", "#8a5f43"]
METAL = "#7d8388"; METAL_D = "#666c72"; CONC = "#b2aea5"
PATH_MAT = "gravel"


def _polys(g):
    if g is None or g.is_empty: return []
    return [g] if g.geom_type == "Polygon" else [q for q in getattr(g, "geoms", []) if q.geom_type == "Polygon"]


def _ds(m, mat, a, b, c, d, color=None):
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _faces(m, mat, P, z, v0, v1, color=None):
    for i in range(len(P) - 1):
        a = (P[i, 0], P[i, 1], z[i] + v0); b = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v0)
        c = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v1); d = (P[i, 0], P[i, 1], z[i] + v1)
        _ds(m, mat, a, b, c, d, color)


def _t_road(mid, n, car):
    if car is None: return None
    for t in np.arange(0.6, 14.0, 0.25):
        if car.contains(Point(mid[0] + n[0] * t, mid[1] + n[1] * t)): return float(t)
    return None


def _fence(m, a, b, lod, r, gate=False):
    L = math.dist(a, b)
    if L < 3.5: return
    kind = r.choices(("sheet", "bars"), (60, 40))[0]
    h = r.uniform(1.9, 2.2) if kind == "sheet" else r.uniform(1.7, 1.9)
    col = r.choice(SHEET) if kind == "sheet" else METAL
    n = max(2, int(round(L / 1.25)))
    pts = [np.array([a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n]) for k in range(n + 1)]
    s = [L * k / n for k in range(n + 1)]
    gw = 4.5
    g0, g1 = (L - gw) / 2, (L + gw) / 2 if (gate and L > gw + 2.5) else (-1, -1)
    ok = [(not R.in_lane(q[0], q[1], 0.35)) and not (g0 < s[i] < g1) for i, q in enumerate(pts)]
    k0 = None
    for i in range(n + 1):
        if ok[i] and k0 is None: k0 = i
        if k0 is not None and (not ok[i] or i == n):
            k1 = i if ok[i] else i - 1
            if s[k1] - s[k0] >= 1.5:
                P = np.asarray(pts[k0:k1 + 1])
                z = np.asarray(ground(P[:, 0], P[:, 1]), dtype=float)
                if lod:
                    _faces(m, "flat", P, z, 0, h, col)
                elif kind == "sheet":
                    _faces(m, "roof_metal", P, z, -0.06, h, col)
                    for k in range(k0, k1 + 1, 2):
                        x, y = P[k - k0]; m.box("metal", (x, y, z[k - k0] + h / 2 - 0.05), (0.09, 0.09, h + 0.2), color=METAL_D, bottom=False)
                else:
                    _faces(m, "concrete", P, z, -0.2, 0.42, CONC)
                    _faces(m, "metal", P, z, h - 0.05, h + 0.02, col)
                    for k in range(k0, k1 + 1, 2):
                        x, y = P[k - k0]; m.box("metal", (x, y, z[k - k0] + h / 2 - 0.05), (0.08, 0.08, h + 0.2), color=col, bottom=False)
                    nb = max(1, int((s[k1] - s[k0]) / 0.3))
                    for k in range(nb + 1):
                        u = s[k0] + (s[k1] - s[k0]) * k / nb
                        i0 = min(int(u / (L / n)), n - 1); t = (u - s[i0]) / (s[i0 + 1] - s[i0])
                        x = pts[i0][0] + (pts[i0 + 1][0] - pts[i0][0]) * t; y = pts[i0][1] + (pts[i0 + 1][1] - pts[i0][1]) * t
                        zz = z[i0] + (z[i0 + 1] - z[i0]) * t + 0.42
                        dx, dy = pts[i0 + 1][0] - pts[i0][0], pts[i0 + 1][1] - pts[i0][1]
                        L2 = math.hypot(dx, dy) or 1; nx, ny = -dy / L2 * 0.024, dx / L2 * 0.024
                        _ds(m, "metal", (x - nx, y - ny, zz), (x + nx, y + ny, zz), (x + nx, y + ny, zz + h - 0.47), (x - nx, y - ny, zz + h - 0.47), col)
            k0 = None


def build(cell, m, lod):
    if lod >= 2: return
    S = surfaces(cell)
    car, pav = S.get("carriageway"), S.get("pavement")
    if car is not None: shapely.prepare(car)
    box = cell_box(cell)
    for bid in sorted(HALLS):
        b = D.by_id.get(bid)
        if not b or b.cell != cell: continue
        for e in b.edges:
            if not e.get("road") or e["party"] > 0.5 or e["len"] < 4.0: continue
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            nx, ny = e["normal"]; mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            t = _t_road(mid, (nx, ny), car)
            if not t or not (2.0 <= t <= 9.5): continue
            # gravel apron between the hall door and the street
            dep = min(3.6, t - 0.7)
            ap = Polygon([p, q, (q[0] + nx * dep, q[1] + ny * dep), (p[0] + nx * dep, p[1] + ny * dep)]).intersection(box)
            cut = None
            for g in (car, pav):
                if g is None: continue
                cut = g.buffer(0.15) if cut is None else cut.union(g.buffer(0.15))
            ap = ap.difference(cut) if cut else ap
            if ap.area > 4: m.drape("gravel", ap, 0.09, step=2.0)
            # yard fence with a wide gate
            if lod == 0:
                ft = max(2.0, t - 1.4)
                _fence(m, (p[0] + nx * ft, p[1] + ny * ft), (q[0] + nx * ft, q[1] + ny * ft), lod, rng(bid, "fence", e["i"]), gate=True)


def place(cell):
    """Benches and a picnic table along the paved forest path."""
    S = surfaces(cell)
    path = S.get("path_paved")
    if path is None: return
    line = LineString(list(path.exterior.coords)[:-1])
    L = line.length
    car = S.get("carriageway")
    r = rng(cell, "park")
    for s, kind in ((0.18 * L, "bench"), (0.42 * L, "picnic"), (0.62 * L, "bench"), (0.85 * L, "bench")):
        pt = line.interpolate(s)
        d = line.interpolate(max(0.0, s - 0.3)); e2 = line.interpolate(min(L, s + 0.3))
        tx, ty = e2.x - d.x, e2.y - d.y; tl = math.hypot(tx, ty) or 1
        for side in (1, -1):
            px, py = pt.x - ty / tl * 2.2 * side, pt.y + tx / tl * 2.2 * side
            if car is not None and car.buffer(0.5).contains(Point(px, py)): continue
            z = ground(px, py)
            ang = math.degrees(math.atan2(pt.y - py, pt.x - px))       # bench faces the path
            yield "furniture/" + ("picnic_table" if kind == "picnic" else "bench_iron"), px, py, z, r.uniform(0, 360) if kind == "picnic" else ang, 1.0
            break