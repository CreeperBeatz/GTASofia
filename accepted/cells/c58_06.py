"""c58_06 - yard of the Unitrade 2002 recycling plant and the last old houses of the
refinery settlement, NPZ Iskar north. Scrap heaps, tyre stacks, bales, a sheet-steel
fence with a gate and a guard post, worn gravel paths, parked work vans."""
import math
import numpy as np
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# the whole quarter sits on a grid turned ~47 deg: P along 48 deg, Q along 136 deg
PX, PY = math.cos(math.radians(48)), math.sin(math.radians(48))
QX, QY = math.cos(math.radians(136)), math.sin(math.radians(136))

PANELC = ["#9aa0a2", "#8d9490", "#a5a59b", "#7f8a84", "#9d9384", "#8a8f8c", "#a29a8c", "#94897b"]
DRUMC = ["#7d5a40", "#6e7a72", "#8a8f8c", "#96897a", "#5f6d74", "#84705a"]
BALEC = ["#6e6a66", "#7c6a54", "#5f6d74", "#84705a"]


def _g(x, y):
    return float(ground(x, y))


def _trees(cell):
    return [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]


def _ok(cell, x, y, bpolys, trees, lane=True, tree_gap=2.0):
    """Free open ground: inside the cell, out of buildings, out of traffic lanes, clear of trunks."""
    b = cell_box(cell).bounds
    if not (b[0] + .6 <= x <= b[2] - .6 and b[1] + .6 <= y <= b[3] - .6):
        return False
    p = Point(x, y)
    if any(g.distance(p) < .4 for g in bpolys):
        return False
    if lane and R.in_lane(x, y):
        return False
    return all((x - tx) ** 2 + (y - ty) ** 2 > tree_gap ** 2 for tx, ty in trees)


def face_quad(m, mat, cx, cy, z0, z1, f, w, h, color=None, uv=None):
    """Vertical quad centred on (cx, cy) between z0..z1, facing the horizontal direction f=(fx, fy)."""
    fx, fy = f
    wx, wy = -fy, fx                                  # width axis: left of f
    a = (cx - wx * w / 2, cy - wy * w / 2, z0)
    b = (cx + wx * w / 2, cy + wy * w / 2, z0)
    c = (cx + wx * w / 2, cy + wy * w / 2, z0 + h)
    d = (cx - wx * w / 2, cy - wy * w / 2, z0 + h)
    m.quad(mat, a, b, c, d, color=color, uv=uv)


def _zsurf(x, y, sf):
    z = _g(x, y)
    for k in ("pavement", "path_paved", "cycleway", "steps"):
        if k in sf and sf[k].contains(Point(x, y)):
            return z + .13
    return z


def sheet_fence(m, pts, r, h=2.0):
    """Patchwork of old sheet-steel panels on steel posts along a 2D polyline."""
    for i in range(len(pts) - 1):
        a0 = np.asarray(pts[i], float); b0 = np.asarray(pts[i + 1], float)
        L = float(np.hypot(*(b0 - a0)))
        if L < .4:
            continue
        d = (b0 - a0) / L
        nseg = max(1, int(round(L / 2.6)))
        for k in range(nseg + 1):
            u = L * k / nseg; a = a0 + d * u; za = _g(*a)
            hh = h + (r.uniform(-.15, .1) if k < nseg else 0)
            m.box("metal_dark", (a[0], a[1], za + hh / 2 - .05), (.08, .08, hh),
                  rot=math.degrees(math.atan2(d[1], d[0])), color=r.choice(["#5f564c", "#6e6a66", "#7a6a58"]))
            if k == nseg:
                break
            b = a0 + d * (u + L / nseg)
            m.sweep("metal", [(-.03, .12), (-.03, hh - .1), (.03, hh - .1), (.03, .12)],
                    [a, b], z=lambda xs, ys: ground(xs, ys), closed=True, color=r.choice(PANELC))


def drum(m, x, y, r, z=None):
    m.revolve("metal", [(0, 0), (.285, 0), (.285, .86), (0, .86)], (x, y, _g(x, y) if z is None else z),
              8, r.choice(DRUMC))


def drum_stack(m, x, y, r, n=3):
    for i in range(n):
        drum(m, x + r.uniform(-.12, .12) * i, y + r.uniform(-.12, .12) * i, r, _g(x, y) + i * .86)


def tyre_stack(m, x, y, r, n=4):
    z = _g(x, y)
    for i in range(n):
        m.revolve("rubber", [(0, z + i * .23), (.44, z + i * .23), (.44, z + i * .23 + .23), (0, z + i * .23 + .23)],
                  (x + r.uniform(-.06, .06), y + r.uniform(-.06, .06), 0), 8, "#232527")


