"""c04_35 - streets and courtyards: the Moderno predgradie villa quarter.

69 mapped houses (+ a few 'building=yes' houses) with 1-2 floors, garages
and sheds in the gardens. This file adds what the map data does not carry:
the plot fences (solid plaster/brick front wall with a gate, proflate sheet
sides and back), footpaths from gate to front door, gravel driveways to the
garages, yard clutter (clothes lines, sandboxes, vegetable patches) and the
garden greenery via place().

Lod 0 (<= 30k tris): everything above.
Lod 1 (<= 2500 tris): only the front walls facing the streets.
place(): garden trees (fruit / thuja / shrubs), parked cars in the yards,
a few benches and swings - never in a traffic lane, never in a building.
"""
import math
from math import hypot

import shapely
from shapely.geometry import LineString, Point, Polygon, box as shbox
from shapely.ops import unary_union

from ks import D, Wall, ground, rng, surfaces, cell_box
from ks import classify

# ------------------------------------------------------------------ palettes
# front-garden walls: sun-faded lime plaster, dusty concrete panels, brick.
# Vertex colours multiply the (neutral) texture, so these are the real tones.
PLASTER = ["#b3ab99", "#a8a294", "#bfae94", "#9b968b", "#ac9585", "#b5a184",
           "#a3a094", "#b8ab97"]
BRICK = "#a3654e"
PANEL = "#9d9a92"
COPING = "#8e8b84"          # concrete cap
PIER = "#a5a094"
# proflate sheet fences, dusty painted greens / greys / rust
SHEETS = ["#5d6b62", "#6a6f6d", "#7a5c48", "#566058", "#77756c", "#676d63"]
WOOD = "#8a6f52"
CLOTH = ["#8a8f94", "#a89f8d", "#7d8894", "#9c8a7d", "#87927f"]

FENCE_T = 0.09              # visual thickness of a wall piece (coping width)
GATE_W = 3.4                # drive-through gate
FOOT_W = 1.4                # foot gate
STEP = 3.4                  # fence piece length (follows the slope in steps)

_LOTS = {}                  # cell -> [(building, plot polygon)]
_CTX = {}                   # cell -> shared geometry for this file


# ------------------------------------------------------------------ helpers
def _ctx(cell):
    c = _CTX.get(cell)
    if c is None:
        sf = surfaces(cell)
        pub = unary_union([g for g in (sf.get("carriageway"), sf.get("pavement"),
                                      sf.get("cycleway")) if g is not None and not g.is_empty])
        blds = D.in_cell("buildings", cell)
        polys = [b.poly() for b in blds]
        for p_ in polys:
            shapely.prepare(p_)
        c = dict(pub=pub, blds=blds, box=cell_box(cell), polys=polys)
        shapely.prepare(pub)
        _CTX[cell] = c
    return c


def _door(b):
    """(point, outward normal) of the front door: midpoint of main_edge."""
    e = b.main_edge()
    if not e:
        p = b.poly().centroid
        return (p.x, p.y), (0.0, -1.0)
    ring = b.ring
    i = e["i"]
    a, q = ring[i], ring[(i + 1) % len(ring)]
    n = e.get("normal") or (0.0, -1.0)
    L = hypot(*n) or 1.0
    return ((a[0] + q[0]) / 2, (a[1] + q[1]) / 2), (n[0] / L, n[1] / L)


def _split(a, p, step=STEP):
    """cut a segment into pieces of <= step metres."""
    L = hypot(p[0] - a[0], p[1] - a[1])
    n = max(1, int(math.ceil(L / step)))
    out = []
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        out.append(((a[0] + (p[0] - a[0]) * t0, a[1] + (p[1] - a[1]) * t0),
                    (a[0] + (p[0] - a[0]) * t1, a[1] + (p[1] - a[1]) * t1)))
    return out


def _inset(a, p, d):
    """move the whole segment d metres to the side that stays inside poly-ish
    (towards its midpoint's interior); here: towards the plot centroid passed
    in via d's sign chosen by the caller - we simply shift perpendicular."""
    L = hypot(p[0] - a[0], p[1] - a[1]) or 1.0
    ux, uy = (p[0] - a[0]) / L, (p[1] - a[1]) / L
    nx, ny = -uy, ux
    return (a[0] + nx * d, a[1] + ny * d), (p[0] + nx * d, p[1] + ny * d)


