"""Courtyard life of c12_10 (бл. 21-23 towers, бл. 27 and 33 low brick houses on Връх Тумба):
clothes lines between poles on the grass, small fenced garden plots (gradina) beside the
low houses, hedges along the block flanks, flower beds at the doors."""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CLOTH = ("#c8c2b4", "#a9b4c0", "#b06a52", "#7d8d9c", "#c9b45f", "#8a9478", "#d8d2c4", "#6f7f92", "#a2543f")
HEDGE_C = ("#4e6a42", "#55704a", "#465e3c")
FLOWER = ("#a8543f", "#c9a83f", "#7d5a8c", "#b86a4a")
SOIL = "#6b5a44"
POLE = "#8f9498"
ROW = "#556e3e"


def _free(cell, sf, blds, x, y, margin=1.2, lane=1.6):
    bx = cell_box(cell)
    if not (bx.bounds[0] + 2 < x < bx.bounds[2] - 2 and bx.bounds[1] + 2 < y < bx.bounds[3] - 2):
        return False
    p = Point(x, y)
    for g in (sf.get("pavement"), sf.get("path_paved"), sf.get("parking"), sf.get("playground"), sf.get("wood"), sf.get("water"), sf.get("pitch"), sf.get("cycleway")):
        if g is not None and g.covers(p):
            return False
    soft = unary_union([sf[k] for k in ("grass", "soil", "grass_dry") if sf.get(k) is not None and not sf[k].is_empty]) if any(sf.get(k) is not None for k in ("grass", "soil", "grass_dry")) else None
    if soft is None or not soft.covers(p):
        return False
    for g in blds:
        if g.buffer(margin).covers(p):
            return False
    if R.in_lane(x, y, lane):
        return False
    return True


def _sites(cell, n=260):
    bx = cell_box(cell)
    sf = {k: g for k, g in surfaces(cell).items() if g is not None}
    blds = [shapely.Polygon(b.ring) for b in D.in_cell("buildings", cell)]
    r = rng(cell, "sites")
    x0, y0, x1, y1 = bx.bounds
    out, tries = [], 0
    while len(out) < n and tries < n * 30:
        tries += 1
        x, y = r.uniform(x0 + 2, x1 - 2), r.uniform(y0 + 2, y1 - 2)
        if _free(cell, sf, blds, x, y) and all((x - a) ** 2 + (y - b) ** 2 > 36 for a, b in out):
            out.append((x, y))
    return out, sf, blds


def _clothes(m, x, y, ang, L, r):
    ca, sa = math.cos(ang), math.sin(ang)
    z = ground(x, y)
    a = (x - ca * L / 2, y - sa * L / 2, z + 2.4)
    b = (x + ca * L / 2, y + sa * L / 2, z + 2.4)
    for p in (a, b):
        m.tube("metal", [[p[0], p[1], z - 0.05], [p[0], p[1], z + 2.45]], 0.045, sides=6, color=POLE)
    pts = []
    for t in np.linspace(0, 1, 7):
        pts.append([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] - 0.22 * math.sin(math.pi * t)])
    m.tube("metal_dark", pts, 0.012, sides=4, color="#4a4a48", caps=False)
    for i in range(r.randint(3, 6)):
        j = min(int(r.uniform(0.08, 0.92) * 6), 5)
        px, py, pz = pts[j]
        wd, hh = r.uniform(0.6, 1.1), r.uniform(0.8, 1.3)
        du = np.array([-sa, ca]) * wd / 2
        sway = r.uniform(-0.12, 0.12)
        m.quad("fabric", (px + du[0], py + du[1], pz - 0.03), (px - du[0], py - du[1], pz - 0.03),
               (px - du[0] + sway, py - du[1] + sway, pz - hh), (px + du[0] + sway, py + du[1] + sway, pz - hh), color=r.choice(CLOTH))