def scrap_heap(m, x, y, rad, hgt, r):
    """Two jammed prisms of baled and loose scrap with a few pipe ends sticking out."""
    z = _g(x, y)
    for tier, (f0, f1, col) in enumerate(((1.0, .62, "#6e6a66"), (.66, .3, "#7c6a54"))):
        ring = []
        n = 9
        for k in range(n):
            a = 2 * math.pi * k / n + r.uniform(-.2, .2)
            rr = rad * f0 * r.uniform(.8, 1.15)
            ring.append((x + rr * math.cos(a), y + rr * math.sin(a)))
        m.prism("metal_dark" if tier == 0 else "metal", ring, z + (0 if tier == 0 else hgt * .52),
                z + (hgt * .6 if tier == 0 else hgt), color=col)
    for k in range(r.randint(2, 4)):
        a = r.uniform(0, 2 * math.pi); rr = rad * r.uniform(.3, .8)
        px, py = x + rr * math.cos(a), y + rr * math.sin(a)
        m.tube("metal_dark", [(px, py, z + hgt * .5), (px + r.uniform(-.5, .5), py + r.uniform(-.5, .5), z + hgt * r.uniform(1.0, 1.3))], .09, 5)


def bale(m, x, y, rot, r, z=None):
    m.box("metal_dark", (x, y, (_g(x, y) if z is None else z) + .45), (1.15, .9, .9), rot=rot, color=r.choice(BALEC))


def guard_post(m, x, y, ang, r):
    """Small concrete guard hut with a window band and a flat roof, door and window to the gate."""
    z = _g(x, y); c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    m.box("plaster", (x, y, z + 1.35), (2.6, 2.3, 2.7), rot=ang, color="#b9b5aa")
    m.box("roof_bitumen", (x, y, z + 2.76), (2.9, 2.6, .12), rot=ang, color="#878c8d")
    face_quad(m, "glass", x + c * 1.32, y + s * 1.32, z + 1.5, z + 2.2, (c, s), 1.6, .7, "#3e4e57")
    m.box("metal_dark", (x + c * 1.32 - s * .85, y + s * 1.32 + c * .85, z + 1.05), (.9, .06, 2.1), rot=ang, color="#6e7a72")


def barrier(m, x, y, ang, r):
    """Boom barrier: pedestal, red-white boom laid almost flat across the entrance."""
    z = _g(x, y); c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    m.box("concrete", (x, y, z + .45), (.4, .35, .9), rot=ang, color="#b7b3aa")
    m.box("metal", (x, y, z + .95), (.3, .26, .12), rot=ang, color="#8a8f8c")
    for k in range(3):
        a0 = .3 + k * 1.35; a1 = a0 + 1.33
        m.tube("metal", [(x + c * a0, y + s * a0, z + 1.0), (x + c * a1, y + s * a1, z + 1.02)], .05, 5,
               "#b03a30" if k != 1 else "#e8e6e0")


def comp_sign(m, x, y, ang, text, r):
    """Company name board on two posts, facing the traffic. The atlas has no fascia
    for this firm, so the board reads as sun-faded old paint: no invented lettering."""
    z = _g(x, y); c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    w, h, v0 = 3.6, .9, 1.75
    for u in (-w / 2 + .25, w / 2 - .25):
        m.box("metal_dark", (x - s * u, y + c * u, z + 1.3), (.09, .09, 2.6), rot=ang)
    m.box("plaster", (x, y, z + v0 + h / 2), (w + .12, .1, h + .12), rot=ang + 90, color="#54575b")
    # faded board: pale ground with a few darker strips where the old paint peeled
    face_quad(m, "plaster", x + c * .07, y + s * .07, z + v0, z + v0 + h, (c, s), w, h, color="#c9c4b6")
    for (u0, u1, zz, hh) in ((-1.5, .6, .62, .16), (-1.2, .9, .38, .1), (.2, 1.55, .55, .13)):
        face_quad(m, "plaster", x + c * .085 + (-s) * (u0 + u1) / 2, y + s * .085 + c * (u0 + u1) / 2,
                  z + v0 + zz, z + v0 + zz + hh, (c, s), u1 - u0, hh, color="#a8a294")


def worn_path(m, pts, w=1.5):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape("gravel", g, dz=.09, step=3, color="#b5aea1")


