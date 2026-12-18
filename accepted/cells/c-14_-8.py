"""Cell c-14_-8 (Kiliite north-east, the 719th / 781st lane and Синята скала):
front gardens get worn paths from the front door to the pavement, low wire /
plaster / picket fences with gates where the path crosses; the two garages and
the shed get concrete / gravel aprons at their doors (one with oil stains);
clothes lines in the back yards; a bin and a bench by the garage court.  Every
path is computed from the mapped door edge, clipped out of the lane and the
house footprints; every post, gate leaf and pole is validated before drawing.
Heights from ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W = 1.2
PAV_DZ = 0.15
GRAV_DZ = 0.09
FENCE_H = 1.1
GATE_W = 2.6
FENCE_SET = 0.8
FENCE_LEN = 3.0
ROAD_MAX = 26.0
EDGE_SET = 2.5
APRON_D = 2.4         # apron depth from the door wall
APRON_W = 4.6         # apron width across the door
WIRE = ("#84898e", "#7d8288", "#8a8d90")
WOOD_G = "#7a6a56"
PLASTER = ("#cfc4ae", "#c9c2b2", "#d6ccb6", "#bfb6a4")
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")


def _door(b):
    """(point, outward normal, edge record) of the main edge - where the door is."""
    e = b.main_edge()
    i = e["i"]
    ring = b.ring
    a, c = ring[i], ring[(i + 1) % len(ring)]
    return ((a[0] + c[0]) / 2.0, (a[1] + c[1]) / 2.0), tuple(e["normal"]), e


def _masks(cell):
    """The checker's view of this corner: lane area, house solids, road lines."""
    bx = cell_box(cell)
    near = bx.buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable()
                              if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
                             or [shapely.Point(1e9, 1e9)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
                           or [shapely.Point(1e9, 1e9)])
    roads = [R.line(r) for r in R.drivable()
             if not r["tunnel"] and not r["bridge"] and R.line(r).distance(bx) < 80]
    return bx, lane, hs, roads


