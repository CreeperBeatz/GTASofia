"""c-14_12 Gorna banya NE: village on gravel roads (Тученица, Подлозище).

Worn dirt-and-gravel paths from the road to each house front, low garden
fences set back from the verge, a few clothes lines and kitchen gardens.
Everything derives from the mapped buildings and roads at run time.
lod 1: nothing -- from far away the roads and houses carry the scene.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, kit, surfaces
from ks import roads as RO

# ---------------------------------------------------------------- look
PATH_W = 1.5           # worn path width, m
PATH_DZ = 0.08         # worn track height above terrain (grass is draped at 0.06)
FENCE_OFF = 2.6        # garden fence setback from the lane edge, m
GATE_W = PATH_W + 1.4  # gate gap in the fence where the path crosses
CLOTH_H = 2.25         # clothes-line post height
GARDEN = (6.0, 5.0)    # kitchen garden width (along road) x depth, m

PLASTER = ("#cfc9ba", "#c7c0af", "#d6d0c1", "#bbb5a7", "#c6c0b0", "#d1c7b3", "#b8b0a1", "#cabfae")
CONCRETE = "#b2aea5"
METAL = "#7d8388"
METAL_D = "#666c72"
RUST = "#7d6b55"
WOOD = ("#98826a", "#8b765e", "#a18d73")
PALISSADE = ("#8fae94", "#87a08c", "#94ab97", "#8aa691")   # weathered painted palissade, as shared barriers
CLOTH = ("#c8c2b4", "#b9c0c4", "#c4b3a4", "#aeb6a2", "#d0c8b8")


# ---------------------------------------------------------------- helpers (copied, cell files stand alone)
def _gz(P):
    return np.asarray(ground(P[:, 0], P[:, 1]), dtype=float)


def _resample(pts, step):
    """Polyline with every edge cut into <= step-metre pieces (original vertices kept)."""
    P = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        d = math.dist(a, b)
        n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            t = k / n
            P.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return np.asarray(P)


def _ds(m, mat, a, b, c, d, color=None):
    """One flat quad, visible from both sides (two windings)."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _faces(m, mat, P, z, v0, v1, color=None):
    """Double-sided vertical strip along the 3D line (P, z), from z+v0 to z+v1."""
    for i in range(len(P) - 1):
        a = (P[i, 0], P[i, 1], z[i] + v0); b = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v0)
        c = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v1); d = (P[i, 0], P[i, 1], z[i] + v1)
        _ds(m, mat, a, b, c, d, color)


def _post(m, mat, x, y, zb, h, s=0.07, color=None):
    m.box(mat, (x, y, zb + h / 2), (s, s, h), color=color, bottom=False)