def build(cell, m, lod):
    r = rng(cell, "yard")
    sf = surfaces(cell)
    bpolys = [b.poly() for b in D.buildings if b.cell == cell]
    trees = _trees(cell)

    # ---- the recycling yard: rectangle SW of the big sorting hall, sides on the street grid
    C0 = np.array([9880., -300.]); C1 = C0 + np.array([-QX, -QY]) * 42
    C2 = C1 + np.array([-PX, -PY]) * 30; C3 = C0 + np.array([-PX, -PY]) * 30
    ctr = (C0 + C1 + C2 + C3) / 4
    sides = [(C0, C1), (C1, C2), (C2, C3), (C3, C0)]
    gate_side = 1                                   # SE side, toward the open paved yard
    ga, gb = sides[gate_side]
    gm = (ga + gb) / 2
    out = gm - ctr; out /= np.hypot(*out)
    ang_out = math.degrees(math.atan2(out[1], out[0]))

    if lod > 0:                                     # far: only the worn ground reads
        worn_path(m, [gm + out * 10, gm + out * 3, gm - (C1 - C0) / np.hypot(*(C1 - C0)) * 6, C0 + (C2 - C0) * .45])
        worn_path(m, [(9984, -368), (9962, -352), (9938, -340), gm + out * 8], 1.3)
        return
    gate_w = 5.0
    for (a, b) in sides:
        if (a, b) is not ga:
            sheet_fence(m, [a, b], r)
        else:
            L = float(np.hypot(*(b - a))); d = (b - a) / L
            sheet_fence(m, [a, a + d * ((L - gate_w) / 2)], r)
            sheet_fence(m, [a + d * ((L + gate_w) / 2), b], r)
    # gate posts + sliding gate leaf folded open along the fence
    gd = (gb - ga); Lg = float(np.hypot(*gd)); gd /= Lg
    for u in ((Lg - gate_w) / 2, (Lg + gate_w) / 2):
        p = ga + gd * u
        m.box("metal_dark", (p[0], p[1], _g(*p) + 1.15), (.14, .14, 2.3), rot=ang_out)
    m.box("metal", (ga[0] + gd[0] * 1.9 - out[0] * .12, ga[1] + gd[1] * 1.9 - out[1] * .12, _g(*ga) + 1.05),
          (3.6, .06, 2.0), rot=math.degrees(math.atan2(gd[1], gd[0])), color="#8d9490")

    guard_post(m, gm[0] + out[0] * 4.2 - gd[0] * 3.4, gm[1] + out[1] * 4.2 - gd[1] * 3.4, ang_out, r)
    barrier(m, gm[0] + out[0] * 1.2, gm[1] + out[1] * 1.2, ang_out + 90, r)
    comp_sign(m, gm[0] + out[0] * 6.5 + gd[0] * 3.5, gm[1] + out[1] * 6.5 + gd[1] * 3.5, ang_out, "УНИТРЕЙД 2002 ООД", r)

    # ---- scrap inside the yard
    for fx, fy, rad, hg in ((.28, .3, 3.2, 1.7), (.62, .26, 2.6, 1.4), (.45, .68, 3.6, 2.0), (.8, .62, 2.2, 1.2)):
        x = C0[0] + (C1 - C0)[0] * fx + (C3 - C0)[0] * fy
        y = C0[1] + (C1 - C0)[1] * fx + (C3 - C0)[1] * fy
        if _ok(cell, x, y, bpolys, trees, lane=False):
            scrap_heap(m, x, y, rad, hg, r)
    for fx, fy in ((.12, .8), (.9, .18), (.2, .15)):
        x = C0[0] + (C1 - C0)[0] * fx + (C3 - C0)[0] * fy
        y = C0[1] + (C1 - C0)[1] * fx + (C3 - C0)[1] * fy
        if _ok(cell, x, y, bpolys, trees, lane=False):
            tyre_stack(m, x, y, r, r.randint(3, 6))
    for k in range(4):                                # bales in a row along the hall wall
        fx = .15 + k * .18
        x = C0[0] + (C1 - C0)[0] * fx + (C3 - C0)[0] * .1
        y = C0[1] + (C1 - C0)[1] * fx + (C3 - C0)[1] * .1
        if _ok(cell, x, y, bpolys, trees, lane=False):
            bale(m, x, y, math.degrees(math.atan2((C1 - C0)[1], (C1 - C0)[0])), r)
    for k in range(5):
        x = C0[0] + (C1 - C0)[0] * r.uniform(.05, .95) + (C3 - C0)[0] * r.uniform(.55, .9)
        y = C0[1] + (C1 - C0)[1] * r.uniform(.05, .95) + (C3 - C0)[1] * r.uniform(.55, .9)
        if _ok(cell, x, y, bpolys, trees, lane=False):
            drum_stack(m, x, y, r, r.randint(1, 3))

    # ---- worn paths are drawn above for every lod; house -> yard path repeats the gate branch

    # ---- the last houses: wood pile, clothes line, a couple of drums
    for (hx, hy) in ((9988, -371), (9857, -309), (9883, -242)):
        for k in range(3):
            x, y = hx - 4.5 + k * .62, hy - 3.2
            if _ok(cell, x, y, bpolys, trees, lane=False):
                m.tube("bark", [(x - .9, y, _g(x, y) + .13), (x + .9, y, _g(x, y) + .13)], .13, 6)
        if _ok(cell, hx - 6, hy + 4, bpolys, trees) and \
           all(_ok(cell, hx - 6 + u, hy + 4, bpolys, trees) for u in (-1.6, 1.6)):
            for u in (-1.6, 1.6):
                m.box("metal_dark", (hx - 6 + u, hy + 4, _g(hx - 6 + u, hy + 4) + .6), (.06, .06, 1.2))
            m.tube("metal", [(hx - 7.6, hy + 4, _g(hx - 7.6, hy + 4) + 1.15), (hx - 4.4, hy + 4, _g(hx - 4.4, hy + 4) + 1.15)], .012, 4)

    # ---- transformer kiosk on a gravel pad in the open ground south of the yard
    tx, ty = 9905., -372.
    if _ok(cell, tx, ty, bpolys, trees):
        m.drape("gravel", Polygon([(tx - 2, ty - 1.6), (tx + 2, ty - 1.6), (tx + 2, ty + 1.6), (tx - 2, ty + 1.6)]), dz=.09, step=2)
        zt = _g(tx, ty); c, s = math.cos(math.radians(48)), math.sin(math.radians(48))
        m.box("concrete", (tx, ty, zt + 1.15), (2.2, 1.5, 2.3), rot=48, color="#a8a49a")
        m.box("roof_bitumen", (tx, ty, zt + 2.36), (2.4, 1.7, .12), rot=48, color="#878c8d")
        face_quad(m, "metal", tx + c * 1.12, ty + s * 1.12, zt + .2, zt + 1.9, (c, s), 1.0, 1.7, "#6e7a72")
        wx, wy = tx + c * 1.13, ty + s * 1.13
        a = (wx - s * .0, wy + c * .0, zt + 1.95)
        m.tri("sign", [a, (a[0] - s * .4, a[1] + c * .4, a[2]), (a[0] - s * .2, a[1] + c * .2, a[2] + .36)], None, "#d8b52a")


