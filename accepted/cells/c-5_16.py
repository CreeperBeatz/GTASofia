"""c-5_16 - the last rows of the old Ovcha kupel village along ул. Гайтанци, with the
open fields of the city edge to the north.

Hand details the generic modules leave empty:
  - worn dirt drives from the house gates to Гайтанци;
  - clothes lines and two small fenced kitchen gardens in the plots;
  - benches and bins by the roadside.

Everything that stands up is placed only on ground verified free of the carriageway
lane and of building footprints, using the same masks the checker uses.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, rng
from ks import roads as R


# ------------------------------------------------------------------ helpers
def _masks(cell):
    """The lane and building polygons the checker uses, prepared for fast queries."""
    bx = D.cells[cell]["bounds"]; near = shapely.box(*bx).buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                              and R.line(r).intersects(near)] or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs)
    return lane, hs


def _ok(lane, hs, x, y, ml=.45, mb=.5):
    """True where nothing is built and no car drives, with margins."""
    p = Point(x, y)
    return lane.distance(p) > ml and hs.distance(p) > mb


def _path(m, pts, w=1.5, dz=.035):
    """A worn dirt path: soil draped along a line buffer."""
    m.drape("soil", LineString(pts).buffer(w / 2, cap_style=2, join_style=2), dz, 2)


def _clothesline(m, x, y, ang, ln=4.0, n=3):
    """Two wooden posts, a wire and a few pieces of laundry, in a village garden."""
    a = math.radians(ang)
    ux, uy, px, py = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
    z = ground(x, y)
    for s in (-.5, .5):
        bx, by = x + ux * ln * s, y + uy * ln * s
        m.box("wood", (bx, by, z + 1.05), (.08, .08, 2.1), math.degrees(a) + 90, "#7d6a52")
    m.tube("metal", [[x - ux * ln / 2, y - uy * ln / 2, z + 2.0], [x + ux * ln / 2, y + uy * ln / 2, z + 2.0]], .012, 4, "#b9b9b9")
    r = rng(round(x, 1), round(y, 1), "laundry")
    for i in range(n):
        u = -ln / 2 + ln * (i + 1) / (n + 1) + r.uniform(-.3, .3)
        cx, cy = x + ux * u, y + uy * u
        w = r.uniform(.5, .85); h = r.uniform(.7, 1.15)
        m.quad("fabric",
               [cx - px * w / 2, cy - py * w / 2, z + 1.98],
               [cx + px * w / 2, cy + py * w / 2, z + 1.98],
               [cx + px * w / 2 + r.uniform(-.06, .06), cy + py * w / 2, z + 1.98 - h],
               [cx - px * w / 2 + r.uniform(-.06, .06), cy - py * w / 2, z + 1.98 - h],
               r.choice(["#c8c2b4", "#7c8894", "#b0563e", "#d9d2c0", "#5f7488", "#c9a26a", "#8896a8"]))


def _line_span_ok(lane, hs, x, y, ang, ln, ml=.45, mb=.55):
    """Every point a clothes line occupies: both posts, the wire, the hanging laundry."""
    a = math.radians(ang)
    ux, uy, px, py = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
    pts = [(x + ux * ln * s, y + uy * ln * s) for s in (-.5, .5)]
    for u in (-ln / 3, 0, ln / 3):
        for v in (-.55, .55):
            pts.append((x + ux * u + px * v, y + uy * u + py * v))
    return all(_ok(lane, hs, qx, qy, ml, mb) for qx, qy in pts)


def _line_spots(lane, hs, n=3):
    """Deterministic scan of the village plots for clothes-line positions."""
    cands = []
    x = -2758.0
    while x <= -2642.0:
        y = 1606.0
        while y <= 1666.0:
            for ang in (0, 90):
                if _line_span_ok(lane, hs, x, y, ang, 4.0):
                    cands.append((x, y, ang))
            y += 1.5
        x += 1.5
    rng("c-5_16", "lines").shuffle(cands)
    out = []
    for c in cands:
        if all(math.dist(c[:2], o[:2]) >= 16 for o in out):
            out.append(c)
        if len(out) == n: break
    return out


def _fence_span_ok(lane, hs, x0, y0, x1, y1, ml=.4, mb=.4):
    """Perimeter and middle of a small rectangle all on free ground."""
    cs = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    pts = []
    for i in range(4):
        a, b = cs[i], cs[(i + 1) % 4]
        L = math.dist(a, b); n = max(2, round(L / .7))
        for k in range(n + 1):
            t = k / n
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    pts.append(((x0 + x1) / 2, (y0 + y1) / 2))
    return all(_ok(lane, hs, qx, qy, ml, mb) for qx, qy in pts)


def _garden_spots(lane, hs, avoid, n=2):
    """Deterministic scan for two small kitchen gardens near the houses."""
    cands = []
    for (w, h) in ((7.5, 7.5), (8.5, 6.5)):
        x = -2757.0
        while x <= -2645.0:
            y = 1607.0
            while y <= 1664.0:
                if _ok(lane, hs, x + w / 2, y + h / 2, .4, .4) \
                   and hs.distance(Point(x + w / 2, y + h / 2)) < 22 \
                   and all(math.dist((x + w / 2, y + h / 2), a[:2]) >= 10 for a in avoid) \
                   and _fence_span_ok(lane, hs, x, y, x + w, y + h):
                    cands.append((x, y, x + w, y + h))
                y += 1.5
            x += 1.5
    rng("c-5_16", "gardens").shuffle(cands)
    out = []
    for c in cands:
        if all(math.dist(((c[0] + c[2]) / 2, (c[1] + c[3]) / 2),
                         ((o[0] + o[2]) / 2, (o[1] + o[3]) / 2)) >= 18 for o in out):
            out.append(c)
        if len(out) == n: break
    return out


def _garden_fence(m, x0, y0, x1, y1, gate=None, h=1.05):
    """Low fence of wooden posts and wire around a small kitchen garden; gate = (x, y) on one side."""
    cs = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    r = rng(round(x0, 1), round(y0, 1), "fence")
    for i in range(4):
        a, b = cs[i], cs[i + 1]
        L = math.dist(a, b); n = max(1, round(L / 2.4))
        for k in range(n + 1):
            t = k / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if gate and math.dist((x, y), gate) < 1.0: continue
            m.box("wood", (x, y, ground(x, y) + h / 2 - .05), (.09, .09, h + .1), r.uniform(0, 90), "#8a7660")
        for zz in (.45, .85):
            pts = []
            for k in range(n + 1):
                t = k / n
                x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                if gate and math.dist((x, y), gate) < 1.0: continue
                pts.append([x, y, ground(x, y) + zz])
            if len(pts) > 1: m.tube("metal", pts, .01, 4, "#9a9a94")


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod: return
    lane, hs = _masks(cell)

    # ---- worn dirt drives from the house gates to Гайтанци
    _path(m, [(-2739.5, 1647.5), (-2739.5, 1651.5)], 1.6)
    _path(m, [(-2704, 1654.5), (-2704, 1658.4)], 1.6)
    _path(m, [(-2676, 1661.6), (-2676, 1663.4)], 1.6)
    _path(m, [(-2717, 1642), (-2717, 1648.5)], 1.6)

    spots = _line_spots(lane, hs)
    gardens = _garden_spots(lane, hs, spots)

    # ---- clothes lines in the plots (verified free ground)
    for x, y, ang in spots:
        _clothesline(m, x, y, ang, 4.0, 3)

    # ---- two small fenced kitchen gardens, gate on the south side,
    #      tilled beds with crop rows inside
    for x0, y0, x1, y1 in gardens:
        _garden_fence(m, x0, y0, x1, y1, gate=((x0 + x1) / 2, y0))
        gx0, gy0, gx1, gy1 = x0 + .8, y0 + .8, x1 - .8, y1 - .8
        m.drape("soil", SBox(gx0, gy0, gx1, gy1), .05, 2)
        rb = rng(round(x0, 1), round(y0, 1), "beds")
        nb = max(2, int((gy1 - gy0) / 1.15))
        for k in range(nb):
            yy = gy0 + (gy1 - gy0) * (k + .5) / nb
            m.box("soil", ((gx0 + gx1) / 2, yy, ground((gx0 + gx1) / 2, yy) + .1),
                  (gx1 - gx0, .4, .2), 0, rb.choice(["#6e8248", "#7d8f52", "#647a42", "#8a975c"]))


# ------------------------------------------------------------------ props
def place(cell):
    lane, hs = _masks(cell)
    r = rng("c-5_16", "props")
    spots = _line_spots(lane, hs)
    gardens = _garden_spots(lane, hs, spots)
    blocked = [SBox(x0 - 1.2, y0 - 1.2, x1 + 1.2, y1 + 1.2) for x0, y0, x1, y1 in gardens]

    # ---- benches by the roadside trees
    for x, y, rot in ((-2738, 1651.5, 0), (-2757, 1648, 0), (-2676, 1662.6, 180)):
        if _ok(lane, hs, x, y, .5, .6) and not any(b.contains(Point(x, y)) for b in blocked) \
           and all(math.dist((x, y), s[:2]) >= 4 for s in spots):
            yield "furniture/bench_iron", x, y, ground(x, y) + .06, rot, 1.0

    # ---- bins at the crossroads of the plots
    for x, y in ((-2731, 1648.5), (-2683, 1660)):
        if _ok(lane, hs, x, y, .5, .6) and not any(b.contains(Point(x, y)) for b in blocked) \
           and all(math.dist((x, y), s[:2]) >= 4 for s in spots):
            yield "furniture/bin_steel", x, y, ground(x, y) + .06, r.uniform(0, 90), 1.0