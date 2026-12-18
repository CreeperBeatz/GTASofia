"""c51_-3: the boulevard side of Druzhba NW2 - hospital, a 9-storey office on a wedge plot,
a row of low warehouses and workshops behind a service road, and the footway along the
boulevard. Fills what the generic modules leave empty: paved forecourts at the hospital and
the tower, concrete loading aprons at the warehouse doors, worn gravel paths between them,
benches and bins at the forecourts, waste containers by the doors, a billboard by the
service road and a couple of vans where the doors are.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m) ------------------------------------------------------------------
FC_W = 6.4          # hospital forecourt width
FC_OFF = 0.35       # ... starts this far out from the wall
TWR_W = 4.6         # tower forecourt width
APR_W = 2.2         # concrete loading apron at warehouse doors (stops at the asphalt)
PATH_W = 2.0        # worn gravel path
PAV_Z = 0.13        # pavement level above terrain
GRV_Z = 0.09        # worn path, a hand above the grass it replaces
BB_H = 5.2          # billboard: panel bottom / top
BB_W, BB_HGT = 6.0, 2.8
FENCE_H = 2.0        # boarded construction fence around the frame (straddles the cell edge)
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


def _billboard(m, x, y, face, lod):
    """steel billboard frame with a blank weathered panel, facing `face` (deg)"""
    c, s = math.cos(math.radians(face)), math.sin(math.radians(face))
    z0 = ground(x, y) + 0.06
    tx, ty = -s, c                                    # along the panel
    for k in (-1, 1):
        px, py = x + tx * 2.2 * k, y + ty * 2.2 * k
        m.tube("metal_dark", [(px, py, z0), (px, py, z0 + BB_H)], 0.11, 6, "#5d6165")
        m.tube("metal_dark", [(px, py, z0 + 1.6), (x, y, z0 + 0.2)], 0.05, 4, "#5d6165")
    if lod < 2:
        nx, ny = c, s                                  # panel normal
        a = (x + tx * BB_W / 2, y + ty * BB_W / 2)
        b = (x - tx * BB_W / 2, y - ty * BB_W / 2)
        for zz0, zz1, mat, col in ((BB_H - BB_HGT, BB_H, "metal", "#8d9194"),
                                   (BB_H - BB_HGT + .15, BB_H - .15, "flat", "#a8a49a")):
            aa = (a[0] + nx * .06, a[1] + ny * .06); bb = (b[0] + nx * .06, b[1] + ny * .06)
            ca = (a[0] - nx * .06, a[1] - ny * .06); cb = (b[0] - nx * .06, b[1] - ny * .06)
            m.quad(mat, (aa[0], aa[1], z0 + zz0), (bb[0], bb[1], z0 + zz0), (bb[0], bb[1], z0 + zz1), (aa[0], aa[1], z0 + zz1), color=col)
            m.quad(mat, (cb[0], cb[1], z0 + zz0), (ca[0], ca[1], z0 + zz0), (ca[0], ca[1], z0 + zz1), (cb[0], cb[1], z0 + zz1), color=col)
        m.tube("metal_dark", [(a[0], a[1], z0 + BB_H - BB_HGT - .1), (b[0], b[1], z0 + BB_H - BB_HGT - .1)], 0.06, 4, "#5d6165")


def _board_fence(m, ring, h, box):
    """boarded construction fence: panels clipped to the cell, skipped where a road runs"""
    for i in range(len(ring)):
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
            if R.in_lane((ax + bx) / 2, (ay + by) / 2, .3):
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

    # ---- hospital forecourt on the boulevard side: paving, and a worn path to the footway
    b = D.by_id["w672749150"]
    e, p, q, n = _edge(b, 0)
    _strip(m, "paving_slab", p, q, n, FC_OFF, FC_OFF + FC_W, z, box)
    _path(m, [_pt(p, n, 2.0), (8572, -2157), (8586, -2152), (8596, -2160)], PATH_W, gz, box)

    # ---- the wedge plot: office tower, forecourt + bench side
    b = D.by_id["w804297019"]
    e, p, q, n = _edge(b, 0)
    _strip(m, "paving_slab", p, q, n, FC_OFF, FC_OFF + TWR_W, z, box)
    _path(m, [_pt(q, n, 2.2), (8552, -2041)], PATH_W, gz, box)

    # ---- warehouses and workshops: concrete apron at every door side
    for bid in ("w166110111", "w167326924", "w166109762", "w167326556", "w1488406229"):
        b = D.by_id[bid]
        e = b.main_edge()
        e, p, q, n = _edge(b, e["i"])
        w1 = min(APR_W, (e.get("road_dist") or 9) - 2.2)
        _strip(m, "concrete", p, q, n, 0.3, max(1.2, 0.3 + w1), lambda g: g + 0.10, box)
    # ---- worn paths in the service yard, connecting aprons and forecourts
    _path(m, [(8522, -2131), (8545, -2130), (8557, -2127), (8566, -2124)], PATH_W, gz, box)
    _path(m, [(8452, -2088), (8470, -2082), (8490, -2078), (8505, -2075)], PATH_W, gz, box)

    # ---- billboard by the service road, facing the traffic
    _billboard(m, 8587, -2125, 250, lod)

    # ---- construction frame straddles the cell edge: the north half of its boarded fence
    b = D.by_id["w1245883002"]
    ring = b.ring
    fr = []
    for i, (x, y) in enumerate(ring):
        px, py = ring[(i - 1) % len(ring)]
        nx2, ny2 = ring[(i + 1) % len(ring)]
        d1 = (x - px, y - py); L1 = math.hypot(*d1) or 1
        d2 = (nx2 - x, ny2 - y); L2 = math.hypot(*d2) or 1
        d1 = (d1[0] / L1, d1[1] / L1); d2 = (d2[0] / L2, d2[1] / L2)
        n1 = (d1[1], -d1[0]); n2 = (d2[1], -d2[0])
        vx, vy = n1[0] + n2[0], n1[1] + n2[1]
        L = math.hypot(vx, vy) or 1
        fr.append((x + vx / L * FENCE_OFF, y + vy / L * FENCE_OFF))
    _board_fence(m, fr, FENCE_H, box)


def place(cell):
    out = []
    r = rng("c51_-3")

    def zz(x, y):
        return ground(x, y) + PAV_Z

    def free(x, y):
        return not R.in_lane(x, y, .25)

    # ---- hospital: benches and bins on the forecourt, bike rack by the door
    b = D.by_id["w672749150"]
    e, p, q, n = _edge(b, 0)
    ang = math.degrees(math.atan2(n[1], n[0]))
    for t in (0.30, 0.62):
        x, y = _pt((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), n, 1.5)
        out.append(("furniture/bench", x, y, zz(x, y), ang, 1.0))
    for t in (0.12, 0.88):
        x, y = _pt((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), n, 1.0)
        out.append(("furniture/bin_steel", x, y, zz(x, y), r.uniform(0, 360), 1.0))
    x, y = _pt((p[0] + (q[0] - p[0]) * 0.45, p[1] + (q[1] - p[1]) * 0.45), n, 2.4)
    out.append(("furniture/bike_rack", x, y, zz(x, y), ang, 1.0))

    # ---- tower: one bench and a bin on its forecourt
    b = D.by_id["w804297019"]
    e, p, q, n = _edge(b, 0)
    ang = math.degrees(math.atan2(n[1], n[0]))
    x, y = _pt((p[0] + (q[0] - p[0]) * 0.5, p[1] + (q[1] - p[1]) * 0.5), n, 1.5)
    out.append(("furniture/bench", x, y, zz(x, y), ang, 1.0))
    x, y = _pt((p[0] + (q[0] - p[0]) * 0.22, p[1] + (q[1] - p[1]) * 0.22), n, 1.0)
    out.append(("furniture/bin_steel", x, y, zz(x, y), r.uniform(0, 360), 1.0))

    # ---- warehouse doors: containers and a van or two on the apron
    for bid in ("w166110111", "w167326924", "w166109762", "w167326556"):
        b = D.by_id[bid]
        e = b.main_edge()
        e, p, q, n = _edge(b, e["i"])
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        for t in (0.25, 0.7):
            x, y = _pt((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), n, 1.5)
            if not free(x, y):
                q2 = R.push_out(x, y, .5)
                if q2 is None:
                    continue
                x, y = q2
            out.append(("furniture/container" if r.random() < .7 else "furniture/container_green",
                        x, y, ground(x, y) + 0.06, ang + r.uniform(-6, 6), 1.0))
        x, y = _pt((p[0] + (q[0] - p[0]) * 0.45, p[1] + (q[1] - p[1]) * 0.45), n, 1.4)
        if free(x, y):
            out.append(("vehicles/" + r.choice(("ducato", "minivan", "wagon")), x, y, ground(x, y) + 0.02, ang + r.uniform(-3, 3), 1.0))
    return out