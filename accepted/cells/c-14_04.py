"""c-14_04, Gorna Banya south-east: the front yards of the village street.

The houses stand 8-25 m back from the carriageway, so every frontage gets a yard fence
(rail, brick-and-rail, plastered wall or hedge) on one line 6.8 m from the road centre --
past the strip where cars park. A gate opens on each front door and a paved path runs to
it; concrete aprons lie in front of the garage doors; clotheslines, flower beds and the
odd bench give the yards their scale. Lod 1 and 2 draw nothing: the village reads at lod 0.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, kit, surfaces, Wall
from ks import roads

CELL = "c-14_04"
BOX = sbox(-4600, -800, -4400, -600)
FENCE_D = 6.8            # fence line: metres from the road centreline (parked cars ~5.4)
GATE_W = 2.6             # gate opening in the fence, m
PATH_W = 1.1             # paved path width
GARAGES = ("w410671418", "w175119807", "w410671411", "w410671406", "w434822549")
RAIL_C = "#6d7073"
POST_C = "#75787b"
PLASTERW = ["#cfc6b4", "#c9c2b2", "#d3cbb8", "#c6beac"]     # sun-faded yard walls
BRICKW = ["#9e755c", "#a07860", "#96705a"]
COPING = "#a8a49a"
CLOTH = ["#c8c2b4", "#8fa0a8", "#b0a48c", "#a8b0ac"]        # muted laundry


# ---------------------------------------------------------------- shared setup
def _roadgeo():
    """name -> merged line of every named street that touches the cell."""
    out = {}
    for r in D.roads:
        nm = r.get("name") or (r.get("tags") or {}).get("name")
        if not nm:
            continue
        g = LineString([p[:2] for p in r["pts"]])
        if not g.intersects(BOX.buffer(60)):
            continue
        out[nm] = unary_union([out[nm], g]) if nm in out else g
    return out


def _lane(margin=.25):
    try:
        return roads._lane_area(margin)
    except Exception:
        return Point(1e9, 1e9)


def _buildings():
    return [b for b in D.in_cell("buildings", CELL)]


def _frontage(b, rg):
    """(distance, road name, edge) of the side of b that faces a street, or None."""
    best = None
    for e in b.edges or []:
        nm = e.get("road")
        if not nm or nm not in rg or e.get("party", 0) > .5:
            continue
        d = b.poly().distance(rg[nm])
        if d > e.get("road_dist", 99) + 8:
            continue
        if best is None or d < best[0]:
            best = (d, nm, e)
    return best if best and 7.6 <= best[0] <= 26 else None


def _runs(rg):
    """Frontage fence runs merged per (street, side): [(street, s0, s1, side, [house,...])]."""
    wants = []
    for b in _buildings():
        if b["height"] < 3.2:
            continue
        f = _frontage(b, rg)
        if not f:
            continue
        d, nm, e = f
        g = rg[nm]
        ring = b["ring"]
        p, q = np.array(ring[e["i"]], float), np.array(ring[(e["i"] + 1) % len(ring)], float)
        mid = (p + q) / 2
        s = np.linspace(0, g.length, 400)
        pts = np.array([g.interpolate(t).coords[0] for t in s])
        k = int(np.argmin(np.hypot(*(pts - mid).T)))
        base = pts[k]
        t2 = np.gradient(g, 1.0)  # not used; tangents below from neighbours
        a = g.interpolate(max(0, s[k] - 1)).coords[0]
        c = g.interpolate(min(g.length, s[k] + 1)).coords[0]
        tg = np.array(c) - np.array(a); tg /= np.linalg.norm(tg) or 1
        nrm = np.array([-tg[1], tg[0]])
        side = 1 if np.dot(mid - base, nrm) >= 0 else -1
        s0 = min(g.project(Point(p)), g.project(Point(q))) - 1.2
        s1 = max(g.project(Point(p)), g.project(Point(q))) + 1.2
        s0, s1 = max(0.0, s0), min(g.length, s1)
        wants.append((nm, side, s0, s1, b))
    runs = {}
    for nm, side, s0, s1, b in wants:
        key = (nm, side)
        hit = False
        for r in runs.setdefault(key, []):
            if s0 <= r[1] + .4 and s1 >= r[0] - .4:
                r[0], r[1] = min(r[0], s0), max(r[1], s1)
                r[3].append(b)
                hit = True
                break
        if not hit:
            runs.setdefault(key, []).append([s0, s1, None, [b]])
    out = []
    for (nm, side), lst in runs.items():
        for s0, s1, _, bs in sorted(lst):
            if s1 - s0 > 1.5:
                out.append((nm, side, s0, s1, bs))
    return out


def _fence_pts(g, side, s0, s1, step=1.5):
    """Polyline parallel to the street g at FENCE_D on `side`, from s0 to s1."""
    n = max(2, int((s1 - s0) / step) + 1)
    ss = np.linspace(s0, s1, n)
    P = [g.interpolate(t) for t in ss]
    out = []
    for i, p in enumerate(P):
        a = g.interpolate(max(0, ss[i] - .5)).coords[0]
        c = g.interpolate(min(g.length, ss[i] + .5)).coords[0]
        tg = np.array(c) - np.array(a); tg = tg / (np.linalg.norm(tg) or 1)
        nrm = np.array([-tg[1], tg[0]])
        q = np.array(p.coords[0]) + nrm * side * FENCE_D
        out.append((q[0], q[1]))
    return out


def _clip(line):
    """Pieces of a fence line inside the cell box, off the lanes, longer than 1.5 m."""
    g = LineString(line).intersection(BOX)
    out = []
    for q in getattr(g, "geoms", [g]):
        if q.geom_type != "LineString" or q.length < 1.5:
            continue
        out.append(q)
    return out


# ---------------------------------------------------------------- fence kinds
def _seg_boxes(m, line, h, t, mat, color, z=None):
    """A run of solid box segments along a line: one box per <=3 m, standing on the ground."""
    pts = np.asarray(line.coords)
    d = np.hypot(*np.diff(pts, axis=0).T)
    s = np.r_[0, np.cumsum(d)]
    n = max(1, int(math.ceil(s[-1] / 3.0)))
    for i in range(n):
        a, b = line.interpolate(s[-1] * i / n), line.interpolate(s[-1] * (i + 1) / n)
        L = math.dist(a.coords[0], b.coords[0])
        if L < .05:
            continue
        cx, cy = (a.x + b.x) / 2, (a.y + b.y) / 2
        ang = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
        zz = ground(cx, cy) if z is None else z
        m.box(mat, (cx, cy, zz + h / 2 - .05), (L + .03, t, h), ang, color)


def _posts_rails(m, line, h, r, rail_h=(None,), post_step=2.4, color=RAIL_C):
    pts = np.asarray(line.coords)
    L = line.length
    n = max(2, int(L / post_step) + 1)
    for i in range(n + 1):
        q = line.interpolate(L * i / n)
        m.box("metal", (q.x, q.y, ground(q.x, q.y) + (h - .06) / 2), (.07, .07, h - .06), 0, POST_C)
    for hgt in rail_h:
        hgt = h if hgt is None else hgt
        m.tube("rail", [[q[0], q[1], ground(*q) + hgt] for q in pts], .022, 4, color)


def _fence(m, line, r):
    """One fence run: rail, brick plinth with rails, solid plastered wall or hedge."""
    kind = r.choice(["rail", "rail", "rail", "brickrail", "brickrail", "wall", "hedge", "hedge"])
    if kind == "rail":
        _posts_rails(m, line, 1.05, r, rail_h=(1.0, .55))
    elif kind == "brickrail":
        col = r.choice(BRICKW)
        _seg_boxes(m, line, .55, .16, "brick", col)
        _seg_boxes(m, line, .07, .24, "concrete", COPING, z=ground(*line.interpolate(line.length / 2).coords[0]) + .55)
        _posts_rails(m, line, 1.15, r, rail_h=(1.1, .82), post_step=2.2)
    elif kind == "wall":
        col = r.choice(PLASTERW)
        _seg_boxes(m, line, 1.8, .16, "plaster", col)
        zc = ground(*line.interpolate(line.length / 2).coords[0])
        _seg_boxes(m, line, .07, .26, "concrete", COPING, z=zc + 1.8)
        for t in (0.0, 1.0):                                  # brick gate posts at the ends
            q = line.interpolate(line.length * t).coords[0]
            m.box("brick", (q[0], q[1], ground(q[0], q[1]) + .95), (.3, .3, 1.9), 0, r.choice(BRICKW))
    else:
        pts = np.asarray(line.coords)
        kit.hedge(m, pts, [ground(*q) for q in pts], 1.35, 0, r, .34)


def _clothesline(m, p0, p1, r):
    z0, z1 = ground(*p0), ground(*p1)
    for p, z in ((p0, z0), (p1, z1)):
        m.tube("metal", [(p[0], p[1], z - .05), (p[0], p[1], z + 2.0)], .03, 5, "#8b8e91")
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    zm = ground(*mid)
    for k in range(2):
        o = .22 * k
        m.tube("rail", [(p0[0], p0[1], z0 + 1.92), (mid[0] + o, mid[1], zm + 1.72), (p1[0], p1[1], z1 + 1.92)], .011, 4, "#b9bcbe")
        if r.random() < .7:                                   # a couple of cloths, muted
            for t in r.uniform(.25, .65), r.uniform(.3, .75):
                if r.random() < .45:
                    continue
                x = p0[0] + (p1[0] - p0[0]) * t + o
                y = p0[1] + (p1[1] - p0[1]) * t
                z = z0 + (z1 - z0) * t - .2 * math.sin(math.pi * t)
                w = r.uniform(.5, .8); h = r.uniform(.6, .9)
                m.quad("fabric", (x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z - h), (x - w / 2, y, z - h), r.choice(CLOTH))


# ---------------------------------------------------------------- the cell
def build(cell, m, lod):
    if lod >= 1:
        return
    rg = _roadgeo()
    lane = _lane()
    bs = _buildings()
    bpoly = unary_union([b.poly() for b in bs])
    sf = surfaces(cell)
    pav = sf.get("pavement")
    pav = pav if pav is not None and not pav.is_empty else Polygon()

    for nm, side, s0, s1, hs in _runs(rg):
        g = rg[nm]
        r = rng(nm, side, "fence")
        line = LineString(_fence_pts(g, side, s0, s1))
        pieces = []
        for pc in _clip(line):                               # never through a house
            q = pc.difference(bpoly)
            pieces += [x for x in getattr(q, "geoms", [q]) if x.geom_type == "LineString" and x.length > 1.5]
        if not pieces:
            continue
        # gates: one gap per house, at the point nearest its front door
        gates = []
        for b in hs:
            dp = _door_point(b, nm, g)
            if dp is None:
                continue
            best, bd = None, 1e9
            for p in pieces:
                q = p.interpolate(p.project(Point(dp)))
                d = math.dist(q.coords[0], dp)
                if d < bd:
                    best, bd = q, d
            if best is not None and bd < 14:
                gates.append((b, best))
        for b, gp in gates:                                   # cut the gate opening
            cut = Point(gp.coords[0]).buffer(GATE_W / 2)
            keep = []
            for p in pieces:
                q = p.difference(cut)
                keep += [x for x in getattr(q, "geoms", [q]) if x.geom_type == "LineString" and x.length > .8]
            pieces = keep
        for p in pieces:
            _fence(m, p, r)
        for b, gp in gates:
            _path(m, b, gp, bpoly, pav, lane)
            if rng(b["id"], "cloth").random() < .5:
                _yard_line(m, b, gp, bpoly, lane)
            if rng(b["id"], "bed").random() < .45:
                _flowerbed(m, b, gp, bpoly, lane, rng(b["id"], "bed"))

    for gid in GARAGES:
        b = D.by_id.get(gid)
        if b is None or b.cell != CELL:
            continue
        f = _garage_wall(b)
        if f is None:
            continue
        p, q, nv = f
        poly = Polygon([p + nv * .15, q + nv * .15, q + nv * 3.2, p + nv * 3.2])
        poly = poly.intersection(BOX).difference(lane).difference(bpoly)
        if not poly.is_empty and poly.area > 2:
            m.drape("paving_slab", poly, .10, 2)


def _door_point(b, nm, g):
    """The front door: middle of the main edge, half a metre out from the wall."""
    try:
        e = b.main_edge()
    except Exception:
        return None
    if not e:
        return None
    ring = b["ring"]
    p, q = np.array(ring[e["i"]], float), np.array(ring[(e["i"] + 1) % len(ring)], float)
    mid = (p + q) / 2
    nv = np.array(e.get("normal") or [0, 0], float)
    if np.linalg.norm(nv) < .5:
        return None
    return tuple(mid + nv * .6)


def _path(m, b, gp, bpoly, pav, lane):
    dp = _door_point(b, None, None)
    if dp is None:
        return
    line = LineString([dp, gp.coords[0]])
    poly = line.buffer(PATH_W / 2, cap_style=2, join_style=1)
    poly = poly.intersection(BOX).difference(lane).difference(bpoly)
    if poly.is_empty or poly.area < .5:
        return
    on = poly.intersection(pav)
    if not on.is_empty and on.area > .3:
        m.drape("paving_slab", on, .15, 2)
    rest = poly.difference(pav)
    if not rest.is_empty and rest.area > .3:
        m.drape("paving_slab", rest, .09, 2)


def _yard_line(m, b, gp, bpoly, lane):
    """A clothesline in the front yard, parallel to the fence, 2.5 m behind it."""
    c = np.array(b["centre"], float)
    u = c - np.array(gp.coords[0]); u = u / (np.linalg.norm(u) or 1)
    v = np.array([-u[1], u[0]])
    r = rng(b["id"], "cloth")
    sgn = 1 if r.random() < .5 else -1
    p0 = np.array(gp.coords[0]) + u * 2.2 + v * sgn * 2.2
    p1 = p0 + v * sgn * r.uniform(4.5, 7.0)
    for p in (p0, p1):
        if R_bad(p, bpoly, lane):
            return
    _clothesline(m, tuple(p0), tuple(p1), r)


def R_bad(p, bpoly, lane):
    x, y = float(p[0]), float(p[1])
    if not BOX.contains(Point(x, y)):
        return True
    if roads.in_lane(x, y, .3) or bpoly.contains(Point(x, y)) or bpoly.distance(Point(x, y)) < .4:
        return True
    return False


def _flowerbed(m, b, gp, bpoly, lane, r):
    dp = _door_point(b, None, None)
    if dp is None:
        return
    c = np.array(b["centre"], float)
    u = c - np.array(gp.coords[0]); u = u / (np.linalg.norm(u) or 1)
    v = np.array([-u[1], u[0]])
    sgn = 1 if r.random() < .5 else -1
    ctr = np.array(dp) + u * 1.6 + v * sgn * 2.2
    ang = math.degrees(math.atan2(v[1], v[0]))
    L, W = 2.4, 1.0
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    poly = Polygon([(ctr[0] + x * ca - y * sa, ctr[1] + x * sa + y * ca) for x, y in
                    ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))])
    poly = poly.intersection(BOX)
    if poly.is_empty or poly.area < 1:
        return
    if any(R_bad(p, bpoly, lane) for p in poly.exterior.coords):
        return
    m.drape("soil", poly, .10, 2)
    for s in (-1, 1):                                         # clipped edging along the long sides
        a = np.array([ctr[0] + x * ca - y * sa, ctr[1] + x * sa + y * ca])
        p0 = a + np.array([ca, sa]) * (-L / 2) + np.array([-sa, ca]) * s * W / 2
        p1 = a + np.array([ca, sa]) * (L / 2) + np.array([-sa, ca]) * s * W / 2
        pts = np.array([p0, (p0 + p1) / 2, p1])
        kit.hedge(m, pts, [ground(*q) for q in pts], .42, 0, r, .2)


def _garage_wall(b):
    """(p, q, outward normal) of the garage door wall: longest free edge near a street."""
    best = None
    ring = b["ring"]
    for e in b.edges or []:
        if e.get("party", 0) > .5 or e["len"] < 2.7:
            continue
        d = e.get("road_dist", 99)
        if best is None or d < best[0]:
            best = (d, e)
    if best is None:
        return None
    e = best[1]
    p = np.array(ring[e["i"]], float)
    q = np.array(ring[(e["i"] + 1) % len(ring)], float)
    nv = np.array(e.get("normal") or [0, 0], float)
    if np.linalg.norm(nv) < .5:
        return None
    return p, q, nv / np.linalg.norm(nv)


# ---------------------------------------------------------------- props
def place(cell):
    rg = _roadgeo()
    lane = _lane()
    bs = _buildings()
    bpoly = unary_union([b.poly() for b in bs])
    sf = surfaces(cell)
    pav = sf.get("pavement")
    pav = pav if pav is not None and not pav.is_empty else Polygon()
    shapely.prepare(pav)

    def ok(x, y, gap=.5):
        if not BOX.contains(Point(x, y)):
            return False
        p = Point(x, y)
        if roads.in_lane(x, y, .3) or bpoly.contains(p) or bpoly.distance(p) < gap:
            return False
        return True

    for nm, side, s0, s1, hs in _runs(rg):
        g = rg[nm]
        for b in hs:
            r = rng(b["id"], "seat")
            if r.random() > .3:
                continue
            gp_pt = _door_point(b, nm, g)
            if gp_pt is None:
                continue
            c = np.array(b["centre"], float)
            u = c - np.array(gp_pt); u = u / (np.linalg.norm(u) or 1)
            v = np.array([-u[1], u[0]])
            sgn = 1 if r.random() < .5 else -1
            x, y = np.array(gp_pt) + u * 1.6 + v * sgn * 2.6
            if not ok(x, y, .8):
                continue
            q = g.interpolate(g.project(Point(x, y))).coords[0]
            rot = math.degrees(math.atan2(q[1] - y, q[0] - x))
            z = ground(x, y) + (.13 if pav.contains(Point(x, y)) else .06)
            yield "furniture/bench" if r.random() < .6 else "furniture/bench_iron", float(x), float(y), round(z, 2), round(rot, 1), 1.0
    # a bin or two by the garages, a postbox on the Patriot side
    for gid in ("w410671418", "w410671419"):
        b = D.by_id.get(gid)
        if b is None or b.cell != CELL:
            continue
        f = _garage_wall(b)
        if f is None:
            continue
        p, q, nv = f
        mid = (p + q) / 2
        x, y = mid + nv * 1.6 + (q - p) / np.linalg.norm(q - p) * 2.2
        if ok(x, y, .7):
            yield "furniture/bin_steel", float(x), float(y), round(ground(x, y) + .06, 2), 0.0, 1.0
    b = D.by_id.get("w175119667")
    if b is not None:
        dp = _door_point(b, None, None)
        if dp is not None:
            x, y = dp[0] + 1.4, dp[1] + .8
            if ok(x, y, .7):
                yield "furniture/postbox", float(x), float(y), round(ground(x, y) + .06, 2), 250.0, 1.0