def place(cell):
    r = rng(cell, "props")
    sf = surfaces(cell)
    bpolys = [b.poly() for b in D.buildings if b.cell == cell]
    trees = _trees(cell)

    def ok(x, y, gap=2.0):
        return _ok(cell, x, y, bpolys, trees, tree_gap=gap)

    # waste containers by the hall wall and the annexes
    for (x, y, a) in ((9918, -312, 48), (9922, -316, 48), (9962, -300, 136), (9966, -304, 136)):
        if ok(x, y, 2.5):
            yield "furniture/container", x, y, _zsurf(x, y, sf), a, 1.0
    yield "furniture/container_green", 9946, -352, _zsurf(9946, -352, sf), 136, 1.0

    # work vans and cars: a row along the road clear of the gate approach, one by the houses
    for (x, y, a) in ((9917, -353, 128), (9921, -357, 128), (9876, -332, 128)):
        p = R.push_out(x, y) or (x, y)
        if ok(*p, 2.2):
            yield r.choices(["vehicles/ducato", "vehicles/minivan", "vehicles/wagon", "vehicles/hatch5"],
                            [3, 3, 2, 2])[0], p[0], p[1], _zsurf(*p, sf), a, 1.0
    for (x, y, a) in ((9982, -364, 48), (9978, -361, 48), (9852, -303, 48)):
        p = R.push_out(x, y) or (x, y)
        if ok(*p, 2.2):
            yield r.choice(["vehicles/punto", "vehicles/logan", "vehicles/compact", "vehicles/suzuki"]), p[0], p[1], _zsurf(*p, sf), a, 1.0

    # street lamps along the street that clips the NW corner of the cell
    street = [t for t in D.in_cell("roads", cell) if (t.get("tags") or {}).get("name") == "Подпоручик Йордан Тодоров"]
    for rd in street:
        ln = LineString(rd["pts"])
        for s in (60, 150, 240):
            q = ln.interpolate(min(s, ln.length))
            if not (cell_box(cell).bounds[0] < q.x < cell_box(cell).bounds[2] and cell_box(cell).bounds[1] < q.y < cell_box(cell).bounds[3]):
                continue
            d = np.array([ln.x, ln.y]); e = ln.interpolate(min(s + 5, ln.length))
            t = np.array([e.x, e.y]) - d; t /= np.hypot(*t)
            n = np.array([t[1], -t[0]]) * 5.5                     # kerb side, south-east
            x, y = d + n
            if ok(x, y, 1.5):
                yield "lights/lamp_conc", x, y, _g(x, y), math.degrees(math.atan2(-n[1], -n[0])), 1.0