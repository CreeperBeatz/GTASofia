"""Cell c-13_-10 (Kiliite north-east, the wooded slope above the 781st lane):
the mapped Kiliite stream as a shallow water thread with damp gravel banks and a
few stones, worn gravel connectors from the four forest houses down to the old
unpaved path along the south cell edge, gravel clearings in front of the doors
and one clothes line + a bench where the path rests under a tree.  Nothing in a
traffic lane, nothing inside a building: every ribbon is clipped against the
lane and the house footprints, every post stands on validated ground.
Heights from ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

STREAM = [(-4290.0, -3600.0), (-4293.4, -3587.7), (-4304.8, -3527.2),
          (-4303.9, -3504.4), (-4300.4, -3450.9), (-4303.8, -3406.2),
          (-4303.9, -3400.0)]
BANK_W = 3.4        # damp earth + gravel strip, 0.8 m each side of the water
WATER_W = 1.8
BANK_DZ = 0.14      # above the 0.06 wood floor
WATER_DZ = 0.09     # 5 cm below the bank tops, 3 cm above the floor

PATH_W = 1.2        # worn gravel connector, house door -> old path
PATH_DZ = 0.08
CLEAR_R = 1.35      # gravel clearing in front of a door
EDGE_SET = 2.5      # keep posts this far inside the cell box

DIRT = ("#b0a48e", "#a89c86", "#cfc4ac")
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")


def _door(b):
    """(point, outward normal, edge record) of the main edge - where the door is."""
    e = b.main_edge()
    i = e["i"]
    ring = b.ring
    a, c = ring[i], ring[(i + 1) % len(ring)]
    return ((a[0] + c[0]) / 2.0, (a[1] + c[1]) / 2.0), tuple(e["normal"]), e


def _masks(cell):
    """The checker's view of this corner: lane area, house solids, cell box."""
    bx = cell_box(cell)
    near = bx.buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable()
                              if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
                             or [shapely.Point(1e9, 1e9)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
                           or [shapely.Point(1e9, 1e9)])
    return bx, lane, hs


