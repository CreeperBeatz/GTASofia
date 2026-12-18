"""c50_-3: the village edge - a short asphalt street ("Константин Костенечки") with a few
old houses among the trees, two warehouses and sheds, and the 110 kV line crossing the
wood. Fills what the generic modules leave empty: the two transformer stations mapped as
points, the lattice towers of the power line, low wire fences and worn door paths at the
house plots, concrete aprons at the warehouse doors and a footpath into the wood.
"""
import math
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m) ------------------------------------------------------------------
PATH_W = 1.8         # worn gravel path
PAV_Z = 0.13         # pavement level above terrain
GRV_Z = 0.09         # worn path, a hand above the grass it replaces
FENCE_H = 1.1        # low wire fence at the house plots
FENCE_OFF = 4.0      # ... stands this far out from the house walls
APR_W = 3.5          # concrete apron at the warehouse doors (stops at the asphalt)
TOW_H = 34.0         # lattice tower height


def _box(cell):
    b = D.cells[cell]["bounds"]
    return (b[0] - .5, b[1] - .5, b[2] + .5, b[3] + .5)


def _clip_seg(p, q, box):
    """Liang-Barsky: the part of segment p-q inside box, or []"""
    x0, y0, x1, y1 = box
    dx, dy = q[0] - p[0], q[1] - p[1]
    t0, t1 = 0.0, 1.0
    for pp, dq in ((-dx, p[0] - x0), (dx, x1 - p[0]), (-dy, p[1] - y0), (dy, y1 - p[1])):
        if pp == 0:
            if dq < 0:
                return []
        else:
            t = dq / pp
            if pp < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return []
    return [(p[0] + dx * t0, p[1] + dy * t0), (p[0] + dx * t1, p[1] + dy * t1)]


def _clear(x, y):
    """the point, pushed out of any traffic lane, or None if it cannot be"""
    if not R.in_lane(x, y, .3):
        return (x, y)
    return R.push_out(x, y, 1.0)


def _bpolys(box):
    """building footprints near the cell, for keeping fences off them"""
    sb = sbox(*box).buffer(12)
    out = []
    for b in D.by_id.values():
        p = b.poly()
        if p is not None and p.intersects(sb):
            out.append(p)
    return out


def _edge(b, i):
    e = b.edges[i]
    return e, b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)], e["normal"]


def _pt(p, n, o):
    return (p[0] + n[0] * o, p[1] + n[1] * o)


def _strip(m, mat, p, q, n, w0, w1, z, box):
    """one flat strip beside a wall line, clipped to the cell"""
    a0, b0 = _pt(p, n, w0), _pt(q, n, w0)
    a1, b1 = _pt(p, n, w1), _pt(q, n, w1)
    for (a, b) in (_clip_seg(a0, b0, box),):
        for (c, d) in (_clip_seg(a1, b1, box),):
            za, zb, zc, zd = z(ground(*a)), z(ground(*b)), z(ground(*c)), z(ground(*d))
            m.tri(mat, [(a[0], a[1], za), (b[0], b[1], zb), (c[0], c[1], zc)])
            m.tri(mat, [(a[0], a[1], za), (c[0], c[1], zc), (d[0], d[1], zd)])


def _path(m, pts, w, z, box):
    """worn gravel path: one quad per segment, following the terrain, lane points pushed
    out, everything clipped to the cell"""
    cl = []
    for p in pts:
        q2 = _clear(p[0], p[1])
        if q2 is None:
            cl.append(None)
        else:
            cl.append(q2)
    for i in range(len(pts) - 1):
        if cl[i] is None or cl[i + 1] is None:
            continue
        seg = _clip_seg(cl[i], cl[i + 1], box)
        if not seg:
            continue
        p, q = seg
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        a, b = (p[0] - nx, p[1] - ny), (q[0] - nx, q[1] - ny)
        c, d = (q[0] + nx, q[1] + ny), (p[0] + nx, p[1] + ny)
        m.tri("gravel", [(a[0], a[1], z(ground(*a))), (b[0], b[1], z(ground(*b))), (c[0], c[1], z(ground(*c)))])
        m.tri("gravel", [(a[0], a[1], z(ground(*a))), (c[0], c[1], z(ground(*c))), (d[0], d[1], z(ground(*d)))])