def _wall(m, a, p, h, mat, col):
    """one fence piece following the ground: base 0.25 m below the lower end."""
    za, zp = ground(*a), ground(*p)
    m.wall(mat, Wall(a, p, min(za, zp) - 0.25, max(za, zp) + h), color=col)


# ------------------------------------------------------------------ lots
def _compute_lots(cell):
    """one garden plot per house: bisector wedge, capped at 28 m, minus
    streets, pavements and every building footprint."""
    ctx = _ctx(cell)
    pub, blds = ctx["pub"], ctx["blds"]
    houses = [b for b in blds if classify.arch(b) == "house"]
    allpoly = unary_union(ctx["polys"])
    out = []
    for b in houses:
        c = b.poly()
        minx, miny, maxx, maxy = c.bounds
        w, h = maxx - minx, maxy - miny
        base = shbox(minx - w, miny - h, maxx + w, maxy + h)
        cen = c.centroid
        cx, cy = cen.x, cen.y
        others = sorted((o for o in houses if o is not b),
                        key=lambda o: c.distance(o.poly()))[:14]
        for o in others:
            oc = o.poly().centroid
            dx, dy = oc.x - cx, oc.y - cy
            d = hypot(dx, dy)
            if d < 1e-6:
                continue
            dx, dy = dx / d, dy / d
            px, py = -dy, dx
            mx, my = (cx + oc.x) / 2, (cy + oc.y) / 2
            R = 300.0
            half = Polygon([(mx - px * R, my - py * R), (mx + px * R, my + py * R),
                            (mx + px * R + dx * R, my + py * R + dy * R),
                            (mx - px * R + dx * R, my - py * R + dy * R)])
            base = base.difference(half)
        lot = base.intersection(c.buffer(28)).difference(pub).difference(allpoly.buffer(0.15))
        lot = lot.intersection(ctx["box"])
        mine = [g for g in getattr(lot, "geoms", [lot])
                if g.geom_type == "Polygon" and g.is_valid and g.intersects(c.buffer(3.0))]
        if not mine:
            continue
        poly = max(mine, key=lambda g: g.area)
        if poly.area < 25:
            continue
        out.append((b, poly))
    return out