def _ok(x, y, bx, hs, sf, kinds=("grass", "yard", "pavement", "path_paved", "path_unpaved", "wood", "bare", None)):
    """May a post / pole stand here? inside the cell, out of the lane, out of the houses, on soft ground."""
    x0, y0, x1, y1 = bx.bounds
    if not (x0 + EDGE_SET <= x <= x1 - EDGE_SET and y0 + EDGE_SET <= y <= y1 - EDGE_SET):
        return False
    if R.in_lane(x, y, 0.2) or hs.contains(Point(x, y)):
        return False
    for k in ("building", "carriageway", "cut", "water", "steps", "cycleway", "tram_bed"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return False
    return True


def _ribbon(m, pts, w, mat, dz, tint, step, r, patches, lane, hs):
    """Worn path: ribbon clipped out of the lane and the house footprints, plus pours."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1).difference(lane).difference(hs)
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, tint)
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
        if not poly.is_empty and poly.area > 0.3:
            m.drape(mat, poly, dz + 0.02, 2, r.choice(DIRT))


def _clothesline(m, p0, p1, r, bx, hs, sf):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    # validate posts, wire and the hanging cloth zones before drawing anything
    probes = [(x0, y0), (x1, y1)]
    for i in range(1, 6):
        t = i / 6.0
        probes.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    for t in (0.3, 0.5, 0.7):
        probes.append((x0 + (x1 - x0) * t + nx * 0.25, y0 + (y1 - y0) * t + ny * 0.25))
    if not all(_ok(x, y, bx, hs, sf) for x, y in probes):
        return
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts = [(x0 + (x1 - x0) * i / 6.0, y0 + (y1 - y0) * i / 6.0,
            g0 + (g1 - g0) * i / 6.0 + 1.86 - 0.24 * math.sin(math.pi * i / 6.0)) for i in range(7)]
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(5, max(0, int(t * 6)))
        a, b = pts[i], pts[i + 1]
        f = t * 6 - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric", (top0[0] + ox, top0[1] + oy, top0[2]), (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]), (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "kiliite")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    sf = surfaces(cell)
    bx, lane, hs = _masks(cell)
    homes = sorted([b for b in D.buildings if b.cell == cell], key=lambda b: b["id"])

    # ---- the stream: damp banks, then the water thread, then a few stones
    line = LineString(STREAM)
    for mat, g, dz, tint in (
        ("soil", line.buffer(BANK_W / 2, cap_style=2), BANK_DZ, "#8a7a62"),
        ("gravel", line.buffer(BANK_W / 2 - 0.5, cap_style=2), BANK_DZ + 0.01, "#a39680"),
        ("water", line.buffer(WATER_W / 2, cap_style=2), WATER_DZ, "#6d8794"),
    ):
        g2 = g.difference(lane).difference(hs)
        if not g2.is_empty:
            m.drape(mat, g2, dz, step, tint)
    if fine:
        for t in np.linspace(0.06, 0.94, 7):
            p = line.interpolate(float(t) * line.length)
            x, y = p.x + r.uniform(-1.1, 1.1), p.y + r.uniform(-0.6, 0.6)
            if not _ok(x, y, bx, hs, sf):
                continue
            s = r.uniform(0.22, 0.5)
            m.box("concrete", (x, y, ground(x, y) + s * 0.25), (s * 1.4, s, s * 0.7), r.uniform(0, 180), "#98948a")

    # ---- worn gravel connectors: every door down to the old path along the south edge
    band = sf.get("path_unpaved")
    if band is not None and not band.is_empty:
        for b in homes:
            p, n, e = _door(b)
            tp = nearest_points(band, Point(p))[1]
            if math.dist(p, (tp.x, tp.y)) < 2.0:
                continue                      # the door already stands on the path
            mid = LineString([p, (tp.x, tp.y)]).interpolate(0.5)
            px, py = -(tp.y - p[1]), (tp.x - p[0])
            pl = math.hypot(px, py) or 1
            off = r.uniform(-2.2, 2.2)
            mx, my = mid.x + px / pl * off, mid.y + py / pl * off
            _ribbon(m, [p, (mx, my), (tp.x, tp.y)], PATH_W, "gravel", PATH_DZ, "#c3b9a3", step, r, fine, lane, hs)

    # ---- gravel clearings in front of the doors
    if fine:
        for b in homes:
            p, n, e = _door(b)
            x, y = p[0] + n[0] * 1.1, p[1] + n[1] * 1.1
            g = Point(x, y).buffer(CLEAR_R).difference(lane).difference(hs)
            if not g.is_empty:
                m.drape("gravel", g, PATH_DZ, step, "#c0b6a0")

    # ---- one clothes line in a back garden, between the trees
    if fine and homes:
        for b in r.sample(homes, min(2, len(homes))):
            p, n, e = _door(b)
            ring = np.asarray(b.ring, float)
            t = ring @ np.asarray(n, float)
            c = ring.mean(axis=0)
            for off, half in ((2.4, 2.0), (3.4, 1.5)):
                back = c - np.asarray(n, float) * ((t.max() - t.min()) / 2 + off)
                perp = np.array([-n[1], n[0]])
                p0, p1 = tuple(back + perp * half), tuple(back - perp * half)
                if all(_ok(*q, bx, hs, sf) for q in (p0, p1)):
                    _clothesline(m, p0, p1, r, bx, hs, sf)
                    break


def place(cell):
    r = rng(cell, "place")
    x, y, rot = -4231.6, -3584.6, 210      # under the tree, by the old path
    if R.in_lane(x, y) or any(b.poly().contains(Point(x, y)) for b in D.buildings):
        return
    yield "furniture/bench_iron", x, y, ground(x, y), rot + r.uniform(-5, 5), 1.0