def _ok(x, y, bx, hs, sf):
    """May a post / pole stand here? inside the cell, out of the lane, out of the houses."""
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
    """A worn path: the ribbon clipped out of lane and footprints, then pours."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1).difference(lane).difference(hs)
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 12))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.7, 1.6)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if not poly.is_empty and poly.area > 0.3:
            m.drape(mat, poly, dz + 0.02, 2, r.choice(("#b2aea4", "#a8a49a", "#d6d2c8")))


def _fence_run(m, p0, p1, kind, col, r):
    """One fence run: posts + wires, or a low plaster wall, or pickets."""
    L = math.dist(p0, p1)
    n = max(2, int(math.ceil(L / 2.3)))
    P = [(p0[0] + (p1[0] - p0[0]) * k / n, p0[1] + (p1[1] - p0[1]) * k / n) for k in range(n + 1)]
    Z = [ground(x, y) for x, y in P]
    if kind == "wall":
        m.sweep("plaster", [(-.08, 0), (.08, 0), (.08, .55), (-.08, .55)], P, z=Z, closed=True, color=col)
        m.sweep("concrete", [(-.1, .55), (.1, .55), (.1, .63), (-.1, .63)], P, z=Z, closed=True, color="#b3aea5")
        return
    for (x, y), z in zip(P, Z):                                    # posts
        m.box("concrete", (x, y, z + FENCE_H / 2 - 0.05), (0.08, 0.08, FENCE_H + 0.1), 0, "#a9a49b")
    for h in (0.45, 0.8, 1.05):
        m.tube("metal_dark", [(x, y, z + h) for (x, y), z in zip(P, Z)], 0.012, 4, col)
    if kind == "picket":
        d = np.asarray([p1[0] - p0[0], p1[1] - p0[1]], float) / L
        ang = math.degrees(math.atan2(d[1], d[0]))
        k = max(2, int(L / 0.3))
        for i in range(k + 1):
            x, y = p0[0] + d[0] * L * i / k, p0[1] + d[1] * L * i / k
            m.box("wood", (x, y, ground(x, y) + 0.6), (0.06, 0.03, 1.2), ang, WOOD_G)


def _gate(m, c, u, gs, r, ok):
    """Concrete posts at the gap ends + one open wooden leaf; only what validates."""
    posts = [(c[0] + u[0] * s * GATE_W / 2, c[1] + u[1] * s * GATE_W / 2) for s in (-1, 1)]
    if not all(ok(x, y) for x, y in posts):
        return
    for x, y in posts:
        m.box("concrete", (x, y, ground(x, y) + 0.55), (0.1, 0.1, 1.2), 0, "#b0aca3")
    if r.random() >= 0.75:
        return
    ang = math.atan2(u[1], u[0]) + gs * 0.7
    ca, sa = math.cos(ang), math.sin(ang)
    hx, hy = c[0] + u[0] * GATE_W / 2 * 0.9, c[1] + u[1] * GATE_W / 2 * 0.9
    cx, cy = hx + ca * 0.55, hy + sa * 0.55                        # leaf centre, 1.1 m long
    corners = [(cx + ca * a * 0.55 - sa * b * 0.03, cy + sa * a * 0.55 + ca * b * 0.03)
               for a in (-1, 1) for b in (-1, 1)]
    if not all(ok(x, y) for x, y in corners):
        return
    m.box("wood", (cx, cy, ground(cx, cy) + 0.5), (1.1, 0.05, 0.95), math.degrees(ang),
          WOOD_G if r.random() < .6 else "#6d7073")


def _clothesline(m, p0, p1, r, bx, hs, sf):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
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


def _backyard(b, off, half):
    """A clothes-line pair in the back garden: opposite the front door."""
    p, n, e = _door(b)
    ring = np.asarray(b.ring, float)
    t = ring @ np.asarray(n, float)
    c = ring.mean(axis=0)
    back = c - np.asarray(n, float) * ((t.max() - t.min()) / 2 + off)
    perp = np.array([-n[1], n[0]])
    return tuple(back + perp * half), tuple(back - perp * half)


def _apron(m, b, r, step, lane, hs, fine):
    """Concrete or gravel apron at a garage / shed door, clipped out of lane and walls."""
    p, n, e = _door(b)
    perp = (-n[1], n[0])
    a = (p[0] + n[0] * 0.12, p[1] + n[1] * 0.12)
    c = (p[0] + n[0] * (APRON_D + 0.12), p[1] + n[1] * (APRON_D + 0.12))
    poly = Polygon([
        (a[0] + perp[0] * APRON_W / 2, a[1] + perp[1] * APRON_W / 2),
        (c[0] + perp[0] * APRON_W / 2, c[1] + perp[1] * APRON_W / 2),
        (c[0] - perp[0] * APRON_W / 2, c[1] - perp[1] * APRON_W / 2),
        (a[0] - perp[0] * APRON_W / 2, a[1] - perp[1] * APRON_W / 2)]).difference(lane).difference(hs)
    if poly.is_empty:
        return
    gravel = b["height"] < 2.7
    mat, tint, dz = ("gravel", "#c3b9a3", GRAV_DZ) if gravel else ("concrete", "#a9a59d", 0.13)
    m.drape(mat, poly, dz, step, tint)
    if fine and not gravel:
        for _ in range(2):                                          # old oil stains
            q = poly.representative_point()
            x = q.x + r.uniform(-1.2, 1.2)
            y = q.y + r.uniform(-0.8, 0.8)
            s = r.uniform(0.25, 0.55)
            stain = shapely.Point(x, y).buffer(s, resolution=6).intersection(poly)
            if not stain.is_empty and stain.area > 0.05:
                m.drape("concrete", stain, 0.15, 2, r.choice(("#8f8b83", "#b6b2aa")))


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "lane")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    sf = surfaces(cell)
    bx, lane, hs, roads = _masks(cell)
    allb = sorted([b for b in D.buildings if b.cell == cell], key=lambda b: b["id"])
    homes = [b for b in allb if b["height"] > 3.2]
    others = [b.poly() for b in D.buildings if b.poly().intersects(bx.buffer(30))]

    # garage / shed aprons at the door
    for b in allb:
        if b["height"] <= 3.2:
            _apron(m, b, r, step, lane, hs, fine)

    x0, y0, x1, y1 = bx.bounds
    for b in homes:
        p, n, e = _door(b)
        if not (x0 - 1.0 <= p[0] <= x1 + 1.0 and y0 - 1.0 <= p[1] <= y1 + 1.0):
            continue                                              # its street is over the cell line
        if not roads:
            break
        P = Point(p)
        L = min(roads, key=lambda q: q.distance(P))
        if L.distance(P) > ROAD_MAX:
            continue
        rp = L.interpolate(L.project(P))
        if (rp.x - p[0]) * n[0] + (rp.y - p[1]) * n[1] <= 0.5:
            continue                                              # the door must face the road
        line = LineString([p, (rp.x, rp.y)])
        if any(q.buffer(0.2).intersects(line) for q in others if not q.equals(b.poly())):
            continue                                              # no path through a neighbour's garden
        S = None
        for t in np.arange(0.0, line.length, 0.4):
            f = line.interpolate(float(t))
            if R.in_lane(f.x, f.y, 0.25):
                S = line.interpolate(max(0.0, float(t) - 0.9))
                break
        if S is None or math.dist(p, (S.x, S.y)) < 2.2:
            continue
        if not (x0 + 1.0 <= S.x <= x1 - 1.0 and y0 + 1.0 <= S.y <= y1 - 1.0):
            continue                                              # the pavement is over the cell line
        mat, tint, dz = r.choice([("paving_slab", "#b6b2aa", PAV_DZ), ("gravel", "#c3b9a3", GRAV_DZ)])
        _ribbon(m, [p, (S.x, S.y)], PATH_W, mat, dz, tint, step, r, fine, lane, hs)
        if not fine:
            continue
        # low fence flanking the path, gate where it crosses
        dx, dy = S.x - p[0], S.y - p[1]
        dl = math.hypot(dx, dy) or 1
        dx, dy = dx / dl, dy / dl
        C = (S.x - dx * FENCE_SET, S.y - dy * FENCE_SET)
        u = (-dy, dx)
        kind = r.choices(("wire", "wall", "picket"), (5, 4, 2))[0]
        col = r.choice(WIRE) if kind == "wire" else r.choice(PLASTER)
        ok = lambda x, y: _ok(x, y, bx, hs, sf)
        for s in (-1, 1):
            a = (C[0] + u[0] * s * GATE_W / 2, C[1] + u[1] * s * GATE_W / 2)
            b2 = (C[0] + u[0] * s * (GATE_W / 2 + FENCE_LEN), C[1] + u[1] * s * (GATE_W / 2 + FENCE_LEN))
            if not all(ok(a[0] + (b2[0] - a[0]) * t, a[1] + (b2[1] - a[1]) * t) for t in (0, .25, .5, .75, 1)):
                continue
            _fence_run(m, a, b2, kind, col, r)
        _gate(m, C, u, 1, r, ok)

    # clothes lines in the back gardens
    if fine:
        for b in r.sample(homes, min(5, len(homes))):
            for off, half in ((2.4, 2.0), (3.4, 1.5)):
                p0, p1 = _backyard(b, off, half)
                if all(_ok(*q, bx, hs, sf) for q in (p0, p1)):
                    _clothesline(m, p0, p1, r, bx, hs, sf)
                    break


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bin_steel", -4514.6, -3079.2, 20),       # garage court
        ("furniture/bench_iron", -4512.8, -3073.6, 90),      # by the tree north of the garage
    ):
        if R.in_lane(x, y) or any(b.poly().contains(Point(x, y)) for b in D.buildings):
            continue
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 1.0