# ------------------------------------------------------------------ one plot
def _plot(cell, m, poly, b, blds):
    ctx = _ctx(cell)
    pub, box = ctx["pub"], ctx["box"]
    r = rng(b.id, "plot")
    x0, y0, x1, y1 = box.bounds
    ring = list(poly.exterior.coords)[:-1]
    if len(ring) < 3:
        return
    # counter-clockwise ring -> the interior is on the LEFT of travel
    ar = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
             for i in range(len(ring)))
    if ar < 0:
        ring = ring[::-1]
    cen = poly.centroid
    door, dn = _door(b)

    others = [o.poly() for o in blds if o is not b]

    def blocked(pt, rad=0.4):
        q = Point(pt[0], pt[1])
        return any(op.distance(q) < rad for op in others)

    def hit_seg(pa, pb, rad=0.38):
        """exact: does the segment come within rad of any other building?"""
        ls = LineString([pa, pb])
        mnx = min(pa[0], pb[0]) - rad; mxx = max(pa[0], pb[0]) + rad
        mny = min(pa[1], pb[1]) - rad; mxy = max(pa[1], pb[1]) + rad
        for op in others:
            b = op.bounds
            if b[0] > mxx or b[2] < mnx or b[1] > mxy or b[3] < mny:
                continue
            if ls.distance(op) < rad:
                return True
        return False

    # every footprint, the own house INCLUDED: the plot ring hugs its own
    # house at a few corners, so inward-offset fence lines can land inside it
    allpolys = ctx["polys"]

    def clear_seg(pa, pb, rad):
        """does the segment stay rad clear of EVERY building (own included)?"""
        ls = LineString([pa, pb])
        mnx = min(pa[0], pb[0]) - rad; mxx = max(pa[0], pb[0]) + rad
        mny = min(pa[1], pb[1]) - rad; mxy = max(pa[1], pb[1]) + rad
        for op in allpolys:
            bnd = op.bounds
            if bnd[0] > mxx or bnd[2] < mnx or bnd[1] > mxy or bnd[3] < mny:
                continue
            if ls.distance(op) < rad:
                return False
        return True

    def clear_pt(pt, rad):
        q = Point(pt[0], pt[1])
        return all(op.distance(q) >= rad for op in allpolys)

    segs = [(ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring))]

    def on_border(a, p):
        return (all(abs(q[0] - x0) < 0.05 or abs(q[0] - x1) < 0.05 or
                    abs(q[1] - y0) < 0.05 or abs(q[1] - y1) < 0.05 for q in (a, p)))

    def near_other(a, p):
        mid = Point((a[0] + p[0]) / 2, (a[1] + p[1]) / 2)
        for o in blds:
            if o is b:
                continue
            if o.poly().distance(mid) < 0.45:
                return True
        return False

    front, side = [], []
    for a, p in segs:
        if on_border(a, p) or hypot(p[0] - a[0], p[1] - a[1]) < 1.2:
            continue
        mid = Point((a[0] + p[0]) / 2, (a[1] + p[1]) / 2)
        (front if pub.distance(mid) < 0.06 else side).append((a, p))
    if not front and side:                      # landlocked: closest side = front
        front.append(min(side, key=lambda ap: hypot(
            (ap[0][0] + ap[1][0]) / 2 - door[0], (ap[0][1] + ap[1][1]) / 2 - door[1])))
        side = [s for s in side if s not in front]

    # ------------------------------------------------ front wall + gate
    # inset every front segment and drop the ones whose wall line would touch
    # a building: the plot ring hugs the own house at a few corners and there
    # a fence cannot fit.
    fsegs = []
    for a, p in front:
        L = hypot(p[0] - a[0], p[1] - a[1])
        ux, uy = (p[0] - a[0]) / L, (p[1] - a[1]) / L
        nx, ny = -uy, ux                     # left of travel = into the plot (CCW ring)
        d = 0.30 + r.uniform(0.0, 0.08)
        a2, p2 = (a[0] + nx * d, a[1] + ny * d), (p[0] + nx * d, p[1] + ny * d)
        if not clear_seg(a2, p2, 0.22):
            continue
        fsegs.append((a, p, a2, p2, ux, uy, nx, ny, L))

    gwidth = GATE_W if any(o is not b and o.kind in ("garage", "garages", "shed", "carport")
                           and o.poly().distance(b.poly()) < 26 for o in blds) else FOOT_W
    gates = []
    if fsegs:
        cand = sorted(fsegs, key=lambda s: hypot(
            (s[0][0] + s[1][0]) / 2 - door[0], (s[0][1] + s[1][1]) / 2 - door[1]))
        for s in cand:
            a, p = s[0], s[1]
            w = min(gwidth, max(1.1, s[8] - 1.0))
            if w < 1.05:
                continue
            mid = ((a[0] + p[0]) / 2, (a[1] + p[1]) / 2)
            if blocked(mid, 0.6) or blocked((a[0] + (p[0] - a[0]) * 0.25, a[1] + (p[1] - a[1]) * 0.25), 0.5) \
                    or blocked((a[0] + (p[0] - a[0]) * 0.75, a[1] + (p[1] - a[1]) * 0.75), 0.5):
                continue                                    # gate would hit a neighbour
            gates.append(dict(a=a, p=p, mid=mid, w=w, car=w > 2.4))
            break

    # ------------------------------------------------ draw the wall
    mat = "brick" if r.random() < 0.30 else ("concrete_panel" if r.random() < 0.2 else "plaster")
    col = BRICK if mat == "brick" else (PANEL if mat == "concrete_panel" else r.choice(PLASTER))
    hwall = r.uniform(0.95, 1.35)
    piers = []
    for a, p, a2, p2, ux, uy, nx, ny, L in fsegs:
        mid = ((a[0] + p[0]) / 2, (a[1] + p[1]) / 2)
        # cut around the gate if it sits on this segment
        cuts = []
        for g in gates:
            if hypot(g["mid"][0] - mid[0], g["mid"][1] - mid[1]) < 0.4:
                sc = hypot(g["mid"][0] - a2[0], g["mid"][1] - a2[1])
                half = g["w"] / 2 + 0.30
                if 0.35 < sc - half and sc + half < L - 0.35:
                    e0 = (a2[0] + ux * (sc - half), a2[1] + uy * (sc - half))
                    e1 = (a2[0] + ux * (sc + half), a2[1] + uy * (sc + half))
                    if blocked(e0, 0.5) or blocked(e1, 0.5) or blocked(g["mid"], 0.5):
                        continue                            # piers would hit a neighbour
                    # gate piers stand 0.15 m back from the cut ends, boxes
                    # reach ~0.21 m: keep their centres clear of every building
                    if not (clear_pt((e0[0] + ux * 0.15, e0[1] + uy * 0.15), 0.32)
                            and clear_pt((e1[0] - ux * 0.15, e1[1] - uy * 0.15), 0.32)):
                        continue
                    cuts.append((sc - half, sc + half, sc, g))
        pieces, cur = [], 0.0
        for s0, s1, sc, g in sorted(cuts):
            if s0 > cur:
                pieces.append((cur, s0))
            cur = max(cur, s1)
            _gate(m, a2, ux, uy, sc, g, r)
        if cur < L - 0.05:
            pieces.append((cur, L))
        for s0, s1 in pieces:
            if s1 - s0 < 0.5:
                continue                                    # stub too short to draw
            q0 = (a2[0] + ux * s0, a2[1] + uy * s0)
            q1 = (a2[0] + ux * s1, a2[1] + uy * s1)
            for pa, pb in _split(q0, q1):
                if hypot(pb[0] - pa[0], pb[1] - pa[1]) < 0.5:
                    continue
                if hit_seg(pa, pb) or not clear_seg(pa, pb, 0.10):
                    continue                                # keep off buildings
                _wall(m, pa, pb, hwall, mat, col)
                za, zp = ground(*pa), ground(*pb)
                zt = max(za, zp) + hwall
                # coping cap, FENCE_T wide, towards the inside; keep the
                # normal up whatever side n points to
                ca = (pa[0], pa[1], zt)
                cb = (pb[0], pb[1], zt)
                cc = (pb[0] + nx * FENCE_T, pb[1] + ny * FENCE_T, zt)
                cd = (pa[0] + nx * FENCE_T, pa[1] + ny * FENCE_T, zt)
                if ux * ny - uy * nx < 0:
                    m.quad("concrete", ca, cd, cc, cb, color=COPING)
                else:
                    m.quad("concrete", ca, cb, cc, cd, color=COPING)
        for q in (a2, p2):
            if all(hypot(q[0] - w[0], q[1] - w[1]) > 0.6 for w in piers):
                piers.append(q)
    # piers (skip the ones the gate already posts)
    for q in piers:
        if gates and any(hypot(q[0] - g["mid"][0], q[1] - g["mid"][1]) < g["w"] / 2 + 0.8 for g in gates):
            continue
        if blocked(q, 0.55) or not clear_pt(q, 0.32):
            continue
        za = ground(*q)
        m.box(mat, (q[0], q[1], za + hwall / 2 - 0.05), (0.34, 0.34, hwall + 0.15),
              rot=r.uniform(0, 180), color=PIER, bottom=False)

    # ------------------------------------------------ side / back: sheets
    for a, p in side:
        if near_other(a, p):
            continue
        if r.random() < 0.30:
            continue                                    # open sides are common
        L = hypot(p[0] - a[0], p[1] - a[1])
        ux, uy = (p[0] - a[0]) / L, (p[1] - a[1]) / L
        nx, ny = -uy, ux                                # left = into the plot
        d = 0.05 + r.uniform(0.0, 0.07)                 # keep off shared edges
        a2, p2 = (a[0] + nx * d, a[1] + ny * d), (p[0] + nx * d, p[1] + ny * d)
        h = r.uniform(1.6, 2.05)
        col = WOOD if r.random() < 0.22 else r.choice(SHEETS)
        mat = "wood" if col == WOOD else "roof_metal"
        for pa, pb in _split(a2, p2, 4.2):
            # a sheet may run right up against a neighbour's wall (normal here);
            # it only must not enter any footprint
            if not clear_seg(pa, pb, 0.06):
                continue
            _wall(m, pa, pb, h, mat, col)

    # ------------------------------------------------ path gate -> door
    if gates:
        g = gates[0]
        gp = g["mid"]
        end = (door[0] - dn[0] * 0.15, door[1] - dn[1] * 0.15)
        mx, my = (gp[0] + end[0]) / 2, (gp[1] + end[1]) / 2
        off = r.uniform(-1.2, 1.2)
        mid = (mx - (end[1] - gp[1]) * 0.10 + off * 0.25,
               my + (end[0] - gp[0]) * 0.10 + off * 0.2)
        pts = [gp, mid, end]
        mat = "paving_slab" if r.random() < 0.45 else "gravel"
        m.ribbon(mat, pts, 1.15, lambda xs, ys: ground(xs, ys) + 0.09)
        # driveway to a nearby garage / shed
        gar = [o for o in blds if o is not b and o.kind in ("garage", "garages", "shed", "carport")
               and o.poly().distance(b.poly()) < 26]
        if gar and r.random() < 0.8:
            gb = min(gar, key=lambda o: o.poly().distance(b.poly()))
            gc = gb.poly().centroid
            dpts = [gp, ((gp[0] + gc.x) / 2, (gp[1] + gc.y) / 2), (gc.x, gc.y)]
            line = LineString(dpts)
            if b.poly().buffer(0.6).intersects(line):
                cc = poly.centroid
                dpts = [gp, (cc.x, cc.y), (gc.x, gc.y)]
            m.ribbon("gravel", dpts, 2.7, lambda xs, ys: ground(xs, ys) + 0.08)

    # ------------------------------------------------ yard clutter
    _yard(m, poly, b, r, blocked, hit_seg)


