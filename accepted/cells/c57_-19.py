"""c57_-19 - Gorublyane centre, villa quarter off Samokovsko shose.

What the generic modules leave empty here: every plot of this old gardening
neighbourhood has its own yard fence and gate (the map has no barrier lines at
all), worn dirt paths from gate to front door, clothes lines in the side yards,
a couple of transformer huts by the garage coops, and the restaurant's terrace
tables on its road-side yard.  Heights from ground(); fences are clipped away
from carriageway, pavement, neighbours and the cell edge.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import Mesh, Wall, D, ground, rng, surfaces
from ks import roads as R

CELL = "c57_-19"
HOUSE_KINDS = ("house", "apartments", "detached", "yes")

# ---- muted, sun-faded palettes (Sofia plots, not garden-centre rainbow)
SHEET = ["#7d8a84", "#8a8f8c", "#77857b", "#94897b", "#6f7a80", "#8d8578", "#7c6a54", "#5f6a6e"]
WALLC = ["#e6dcc4", "#d9c9a8", "#cfc9bc", "#e0cfa0", "#c4c0b2", "#d8ad7e", "#c9c2b2", "#b9c2b0"]
BRICKW = "#a07860"
CONC = "#b0aca3"
POSTC = "#5d6266"
HEDGE = "#5c7a45"
PATHC = "#c8bb9f"
_PP = [0.0, 0.0]                       # post-spacing state for _fence_side


def _hex(c):
    c = c.lstrip("#")
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def _shade(c, k):
    v = [min(255, max(0, round(x * (1 + k)))) for x in _hex(c)]
    return "#" + "".join(f"{x:02x}" for x in v)


def _clamp(v, a, b):
    return max(a, min(b, v))


def _line_isect(a1, d1, a2, d2):
    """intersection of two 2D lines (point + unit dir); None when parallel."""
    cr = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(cr) < 1e-9:
        return None
    t = ((a2[0] - a1[0]) * d2[1] - (a2[1] - a1[1]) * d2[0]) / cr
    return (a1[0] + t * d1[0], a1[1] + t * d1[1])


def _plot_rect(poly, road, road_w, r):
    """Fence rectangle around a house: expanded minimum-rotated-rectangle, front
    side (towards the road) pulled in, back side given room for a yard."""
    mrr = poly.minimum_rotated_rectangle
    if poly.area / mrr.area < .55:
        return poly.buffer(2.4, join_style=2)
    c = list(mrr.exterior.coords)[:-1]
    n = len(c)
    mids, out = [], []
    for i in range(n):
        p, q = np.array(c[i]), np.array(c[(i + 1) % n])
        d = q - p
        L = float(np.hypot(*d)) or 1e-9
        u = d / L
        out.append((p, u, np.array([u[1], -u[0]])))
        mids.append(p + u * L / 2)
    rl = LineString(road)
    dist = [rl.distance(Point(m)) for m in mids]
    fi = int(np.argmin(dist))
    d = [0.0] * n
    d[fi] = _clamp(dist[fi] - road_w / 2 - 1.35, 1.1, 4.2)
    d[(fi + 2) % n] = 3.0 + r.random() * 1.4
    for k in ((fi + 1) % n, (fi + 3) % n):
        d[k] = 1.9 + r.random() * .9
    pts = []
    for k in range(n):
        # corner k: intersection of the offset line of edge k-1 with that of edge k
        a1, d1, _ = out[(k - 1) % n]
        a2, d2, _ = out[k]
        o1 = a1 + out[(k - 1) % n][2] * d[(k - 1) % n]
        o2 = a2 + out[k][2] * d[k]
        q = _line_isect(o1, d1, o2, d2)
        pts.append(q if q else tuple(mids[k]))
    return Polygon(pts)


def _fence_side(m, run, kind, h, col, r, gg):
    """One valid run of fence along run points (2D, CCW plot boundary -> outside is right)."""
    n = len(run)
    if n < 2:
        return
    _PP[0], _PP[1] = 0.0, -1e9        # cumulative length, length of last post
    # outward normal of the run (away from the plot): boundary is CCW
    for i in range(n - 1):
        p = np.array(run[i], float)
        q = np.array(run[i + 1], float)
        d = q - p
        L = float(np.hypot(*d))
        if L < .05:
            continue
        u = d / L
        nrm = np.array([u[1], -u[0]])
        pi, qi = p - nrm * .06, q - nrm * .06
        zb = min(gg(*p), gg(*q)) - .07
        zt = max(gg(*p), gg(*q)) + h
        if kind == "hedge":
            m.wall("hedge", Wall(tuple(p), tuple(q), zb + .05, zt), color=HEDGE)
            continue
        if kind == "bars":
            # low brick plinth + steel bars + two rails
            m.wall("brick", Wall(tuple(p), tuple(q), zb, zb + .5), color=BRICKW)
            m.wall("brick", Wall(tuple(qi), tuple(pi), zb, zb + .5), color=_shade(BRICKW, -.12))
            m.quad("brick", (*p, zb + .5), (*q, zb + .5), (*qi, zb + .5), (*pi, zb + .5), _shade(BRICKW, .08))
            continue
        # metal sheet / plaster wall: outer + inner face + top edge
        mat = "metal" if kind == "metal" else "plaster"
        c1 = col if (kind != "metal" or i % 2 == 0) else _shade(col, .06)
        m.wall(mat, Wall(tuple(p), tuple(q), zb, zt), color=c1)
        m.wall(mat, Wall(tuple(qi), tuple(pi), zb, zt), color=_shade(c1, -.14))
        m.quad(mat, (*p, zt), (*q, zt), (*qi, zt), (*pi, zt), _shade(c1, .1))
        ang = math.degrees(math.atan2(u[1], u[0]))
        mid = (p + q) / 2
        if kind == "wall":
            # dark plinth + concrete coping: a plain render wall reads as a slab
            # without them; the plinth hides the soil line, the cap kills the flicker
            po, qo = p + nrm * .03, q + nrm * .03
            m.wall("plaster", Wall(tuple(po), tuple(qo), zb, zb + .3), color=_shade(col, -.3))
            m.box("concrete", (mid[0], mid[1], zt + .045), (L + .07, .3, .09), ang, "#9d998f")
        else:
            m.tube("metal_dark", [(p[0], p[1], zt - .03), (q[0], q[1], zt - .03)], .022, 4, _shade(col, -.22))
        # posts at a realistic 2.5-3 m spacing (not every 0.45 m step)
        _PP[0] += L
        if _PP[0] - _PP[1] >= 2.6:
            _PP[1] = _PP[0]
            if kind == "wall":
                m.box("plaster", (p[0], p[1], (zb + zt) / 2 + .04), (.2, .34, zt - zb + .08), ang, _shade(col, -.16))
            else:
                m.box("metal_dark", (p[0], p[1], (zb + zt) / 2 + .03), (.09, .16, zt - zb + .06), ang, _shade(col, -.3))


def _bars_fill(m, run, h, col, gg):
    """vertical bars + rails over a 'bars' run (added after the plinth)."""
    for i in range(len(run) - 1):
        p = np.array(run[i], float)
        q = np.array(run[i + 1], float)
        d = q - p
        L = float(np.hypot(*d))
        if L < .3:
            continue
        u = d / L
        nrm = np.array([u[1], -u[0]])
        zb = max(gg(*p), gg(*q)) + .5
        zt = max(gg(*p), gg(*q)) + h
        k = max(1, int(L / .42))
        for t in range(k + 1):
            s = p + u * (L * t / k)
            a, b = s - nrm * .03, s + nrm * .03
            m.quad("metal_dark", (*a, zb), (*b, zb), (*b, zt), (*a, zt), col)
            m.quad("metal_dark", (*b, zb), (*a, zb), (*a, zt), (*b, zt), col)
        for hz in (zb + .12, zt - .04):
            m.tube("metal_dark", [(*p, hz), (*q, hz)], .02, 4, col)


def _gate(m, c, tdir, gg, r):
    """posts, concrete apron and one leaf standing open across a 2.8 m gap."""
    c = np.array(c, float)
    t = np.array(tdir, float)
    t /= np.hypot(*t)
    ang = math.degrees(math.atan2(t[1], t[0]))
    z0 = gg(*c)
    for s in (-1, 1):
        p = c + s * 1.4 * t
        m.box("metal_dark", (p[0], p[1], z0 + .92), (.1, .1, 1.84), ang, POSTC)
        m.box("concrete", (p[0], p[1], z0 + .12), (.2, .2, .24), ang, CONC)
    # apron across the gate
    nrm = np.array([t[1], -t[0]])
    a, b = c - t * 1.4, c + t * 1.4
    a2, b2 = a - nrm * .9, b - nrm * .9
    m.quad("concrete", (*a, z0 + .1), (*b, z0 + .1), (*b2, z0 + .1), (*a2, z0 + .1), "#b5b1a8")
    # one leaf closed on the right half, one swung open on the left
    m.box("metal", (c[0] + .7 * t[0], c[1] + .7 * t[1], z0 + .78), (1.34, .05, 1.5), ang, "#6e7a72")
    da = math.radians(78)
    od = t * math.cos(da) - nrm * math.sin(da)
    hinge = c - t * 1.4
    oc = hinge + od * .67
    m.box("metal", (oc[0], oc[1], z0 + .78), (1.34, .05, 1.5), math.degrees(math.atan2(od[1], od[0])), "#6e7a72")


def _clothes(m, p, tdir, gg):
    """two steel poles and a line, in a side yard."""
    p = np.array(p, float)
    t = np.array(tdir, float)
    t /= np.hypot(*t)
    z = gg(*p)
    for s in (-1, 1):
        q = p + s * 2.2 * t
        m.tube("metal", [(q[0], q[1], gg(*q) - .05), (q[0], q[1], gg(*q) + 2.1)], .03, 5, "#8a8f8c")
    m.tube("rail", [(p[0] - t[0] * 2.2, p[1] - t[1] * 2.2, z + 2.05), (p[0] + t[0] * 2.2, p[1] + t[1] * 2.2, z + 2.05)], .008, 3, "#d8d4c6")


def _hut(m, x, y, ang, gg, r):
    """transformer hut: concrete box, dark door, yellow warning plate."""
    z = gg(x, y)
    m.box("concrete", (x, y, z + 1.05), (1.9, 1.3, 2.1), ang, "#b3aea2")
    m.box("concrete", (x, y, z + 2.16), (2.0, 1.4, .12), ang, "#9d9a92")
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    m.quad("metal_dark", (x - .45 * c + .66 * s, y - .45 * s - .66 * c, z + .1), (x + .45 * c + .66 * s, y + .45 * s - .66 * c, z + .1),
           (x + .45 * c + .66 * s, y + .45 * s - .66 * c, z + 1.75), (x - .45 * c + .66 * s, y - .45 * s - .66 * c, z + 1.75), "#4a4f52")
    m.quad("sign", (x - .3 * c + .67 * s, y - .3 * s + .67 * c, z + 1.5), (x + .3 * c + .67 * s, y + .3 * s + .67 * c, z + 1.5),
           (x + .3 * c + .67 * s, y + .3 * s + .67 * c, z + 1.9), (x - .3 * c + .67 * s, y - .3 * s + .67 * c, z + 1.9), "#e0b455")


def build(cell, m, lod):
    if lod:
        return                                                            # lod 1: nothing, the fences read as noise from 700 m
    bx = D.cells[cell]["bounds"]
    cellbox = sbox(bx[0] + 1.0, bx[1] + 1.0, bx[2] - 1.0, bx[3] - 1.0)
    gg = ground
    sf = surfaces(cell)
    hard = unary_union([sf[k] for k in ("pavement", "carriageway") if k in sf and not sf[k].is_empty]).buffer(.35)
    roads = [r for r in R.drivable() if LineString([p[:2] for p in r["pts"]]).intersects(cellbox.buffer(60))]
    lane = unary_union([LineString([p[:2] for p in r["pts"]]).buffer(r["width"] / 2 + .5, cap_style=2) for r in roads]) \
        if roads else Point(1e7, 1e7)
    allb = [b for b in D.buildings if Polygon(b["ring"]).intersects(cellbox.buffer(25))]
    houses = [b for b in allb if b["cell"] == cell and b.get("kind") in HOUSE_KINDS and b.get("area", 0) >= 35]
    block_all = unary_union([Polygon(b["ring"]).buffer(.25) for b in allb])
    shapely.prepare(hard)
    shapely.prepare(lane)
    shapely.prepare(block_all)
    trees = [Point(p["x"], p["y"]) for p in D.points.get("tree", []) if cellbox.buffer(15).contains(Point(p["x"], p["y"]))]
    tree_g = unary_union([t.buffer(1.6) for t in trees]) if trees else Point(1e7, 1e7)
    shapely.prepare(tree_g)

    def ok(x, y, own):
        if not cellbox.contains(Point(x, y)):
            return False
        if hard.contains(Point(x, y)) or lane.contains(Point(x, y)):
            return False
        if block_all.contains(Point(x, y)) or own.contains(Point(x, y)):
            return False
        return True

    for b in houses:
        r = rng(b["id"], "fence")
        poly = Polygon(b["ring"])
        ctr = poly.centroid
        # nearest road: the gate and the front of the plot follow it
        best = min(roads, key=lambda r: LineString([p[:2] for p in r["pts"]]).distance(ctr)) if roads else None
        if best is None:
            continue
        bl = LineString([p[:2] for p in best["pts"]])
        plot = _plot_rect(poly, [p[:2] for p in best["pts"]], best["width"], r)
        plot = plot.intersection(cellbox).difference(hard).difference(block_all)
        parts = [g for g in shapely.get_parts(plot) if g.geom_type == "Polygon" and g.area > 6]
        if not parts:
            continue
        plot = max(parts, key=lambda g: g.area)
        own = poly.buffer(.15)
        shapely.prepare(own)
        # fence type and colours for this plot
        k = r.random()
        kind = "metal" if k < .42 else "wall" if k < .76 else "bars" if k < .9 else "hedge"
        h = {"metal": 1.62 + r.random() * .2, "wall": 1.55 + r.random() * .3, "bars": 1.7 + r.random() * .15, "hedge": 1.1 + r.random() * .2}[kind]
        col = r.choice(SHEET) if kind == "metal" else r.choice(WALLC)
        # walk the boundary, collect valid runs
        ext = list(plot.exterior.simplify(.06).coords)[:-1]
        if len(ext) < 3:
            continue
        rl = bl
        runs, gate = [], None
        for i in range(len(ext)):
            p = np.array(ext[i], float)
            q = np.array(ext[(i + 1) % len(ext)], float)
            L = float(np.hypot(*(q - p)))
            if L < .5:
                continue
            u = (q - p) / L
            step = .45
            ts = np.arange(0, L + 1e-6, step)
            if ts[-1] < L - .05:
                ts = np.r_[ts, L]
            pts = [tuple(p + u * t) for t in ts]
            val = [ok(x, y, own) for x, y in pts]
            # gate window on the edge closest to the road
            mid = (p + q) / 2
            if rl.distance(Point(mid)) < 14 and L > 4.5 and gate is None:
                gc = float(np.clip(np.dot(np.array(ctr.coords[0]) - p, u), 1.6, L - 1.6))
                for shift in (0, .5, -.5, 1.0, -1.0, 1.5, -1.5):
                    g2 = gc + shift
                    a, bb = g2 - 1.45, g2 + 1.45
                    if a < .3 or bb > L - .3:
                        continue
                    idx = [t for t in range(len(ts)) if a - .2 <= ts[t] <= bb + .2]
                    if idx and all(val[t] for t in idx):
                        gate = (tuple(p + u * g2), tuple(u))
                        for t in idx:
                            val[t] = False
                        break
            cur = []
            for t in range(len(pts)):
                if val[t]:
                    cur.append(pts[t])
                else:
                    if len(cur) >= 2 and (cur[-1][0] - cur[0][0]) ** 2 + (cur[-1][1] - cur[0][1]) ** 2 > .8:
                        runs.append(cur)
                    cur = []
            if len(cur) >= 2:
                runs.append(cur)
        for run in runs:
            _fence_side(m, run, kind, h, col, r, gg)
            if kind == "bars":
                _bars_fill(m, run, h, _shade(col, .1), gg)
        if gate:
            gc_, td_ = gate
            tn = np.array([td_[1], -td_[0]])
            corners = [np.array(gc_) + s1 * 1.5 * np.array(td_) + s2 * 1.5 * tn for s1 in (-1, 1) for s2 in (0, -1)]
            if all(ok(c[0], c[1], own) for c in corners):
                _gate(m, gate[0], gate[1], gg, r)
            else:
                gate = None
        if gate:
            # worn path from the gate to the front door wall
            gc = Point(gate[0])
            tp = poly.exterior.interpolate(poly.exterior.project(gc))
            midp = np.array([(gc.x + tp.x) / 2, (gc.y + tp.y) / 2]) + np.array([-(tp.y - gc.y), tp.x - gc.x]) / (math.dist((gc.x, gc.y), (tp.x, tp.y)) + 1e-6) * r.uniform(-.7, .7)
            strip = LineString([(gc.x, gc.y), tuple(midp), (tp.x, tp.y)]).buffer(.42, cap_style=1)
            strip = strip.intersection(plot.buffer(.4)).difference(block_all)
            if not strip.is_empty and strip.area > 1:
                m.drape("soil", strip, .085, 2, PATHC)
            # clothes line in the side yard of some plots
            if r.random() < .3:
                for t in (-1, 1):
                    side = np.array([-gate[1][1], gate[1][0]]) * t
                    p = np.array(gate[0]) + side * 3.2 + np.array(gate[1]) * r.uniform(-1.5, 1.5)
                    if ok(p[0], p[1], own) and not tree_g.contains(Point(*p)):
                        _clothes(m, p, gate[1], gg)
                        break

    # ---- transformer huts by the garage coops
    huts = 0
    for gx, gy in ((9665, -5301), (9663, -5375), (9761, -5276)):
        if huts >= 2:
            break
        r = rng("hut", gx, gy)
        for _ in range(40):
            x = gx + r.uniform(-14, 14)
            y = gy + r.uniform(-14, 14)
            if not (cellbox.buffer(-2).contains(Point(x, y))):
                continue
            pad = Point(x, y).buffer(1.35)
            if lane.intersects(pad) or hard.intersects(pad) or block_all.intersects(pad) or tree_g.intersects(pad):
                continue
            if not ok(x, y, Point(1e7, 1e7)):
                continue
            _hut(m, x, y, r.uniform(0, 180), gg, r)
            huts += 1
            break


def place(cell):
    """waste containers by the garage coops, bins and the restaurant's terrace tables."""
    bx = D.cells[cell]["bounds"]
    cellbox = sbox(bx[0] + 3, bx[1] + 3, bx[2] - 3, bx[3] - 3)
    sf = surfaces(cell)
    hard = unary_union([sf[k] for k in ("pavement", "carriageway") if k in sf and not sf[k].is_empty]).buffer(.4)
    roads = [r for r in R.drivable() if LineString([p[:2] for p in r["pts"]]).intersects(cellbox.buffer(40))]
    lane = unary_union([LineString([p[:2] for p in r["pts"]]).buffer(r["width"] / 2 + .7, cap_style=2) for r in roads])
    hs = unary_union([Polygon(b["ring"]).buffer(.4) for b in D.buildings if Polygon(b["ring"]).intersects(cellbox)])
    gg = ground
    out = []

    def free(x, y, pad=1.2):
        p = Point(x, y)
        return cellbox.contains(p) and not lane.contains(p) and not hard.contains(p) and not hs.contains(p.buffer(pad * .3))

    # containers: a grey pair and a green one where the cars park by the garages
    for (gx, gy), name in (((9660.5, -5306.5), "furniture/container"), ((9658.8, -5305.2), "furniture/container"), ((9662.2, -5372.0), "furniture/container_green")):
        if free(gx, gy):
            out.append((name, gx, gy, gg(gx, gy) + .02, 20 + (gx * 7 + gy * 3) % 60, 1.0))
    # restaurant terrace: two tables in its road-side yard
    rest = D.by_id["w440420642"]
    poly = Polygon(rest["ring"])
    rl = min((LineString([p[:2] for p in r["pts"]]) for r in roads), key=lambda l: l.distance(poly.centroid))
    c = poly.centroid
    s = rl.project(c)
    toward = np.array(rl.interpolate(s).coords[0]) - np.array([c.x, c.y])
    toward /= np.hypot(*toward) or 1
    for k, off in ((0, 5.5), (1, 7.5)):
        p = np.array([c.x, c.y]) + toward * off + np.array([toward[1], -toward[0]]) * (k * 3.2 - 1.6)
        if free(p[0], p[1], .8):
            out.append(("furniture/picnic_table", p[0], p[1], gg(p[0], p[1]) + .02, 15 + k * 40, 1.0))
    # a bin by the kiosk and by the restaurant corner
    for x, y in ((9663.0, -5290.0), (9722.0, -5341.5)):
        if free(x, y, .6):
            out.append(("furniture/bin_steel", x, y, gg(x, y) + .02, 0, 1.0))
    return out