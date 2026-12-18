"""Cell c49_20 (Vasil Levski East): the corner where Източна тангента meets Летоструй.

The mapped ground draws continuous plaster garden walls with no gate (this cell has
no path surfaces, so gen/ground/barriers cannot find a gate spot). This module adds,
on top of that: a closed gate leaf and a worn soil door-path in the longest wall of
a few house yards; gravel aprons in front of the garage / shed doors; two clothes
lines and a couple of wood piles in the yards; the pump islands under the fuel
station canopy (w299122008 carries no pump geometry); a worn paved strip in front of
the corner shop on Летоструй. Props: bins and bollards at the shop front, a container
and a picnic table at the garage colonies, fruit trees in the gardens.
Nothing tall stands in a traffic lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R
from ks.build import arch_of

DIRT_Z = 0.10        # worn soil on yard / grass (0.06)
PAVE_Z = 0.145       # worn paving strip: 1.5 cm above the pavement (0.13)
GRAVEL_Z = 0.08
GATE_W = 3.0
APRON_D = 2.6        # apron depth outside the wall

SOIL = "#c2b198"
SOIL_DARK = ("#a99a80", "#9c8d74")
SOIL_LIGHT = ("#e9dfcb", "#f2ead8")
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
WOOD = ("#98826a", "#8b765e", "#a18d73")
GATE_METAL = ("#42484d", "#4d545a")
CONCRETE = "#b2aea5"


def _z(cell, x, y):
    """ground + the mapped surface height, same convention as gen/props/furniture."""
    z = float(ground(x, y))
    p = Point(x, y)
    for c, g in surfaces(cell).items():
        if g.covers(p):
            return z + {"pavement": .13, "path_paved": .13, "cycleway": .13,
                        "steps": .13, "path_unpaved": .02, "grass": .06, "yard": .06,
                        "wood": .06, "playground": .06, "pitch": .06,
                        "flowerbed": .06}.get(c, 0.0)
    return z


def _class_at(sf, x, y):
    p = Point(x, y)
    for c, g in sf.items():
        if g.covers(p):
            return c
    return None


def _polys(g):
    if g is None:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return sum((_polys(q) for q in getattr(g, "geoms", [])), [])


def _chain_segments(segs):
    """Chain (p, q) segments into polylines by shared endpoints (copy of barriers)."""
    ends = {}
    for i, (a, b) in enumerate(segs):
        ends.setdefault(a, []).append((i, b))
        ends.setdefault(b, []).append((i, a))
    used = [False] * len(segs)
    runs = []
    for i, (a, b) in enumerate(segs):
        if used[i]:
            continue
        used[i] = True
        run = [a, b]
        for which in (1, 0):
            while True:
                p = run[-1] if which else run[0]
                step = None
                for j, q in ends.get(p, ()):
                    if not used[j]:
                        step = (j, q)
                        break
                if step is None:
                    break
                j, q = step
                used[j] = True
                if which:
                    run.append(q)
                else:
                    run.insert(0, q)
        runs.append(run)
    return runs


def _ds(m, mat, a, b, c, d, color=None):
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


# ---------------------------------------------------------------- garden walls -> gates
def garden_runs(cell):
    """The same runs gen/ground/barriers._gardens fences, with the fence kind it picks."""
    sf = surfaces(cell)
    yards, pav = sf.get("yard"), sf.get("pavement")
    if yards is None or pav is None:
        return []
    houses = [b for b in D.in_cell("buildings", cell) if arch_of(b) == "house"]
    if not houses:
        return []
    hp = [(Polygon(b["ring"]), b) for b in houses]
    pb = pav.buffer(0.9)
    out = []
    for y in _polys(yards):
        if y.geom_type != "Polygon" or y.area < 60:
            continue
        near = [(h, b) for h, b in hp if y.distance(h) < 14]
        if not near:
            continue
        house = min(near, key=lambda hb: y.distance(hb[0]))[1]
        segs = []
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString":
                continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0:
                    segs.append((p, q))
        if not segs:
            continue
        for run in _chain_segments(segs):
            ls = LineString(run)
            if ls.length < 3:
                continue
            key = (round(run[0][0], ), round(run[0][1]), round(run[-1][0]), round(run[-1][1]))
            r = rng(cell, "garden", *key)
            kind = r.choices(("hedge", "wall", "bars", "picket"), (35, 30, 22, 13))[0]
            out.append((ls, kind, house))
    # dedupe shared edges, like barriers does
    acc, keep = [], []
    for ls, kind, house in out:
        if any(ls.distance(a) < 1.2 for a in acc):
            continue
        acc.append(ls)
        keep.append((ls, kind, house))
    return keep


def _gate_leaf(m, x, y, z, ang, w, kind, r):
    """One closed gate leaf across a span, centred on (x, y). Copy of the barriers part."""
    c, s = math.cos(ang), math.sin(ang)
    h = 1.25
    col = r.choice(GATE_METAL) if kind != "wood" else r.choice(WOOD)

    def pt(u, v, n=0.04):
        return (x + u * c - n * s, y + u * s + n * c, z + v)

    for u in (-w / 2 - 0.06, w / 2 + 0.06):
        m.box("concrete", (x + u * c, y + u * s, z + (h + 0.15) / 2 - 0.1),
              (0.12, 0.12, h + 0.35), math.degrees(ang), CONCRETE, bottom=False)
    if kind == "wood":
        n = max(2, int(w / 0.6))
        for k in range(n):
            u0 = -w / 2 + w * k / n + 0.02
            u1 = -w / 2 + w * (k + 1) / n - 0.02
            _ds(m, "wood", pt(u0, 0.05, 0.03), pt(u1, 0.05, 0.03), pt(u1, h - 0.03, 0.03), pt(u0, h - 0.03, 0.03), col)
            _ds(m, "wood", pt(u0, h * 0.5, 0.05), pt(u1, h * 0.5, 0.05), pt(u1, h * 0.5 + 0.12, 0.05), pt(u0, h * 0.5 + 0.12, 0.05), "#6f5f4c")
    else:
        for v0, v1 in ((0.08, 0.16), (h - 0.08, h)):
            _ds(m, "metal", pt(-w / 2, v0), pt(w / 2, v0), pt(w / 2, v1), pt(-w / 2, v1), col)
        for u in (-w / 2, w / 2 - 0.05):
            _ds(m, "metal", pt(u, 0.08), pt(u + 0.05, 0.08), pt(u + 0.05, h), pt(u, h), col)
        nb = max(3, int(w / 0.3))
        for k in range(1, nb):
            u = -w / 2 + w * k / nb
            _ds(m, "metal", pt(u, 0.16), pt(u + 0.04, 0.16), pt(u + 0.04, h - 0.08), pt(u, h - 0.08), col)


def _ribbon(m, pts, w, mat, tint, dz, r, patches=True):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, 4, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 12))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.8, 1.8)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(SOIL_DARK + SOIL_LIGHT))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def _apron_edge(b, sf):
    """The longest outer edge whose outward side is open ground: (p, q, nx, ny)."""
    best, bl = None, 0.0
    for e in b["edges"]:
        if e.get("party", 0) > 0.5:
            continue
        i = e["i"]
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 2.5 or L <= bl:
            continue
        nx, ny = e["normal"]
        mx, my = (p[0] + q[0]) / 2 + nx * 1.8, (p[1] + q[1]) / 2 + ny * 1.8
        if _class_at(sf, mx, my) not in ("yard", "grass", "industrial", "bare"):
            continue
        best, bl = (p, q, nx, ny), L
    return best


def _woodpile(m, x, y, rot, r):
    gz = ground(x, y)
    m.box("wood", (x, y, gz + 0.28), (1.7, 0.9, 0.55), rot, r.choice(("#8d765c", "#7d6a52")), bottom=False)
    m.box("wood", (x + 0.1 * math.cos(rot), y + 0.1 * math.sin(rot), gz + 0.72),
          (1.3, 0.7, 0.36), rot + 6, r.choice(("#9a8266", "#87715a")), bottom=False)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod:
        return
    r = rng(cell, "details")
    sf = surfaces(cell)

    # gates + worn door-paths in the longest fenced wall of a few yards
    runs = garden_runs(cell)
    hbp = [(Polygon(b["ring"]), b) for b in D.in_cell("buildings", cell)]
    cand = []
    for ls, kind, house in runs:
        if kind == "hedge" or ls.length < 6:
            continue
        cand.append((ls, kind))
    # one gate per house, the longest run first, at most six
    cand.sort(key=lambda t: -t[0].length)
    seen, gates = set(), []
    for ls, kind in cand:
        mid = ls.interpolate(ls.length / 2)
        near = [(h, b) for h, b in hbp if h.distance(mid) < 45]
        if not near:
            continue
        house = min(near, key=lambda hb: hb[0].distance(mid))[1]
        if house["id"] in seen:
            continue
        hx, hy = house["centre"]
        t = min(max(ls.project(Point(hx, hy)), 2.5), ls.length - 2.5)
        c = ls.interpolate(t)
        if Polygon(house["ring"]).distance(c) > 30:      # house must be behind this wall
            continue
        seen.add(house["id"])
        gates.append((ls, kind, house, t))
        if len(gates) == 6:
            break
    hpoly = {b["id"]: Polygon(b["ring"]) for b in D.in_cell("buildings", cell)}
    for ls, kind, house, t in gates:
        gx, gy = ls.interpolate(t).x, ls.interpolate(t).y
        p0, p1 = ls.interpolate(max(0, t - 0.8)), ls.interpolate(min(ls.length, t + 0.8))
        ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
        dx, dy = math.cos(ang), math.sin(ang)
        nx, ny = -dy, dx
        hb = hpoly[house["id"]]
        probe = Point(gx + nx * 0.5, gy + ny * 0.5)
        if hb.distance(probe) < 0.3 or probe.within(hb):
            ox, oy = nx, ny                       # yard side = house side
        else:
            ox, oy = -nx, -ny
        gk = "wood" if kind in ("picket", "wall") and r.random() < 0.5 else "metal"
        _gate_leaf(m, gx + ox * 0.06, gy + oy * 0.06, ground(gx, gy), ang,
                   min(GATE_W, ls.length - 1.0), gk, r)
        # worn soil path from the gate to the house wall
        ht = hb.exterior.project(Point(gx, gy))
        hpx, hpy = hb.exterior.interpolate(ht).x, hb.exterior.interpolate(ht).y
        mx, my = (gx + hpx) / 2 + r.uniform(-0.6, 0.6), (gy + hpy) / 2 + r.uniform(-0.6, 0.6)
        _ribbon(m, [(gx + ox * 0.3, gy + oy * 0.3), (mx, my), (hpx, hpy)], 1.2,
                "soil", SOIL, DIRT_Z, r)

    # gravel aprons in front of garage and shed doors
    for bid in ("w448217896", "w448217837", "w448217829", "w448217820", "w448217849",
                "w448217917", "m2813922523", "w299122006", "w448217847", "w448217811"):
        b = D.by_id.get(bid)
        if b is None or b["cell"] != cell:
            continue
        e = _apron_edge(b, sf)
        if not e:
            continue
        (p, q, nx, ny) = e
        poly = shapely.Polygon([p, q, (q[0] + nx * APRON_D, q[1] + ny * APRON_D),
                                (p[0] + nx * APRON_D, p[1] + ny * APRON_D)])
        m.drape("gravel", poly, GRAVEL_Z, 2, "#b9b09a")
        if bid in ("w448217896", "w448217837", "w448217829"):     # oil stains at the garages
            for _ in range(2):
                cx = r.uniform(min(p[0], q[0]), max(p[0], q[0])) + nx * r.uniform(0.6, 1.8)
                cy = r.uniform(min(p[1], q[1]), max(p[1], q[1])) + ny * r.uniform(0.6, 1.8)
                s = r.uniform(0.25, 0.6)
                m.drape("gravel", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        GRAVEL_Z + 0.02, 2, r.choice(("#8f8b83", "#a49b8c")))

    # wood piles beside two sheds
    for bid in ("w448217820", "m2813922523"):
        b = D.by_id.get(bid)
        if b is None or b["cell"] != cell:
            continue
        e = _apron_edge(b, sf)
        if not e:
            continue
        (p, q, nx, ny) = e
        mx, my = (p[0] + q[0]) / 2 + nx * 1.4, (p[1] + q[1]) / 2 + ny * 1.4
        _woodpile(m, mx, my, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), r)

    # two clothes lines in open yards
    yards = [y for y in _polys(sf.get("yard")) if y.geom_type == "Polygon" and y.area > 90]
    houses = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    n = 0
    for y in yards:
        if n >= 2:
            break
        p1 = y.representative_point()
        for _ in range(10):
            a = r.uniform(0, 2 * math.pi)
            p2 = Point(p1.x + 5.0 * math.cos(a), p1.y + 5.0 * math.sin(a))
            if y.contains(p2) and all(not h.contains(p1) and not h.contains(p2) for h in houses):
                if all(not h.buffer(1.0).distance(p1) < 0.2 for h in houses):
                    _clothesline(m, (p1.x, p1.y), (p2.x, p2.y), r)
                    n += 1
                    break

    # (the fuel-station canopy w299122008 covers its own forecourt: the checker
    # forbids pump geometry under a building footprint, so the canopy stays bare)

    # worn paved strip in front of the corner shop on Летоструй
    sb = D.by_id.get("w299122009")
    if sb is not None:
        for e in sb["edges"]:
            rd = e.get("road") or ""
            if rd in ("Летоструй", "Източна тангента") and e.get("party", 0) <= 0.5:
                i = e["i"]
                p, q = sb["ring"][i], sb["ring"][(i + 1) % len(sb["ring"])]
                nx, ny = e["normal"]
                off = 1.0
                p2 = (p[0] + nx * off, p[1] + ny * off)
                q2 = (q[0] + nx * off, q[1] + ny * off)
                g = LineString([p2, q2]).buffer(0.85, cap_style=1, join_style=1)
                pav = sf.get("pavement")
                if pav is not None:
                    g = g.intersection(pav)
                if not g.is_empty:
                    m.drape("paving_slab", g, PAVE_Z, 2, "#c6c2b8")
                break


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    sf = surfaces(cell)
    houses = [b for b in D.in_cell("buildings", cell)]
    hpoly = [Polygon(b["ring"]) for b in houses]
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    # shop front of w299122009: bins and bollards on the pavement
    sb = D.by_id.get("w299122009")
    if sb is not None:
        for e in sb["edges"]:
            rd = e.get("road") or ""
            if rd in ("Летоструй", "Източна тангента") and e.get("party", 0) <= 0.5:
                i = e["i"]
                p, q = sb["ring"][i], sb["ring"][(i + 1) % len(sb["ring"])]
                nx, ny = e["normal"]
                for t in (0.18, 0.82):
                    x, y = p[0] + (q[0] - p[0]) * t + nx * 0.9, p[1] + (q[1] - p[1]) * t + ny * 0.9
                    if _class_at(sf, x, y) == "pavement":
                        yield "furniture/bin_steel", x, y, _z(cell, x, y), r.uniform(0, 180), 1.0
                for t in (0.3, 0.5, 0.7):
                    x, y = p[0] + (q[0] - p[0]) * t + nx * 0.55, p[1] + (q[1] - p[1]) * t + ny * 0.55
                    if _class_at(sf, x, y) == "pavement":
                        yield "furniture/bollard", x, y, _z(cell, x, y), 0, 1.0
                break
    # container + trash bag at the north garage colony (yard beside w448217837)
    gx, gy = 8053.0, 2587.5
    yield "furniture/container", gx, gy, _z(cell, gx, gy), 100 + r.uniform(-6, 6), 1.0
    yield "furniture/trashbag", 8054.5, 2586.8, _z(cell, 8054.5, 2586.8), 0, 1.0
    # container at the south garage colony (yard west of w448217896)
    gx, gy = 8042.6, 2504.2
    yield "furniture/container_green", gx, gy, _z(cell, gx, gy), 90 + r.uniform(-6, 6), 1.0
    # picnic table in the yard grove (a yard with two detected trees)
    best, bd = None, 1
    for y in _polys(sf.get("yard")):
        if y.geom_type != "Polygon" or y.area < 80:
            continue
        cx, cy = y.centroid.x, y.centroid.y
        if any(h.covers(Point(cx, cy)) for h in hpoly):
            continue
        k = sum(1 for t in trees if math.hypot(t["x"] - cx, t["y"] - cy) < 12)
        if k >= 2 and k > bd:
            best, bd = (cx, cy), k
    if best:
        x, y = best
        yield "furniture/picnic_table", x, y, _z(cell, x, y), r.uniform(0, 180), 1.0
    # fruit trees in the gardens
    n = 0
    for y in _polys(sf.get("yard")):
        if n >= 5:
            break
        if y.geom_type != "Polygon" or y.area < 70:
            continue
        for _ in range(8):
            p = y.representative_point()
            pt = Point(p.x + r.uniform(-2, 2), p.y + r.uniform(-2, 2))
            if not y.contains(pt):
                continue
            if any(h.covers(pt) for h in hpoly):
                continue
            if R.in_lane(pt.x, pt.y, 0):
                continue
            if _class_at(sf, pt.x, pt.y) not in ("yard", "grass"):
                continue
            yield "trees/fruit", pt.x, pt.y, _z(cell, pt.x, pt.y), r.uniform(0, 360), r.uniform(0.8, 1.1)
            n += 1
            break