def _gate(m, a, ux, uy, s, g, r):
    """gate opening in the front wall: two piers + a leaf."""
    x0, y0 = a[0] + ux * (s - g["w"] / 2), a[1] + uy * (s - g["w"] / 2)
    x1, y1 = a[0] + ux * (s + g["w"] / 2), a[1] + uy * (s + g["w"] / 2)
    z = ground((x0 + x1) / 2, (y0 + y1) / 2)
    col = r.choice(SHEETS)
    for (px, py) in ((x0 - ux * 0.30, y0 - uy * 0.30), (x1, y1)):
        m.box("concrete_panel", (px + ux * 0.15, py + uy * 0.15, z + 0.72),
              (0.30, 0.30, 1.65), rot=math.degrees(math.atan2(uy, ux)),
              color=PIER, bottom=False)
    if g["car"]:
        m.wall("roof_metal", Wall((x0, y0), (x1, y1), z + 0.05, z + 1.30), color=col)
    else:
        m.wall("wood", Wall((x0, y0), (x1, y1), z + 0.02, z + 1.05), color=WOOD)


def _yard(m, poly, b, r, blocked, hit_seg):
    """clothes line, sandbox, vegetable patch, wood pile - inside the plot,
    away from the house."""
    g_ = ground
    interior = poly.buffer(-2.2)
    if interior.is_empty:
        return
    cbig = b.poly().buffer(2.0)
    minx, miny, maxx, maxy = interior.bounds
    pts = []
    tries = 0
    while len(pts) < 8 and tries < 160:
        tries += 1
        x, y = r.uniform(minx, maxx), r.uniform(miny, maxy)
        pt = Point(x, y)
        if not interior.contains(pt) or cbig.contains(pt):
            continue
        if all(hypot(x - px, y - py) > 3.5 for px, py in pts):
            pts.append((x, y))
    if not pts:
        return
    # clothes line between the two closest points, but only where the whole
    # span stays inside the plot and clear of every building
    if len(pts) > 1 and r.random() < 0.55:
        p0 = pts[0]
        p1 = min(pts[1:], key=lambda q: hypot(q[0] - p0[0], q[1] - p0[1]))
        if hypot(p1[0] - p0[0], p1[1] - p0[1]) < 13:
            span = not hit_seg(p0, p1, 1.0)
            if span and LineString([p0, p1]).distance(b.poly()) < 0.6:
                span = False                                # line would cross the own house
            if span:
                for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                    x = p0[0] + (p1[0] - p0[0]) * t
                    y = p0[1] + (p1[1] - p0[1]) * t
                    if not interior.contains(Point(x, y)):
                        span = False
                        break
            if span:
                z0, z1 = g_(*p0), g_(*p1)
                for (px, py), pz in ((p0, z0), (p1, z1)):
                    m.tube("metal_dark", [(px, py, pz - 0.05), (px, py, pz + 2.15)], 0.035, 4)
                m.tube("metal_dark", [(p0[0], p0[1], z0 + 2.12), (p1[0], p1[1], z1 + 2.12)], 0.012, 3)
                ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
                for t in (0.3, 0.5, 0.72):
                    x = p0[0] + (p1[0] - p0[0]) * t
                    y = p0[1] + (p1[1] - p0[1]) * t
                    zz = z0 + (z1 - z0) * t + 2.05
                    m.box("fabric", (x, y, zz - 0.42), (0.62, 0.06, 0.85), rot=ang,
                          color=r.choice(CLOTH), bottom=False)
    # sandbox
    if r.random() < 0.25:
        x, y = pts[0]
        z = g_(x, y)
        m.box("wood", (x, y, z + 0.05), (1.5, 1.5, 0.16), rot=r.uniform(0, 180),
              color=WOOD, bottom=False)
        m.quad("sand", (x - 0.65, y - 0.65, z + 0.12), (x + 0.65, y - 0.65, z + 0.12),
               (x + 0.65, y + 0.65, z + 0.12), (x - 0.65, y + 0.65, z + 0.12))
    # vegetable patch: three raised beds in rows, not one flat stain
    if r.random() < 0.30 and len(pts) > 2:
        x, y = pts[2 % len(pts)]
        z = g_(x, y)
        ang = r.uniform(0, 180)
        sa, ca = math.sin(math.radians(ang)), math.cos(math.radians(ang))
        for k in (-0.6, 0.0, 0.6):
            m.box("soil", (x - sa * k, y + ca * k, z + 0.06), (2.4, 0.35, 0.18),
                  rot=ang, color="#6d5844", bottom=False)
    # wood pile / junk
    if r.random() < 0.20 and len(pts) > 3:
        x, y = pts[3 % len(pts)]
        z = g_(x, y)
        m.box("wood", (x, y, z + 0.24), (1.2, 0.8, 0.55), rot=r.uniform(0, 180),
              color="#7a6248", bottom=False)


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    lots = _LOTS.get(cell)
    if lots is None:
        lots = _compute_lots(cell)
        _LOTS[cell] = lots
    if lod >= 1:
        # far view: only the front walls facing the streets
        ctx = _ctx(cell)
        pub = ctx["pub"]
        for b, poly in lots:
            ring = list(poly.exterior.coords)[:-1]
            for i in range(len(ring)):
                a, p = ring[i], ring[(i + 1) % len(ring)]
                mid = Point((a[0] + p[0]) / 2, (a[1] + p[1]) / 2)
                if hypot(p[0] - a[0], p[1] - a[1]) > 1.5 and pub.distance(mid) < 0.06:
                    za, zp = ground(*a), ground(*p)
                    m.wall("plaster", Wall(a, p, min(za, zp) - 0.1, max(za, zp) + 1.1),
                           color="#aaa294")
        return
    blds = _ctx(cell)["blds"]
    for b, poly in lots:
        _plot(cell, m, poly, b, blds)