def _expand(ring, d):
    """ring pushed out by d along the corner bisectors"""
    out = []
    n = len(ring)
    for i in range(n):
        x, y = ring[i]
        px, py = ring[(i - 1) % n]
        nx2, ny2 = ring[(i + 1) % n]
        d1 = (x - px, y - py); L1 = math.hypot(*d1) or 1
        d2 = (nx2 - x, ny2 - y); L2 = math.hypot(*d2) or 1
        d1 = (d1[0] / L1, d1[1] / L1); d2 = (d2[0] / L2, d2[1] / L2)
        n1 = (d1[1], -d1[0]); n2 = (d2[1], -d2[0])
        vx, vy = n1[0] + n2[0], n1[1] + n2[1]
        L = math.hypot(vx, vy) or 1
        out.append((x + vx / L * d, y + vy / L * d))
    return out


def _wire_fence(m, ring, box, bpolys, gate, lod):
    """low wire fence: posts + two wires. Panels are skipped where the road runs through,
    where a neighbouring building stands, outside the cell, and at the gate."""
    step = 2.2 if lod < 1 else 4.5
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        n = max(1, int(round(L / step)))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            a = (p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0)
            b = (p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1)
            seg = _clip_seg(a, b, box)
            if not seg:
                continue
            ax, ay = seg[0]
            bx, by = seg[1]
            mx, my = (ax + bx) / 2, (ay + by) / 2
            if R.in_lane(mx, my, .3) or R.in_lane(ax, ay, .3) or R.in_lane(bx, by, .3):
                continue
            if any(bp.covers(Point(mx, my)) for bp in bpolys):
                continue
            if gate and gate.distance(LineString([(ax, ay), (bx, by)])) < 1.3:
                continue
            m.tube("metal_dark", [(ax, ay, ground(ax, ay)), (ax, ay, ground(ax, ay) + FENCE_H)], .05, 4, "#5c605a")
            if lod < 1:
                for h in (0.45, 0.95):
                    m.tube("metal_dark", [(ax, ay, ground(ax, ay) + h), (bx, by, ground(bx, by) + h)], .025, 3, "#767a70")


