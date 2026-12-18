"""c51_-4: the south end - a car park by the wood, a 4-storey office with a photo shop on the
service road, the brick block 621 behind it, a construction frame and a lone shed.
Fills what the generic modules leave empty: a worn path from the car park to the block yard,
paved aprons at the doors, a boarded construction fence around the frame, benches and bins
in the block yard, waste containers by the shed and a couple of cars in the yard.
"""
import math
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m) ------------------------------------------------------------------
APRON_W = 3.4        # concrete/paving apron, shortened where the asphalt comes close
PATH_W = 2.0         # worn gravel path
PAV_Z = 0.13         # pavement level above terrain
GRV_Z = 0.09         # worn path, a hand above the grass it replaces
FENCE_H = 2.0        # boarded construction fence
FENCE_OFF = 1.6      # ... stands this far out from the frame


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
    """worn gravel path: one quad per segment, following the terrain, clipped to the cell"""
    for i in range(len(pts) - 1):
        seg = _clip_seg(pts[i], pts[i + 1], box)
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


def _fence(m, ring, h, gap_i, box):
    """boarded construction fence: one panel per side, per-vertex ground, gate left open,
    panels clipped to the cell and skipped where a road runs through"""
    for i in range(len(ring)):
        if i == gap_i:
            continue
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        n = max(1, int(round(L / 2.5)))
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
            if R.in_lane(mx, my, .3):
                continue
            za, zb = ground(ax, ay), ground(bx, by)
            col = "#8f9a9c" if (i + k) % 2 else "#9aa3a4"
            m.tri("metal", [(ax, ay, za), (bx, by, zb), (bx, by, zb + h)], color=col)
            m.tri("metal", [(ax, ay, za), (bx, by, zb + h), (ax, ay, za + h)], color=col)
        tx, ty = p
        if box[0] <= tx <= box[2] and box[1] <= ty <= box[3] and not R.in_lane(tx, ty, .3):
            m.tube("metal_dark", [(tx, ty, ground(tx, ty)), (tx, ty, ground(tx, ty) + h + .1)], .05, 5, "#565b5e")


def build(cell, m, lod):
    box = _box(cell)
    z = lambda g: g + PAV_Z
    gz = lambda g: g + GRV_Z

    # ---- office w221985714: apron on the shop front (service road side)
    b = D.by_id["w221985714"]
    e, p, q, n = _edge(b, 20)
    w1 = min(2.6, (e.get("road_dist") or 9) - 2.2)
    _strip(m, "paving_slab", p, q, n, 0.3, max(1.2, 0.3 + w1), z, box)

    # ---- block 621: apron on the street face, worn path and paving in the yard side
    b = D.by_id["w1308402810"]
    e, p, q, n = _edge(b, 3)
    w1 = min(APRON_W, (e.get("road_dist") or 9) - 2.2)
    _strip(m, "paving_slab", p, q, n, 0.3, max(1.2, 0.3 + w1), z, box)
    e, p, q, n = _edge(b, 7)
    _path(m, [_pt(p, n, 0.6), _pt(q, n, 0.6), _pt(q, n, 3.0)], 2.4, gz, box)

    # ---- worn paths: car park -> block yard, car park -> wood edge
    _path(m, [(8500, -2362), (8516, -2356), (8526, -2347)], PATH_W, gz, box)
    _path(m, [(8462, -2336), (8452, -2300), (8444, -2262), (8438, -2230), (8432, -2206)], PATH_W, gz, box)

    # ---- shed apron on the yard side (the street side is too close to the asphalt)
    b = D.by_id["w405393865"]
    e, p, q, n = _edge(b, 1)
    _strip(m, "concrete", p, q, n, 0.3, 0.3 + 2.8, lambda g: g + 0.10, box)

    # ---- construction fence around the frame, gate on the road side
    b = D.by_id["w1245883002"]
    ring = b.ring
    fr = []
    for i, (x, y) in enumerate(ring):
        px, py = ring[(i - 1) % len(ring)]
        nx2, ny2 = ring[(i + 1) % len(ring)]
        # outward bisector normal of the corner
        d1 = (x - px, y - py); L1 = math.hypot(*d1) or 1
        d2 = (nx2 - x, ny2 - y); L2 = math.hypot(*d2) or 1
        d1 = (d1[0] / L1, d1[1] / L1); d2 = (d2[0] / L2, d2[1] / L2)
        n1 = (d1[1], -d1[0]); n2 = (d2[1], -d2[0])
        vx, vy = n1[0] + n2[0], n1[1] + n2[1]
        L = math.hypot(vx, vy) or 1
        fr.append((x + vx / L * FENCE_OFF, y + vy / L * FENCE_OFF))
    _fence(m, fr, FENCE_H, 2, box)


def place(cell):
    out = []
    r = rng("c51_-4")
    zz = lambda x, y: ground(x, y) + PAV_Z

    def free(x, y):
        return not R.in_lane(x, y, .25)

    def dropped(x, y):
        """push the point out of any traffic lane, or None"""
        if free(x, y):
            return (x, y)
        return R.push_out(x, y, .8)

    # ---- car park lamps (no light poles mapped here)
    for x, y in ((8441, -2344), (8468, -2341), (8494, -2344)):
        out.append(("lights/lamp_park", x, y, ground(x, y) + 0.06, 0.0, 1.0))

    # ---- block 621 yard: benches, bins, cars
    b = D.by_id["w1308402810"]
    e, p, q, n = _edge(b, 7)
    ang = math.degrees(math.atan2(n[1], n[0]))
    for t in (0.35, 0.7):
        x, y = _pt((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), n, 1.6)
        out.append(("furniture/bench", x, y, zz(x, y), ang, 1.0))
    for t in (0.15, 0.9):
        x, y = _pt((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), n, 1.1)
        out.append(("furniture/bin_steel", x, y, zz(x, y), r.uniform(0, 360), 1.0))
    for t, car in ((0.5, "hatch"), (0.82, "logan")):
        q2 = dropped(*_pt((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), n, 3.2))
        if q2:
            out.append(("vehicles/" + car, q2[0], q2[1], ground(q2[0], q2[1]) + 0.02, ang + r.uniform(-8, 8), 1.0))

    # ---- office apron: bin under the awning
    b = D.by_id["w221985714"]
    e, p, q, n = _edge(b, 20)
    q2 = dropped(*_pt((p[0] + (q[0] - p[0]) * 0.3, p[1] + (q[1] - p[1]) * 0.3), n, 1.1))
    if q2:
        out.append(("furniture/bin_steel", q2[0], q2[1], zz(q2[0], q2[1]), r.uniform(0, 360), 1.0))

    # ---- shed: container group on the yard-side apron
    b = D.by_id["w405393865"]
    e, p, q, n = _edge(b, 1)
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    for t in (0.3, 0.6):
        q2 = dropped(*_pt((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), n, 1.5))
        if q2:
            out.append(("furniture/container", q2[0], q2[1], ground(q2[0], q2[1]) + 0.06, ang + r.uniform(-6, 6), 1.0))

    # ---- construction site: a van by the fence, outside the frame
    b = D.by_id["w1245883002"]
    x, y = (b.ring[2][0] - 3.0, b.ring[2][1] - 1.0)
    q2 = dropped(x, y)
    if q2:
        out.append(("vehicles/ducato", q2[0], q2[1], ground(q2[0], q2[1]) + 0.02, 35.0, 1.0))
    return out