def _bar_fence(m, P, z, h, r, color=None):
    """Vertical metal bars on a concrete base (the standard Sofia yard fence)."""
    hb = min(0.45, max(0.25, h * 0.22))
    L = LineString(P).length
    pitch = 0.34 if L < 25 else 0.5 if L < 80 else 0.62
    pstep = 2.5 if L < 40 else 5.0
    col = color or (RUST if r.random() < 0.12 else METAL if r.random() < 0.5 else METAL_D)
    _faces(m, "concrete", P, z, -0.2, hb, CONCRETE)
    top = h - 0.04
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    n = max(2, int(round(s[-1] / pstep)) + 1)
    for k in np.linspace(0, s[-1], n):
        i = int(np.searchsorted(s, k, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (k - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
        zz = z[i] + (z[i + 1] - z[i]) * t
        _post(m, "metal", x, y, zz + hb, top - hb, 0.08, col)
    nb = max(1, int(s[-1] / pitch))
    for k in range(nb + 1):
        u = s[-1] * k / nb
        i = int(np.searchsorted(s, u, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (u - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
        zz = z[i] + (z[i + 1] - z[i]) * t + hb
        dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
        L2 = math.hypot(dx, dy) or 1; nx, ny = -dy / L2 * 0.025, dx / L2 * 0.025
        cb = RUST if r.random() < 0.15 else col
        _ds(m, "metal", (x - nx, y - ny, zz), (x + nx, y + ny, zz), (x + nx, y + ny, zz + top - hb), (x - nx, y - ny, zz + top - hb), cb)
    _faces(m, "metal", P, z, top, top + 0.05, col)


def _picket_fence(m, P, z, h, r, palissade=True):
    """Wooden pickets / painted palissade: boards on two rails."""
    col = r.choice(PALISSADE) if palissade else r.choice(WOOD)
    _faces(m, "wood", P, z, -0.15, 0.12, CONCRETE)
    L = LineString(P).length
    pitch = 0.15 if L < 25 else 0.24
    n = max(1, int(L / pitch))
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    for k in range(n + 1):
        u = s[-1] * k / n
        i = int(np.searchsorted(s, u, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (u - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
        zz = z[i] + (z[i + 1] - z[i]) * t
        dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
        L2 = math.hypot(dx, dy) or 1; hw = 0.062
        nx, ny = -dy / L2 * hw, dx / L2 * hw
        hh = h + (0.0 if palissade else r.uniform(-0.05, 0.05))
        _ds(m, "wood", (x - nx, y - ny, zz + 0.1), (x + nx, y + ny, zz + 0.1), (x + nx, y + ny, zz + hh), (x - nx, y - ny, zz + hh), col)
    _faces(m, "wood", P, z, h * 0.35, h * 0.35 + 0.09, "#6f5f4c")
    _faces(m, "wood", P, z, h * 0.8, h * 0.8 + 0.09, "#6f5f4c")


def _lines(m, P, z, hs, sag, r, color):
    """Rope lines with a little sag between two posts."""
    for h in hs:
        Q = []
        n = len(P)
        for i in range(n - 1):
            for k in range(5):
                t = k / 4
                x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t
                y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
                zz = z[i] + (z[i + 1] - z[i]) * t + h - sag * math.sin(math.pi * t)
                Q.append((x, y, zz))
        m.tube("wood", Q, 0.012, sides=4, color=color)


# ---------------------------------------------------------------- the cell
def build(cell, m, lod):
    if lod:
        return                                        # far view: nothing extra
    bx = D.cells[cell]["bounds"]
    keep = sbox(bx[0] - 1.5, bx[1] - 1.5, bx[2] + 1.5, bx[3] + 1.5)
    sf = surfaces(cell)
    pav = sf.get("pavement")
    bs = [b for b in D.buildings if b.get("cell") == cell]
    polys = [(b, b.poly()) for b in bs if b.poly() is not None and not b.poly().is_empty]
    houses = [(b, p) for b, p in polys if p.area < 400 and (b.get("height") or 0) < 8]
    if not houses:
        return
    obs = shapely.union_all([p.buffer(0.3) for _, p in polys])     # nothing grows through a wall
    near40 = sbox(bx[0] - 40, bx[1] - 40, bx[2] + 40, bx[3] + 40)
    rs = []
    for r in D.roads:                                    # every street that passes near, not just its centre cell
        if r.get("kind") == "footway" or r.get("bridge") or r.get("tunnel"): continue
        L = LineString([q[:2] for q in r["pts"]])
        if L.intersects(near40): rs.append((r, L))
    rk = shapely.union_all([L.buffer(r["width"] / 2 + 0.8, cap_style=2) for r, L in rs])   # fences keep off every surface

    for b, poly in houses:
        r = rng(b["id"], "lot")
        cx, cy = poly.centroid.x, poly.centroid.y
        c = Point(cx, cy)
        best = None
        for road, L in rs:
            d = L.distance(c)
            if best is None or d < best[0]:
                best = (d, road, L)
        d, road, L = best
        if not 7 < d < 46:
            continue
        pr = L.interpolate(L.project(c))
        vx, vy = cx - pr.x, cy - pr.y
        n = math.hypot(vx, vy) or 1
        dx, dy = vx / n, vy / n                    # road -> house
        tx, ty = -dy, dx                           # along the road
        hw = road["width"] / 2
        # --- worn path from the road edge to the house front
        start = (pr.x + dx * (hw + 0.4), pr.y + dy * (hw + 0.4))
        line = LineString([(cx, cy), start])
        outer = line.difference(poly)
        parts = [q for q in getattr(outer, "geoms", [outer]) if q.geom_type == "LineString" and q.length > 2]
        if parts:
            seg = max(parts, key=lambda q: q.length)
            (ax, ay), (bx2, by2) = seg.coords[0], seg.coords[-1]
            mid = ((ax + bx2) / 2 + tx * r.uniform(-1.6, 1.6), (ay + by2) / 2 + ty * r.uniform(-1.6, 1.6))
            g = LineString([(ax, ay), mid, (bx2, by2)]).buffer(PATH_W / 2, cap_style=2, join_style=2)
            g = g.intersection(keep).difference(obs)
            mat = "gravel"                              # worn track, same metal as the gravel roads here
            if pav is not None and g.intersects(pav):        # worn track over the pavement sits on it
                gp = g.intersection(pav)
                if not gp.is_empty and gp.area > 1:
                    m.drape(mat, gp, 0.145, step=2)
                g = g.difference(pav)
            if not g.is_empty and g.area > 3:
                m.drape(mat, g, PATH_DZ, step=2)
        # --- garden fence parallel to the road, gate gap where the path crosses
        fenced = d > hw + FENCE_OFF + 5 and r.random() < 0.55
        if fenced:
            off = hw + FENCE_OFF
            c0 = np.array([pr.x + dx * off, pr.y + dy * off])
            half = r.uniform(7, 12)
            A, B = c0 - np.array([tx, ty]) * half, c0 + np.array([tx, ty]) * half
            for (p0, p1) in ((A, c0 - np.array([tx, ty]) * GATE_W / 2), (c0 + np.array([tx, ty]) * GATE_W / 2, B)):
                s = LineString([tuple(p0), tuple(p1)])
                cut = s.intersection(keep).difference(rk).difference(obs)
                for q in [q for q in getattr(cut, "geoms", [cut]) if q.geom_type == "LineString" and q.length > 3]:
                    P = _resample(q.coords, 2.5)
                    z = _gz(P)
                    st = r.random()
                    if st < 0.45:
                        _bar_fence(m, P, z, 1.5, r)
                    elif st < 0.72:
                        _picket_fence(m, P, z, 1.35, r, palissade=True)
                    else:
                        _picket_fence(m, P, z, 1.2, r, palissade=False)
            # --- clothes line in the yard between fence and house
            if r.random() < 0.4:
                p1 = c0 + np.array([dx, dy]) * 2.0
                p2 = p1 + np.array([dx, dy]) * r.uniform(4.5, 6.5)
                if not obs.contains(Point(*p1)) and not obs.contains(Point(*p2)) and keep.contains(Point(*p2)) and not rk.contains(Point(*p1)) and not rk.contains(Point(*p2)):
                    P = np.array([p1, p2]); z = _gz(P)
                    for k, p in enumerate(P):
                        _post(m, "wood", p[0], p[1], z[k] - 0.15, CLOTH_H + 0.15, 0.09, r.choice(WOOD))
                    _lines(m, P, z, (2.05, 1.8, 1.55), 0.16, r, "#c9c2b2")
                    if r.random() < 0.7:                            # a sheet or two out to dry
                        t = r.uniform(0.25, 0.75)
                        x = p1[0] + (p2[0] - p1[0]) * t; y = p1[1] + (p2[1] - p1[1]) * t
                        zz = ground(x, y) + 2.02
                        w2, h2 = r.uniform(0.5, 0.7), r.uniform(0.6, 0.85)
                        col = r.choice(CLOTH)
                        _ds(m, "fabric", (x - tx * w2 / 2, y - ty * w2 / 2, zz), (x + tx * w2 / 2, y + ty * w2 / 2, zz),
                            (x + tx * w2 / 2, y + ty * w2 / 2, zz - h2), (x - tx * w2 / 2, y - ty * w2 / 2, zz - h2), col)
        # --- kitchen garden beside the fence
        elif r.random() < 0.3:
            off = hw + 5.5
            side = 1 if r.random() < 0.5 else -1
            gc = np.array([pr.x + dx * off, pr.y + dy * off]) + np.array([tx, ty]) * side * (GATE_W / 2 + 1 + GARDEN[0] / 2)
            corners = [gc + np.array([tx, ty]) * sx * GARDEN[0] / 2 + np.array([dx, dy]) * sy * GARDEN[1] / 2
                       for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
            g = LineString(corners).buffer(0)
            if g.is_valid and not g.intersects(rk) and not g.intersects(obs) and keep.contains(g):
                m.drape("soil", g, 0.09, step=2)
                for k in (-1, 0, 1):                       # three low rows of greens
                    row = gc + np.array([dx, dy]) * k * 1.4
                    P = np.array([row - np.array([tx, ty]) * (GARDEN[0] / 2 - 0.5), row + np.array([tx, ty]) * (GARDEN[0] / 2 - 0.5)])
                    kit.hedge(m, P, _gz(P), 0.45, 0, r, half=0.3)


def place(cell):
    z = ground
    # waste containers by the two house clusters (none mapped here, villagers share one spot)
    for x, y, a in ((-4508.0, 955.0, 25.0), (-4474.0, 888.0, 115.0)):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        yield "furniture/container", x, y, z(x, y), a, 1.0
        yield "furniture/container", x - sa * 1.5, y + ca * 1.5, z(x - sa * 1.5, y + ca * 1.5), a + 3, 1.0
        yield "furniture/trashbag", x + ca * 1.2 + sa * 0.9, y + sa * 1.2 - ca * 0.9, z(x + ca * 1.2, y + sa * 1.2), 40.0, 0.9
    # electric cabinet under the lone pole east of the village
    yield "furniture/cabinet", -4417.6, 945.8, z(-4417.6, 945.8), 90, 1.0
    # post box at the Podloziszishte houses
    yield "furniture/postbox", -4512.0, 958.0, z(-4512.0, 958.0), 200, 1.0