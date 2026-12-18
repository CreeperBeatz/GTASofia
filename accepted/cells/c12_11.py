"""Courtyard life of c12_11 (Софийски герой / бл. 24-26, 112): clothes lines strung between
poles on the grass between the blocks, clipped hedges along the block flanks, flower beds at
the entrance doors, and a couple of benches by the doors. Everything stands on grass or soil,
never in a lane, never inside a building."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CLOTH = ("#c8c2b4", "#a9b4c0", "#b06a52", "#7d8d9c", "#c9b45f", "#8a9478", "#d8d2c4", "#6f7f92", "#a2543f")
HEDGE_C = ("#4e6a42", "#55704a", "#465e3c")
FLOWER = ("#a8543f", "#c9a83f", "#7d5a8c", "#b86a4a")
SOIL = "#6b5a44"
POLE = "#8f9498"


def _free(cell, sf, blds, x, y, margin=1.2, lane=1.6):
    """True where a person could stand: open ground, out of buildings, lanes and paved areas."""
    if not (cell_box(cell).bounds[0] + 2 < x < cell_box(cell).bounds[2] - 2 and cell_box(cell).bounds[1] + 2 < y < cell_box(cell).bounds[3] - 2):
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
        if _free(cell, sf, blds, x, y):
            if all((x - a) ** 2 + (y - b) ** 2 > 36 for a, b in out):
                out.append((x, y))
    return out, sf, blds


def _line(m, a, b, sag=0.22):
    """Sagging wire between two pole tops."""
    pts = []
    for t in np.linspace(0, 1, 7):
        pts.append([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - sag * math.sin(math.pi * t)])
    m.tube("metal_dark", pts, 0.012, sides=4, color="#4a4a48", caps=False)
    return pts


def _clothes(m, x, y, ang, L, r):
    ca, sa = math.cos(ang), math.sin(ang)
    z = ground(x, y)
    a = (x - ca * L / 2, y - sa * L / 2, z + 2.4)
    b = (x + ca * L / 2, y + sa * L / 2, z + 2.4)
    for p in (a, b):
        m.tube("metal", [[p[0], p[1], z - 0.05], [p[0], p[1], z + 2.45]], 0.045, sides=6, color=POLE)
    pts = _line(m, a, b)
    for i in range(r.randint(3, 6)):
        t = r.uniform(0.08, 0.92)
        j = min(int(t * 6), 5)
        px, py, pz = pts[j]
        wd, hh = r.uniform(0.6, 1.1), r.uniform(0.8, 1.3)
        du = np.array([-sa, ca]) * wd / 2
        c = r.choice(CLOTH)
        sway = r.uniform(-0.12, 0.12)
        m.quad("fabric", (px + du[0], py + du[1], pz - 0.03), (px - du[0], py - du[1], pz - 0.03),
               (px - du[0] + sway, py - du[1] + sway, pz - hh), (px + du[0] + sway, py + du[1] + sway, pz - hh), color=c)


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
        c = r.choice(FLOWER)
        m.quad("leaf", (px - 0.07, py, z + 0.05), (px + 0.07, py, z + 0.05), (px + 0.05, py, z + 0.32), (px - 0.05, py, z + 0.32), color=c)


def build(cell, m, lod):
    if lod > 0:
        return
    sites, sf, blds = _sites(cell)
    if not sites:
        return
    r = rng(cell, "yard")
    taken = []

    def grab(minsep=10.0):
        for i, s in enumerate(sites):
            if all((s[0] - t[0]) ** 2 + (s[1] - t[1]) ** 2 > minsep * minsep for t in taken):
                taken.append(s)
                return s
        return None

    # clothes lines in the courtyards between the blocks
    for _ in range(9):
        s = grab(14)
        if s is None:
            break
        ang = r.uniform(0, math.pi)
        L = r.uniform(7, 12)
        x, y = s
        if all(_free(cell, sf, blds, x + math.cos(ang) * t * L / 2, y + math.sin(ang) * t * L / 2) for t in (-1, -0.5, 0, 0.5, 1)):
            _clothes(m, x, y, ang, L, rng((cell, x, y), "cloth"))
    # hedges along the flanks of the big blocks
    for b in D.in_cell("buildings", cell):
        if (b.get("levels") or 0) < 6 or b.area < 300:
            continue
        rr = rng(b["id"], "hedge")
        ring = b.ring
        n = len(ring)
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
            outward = nrm if not shapely.Polygon(ring).covers(Point(*(mid + nrm))) else -nrm
            c = mid + outward * 1.9
            if not _free(cell, sf, blds, c[0], c[1], margin=0.8, lane=1.2):
                continue
            ang = math.atan2(d[1], d[0])
            for u in np.arange(2.0, L - 2.0, r.uniform(4.5, 7.0)):
                p = a + d * u + outward * 1.9
                if _free(cell, sf, blds, p[0], p[1], margin=0.8, lane=1.2):
                    _hedge(m, p[0], p[1], ang, r.uniform(2.6, 4.2), rr)
    # flower beds by the entrance doors of the big blocks
    for b in D.in_cell("buildings", cell):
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
    """A bench and a bin beside the entrance of each big block that has no data furniture near it."""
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
        c = mid + outward * 2.6
        x, y = float(c[0]), float(c[1])
        if any((x - p["x"]) ** 2 + (y - p["y"]) ** 2 < 100 for p in bench_pts):
            continue
        if not shapely.Polygon(ring).buffer(1.2).covers(Point(x, y)) and not R.in_lane(x, y, 1.0):
            z = ground(x, y)
            # bench faces the building (back to the yard), bin beside it towards the door
            yield "furniture/bench", x, y, z + 0.02, math.degrees(math.atan2(-outward[1], -outward[0])), 1.0
            bx, by = x + outward[0] * 0.0 - d[0] * 1.4, y - d[1] * 1.4
            yield "furniture/bin_steel", float(bx), float(by), z + 0.02, 0, 1.0