def _garden(m, x, y, ang, r):
    """A 3.2 x 2.4 m fenced plot: soil, two planting rows, sometimes a little greenhouse."""
    ca, sa = math.cos(ang), math.sin(ang)
    z = ground(x, y)
    P = lambda u, v: (x + ca * u - sa * v, y + sa * u + ca * v)
    L, W = 3.2, 2.4
    ring = [P(-L / 2, -W / 2), P(L / 2, -W / 2), P(L / 2, W / 2), (-L / 2, W / 2)]
    m.polygon("soil", ring, z + 0.02, color=SOIL)
    deg = math.degrees(ang)
    posts = [(-L / 2, -W / 2), (0, -W / 2), (L / 2, -W / 2), (-L / 2, W / 2), (0, W / 2), (L / 2, W / 2), (-L / 2, 0), (L / 2, 0)]
    for u, v in posts:
        px, py = P(u, v)
        m.box("wood", (px, py, z + 0.55), (0.07, 0.07, 1.1), rot=deg, color="#7a6248")
    for (u0, v0), (u1, v1) in (((-L / 2, -W / 2), (L / 2, -W / 2)), ((-L / 2, W / 2), (L / 2, W / 2)), ((-L / 2, -W / 2), (-L / 2, W / 2)), ((L / 2, -W / 2), (L / 2, W / 2))):
        a, b = P(u0, v0), P(u1, v1)
        for h in (0.45, 0.9):
            m.box("wood", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + h), (L + 0.06, 0.05, 0.06), rot=deg, color="#8a7256")
    for v in (-W / 4, W / 4):
        a, b = P(-L / 2 + 0.3, v), P(L / 2 - 0.3, v)
        m.box("hedge", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + 0.14), (L - 0.6, 0.34, 0.26), rot=deg, color=ROW)
    if r.random() < 0.3:
        gx, gy = P(L / 2 - 0.9, 0)
        m.box("wood", (gx, gy, z + 0.06), (1.7, 1.2, 0.12), rot=deg, color="#6b5a44")
        m.box("glass", (gx, gy, z + 0.62), (1.6, 1.1, 1.0), rot=deg, color="#cfd8d4")


def _hedge(m, x, y, ang, L, r):
    z = ground(x, y)
    m.box("hedge", (x, y, z + 0.45), (L, 0.5, 0.9), rot=math.degrees(ang), color=r.choice(HEDGE_C))