# ------------------------------------------------------------------ place()
def place(cell):
    """garden greenery, parked cars, benches, swings. Names are module/name;
    nothing stands in a traffic lane or inside a building."""
    ctx = _ctx(cell)
    pub, blds = ctx["pub"], ctx["blds"]
    r = rng(cell, "place")
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    mapped = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
    mapped += [(p["x"], p["y"]) for p in D.points.get("light_pole", []) if p.get("cell") == cell]
    hs = unary_union([b.poly() for b in blds])
    shapely.prepare(hs)
    # driveway corridors: house centre -> nearby garage centre
    corridors = []
    for b in blds:
        if classify.arch(b) != "house":
            continue
        bc = b.poly().centroid
        for o in blds:
            if o is b or o.kind not in ("garage", "garages", "shed", "carport"):
                continue
            if o.poly().distance(b.poly()) < 26:
                corridors.append(((bc.x, bc.y), (o.poly().centroid.x, o.poly().centroid.y)))
                break

    def clear(x, y, rad, tree_gap=2.6):
        pt = Point(x, y)
        if pub.distance(pt) < rad + 0.6:
            return False
        if hs.distance(pt) < rad:
            return False
        if any(hypot(x - mx, y - my) < tree_gap for mx, my in mapped):
            return False
        for (ca, cb) in corridors:
            if LineString([ca, cb]).distance(pt) < rad + 2.0:
                return False
        return True

    out = []
    taken = []

    def ok(x, y, rad, gap):
        if any(hypot(x - px, y - py) < gap for px, py in taken):
            return False
        if clear(x, y, rad):
            taken.append((x, y))
            return True
        return False

    # --- garden trees -------------------------------------------------
    n = 0
    tries = 0
    while n < 78 and tries < 6000:
        tries += 1
        x, y = r.uniform(x0 + 3, x1 - 3), r.uniform(y0 + 3, y1 - 3)
        kind = r.choices(["fruit", "thuja", "shrub", "shrub_b"], [4, 3, 2, 1])[0]
        rad = {"fruit": 1.6, "thuja": 1.0, "shrub": 0.9, "shrub_b": 1.1}[kind]
        if not ok(x, y, rad, 3.2):
            continue
        h = {"fruit": r.uniform(3.4, 5.6), "thuja": r.uniform(2.2, 5.2),
             "shrub": r.uniform(1.2, 2.0), "shrub_b": r.uniform(2.0, 3.0)}[kind]
        nominal = {"fruit": 5.5, "thuja": 5.8, "shrub": 2.0, "shrub_b": 3.0}[kind]
        out.append((f"trees/{kind}", x, y, ground(x, y), r.uniform(0, 360),
                    h / nominal * r.uniform(0.95, 1.05)))
        n += 1

    # --- cars parked in the yards / driveways --------------------------
    CAR = ["punto", "compact", "hatch", "logan", "saloon", "wagon", "vaz",
           "tucson", "minivan", "ducato", "suzuki", "hatch5"]
    n = 0
    tries = 0
    while n < 30 and tries < 1500:
        tries += 1
        b = r.choice([b for b in blds if classify.arch(b) == "house"])
        bc = b.poly().centroid
        gar = [o for o in blds if o is not b and o.kind in ("garage", "garages", "shed", "carport")
               and o.poly().distance(b.poly()) < 26]
        if not gar:
            continue
        gb = min(gar, key=lambda o: o.poly().distance(b.poly()))
        gc = gb.poly().centroid
        t = 0.55 + r.uniform(-0.12, 0.12)
        x = bc.x + (gc.x - bc.x) * t
        y = bc.y + (gc.y - bc.y) * t
        if not ok(x, y, 1.4, 4.0):
            continue
        rot = math.degrees(math.atan2(gc.y - y, gc.x - x)) + r.uniform(-8, 8)
        out.append((f"vehicles/{r.choice(CAR)}", x, y, ground(x, y) + 0.07, rot, 1.0))
        n += 1

    # --- benches near a few front doors --------------------------------
    houses = [b for b in blds if classify.arch(b) == "house"]
    n = 0
    tries = 0
    while n < 7 and tries < 600:
        tries += 1
        b = r.choice(houses)
        door, dn = _door(b)
        x = door[0] + dn[0] * r.uniform(2.5, 6.0) + r.uniform(-2, 2)
        y = door[1] + dn[1] * r.uniform(2.5, 6.0) + r.uniform(-2, 2)
        if not ok(x, y, 0.9, 5.0):
            continue
        out.append(("furniture/bench", x, y, ground(x, y),
                    math.degrees(math.atan2(-dn[1], -dn[0])) + r.uniform(-25, 25), 1.0))
        n += 1

    # --- a swing or two in the bigger gardens ---------------------------
    n = 0
    tries = 0
    while n < 3 and tries < 500:
        tries += 1
        b = r.choice(houses)
        bc = b.poly().centroid
        ang = r.uniform(0, 2 * math.pi)
        d = r.uniform(7, 13)
        x, y = bc.x + math.cos(ang) * d, bc.y + math.sin(ang) * d
        if not ok(x, y, 1.8, 6.0):
            continue
        out.append(("furniture/swing", x, y, ground(x, y), r.uniform(0, 360), 1.0))
        n += 1

    return out