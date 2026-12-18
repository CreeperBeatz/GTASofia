"""c-19_02: one villa on the slope beside a big mapped construction plot.
Details: a fenced construction site on the plot (mesh panels, gravel pad,
site container, pipe and block stacks), a worn track down the slope from the
villa, a clothes line and a low stone garden wall by the house."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, surfaces, rng
from ks import roads as R

PATH_W, PATH_DZ = 1.5, .12
FENCE_H = 2.05          # construction fence panel height
POST_STEP = 3.0


def _door(b):
    ring = b.ring
    ed = b.get("entrances") or []
    if ed and ed[0].get("edge") is not None:
        i = ed[0]["edge"] % len(ring)
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q) or 1.0
        t = min(max((ed[0].get("at") or L / 2) / L, .05), .95)
        return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    me = b.main_edge()
    if me is not None:
        i = me["i"] % len(ring); p, q = ring[i], ring[(i + 1) % len(ring)]
        return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    return tuple(b.centre)


def _path(m, pts, w=PATH_W):
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / 2.0))
        for k in range(1, n + 1):
            t = k / n
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    m.ribbon("gravel", out, w, lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#b4aa9c")


def _site_fence(m, rect, gate_side, r):
    """Mesh construction fence around a rectangle, one open gate side."""
    x0, y0, x1, y1 = rect
    sides = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)),
             "n": ((x1, y1), (x0, y1)), "w": ((x0, y1), (x0, y0))}
    for name, (a, b) in sides.items():
        L = math.dist(a, b)
        n = max(1, round(L / POST_STEP))
        prev = None
        for k in range(n + 1):
            t = k / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            m.box("metal", (x, y, ground(x, y) + FENCE_H / 2), (.06, .06, FENCE_H), 0, "#5d6063")
            if prev is not None and not (name == gate_side and 0.35 < t < 0.65):
                pa, pb = prev, (x, y)
                za, zb = ground(*pa), ground(*pb)
                col = r.choice(["#6e7478", "#66706a", "#767b7b", "#7a8085", "#6b7276"])
                m.quad("metal", (pa[0], pa[1], za + .06), (pb[0], pb[1], zb + .06),
                       (pb[0], pb[1], zb + FENCE_H), (pa[0], pa[1], za + FENCE_H), color=col)
                m.quad("metal", (pb[0], pb[1], zb + .06), (pa[0], pa[1], za + .06),
                       (pa[0], pa[1], za + FENCE_H), (pb[0], pb[1], zb + FENCE_H), color=col)
            prev = (x, y)
        # header rail along the top of the panel line
        m.tube("rail", [(a[0], a[1], ground(*a) + FENCE_H), (b[0], b[1], ground(*b) + FENCE_H)],
               .03, 4, "#5d6063")


def build(cell, m, lod):
    if lod >= 1: return
    r = rng(cell, "site")
    cb = None
    areas = D.in_cell("areas", cell)
    con = None
    for a in areas:
        if "construction" in (a.get("kind") or ""): con = Polygon(a["ring"])
    if con is None: return
    # site rectangle: a tidy 40 x 34 m plot inside the mapped construction area
    inter = con.buffer(-6)
    if inter.is_empty: return
    try:
        from ks import cell_box
        inter = inter.intersection(cell_box(cell))
    except Exception:
        pass
    if inter.is_empty: return
    x0, y0, x1, y1 = inter.bounds
    w, h = min(40, x1 - x0), min(34, y1 - y0)
    cx, cy = inter.centroid.x, inter.centroid.y
    rect = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    _site_fence(m, rect, "e", r)
    m.drape("gravel", Polygon([(rect[0], rect[1]), (rect[2], rect[1]), (rect[2], rect[3]), (rect[0], rect[3])]), .04, 4, "#b6ada0")
    # site container at the north-west corner, door to the south
    bx, by = rect[0] + 4.5, rect[3] - 2.0
    z = ground(bx, by)
    m.box("metal", (bx, by, z + 1.3), (6.0, 2.4, 2.55), 0, "#7d8288")
    m.quad("door", (bx - .9, by - 1.21, z + .05), (bx + .0, by - 1.21, z + .05), (bx + .0, by - 1.21, z + 2.0), (bx - .9, by - 1.21, z + 2.0), color="#4a4e52")
    # pipe stack and block stack inside
    px, py = rect[2] - 5.0, rect[1] + 4.0
    zp = ground(px, py)
    for row, zz in enumerate((zp + .24, zp + .24, zp + .24, zp + .68, zp + .68)):
        yy = py + (row % 3) * .5
        m.tube("concrete", [(px - 2.6, yy, zz), (px + 2.6, yy, zz)], .23, 8, "#a8a49c")
    for k in range(2):
        x, y = rect[0] + 3.0 + k * 3.0, rect[1] + 3.0
        m.box("concrete", (x, y, ground(x, y) + .4), (2.2, 1.1, .8), 12 * k, "#b0aca3")
    # the villa: worn track down the slope, clothes line, low stone garden wall
    for b in D.buildings:
        if b.cell != cell: continue
        door = _door(b)
        xs = [p[0] for p in b.ring]; ys = [p[1] for p in b.ring]
        xmn, xmx, ymn, ymx = min(xs), max(xs), min(ys), max(ys)
        dx, dy = door[0] - (xmn + xmx) / 2, door[1] - (ymn + ymx) / 2
        n = math.hypot(dx, dy) or 1.0
        vx, vy = dx / n, dy / n
        d0 = (door[0] + vx * .8, door[1] + vy * .8)
        from ks import cell_box as _cb
        x0c, y0c, x1c, y1c = _cb(cell).bounds
        stub = [d0, (d0[0] + vx * 8 - vy * 1.0, d0[1] + vy * 8 + vx * 1.0),
                (d0[0] + vx * 16, d0[1] + vy * 16), (d0[0] + vx * 24, d0[1] + vy * 24)]
        stub = [(min(max(qx, x0c + .4), x1c - .4), min(max(qy, y0c + .4), y1c - .4))
                for qx, qy in stub]
        _path(m, stub)
        # small paved apron at the door
        ax, ay = -vy, vx
        e0 = (door[0] + vx * 2.2, door[1] + vy * 2.2)
        ring3 = [(min(max(door[0] - ax * 1.6, x0c + .3), x1c - .3), min(max(door[1] - ay * 1.6, y0c + .3), y1c - .3)),
                 (min(max(door[0] + ax * 1.6, x0c + .3), x1c - .3), min(max(door[1] + ay * 1.6, y0c + .3), y1c - .3)),
                 (min(max(e0[0] + ax * 1.6, x0c + .3), x1c - .3), min(max(e0[1] + ay * 1.6, y0c + .3), y1c - .3)),
                 (min(max(e0[0] - ax * 1.6, x0c + .3), x1c - .3), min(max(e0[1] - ay * 1.6, y0c + .3), y1c - .3))]
        m.drape("paving_slab", shapely.Polygon(ring3), .09, 2, "#c9c2b4")
        # clothes line on the side of the house away from the door
        px, py = xmx + 2.5, (ymn + ymx) / 2
        if abs(vx) > .5: px = xmn - 2.5
        za, zb = ground(px, py - 2.5), ground(px, py + 2.5)
        m.box("wood", (px, py - 2.5, za + .95), (.07, .07, 1.95), 0, "#7a6a56")
        m.box("wood", (px, py + 2.5, zb + .95), (.07, .07, 1.95), 0, "#7a6a56")
        m.tube("rail", [(px, py - 2.5, za + 1.85), (px, py, (za + zb) / 2 + 1.78), (px, py + 2.5, zb + 1.85)], .008, 4, "#8a8d90")
        m.box("fabric", (px, py - .8, (za + zb) / 2 + 1.33), (.03, .65, .9), 0, "#a6766a")
        # low stone garden wall along that side
        wx = px + 2.5 if abs(vx) > .5 else xmx + 5.0
        wy0, wy1 = (py - 5, py + 5) if abs(vx) > .5 else (ymn - 3, ymx + 3)
        if abs(vx) > .5:
            a, bpt = (wx, wy0), (wx, wy1)
        else:
            a, bpt = (xmx + 5.0, wy0), (xmx + 5.0, wy1)
        L = math.dist(a, bpt); nseg = max(1, round(L / 1.15))
        ang = math.degrees(math.atan2(bpt[1] - a[1], bpt[0] - a[0]))
        for k in range(nseg):
            t = (k + .5) / nseg
            x, y = a[0] + (bpt[0] - a[0]) * t, a[1] + (bpt[1] - a[1]) * t
            m.box("concrete", (x, y, ground(x, y) + .24), (L / nseg - .02, .3, .5), ang,
                  r.choice(["#a29b91", "#aaa398", "#989187"]))


def place(cell):
    r = rng(cell, "site-props")
    from ks import cell_box
    areas = D.in_cell("areas", cell)
    con = None
    for a in areas:
        if "construction" in (a.get("kind") or ""): con = Polygon(a["ring"])
    if con is None: return
    inter = con.buffer(-6).intersection(cell_box(cell))
    if inter.is_empty: return
    x0, y0, x1, y1 = inter.bounds
    w, h = min(40, x1 - x0), min(34, y1 - y0)
    cx, cy = inter.centroid.x, inter.centroid.y
    rx0, ry0 = cx - w / 2, cy - h / 2
    for k in range(2):
        x, y = rx0 + 3.6 + k * 1.6, ry0 + h - 4.2 + k * .5
        yield "furniture/trashbag", x, y, ground(x, y) + .02, r.uniform(0, 360), r.uniform(.8, 1.2)
    for k in range(3):
        x, y = rx0 + 14.0 + k * 2.4, ry0 + 2.6
        yield "furniture/block", x, y, ground(x, y) + .02, r.uniform(0, 30), 1.0