def _flowerbed(m, x, y, ang, r):
    ca, sa = math.cos(ang), math.sin(ang)
    z = ground(x, y)
    L, W = 1.7, 0.7
    ring = [(x + ca * u - sa * v, y + sa * u + ca * v) for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
    m.polygon("soil", ring, z + 0.03, color=SOIL)
    for i in range(4):
        u0, v0 = ring[i]; u1, v1 = ring[(i + 1) % 4]
        m.box("hedge", ((u0 + u1) / 2, (v0 + v1) / 2, z + 0.16), (math.dist((u0, v0), (u1, v1)) + 0.06, 0.14, 0.3), rot=math.degrees(math.atan2(v1 - v0, u1 - u0)), color="#4e6a42")
    for i in range(r.randint(4, 7)):
        u, v = r.uniform(-L / 2 + 0.15, L / 2 - 0.15), r.uniform(-W / 2 + 0.1, W / 2 - 0.1)
        px, py = x + ca * u - sa * v, y + sa * u + ca * v
        m.quad("leaf", (px - 0.07, py, z + 0.05), (px + 0.07, py, z + 0.05), (px + 0.05, py, z + 0.32), (px - 0.05, py, z + 0.32), color=r.choice(FLOWER))


def build(cell, m, lod):
    if lod > 0:
        return
    sites, sf, blds = _sites(cell)
    if not sites:
        return
    r = rng(cell, "yard")
    taken = []

    def grab(minsep=10.0):
        for s in sites:
            if all((s[0] - t[0]) ** 2 + (s[1] - t[1]) ** 2 > minsep * minsep for t in taken):
                taken.append(s)
                return s
        return None

    for _ in range(9):                                  # clothes lines between the blocks
        s = grab(14)
        if s is None:
            break
        ang, L, x, y = r.uniform(0, math.pi), r.uniform(7, 12), s[0], s[1]
        if all(_free(cell, sf, blds, x + math.cos(ang) * t * L / 2, y + math.sin(ang) * t * L / 2) for t in (-1, -0.5, 0, 0.5, 1)):
            _clothes(m, x, y, ang, L, rng((cell, x, y), "cloth"))
    low = [b for b in D.in_cell("buildings", cell) if (b.get("levels") or 0) <= 4]
    for _ in range(6):                                  # garden plots beside the low houses
        s = grab(8)
        if s is None:
            break
        x, y = s
        best, bb = 9e9, None
        for b in low:
            cx = sum(q[0] for q in b.ring) / len(b.ring)
            cy = sum(q[1] for q in b.ring) / len(b.ring)
            dd = math.dist((x, y), (cx, cy))
            if dd < best:
                best, bb = dd, b
        if bb is not None and best < 26:
            _garden(m, x, y, r.uniform(0, math.pi), rng((cell, x, y), "garden"))
    for b in D.in_cell("buildings", cell):              # hedges along the block flanks
        if (b.get("levels") or 0) < 6 or b.area < 300:
            continue
        rr = rng(b["id"], "hedge")
        ring, n = b.ring, len(b.ring)
        poly = shapely.Polygon(ring)
        for i in range(n):
            e = b.edges[i] if i < len(b.edges) else None
            if e and e.get("party", 0) > 0.5:
                continue
            a, bq = np.array(ring[i]), np.array(ring[(i + 1) % n])
            L = float(np.hypot(*(bq - a)))
            if L < 14:
                continue
            d = (bq - a) / L
            nrm = np.array([-d[1], d[0]])
            mid = (a + bq) / 2
            outward = nrm if not poly.covers(Point(*(mid + nrm))) else -nrm
            for u in np.arange(2.0, L - 2.0, rr.uniform(4.5, 7.0)):
                p = a + d * u + outward * 1.9
                if _free(cell, sf, blds, p[0], p[1], margin=0.8, lane=1.2):
                    _hedge(m, p[0], p[1], math.atan2(d[1], d[0]), rr.uniform(2.6, 4.2), rr)
    for b in D.in_cell("buildings", cell):              # flower beds by the doors
        if b.area < 350 or not hasattr(b, "main_edge"):
            continue
        e = b.main_edge()
        if e is None:
            continue
        ring = b.ring
        i = e["i"]
        a, bq = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
        L = float(np.hypot(*(bq - a)))
        if L < 6:
            continue
        d = (bq - a) / L
        nrm = np.array([-d[1], d[0]])
        mid = (a + bq) / 2
        outward = nrm if not shapely.Polygon(ring).covers(Point(*(mid + nrm * 0.5))) else -nrm
        c = mid + outward * 2.2
        if _free(cell, sf, blds, c[0], c[1], margin=0.6, lane=1.0):
            _flowerbed(m, c[0], c[1], math.atan2(d[1], d[0]), rng(b["id"], "bed"))


def place(cell):
    sf = surfaces(cell)
    bench_pts = [p for p in D.points.get("bench", []) if p["cell"] == cell]
    for b in D.in_cell("buildings", cell):
        if b.area < 350 or not hasattr(b, "main_edge"):
            continue
        e = b.main_edge()
        if e is None:
            continue
        ring = b.ring
        i = e["i"]
        a, bq = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
        d = (bq - a) / float(np.hypot(*(bq - a)))
        nrm = np.array([-d[1], d[0]])
        mid = (a + bq) / 2
        outward = nrm if not shapely.Polygon(ring).covers(Point(*(mid + nrm * 0.5))) else -nrm
        x, y = float(mid[0] + outward[0] * 2.6), float(mid[1] + outward[1] * 2.6)
        if any((x - p["x"]) ** 2 + (y - p["y"]) ** 2 < 100 for p in bench_pts):
            continue
        if not shapely.Polygon(ring).buffer(1.2).covers(Point(x, y)) and not R.in_lane(x, y, 1.0):
            z = ground(x, y)
            yield "furniture/bench", x, y, z + 0.02, math.degrees(math.atan2(-outward[1], -outward[0])), 1.0
            yield "furniture/bin_steel", float(x - d[0] * 1.4), float(y - d[1] * 1.4), z + 0.02, 0, 1.0