def _transformer(m, x, y, rot, lod):
    """small concrete transformer station: plinth, hut, roof slab, louvred door"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    z0 = ground(x, y)
    m.box("concrete", (x, y, z0 + .15), (1.5, 1.1, .3), rot, "#a8a49a")
    m.box("plaster", (x, y, z0 + 1.3), (1.2, 0.9, 2.0), rot, "#b9b5aa")
    m.box("concrete", (x, y, z0 + 2.36), (1.45, 1.15, .12), rot, "#9d9a92")
    # louvred door on the local +x side
    m.box("metal_dark", (x + c * .61, y + s * .61, z0 + 1.1), (0.06, 0.5, 0.8), rot, "#6e7a72")


def _tower(m, x, y, lod):
    """lattice mast of the 110 kV line"""
    z0 = ground(x, y)
    h = TOW_H
    levels = 5 if lod < 1 else 2
    wb, wt = 2.0, 0.6                       # half width at base / top
    def w(t):
        return wb + (wt - wb) * t
    corners = [(1, 1), (1, -1), (-1, -1), (-1, 1)]
    zs = [h * k / levels for k in range(levels + 1)]
    for cx, cy in corners:
        for k in range(levels):
            t0, t1 = k / levels, (k + 1) / levels
            m.tube("metal_dark", [(x + cx * w(t0), y + cy * w(t0), z0 + zs[k]),
                                  (x + cx * w(t1), y + cy * w(t1), z0 + zs[k + 1])], .07, 4, "#70767a")
    for k in range(levels + 1):
        t = k / levels
        ww = w(t)
        for a in range(4):
            c0, c1 = corners[a], corners[(a + 1) % 4]
            m.tube("metal_dark", [(x + c0[0] * ww, y + c0[1] * ww, z0 + zs[k]),
                                  (x + c1[0] * ww, y + c1[1] * ww, z0 + zs[k])], .04, 3, "#70767a")
    # cross-arms
    for az in (h * 0.82, h * 0.93):
        ww = w(az / h)
        m.tube("metal_dark", [(x - ww - 2.6, y, z0 + az), (x + ww + 2.6, y, z0 + az)], .06, 4, "#70767a")
        m.tube("metal_dark", [(x - ww - 2.6, y, z0 + az), (x, y, z0 + az + 1.2)], .04, 3, "#70767a")
        m.tube("metal_dark", [(x + ww + 2.6, y, z0 + az), (x, y, z0 + az + 1.2)], .04, 3, "#70767a")


def build(cell, m, lod):
    box = _box(cell)
    z = lambda g: g + PAV_Z
    gz = lambda g: g + GRV_Z
    bpolys = _bpolys(box)

    # ---- transformer stations
    _transformer(m, 8225, -2091, 15, lod)
    _transformer(m, 8212, -2079, -30, lod)

    # ---- lattice towers of the 110 kV line
    if lod < 2:
        _tower(m, 8274, -2024, lod)
        _tower(m, 8245, -2044, lod)

    # ---- house plots: wire fence + worn path from the door to the gate
    for bid in ("m2821817829", "m2825617806"):
        b = D.by_id[bid]
        fr = _expand(b.ring, FENCE_OFF)
        me = b.main_edge()
        e, p, q, n = _edge(b, me["i"])
        w0 = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        a, bpt = _pt(w0, n, 0.7), _pt(w0, n, FENCE_OFF - 0.1)
        gate = LineString([a, bpt])
        _wire_fence(m, fr, box, bpolys, gate, lod)
        _path(m, [a, bpt], PATH_W, gz, box)

    # ---- warehouses: concrete apron at the door side
    for bid in ("w166110030", "w166110335"):
        b = D.by_id[bid]
        e = b.main_edge()
        e, p, q, n = _edge(b, e["i"])
        w1 = min(APR_W, (e.get("road_dist") or 9) - 2.2)
        _strip(m, "concrete", p, q, n, 0.3, max(1.2, 0.3 + w1), lambda g: g + 0.10, box)

    # ---- footpath into the wood, south of the street
    _path(m, [(8262, -2169), (8270, -2180), (8276, -2192), (8278, -2198)], PATH_W, gz, box)


def place(cell):
    out = []
    r = rng("c50_-3")

    def dropped(x, y):
        """push the point out of any traffic lane, or None"""
        if not R.in_lane(x, y, .25):
            return (x, y)
        return R.push_out(x, y, .8)

    # ---- warehouse aprons: containers and a van
    for bid in ("w166110030", "w166110335"):
        b = D.by_id[bid]
        e = b.main_edge()
        e, p, q, n = _edge(b, e["i"])
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        for t in (0.3, 0.65):
            q2 = dropped(*_pt((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), n, 1.6))
            if q2 is None:
                continue
            out.append(("furniture/container" if r.random() < .7 else "furniture/container_green",
                        q2[0], q2[1], ground(q2[0], q2[1]) + 0.06, ang + r.uniform(-6, 6), 1.0))
        q2 = dropped(*_pt((p[0] + (q[0] - p[0]) * 0.45, p[1] + (q[1] - p[1]) * 0.45), n, 1.4))
        if q2 is not None:
            out.append(("vehicles/ducato", q2[0], q2[1], ground(q2[0], q2[1]) + 0.02, ang + r.uniform(-3, 3), 1.0))
    return out