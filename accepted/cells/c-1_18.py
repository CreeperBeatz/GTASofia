"""The mahala of c-1_18: front gardens, worn paths and back yards.

The house module and ground.barriers already put a fence where a yard touches
the pavement; this file does what is missing on the dirt streets and behind the
houses: a fence at the street edge where no yard fence exists, a worn soil path
from the gate to every front door, clothes lines, wood stacks, vegetable patches
and a few fruit trees in the yards.  Everything follows ground(x, y) and stays
out of the traffic lanes and out of the buildings.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as RO

# ---------------------------------------------------------------- sizes (m)
FENCE_STEP = 2.5          # terrain-following step of a fence run
FENCE_H = {"picket": (1.25, 1.55), "bars": (1.45, 1.75), "wall": (1.5, 1.9)}
GATE_W = 2.4              # opening in the fence at the front door
FENCE_MAX = 7.0           # fence never stands further than this from the wall
PATH_W = 1.1              # worn soil path from gate to door
PATH_DZ = 0.07            # above the yard pads (0.02-0.06), below the pavement (0.13)
LANE_MARGIN = 1.2         # fence line stands this far outside the lane buffer
POST = 0.09               # fence post thickness
LOG_R = 0.13              # firewood log radius
VEG = (5.0, 3.0)          # vegetable patch size

WOOD = ["#8a6f52", "#97795a", "#7d6549", "#a08462", "#6f5a42"]
PLASTER = ["#c9c2b2", "#b9b5aa", "#cfc8b8", "#aca89e"]
BARS = ["#84898e", "#7d8288", "#8b8274"]
CLOTH = ["#c9c6bc", "#8b98a5", "#a5766a", "#7d8a77", "#b9b3a4"]


def _gz(P):
    """z of a list of (x, y) points on the terrain."""
    P = np.asarray(P, dtype=float)
    return ground(P[:, 0], P[:, 1]) if len(P) else np.zeros(0)


def _in_box(cell, x, y):
    """True inside the cell box (+2 m, what the checker allows)."""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return x0 - 2 <= x <= x1 + 2 and y0 - 2 <= y <= y1 + 2


def _free(cell, x, y, hp, mapped, rails, lane=0.1, bld=0.3, rail=4.0, mp=1.0):
    """True where a post / panel corner may stand: in the box, out of the lanes
    (the checker's own margin), out of the buildings and away from rails and walls."""
    if not _in_box(cell, x, y):
        return False
    if RO.in_lane(x, y, margin=lane):
        return False
    pt = Point(x, y)
    if any(h.buffer(-bld).contains(pt) for h in hp):
        return False
    return all(rp.distance(pt) > rail for rp in rails) and all(m.distance(pt) > mp for m in mapped)


def _ds(m, mat, a, b, c, d, color=None):
    """One quad seen from both sides (a fence panel is never a wall)."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, a, d, c, b, color)


def _post(m, x, y, h, color, w=POST):
    z = ground(x, y)
    m.box("wood", (x, y, z + h / 2 - 0.1), (w, w, h + 0.2), color=color, bottom=False)


# ---------------------------------------------------------------- one fence run
def _run(m, P, lod, r):
    """A fence run: P = (x, y) polyline. Type, height and colour from r."""
    kind = r.choices(("picket", "bars", "wall"), (42, 26, 32))[0]
    h = r.uniform(*FENCE_H[kind])
    z = _gz(P)
    if lod:                                   # far: one flat strip, no parts
        col = {"picket": "#8fae94", "bars": "#84898e", "wall": r.choice(PLASTER)}[kind]
        for (x0, y0), (x1, y1), z0, z1 in zip(P[:-1], P[1:], z[:-1], z[1:]):
            m.quad("flat", (x0, y0, z0), (x1, y1, z1), (x1, y1, z1 + h), (x0, y0, z0 + h), col)
            m.quad("flat", (x0, y0, z0), (x0, y0, z0 + h), (x1, y1, z1 + h), (x1, y1, z1), col)
        return
    if kind == "wall":
        col = r.choice(PLASTER)
        for (p, q), zp, zq in zip(zip(P[:-1], P[1:]), z[:-1], z[1:]):
            _ds(m, "plaster", (p[0], p[1], zp), (q[0], q[1], zq), (q[0], q[1], zq + h), (p[0], p[1], zp + h), col)
            _ds(m, "plaster", (p[0], p[1], zp + h), (q[0], q[1], zq + h), (q[0], q[1], zq + h + 0.06), (p[0], p[1], zp + h + 0.06), "#9d968c")
        for p, zp in zip(P, z):
            _post(m, p[0], p[1], h + 0.06, "#9d968c", 0.12)
        return
    col = r.choice(BARS if kind == "bars" else WOOD)
    rails = []
    for lvl in (h - 0.12, h * 0.45):
        rails.append([(p[0], p[1], zp + lvl) for p, zp in zip(P, z)])
    step = 0.5 if kind == "bars" else 0.22          # bar pitch / plank pitch along the run
    if kind == "bars":
        for line in rails:
            m.tube("metal", line, 0.022, 4, color=col)
    else:
        for line in rails:
            m.tube("wood", line, 0.03, 4, color=col)
    # the vertical parts: planks (solid) or bars (see-through)
    n_bar = 0
    for (p, q), zp, zq in zip(zip(P[:-1], P[1:]), z[:-1], z[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        n = max(1, int(L / step))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            if kind == "bars":
                x, y = p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0
                zz = zp + (zq - zp) * t0
                n_bar += 1
                _ds(m, "metal", (x - 0.012, y - 0.012, zz + 0.15), (x + 0.012, y + 0.012, zz + 0.15),
                    (x + 0.012, y + 0.012, zz + h), (x - 0.012, y - 0.012, zz + h), col)
            else:
                w = 0.055                                   # plank half width along the run
                ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
                a0 = (p[0] + ux * L * t0 - uy * w, p[1] + uy * L * t0 + ux * w)
                a1 = (p[0] + ux * L * t1 - uy * w, p[1] + uy * L * t1 + ux * w)
                a2 = (p[0] + ux * L * t1 + uy * w, p[1] + uy * L * t1 - ux * w)
                a3 = (p[0] + ux * L * t0 + uy * w, p[1] + uy * L * t0 - ux * w)
                za = zp + (zq - zp) * t0
                _ds(m, "wood", (a0[0], a0[1], za), (a1[0], a1[1], za), (a1[0], a1[1], za + h), (a0[0], a0[1], za + h), col)
    if kind != "bars":
        for p, zp in zip(P, z):
            _post(m, p[0], p[1], h + 0.08, r.choice(WOOD), 0.1)


def _gate(m, c, ang, r):
    """Two gate posts and, half the time, one open leaf. c = (x, y) of the gate centre."""
    cx, cy = c
    for u in (-GATE_W / 2, GATE_W / 2):
        _post(m, cx + u * math.cos(ang), cy + u * math.sin(ang), 1.6, "#9d968c", 0.12)
    if r.random() < 0.5:                                   # one leaf standing open
        w = GATE_W / 2 - 0.15
        px, py = cx - GATE_W / 2 * math.cos(ang), cy - GATE_W / 2 * math.sin(ang)
        qx, qy = px + w * math.cos(ang + 0.9), py + w * math.sin(ang + 0.9)
        z = ground(px, py) + 0.05
        _ds(m, "wood", (px, py, z), (qx, qy, z), (qx, qy, z + 1.3), (px, py, z + 1.3), r.choice(WOOD))


# ---------------------------------------------------------------- back yard bits
def _cloth_line(m, P, r, ok):
    z = _gz(P)
    if not ok(P):
        return
    for (p, zp) in zip(P, z):
        m.tube("metal", [(p[0], p[1], zp - 0.1), (p[0], p[1], zp + 1.75)], 0.03, 4, "#8b8f94")
    m.tube("metal", [(p[0], p[1], zp + 1.7) for p, zp in zip(P, z)], 0.012, 3, "#a9adb2")
    L = sum(math.dist(a, b) for a, b in zip(P[:-1], P[1:]))
    n = max(1, int(L / 3.5))
    for k in range(n):
        t = (k + 0.5) / n
        c = LineString(P).interpolate(t * L)
        zz = ground(c.x, c.y) + 1.66
        w, h = 0.55, r.uniform(0.7, 1.0)
        ux, uy = math.cos(r.uniform(0, 3.14)), math.sin(r.uniform(0, 3.14))
        if not ok([(c.x - ux * w, c.y - uy * w), (c.x + ux * w, c.y + uy * w)]):
            continue
        _ds(m, "fabric", (c.x - ux * w, c.y - uy * w, zz), (c.x + ux * w, c.y + uy * w, zz),
            (c.x + ux * w * 0.9, c.y + uy * w * 0.9, zz - h), (c.x - ux * w * 0.9, c.y - uy * w * 0.9, zz - h), r.choice(CLOTH))


def _wood_stack(m, c, r, ok):
    z = ground(*c)
    ux, uy = math.cos(r.uniform(0, 3.14)), math.sin(r.uniform(0, 3.14))
    logs = [(c[0] - uy * o, c[1] + ux * o) for o in (0, 0.26, -0.26, 0.52, -0.52)]
    if not ok([pt for x, y in logs for pt in ((x - ux * 0.45, y - uy * 0.45), (x + ux * 0.45, y + uy * 0.45))]):
        return
    for row in range(3):
        for k in range(3 - (row == 2)):
            o = (k - (2 - row) / 2.0) * 0.26
            x, y = c[0] - uy * o, c[1] + ux * o
            zz = z + LOG_R + row * 0.24
            m.tube("bark", [(x - ux * 0.45, y - uy * 0.45, zz), (x + ux * 0.45, y + uy * 0.45, zz)], LOG_R, 5, r.choice(["#8a6f52", "#7d6549", "#97795a"]))


def _veg(m, c, ang, r, ok):
    a, b = VEG
    ca, sa = math.cos(ang), math.sin(ang)
    ring = [(c[0] + ux * ca - uy * sa, c[1] + ux * sa + uy * ca) for ux, uy in ((-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2))]
    rows = [(c[0] - o * sa, c[1] + o * ca) for o in [-b / 2 + b * (k + 0.5) / 4 for k in range(4)]]
    ends = [(x - ca * (a - 0.3) / 2, y - sa * (a - 0.3) / 2) for x, y in rows] + [(x + ca * (a - 0.3) / 2, y + sa * (a - 0.3) / 2) for x, y in rows]
    if not ok(ring + ends):
        return
    m.drape("soil", Polygon(ring), 0.05, 1.5)
    for x, y in rows:
        m.box("soil", (x, y, ground(x, y) + 0.09), (a - 0.3, 0.22, 0.12), rot=math.degrees(ang), color="#6b5a41", bottom=False)


def _path(m, pts, r):
    """Worn soil path: one quad per 1 m segment on the terrain."""
    ls = LineString(pts)
    L = ls.length
    n = max(2, int(L / 1.0))
    w = PATH_W * r.uniform(0.85, 1.1)
    for k in range(n):
        p = ls.interpolate(L * k / n)
        q = ls.interpolate(L * (k + 1) / n)
        ux, uy = q.x - p.x, q.y - p.y
        l = math.hypot(ux, uy) or 1e-9
        nx, ny = -uy / l * w / 2, ux / l * w / 2
        a, b = (p.x + nx, p.y + ny), (q.x + nx, q.y + ny)
        c, d = (q.x - nx, q.y - ny), (p.x - nx, p.y - ny)
        za, zb = ground(*a) + PATH_DZ, ground(*b) + PATH_DZ
        m.quad("soil", (a[0], a[1], za), (b[0], b[1], zb), (c[0], c[1], ground(*c) + PATH_DZ), (d[0], d[1], ground(*d) + PATH_DZ), None if r.random() < 0.5 else "#8d7c62")


# ---------------------------------------------------------------- entry points
def build(cell, m, lod):
    sf = surfaces(cell)
    pav = sf.get("pavement")
    pb = pav.buffer(0.9) if pav is not None and not pav.is_empty else None
    yards = sf.get("yard")
    ypolys = [g for g in (shapely.get_parts(yards) if yards is not None and not yards.is_empty else []) if g.geom_type == "Polygon"]
    mapped = [LineString(l["pts"]) for l in D.in_cell("lines", cell) if str(l.get("kind", "")).startswith("barrier=")]
    rails = [LineString([p[:2] for p in r["pts"]]) for r in D.roads if r["kind"].startswith("rail")]
    shapely.prepare(mapped or [])
    nb = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    hp = [Polygon(b.ring) for b in D.buildings if Polygon(b.ring).intersects(nb)]
    shapely.prepare(hp)
    car = sf.get("carriageway")
    paved = shapely.union_all([g for g in (car, pav) if g is not None and not g.is_empty]) if (car or pav) else None
    if paved is not None and not paved.is_empty:
        shapely.prepare(paved)

    for b in D.in_cell("buildings", cell):
        r = rng(b.id, "c18")
        ring = b.ring
        free = [e for e in b["edges"] if e["party"] < 0.5 and e.get("road") and e["road_dist"] < 30 and e["len"] >= 3.0]
        if not free:
            continue
        e = min(free, key=lambda e: e["road_dist"])
        i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        n = np.array(e["normal"], dtype=float)
        # the fence sits just behind the edge of the pavement / carriageway: 0.6 m
        # short of the paved area, measured from the wall, capped at FENCE_MAX
        door = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        F = shapely.distance(Point(door), paved) - 0.6 if paved is not None and not paved.is_empty else e["road_dist"] - 3.6
        F = min(F, FENCE_MAX)
        if 1.4 <= F <= 7.0:
            # a fence at the street edge - unless ground.barriers fenced this frontage already
            a0 = (p[0] + n[0] * F, p[1] + n[1] * F)
            a1 = (q[0] + n[0] * F, q[1] + n[1] * F)
            ls = LineString([a0, a1])
            ok = True
            if pb is not None:
                for y in ypolys:
                    bd = y.boundary
                    for bl in (bd.geoms if bd.geom_type == "MultiLineString" else [bd]):
                        if bl.geom_type == "LineString" and bl.intersection(pb).length > 1.0 and ls.distance(bl) < 1.6:
                            ok = False
            if ok:
                for mp in mapped:
                    if ls.distance(mp) < 1.3:
                        ok = False
            if ok:
                for rp in rails:
                    if ls.distance(rp) < 5.0:
                        ok = False
            if ok:
                np_ = max(2, int(math.ceil(ls.length / FENCE_STEP)))
                P = [(ls.interpolate(ls.length * k / np_).x, ls.interpolate(ls.length * k / np_).y) for k in range(np_ + 1)]
                if not all(_free(cell, x, y, hp, mapped, rails) for x, y in P):
                    ok = False
            if ok:
                # gate gap in the middle, at the door
                t = ls.project(Point(door))
                g0, g1 = max(0.4, t - GATE_W / 2), min(ls.length - 0.4, t + GATE_W / 2)
                pieces = [(0, g0), (g1, ls.length)] if g1 - g0 < ls.length - 0.8 else [(0, ls.length)]
                for u0, u1 in pieces:
                    if u1 - u0 < 0.6:
                        continue
                    k = max(2, int(math.ceil((u1 - u0) / FENCE_STEP)))
                    Q = [(ls.interpolate(u0 + (u1 - u0) * j / k).x, ls.interpolate(u0 + (u1 - u0) * j / k).y) for j in range(k + 1)]
                    _run(m, Q, lod, rng(b.id, "fence", u0))
                if not lod and g1 - g0 >= 1.2:
                    ang = math.atan2(a1[1] - a0[1], a1[0] - a0[0])
                    gp = ls.interpolate(t)
                    if all(_free(cell, gp.x + u * math.cos(ang), gp.y + u * math.sin(ang), hp, mapped, rails) for u in (-GATE_W / 2, GATE_W / 2)):
                        _gate(m, (gp.x, gp.y), ang, rng(b.id, "gate"))
                gp2 = ls.interpolate(t)
                if lod == 0 and _in_box(cell, gp2.x, gp2.y) and _in_box(cell, *door):
                    _path(m, [(gp2.x, gp2.y), door], rng(b.id, "path"))
        # back yard: clothes line, wood stack, vegetable patch
        if lod == 0:
            back = [ed for ed in b["edges"] if ed["party"] < 0.5 and ed["len"] >= 4.0 and not ed.get("road")]
            if back and r.random() < 0.8:
                ed = min(back, key=lambda ed: ed["len"])
                i2 = ed["i"]
                p2, q2 = ring[i2], ring[(i2 + 1) % len(ring)]
                n2 = np.array(ed["normal"], dtype=float)
                mid = ((p2[0] + q2[0]) / 2, (p2[1] + q2[1]) / 2)
                for tries in range(3):
                    off = 2.5 + tries * 1.5
                    c = (mid[0] + n2[0] * off, mid[1] + n2[1] * off)
                    if not _free(cell, c[0], c[1], hp, mapped, rails, lane=0.3, rail=4.0, mp=0.6):
                        continue
                    ang = math.atan2(q2[1] - p2[1], q2[0] - p2[0])
                    ok = lambda pts: all(_free(cell, x, y, hp, mapped, rails, lane=0.3, mp=0.6) for x, y in pts)
                    pick = r.random()
                    if pick < 0.4:
                        Lc = min(ed["len"] - 1.0, 6.0)
                        P = [(mid[0] + n2[0] * off - math.cos(ang) * Lc / 2 + math.cos(ang) * Lc * k / 2,
                              mid[1] + n2[1] * off - math.sin(ang) * Lc / 2 + math.sin(ang) * Lc * k / 2) for k in range(3)]
                        before = m.tris
                        _cloth_line(m, P, rng(b.id, "cloth"), ok)
                        if m.tris > before:
                            break
                    elif pick < 0.75:
                        before = m.tris
                        _wood_stack(m, c, rng(b.id, "wood"), ok)
                        if m.tris > before:
                            break
                    else:
                        before = m.tris
                        _veg(m, c, ang, rng(b.id, "veg"), ok)
                        if m.tris > before:
                            break


def place(cell):
    """Fruit trees and shrubs in the front and back yards."""
    nb = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    hp = [Polygon(b.ring) for b in D.buildings if Polygon(b.ring).intersects(nb)]
    shapely.prepare(hp)
    rails = [LineString([p[:2] for p in r["pts"]]) for r in D.roads if r["kind"].startswith("rail")]
    for b in D.in_cell("buildings", cell):
        r = rng(b.id, "tree18")
        for e in [e for e in b["edges"] if e["party"] < 0.5 and e["len"] >= 4.0][:3]:
            if r.random() > 0.4:
                continue
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            n = np.array(e["normal"], dtype=float)
            t = r.uniform(0.25, 0.75)
            x, y = p[0] + (q[0] - p[0]) * t + n[0] * r.uniform(2.5, 5.0), p[1] + (q[1] - p[1]) * t + n[1] * r.uniform(2.5, 5.0)
            if not _in_box(cell, x, y) or RO.in_lane(x, y, margin=0.2) or any(h.buffer(0.5).contains(Point(x, y)) for h in hp):
                continue
            if any(rp.distance(Point(x, y)) < 5.0 for rp in rails):
                continue
            if r.random() < 0.7:
                h = r.uniform(3.2, 5.0)
                yield "trees/fruit", x, y, ground(x, y), r.uniform(0, 360), h / 5.5
            else:
                yield "trees/shrub", x, y, ground(x, y), r.uniform(0, 360), r.uniform(0.7, 1.2)