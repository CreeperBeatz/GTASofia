"""c-17_19 - the old village lane Zhotе Iulkov, Suhodol centre.

The shared modules draw the road, the kerbs, the houses and the trees, but a real
Sofia village lane is known by its front garden edge: the plots that are set back from
the asphalt meet it with their own low fence or hedge (brick wall, wire on concrete
posts, thuya hedge, board fence), a gate, and a worn gravel driveway over the kerb.
The houses that stand right at the lane keep their frontage open - cars park in front
of them all day. The side yards hold clothes lines and small vegetable beds, the sheds
keep a stack of split logs, and the orchard belt north of the lane keeps its fruit
trees. lod 0 builds all of that; lod 1 builds nothing - the details are too small to
read from 700 m and would only cost triangles.

The lane bends once, near the south-west corner, so every placement works in the frame
of the road segment the plot faces (a straight chord across the bend would drift metres
onto the asphalt). Sizes are in named constants; everything stands on ground(x, y).
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from ks import D, ground, rng
from ks import roads as R

CELL = "c-17_19"

# ---- the front garden edge along the lane -------------------------------------------------
FENCE_GAP = (1.0, 1.9)       # fence line stands this far in front of the front wall
FENCE_MIN = 5.0              # ... and never closer than this to the road centre line
FENCE_SETBACK = 6.6          # houses nearer than this to the lane get no front fence
GATE_W = 2.6                 # gate opening (m)
GATE_STEP = 2.6              # pier / post spacing (m)
WALL_H = (0.62, 0.85)        # low brick wall height
WIRE_H = 1.12                # wire fence on concrete posts
HEDGE_H = (1.05, 1.35)       # thuya / privet hedge
PLANK_W = 0.27               # board fence: one board
PLANK_H = (0.95, 1.15)
DRIVE_W = 2.6                # gravel driveway over the kerb
PAV_OFF = 3.1                # where the apron starts (just clear of the gutter)
HOUSE_REACH = 26.0           # houses further from the lane get no front fence
CLOTH = ["#e6e1d5", "#cfc8ba", "#adb6bc", "#b9a89b", "#d8d2c4"]     # faded sheets
HEDGE_TINT = ["#7f9068", "#87976e", "#75875f"]                      # light tints only
WOOD_STACK = "#8a6f4d"


def _lane():
    """The village lane of this cell as a LineString; None if there is none."""
    best = None
    for r in D.in_cell("roads", CELL):
        if r["kind"] != "residential" or len(r["pts"]) < 2:
            continue
        L = LineString(r["pts"])
        if best is None or L.length > best.length:
            best = L
    return best


def _frame(L, p):
    """Frame of the road segment nearest to p: (A, t, n, u, seg_len).

    u runs along that straight segment from its first vertex, so fences built in this
    frame follow the asphalt even where the lane bends.
    """
    coords = list(L.coords)
    p = np.array(p, float)
    best = None
    for i in range(len(coords) - 1):
        a = np.array(coords[i], float)
        b = np.array(coords[i + 1], float)
        t = b - a
        ln = float(np.hypot(*t))
        if ln < 1e-9:
            continue
        t = t / ln
        w = p - a
        u = float(w @ t)
        uc = min(max(u, 0.0), ln)
        d = float(np.hypot(*(w - t * uc)))
        if best is None or d < best[0]:
            best = (d, a, t, np.array([-t[1], t[0]]), u, ln)
    if best is None:
        return None
    return best[1], best[2], best[3], best[4], best[5]


def _pt(A, t, n, u, off, side):
    """Point at u metres along the segment, off metres to one side of it."""
    p = A + t * u + n * (side * off)
    return float(p[0]), float(p[1])


def _tint(c, k):
    c = c.lstrip("#")
    rgb = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{min(255, round(v * k)):02x}" for v in rgb)


def _wall(a, b, z0, z1):
    from ks import Wall
    return Wall(a, b, z0, z1)


def _fence_seg(m, p, q, kind, r):
    """One piece of garden fence from p to q (both (x, y)); the terrain dips are taken
    from ground() at every post, the wall and boards follow the highest end."""
    p, q = np.array(p), np.array(q)
    L = float(np.hypot(*(q - p)))
    if L < 0.4:
        return
    d = (q - p) / L
    ang = math.degrees(math.atan2(d[1], d[0]))
    n = max(1, int(round(L / GATE_STEP)))
    us = np.linspace(0, L, n + 1)
    pts = [p + d * u for u in us]
    zs = [ground(x, y) for x, y in pts]
    if kind == "wall":
        h = r.uniform(*WALL_H)
        ztop = max(zs) + h
        for i in range(n):
            a, b = pts[i], pts[i + 1]
            za, zb = min(zs[i], zs[i + 1]) - 0.25, ztop - 0.06
            m.wall("brick", _wall(a, b, za, zb),
                   color=r.choice(["#a29b91", "#aaa398", "#989187", "#a89484"]))
            c = (a + b) / 2
            m.box("concrete", (c[0], c[1], ztop + 0.03),
                  (float(np.hypot(*(b - a)) + 0.02), 0.32, 0.07), ang, "#9b968c")
        for pt, z in zip(pts, zs):
            m.box("concrete", (pt[0], pt[1], z + h / 2 + 0.08), (0.3, 0.3, h + 0.3), 0, "#a5a096")
    elif kind == "wire":
        for pt, z in zip(pts, zs):
            m.box("concrete", (pt[0], pt[1], z + WIRE_H / 2 - 0.1),
                  (0.08, 0.08, WIRE_H + 0.2), ang, "#a8a49a")
        for h in (0.5, 0.8, WIRE_H - 0.02):
            m.tube("metal_dark", [(x, y, z + h) for (x, y), z in zip(pts, zs)],
                   0.011, 4, "#5d6266")
    elif kind == "hedge":
        h = r.uniform(*HEDGE_H)
        k = max(1, int(L / 0.55))
        for i in range(k):
            a = p + d * (L * i / k)
            b = p + d * (L * (i + 1) / k)
            z = ground((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            hi = h * r.uniform(0.9, 1.06)          # a sheared hedge is never even
            m.quad("hedge", (a[0], a[1], z - 0.05), (b[0], b[1], z - 0.05),
                   (b[0], b[1], z + hi), (a[0], a[1], z + hi),
                   color=r.choice(HEDGE_TINT), uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    elif kind == "wood":
        h = r.uniform(*PLANK_H)
        k = max(1, int(L / PLANK_W))
        col = r.uniform(0.86, 1.1)
        for i in range(k):
            a = p + d * (L * i / k)
            b = p + d * (L * (i + 1) / k)
            z = ground((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            m.quad("wood", (a[0], a[1], z - 0.05), (b[0], b[1], z - 0.05),
                   (b[0], b[1], z + h), (a[0], a[1], z + h),
                   color=_tint("#a8946f", r.uniform(0.9, 1.08) * col))
        for pt, z in zip(pts[::2], zs[::2]):
            m.box("wood", (pt[0], pt[1], z + 0.55), (0.09, 0.09, 1.2 + h * 0.1), ang, "#8a7454")


def _split_u(segs, lo, hi):
    """Remove (lo, hi) metres along the lane from the list of u ranges."""
    out = []
    for a, b in segs:
        if hi <= a or lo >= b:
            out.append((a, b))
            continue
        if lo > a:
            out.append((a, lo))
        if hi < b:
            out.append((hi, b))
    return [(a, b) for a, b in out if b - a > 1.2]


def _lane_cut(nearbox):
    """Traffic buffers of every drivable road near the cell, with a hand's width of
    margin: the lane bends and roads of the neighbouring cells clip this one, so the
    fence is checked against the asphalt the checker sees, not against my own chord."""
    out = []
    for r in R.drivable():
        if r["tunnel"] or r["bridge"]:
            continue
        ln = R.line(r)
        if not ln.intersects(nearbox):
            continue
        out.append(ln.buffer(r["width"] / 2 - 0.1 + 0.35, cap_style=2))
    return unary_union(out) if out else shapely.GeometryCollection()


def _plots(lane):
    """The plots facing the lane with a garden deep enough to fence: building, its rng
    stream, the frame of the road segment it faces, gate position, fence offset and the
    setback of its front wall. Houses standing at the asphalt are left out - cars park
    in front of them all day and a fence there would stand in the traffic."""
    out = []
    for b in D.buildings:
        if b.cell != CELL or b.kind not in ("house", "yes") or b.levels > 4:
            continue
        ring = Polygon(b.ring)
        cx, cy = ring.centroid.x, ring.centroid.y
        fr = _frame(lane, (cx, cy))
        if fr is None:
            continue
        A, t, n, u_c, LL = fr
        rel = np.array([cx, cy]) - A
        v_c = float(rel @ n)
        side = 1 if v_c >= 0 else -1
        if not (6.0 < abs(v_c) < HOUSE_REACH) or not (3.0 < u_c < LL - 3.0):
            continue
        us = [float((np.array(p) - A) @ t) for p in b.ring]
        vs = [float((np.array(p) - A) @ n) for p in b.ring]
        v_front = min(v * side for v in vs)
        v_back = max(v * side for v in vs)
        if v_front < FENCE_SETBACK:
            continue
        u0, u1 = max(min(us) - 1.0, 0.6), min(max(us) + 1.0, LL - 0.6)
        if u1 - u0 < 4.0:
            continue
        r = rng(b.id, "lane")
        gap = r.uniform(*FENCE_GAP)
        O = max(v_front - gap, FENCE_MIN)
        if v_front - O < 1.2:
            continue
        u_g = min(max(u_c + r.uniform(-2.4, 2.4), u0 + 1.4), u1 - 1.4)
        out.append((b, r, A, t, n, u_g, O, v_front, v_back, u0, u1, side))
    return out


def _build(cell, m, lod):
    if lod != 0 or cell != CELL:
        return
    lane = _lane()
    if lane is None:
        return
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == CELL]
    trunks = (unary_union([Point(x, y).buffer(0.5) for x, y in trees])
              if trees else shapely.GeometryCollection())
    # every house near the lane (this cell and its neighbours): the fence must not run through one
    x0, y0, x1, y1 = D.cells[CELL]["bounds"]
    nearbox = shapely.box(x0 - 40, y0 - 40, x1 + 40, y1 + 40)
    hs = unary_union([b.poly() for b in D.buildings
                      if b.poly().intersects(nearbox)]).buffer(0.35)
    cut = trunks.union(hs).union(_lane_cut(nearbox))
    service = unary_union([LineString(r["pts"]).buffer(2.0) for r in D.in_cell("roads", CELL)
                           if r["tags"].get("service")]) if any(r["tags"].get("service")
                                                                for r in D.in_cell("roads", CELL)) else shapely.GeometryCollection()
    cut = cut.union(service)

    for (b, r, A, t, n, u_g, O, v_front, v_back, u0, u1, side) in _plots(lane):
        kind = r.choice(["wall", "wall", "wire", "hedge", "wood", "wire"])

        # the fence line, cut around gate, trunks, neighbours and any traffic
        line = LineString([_pt(A, t, n, u0, O, side), _pt(A, t, n, u1, O, side)])
        free = line.difference(cut)
        geoms = getattr(free, "geoms", [free])
        for g in geoms:
            if g.geom_type != "LineString" or g.length < 1.2:
                continue
            cs = list(g.coords)
            # keep the gate open: cut the fence at the gate width
            a, b2 = cs[0], cs[-1]
            ua, ub = (np.array(a) - A) @ t, (np.array(b2) - A) @ t
            if ua > ub:
                ua, ub = ub, ua
            parts = [(min(ua, ub), max(ua, ub))]
            if min(ua, ub) < u_g < max(ua, ub):
                parts = _split_u(parts, u_g - GATE_W / 2, u_g + GATE_W / 2)
            for pa, pb in parts:
                q0 = _pt(A, t, n, pa, O, side)
                q1 = _pt(A, t, n, pb, O, side)
                _fence_seg(m, q0, q1, kind, r)

        # gate posts, only where nothing stands: not in a footprint, not in traffic
        for s in (-1, 1):
            x, y = _pt(A, t, n, u_g + s * GATE_W / 2, O, side)
            if hs.contains(Point(x, y)) or cut.contains(Point(x, y)):
                continue
            m.box("concrete", (x, y, ground(x, y) + 0.55), (0.22, 0.22, 1.1), 0, "#a5a096")

        # worn gravel driveway: over the kerb and across the pavement, then into the yard
        drive = Polygon([_pt(A, t, n, u_g - DRIVE_W / 2, PAV_OFF, side),
                         _pt(A, t, n, u_g + DRIVE_W / 2, PAV_OFF, side),
                         _pt(A, t, n, u_g + DRIVE_W / 2, O + 0.6, side),
                         _pt(A, t, n, u_g - DRIVE_W / 2, O + 0.6, side)])
        if not drive.intersects(hs):
            m.drape("gravel", drive, dz=0.16, step=1.5)
            path = Polygon([_pt(A, t, n, u_g - 0.9, O + 0.4, side),
                            _pt(A, t, n, u_g + 0.9, O + 0.4, side),
                            _pt(A, t, n, u_g + 0.9, min(v_front - 0.4, O + 4.0), side),
                            _pt(A, t, n, u_g - 0.9, min(v_front - 0.4, O + 4.0), side)])
            if not path.intersects(hs):
                m.drape("gravel", path, dz=0.10, step=1.5)

        # clothes line across the side yard, next to the house corner
        if r.random() < 0.6:
            uc = u1 + 1.7
            o1, o2 = O + 0.6, min(v_back + 2.5, O + 10.0)
            c1 = np.array(_pt(A, t, n, uc, o1, side))
            c2 = np.array(_pt(A, t, n, uc, o2, side))
            seg = LineString([c1, c2])
            if not seg.intersects(hs) and not seg.intersects(trunks) and not cut.intersects(seg):
                z1, z2 = ground(*c1), ground(*c2)
                for (x, y), z in ((c1, z1), (c2, z2)):
                    m.box("metal_dark", (x, y, z + 1.1), (0.06, 0.06, 2.2), 0, "#6d7073")
                m.tube("metal", [(c1[0], c1[1], z1 + 2.15), (c2[0], c2[1], z2 + 2.15)],
                       0.006, 4, "#84888c")
                if r.random() < 0.75:
                    a = c1 + (c2 - c1) * r.uniform(0.15, 0.4)
                    bx = c1 + (c2 - c1) * r.uniform(0.55, 0.85)
                    za = z1 + 2.1
                    m.quad("fabric", (a[0], a[1], za - 0.02), (bx[0], bx[1], za - 0.02),
                           (bx[0], bx[1], za - 0.85), (a[0], a[1], za - 0.8),
                           color=r.choice(CLOTH))

        # small vegetable / flower bed between the fence and the house
        if r.random() < 0.55 and v_front - O > 2.6:
            ub = u_g + r.choice([-1, 1]) * r.uniform(2.8, 4.4)
            if u0 + 1.8 < ub < u1 - 1.8:
                ob = (O + 1.0 + v_front - 0.7) / 2
                bed = _rect(t, n, _pt(A, t, n, ub, ob, side), 3.0, 1.6)
                if not bed.intersects(hs):
                    m.drape("soil", bed, dz=0.10, step=1.0)
                    for i in range(2):
                        for j in range(4):
                            q = _pt(A, t, n, ub - 1.0 + j * 0.68, ob - 0.35 + i * 0.7, side)
                            z = ground(*q)
                            m.quad("leaf", (q[0] - 0.22, q[1], z), (q[0] + 0.22, q[1], z),
                                   (q[0] + 0.22, q[1], z + 0.42), (q[0] - 0.22, q[1], z + 0.42),
                                   color=r.choice(["#7a8f56", "#8a9a63", "#6f8752"]),
                                   uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    _wood_stacks(m, lane, hs, cut)


def _rect(t, n, c, a, b):
    """Rectangle a x b metres centred on c, axes along the segment (t) and across it (n)."""
    c = np.array(c)
    pts = [c + t * (a / 2) + n * (b / 2), c - t * (a / 2) + n * (b / 2),
           c - t * (a / 2) - n * (b / 2), c + t * (a / 2) - n * (b / 2)]
    return Polygon([(p[0], p[1]) for p in pts])


def _wood_stacks(m, lane, hs, cut):
    """Firewood by the sheds and garages that stand by the lane: split logs, stacked."""
    if lane is None:
        return
    for b in D.buildings:
        if b.cell != CELL or b.kind != "utility" or b.levels > 1:
            continue
        r = rng(b.id, "wood")
        if r.random() < 0.5:
            continue
        ring = Polygon(b.ring)
        cx, cy = ring.centroid.x, ring.centroid.y
        fr = _frame(lane, (cx, cy))
        if fr is None:
            continue
        A, t, n, u, LL = fr
        rel = np.array([cx, cy]) - A
        v = float(rel @ n)
        side = 1 if v >= 0 else -1
        if not (-2 < u < LL + 2) or not (6 < abs(v) < 30):
            continue
        # step out of the footprint towards the lane
        p = np.array([cx, cy])
        step = (A + t * u + n * (side * abs(v))) - p
        step /= max(1e-6, np.hypot(*step))
        while ring.contains(Point(*p)):
            p = p + step * 0.4
        p = p + step * 0.8
        if hs.contains(Point(*p)) or cut.contains(Point(*p)):
            continue
        ang = math.degrees(math.atan2(t[1], t[0]))
        z = ground(*p)
        m.box("wood", (p[0], p[1], z + 0.21), (1.15, 0.5, 0.42), ang, WOOD_STACK)
        m.box("wood", (p[0] + n[0] * 0.05, p[1] + n[1] * 0.05, z + 0.62),
              (1.0, 0.46, 0.4), ang + 90, _tint(WOOD_STACK, 0.92))
        if r.random() < 0.6:
            m.box("wood", (p[0] - t[0] * 1.5, p[1] - t[1] * 1.5, z + 0.16),
                  (0.8, 0.42, 0.32), ang, _tint(WOOD_STACK, 0.85))


def build(cell, m, lod):
    _build(cell, m, lod)


def place(cell):
    """Fruit trees for the orchard belt north of the lane, where the map has grass but
    no tree: a village keeps its gardens between the houses and the fields."""
    if cell != CELL:
        return
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == CELL]
    r = rng(CELL, "orchard")
    made = []
    for _ in range(200):
        if len(made) >= 9:
            break
        x = r.uniform(-5196, -5012)
        y = r.uniform(2326, 2396)
        if any(math.hypot(x - tx, y - ty) < 7.5 for tx, ty in trees + made):
            continue
        if any(b.poly().buffer(2.5).contains(Point(x, y)) for b in D.buildings if b.cell == CELL):
            continue
        if R.in_lane(x, y):
            continue
        yield "trees/fruit", x, y, ground(x, y) + 0.06, r.uniform(0, 360), r.uniform(0.85, 1.2)
        made.append((x, y))
    # wheelie bins and tied trash bags inside the garden gate: every fenced plot keeps
    # its bin by the fence, and on collection day the bag stands next to it
    lane = _lane()
    if lane is None:
        return
    x0, y0, x1, y1 = D.cells[CELL]["bounds"]
    nearbox = shapely.box(x0 - 40, y0 - 40, x1 + 40, y1 + 40)
    hs = unary_union([b.poly() for b in D.buildings
                      if b.poly().intersects(nearbox)]).buffer(0.35)
    cut = _lane_cut(nearbox)
    r = rng(CELL, "gates")
    for (b, _r, A, t, n, u_g, O, v_front, v_back, u0, u1, side) in _plots(lane):
        if r.random() < 0.45:
            continue
        for s in (1.8, 2.5):
            x, y = _pt(A, t, n, u_g + s, O + 0.8, side)
            if hs.contains(Point(x, y)) or cut.contains(Point(x, y)):
                continue
            yield ("furniture/bin_steel" if r.random() < 0.6 else "furniture/bin_stone",
                   x, y, ground(x, y), r.uniform(0, 360), r.uniform(0.92, 1.05))
            if r.random() < 0.5:
                bx, by = _pt(A, t, n, u_g + s + 0.55, O + 0.75, side)
                if not hs.contains(Point(bx, by)) and not cut.contains(Point(bx, by)):
                    yield "furniture/trashbag", bx, by, ground(bx, by), r.uniform(0, 360), 1.0