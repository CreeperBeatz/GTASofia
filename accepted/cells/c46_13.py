"""c46_13 - streets and courtyards of a low single-family quarter (Hristo Botev SW).

The maps give houses, sheds and numbered lanes (533-та, 517-та ...); everything a
person recognises here lives between the house and the lane: a worn path from the
gate to the front door, a low fence of pipe / wire / boards / hedge around the plot,
flower beds by the door, clothes lines and vegetable beds behind the house, gravel
yards where the garages cluster. All of it is generated from the map footprints with
rng(b.id), deterministic on every run. Every line and point is clipped against the
cell bounds, against every nearby building and against every traffic lane, so
nothing stands where cars drive or inside a house; heights come from ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, kit
from ks import roads as R

CELL = "c46_13"

PIPE = "#787f85"          # galvanised tube fence, sun-faded
RUST = "#7d6a55"
WIRE = "#5d6266"
CONC_POST = "#a5a094"
WOODF = "#8a745a"
BOARD = ["#9c8467", "#8d7a60", "#a89070", "#7e6c54"]
SOIL = "#6f5f49"
FLOWER = ["#b3423a", "#d9b23a", "#e8e4da", "#c76a8a", "#a84f9c"]
GREEN = "#5f7a45"


def _n(v):
    v = np.asarray(v, float)
    n = np.hypot(*v)
    return v / n if n > 1e-9 else v


def _edge_normal(p, q):
    d = np.asarray(q) - np.asarray(p)
    return _n([d[1], -d[0]])


def _tube_fence(m, P, r, h, color, posts_every, pr, pcolor, zoff=.0):
    """Straight run of posts + one top rail between them. P: (N,2) polyline points."""
    zs = np.array([ground(*p) + zoff for p in P])
    # posts
    if pr > 0:
        d = np.hypot(*np.diff(P, axis=0).T)
        s = np.r_[0, np.cumsum(d)]
        n = max(1, int(round(s[-1] / posts_every)))
        for k in range(n + 1):
            a = s[-1] * k / n
            x, y = np.interp(a, s, P[:, 0]), np.interp(a, s, P[:, 1])
            z = np.interp(a, s, zs)
            m.tube("metal", [(x, y, z - .05), (x, y, z + h)], pr, 6, pcolor)
    # rails follow the ground line
    for i in range(len(P) - 1):
        m.tube("metal", [(*P[i], zs[i] + h), (*P[i + 1], zs[i + 1] + h)], r, 4, color)
        if h > .8:
            m.tube("metal", [(*P[i], zs[i] + h * .55), (*P[i + 1], zs[i + 1] + h * .55)], r, 4, color)


def _pipe_fence(m, P, r, color=None):
    _tube_fence(m, P, .018, 1.05, color or (PIPE if r.random() < .7 else RUST), 2.4, .026, "#6d747a")


def _wire_fence(m, P, r):
    _tube_fence(m, P, .011, 1.1, WIRE, 3.0, 0.0, WIRE)     # rails only, concrete posts below
    zs = np.array([ground(*p) for p in P])
    d = np.hypot(*np.diff(P, axis=0).T)
    s = np.r_[0, np.cumsum(d)]
    n = max(1, int(round(s[-1] / 3.0)))
    for k in range(n + 1):
        a = s[-1] * k / n
        x, y = np.interp(a, s, P[:, 0]), np.interp(a, s, P[:, 1])
        z = np.interp(a, s, zs)
        m.box("concrete", (x, y, z + .55), (.08, .08, 1.2), 0, CONC_POST)


def _board_fence(m, P, r):
    zs = np.array([ground(*p) + .02 for p in P])
    d = np.hypot(*np.diff(P, axis=0).T)
    s = np.r_[0, np.cumsum(d)]
    n = max(1, int(round(s[-1] / 2.4)))
    col = r.choice(BOARD)
    for k in range(n + 1):
        a = s[-1] * k / n
        x, y = np.interp(a, s, P[:, 0]), np.interp(a, s, P[:, 1])
        z = np.interp(a, s, zs)
        m.box("wood", (x, y, z + .75), (.1, .1, 1.5), 0, WOODF)
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        L = math.dist(a, b)
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        for h in (.45, .85, 1.25):
            m.box("wood", (*mid, zs[i] + h), (L, .03, .14), ang, col)


def _fence(m, P, style, r):
    if style == 0: _pipe_fence(m, P, r)
    elif style == 1: _wire_fence(m, P, r)
    elif style == 2: _board_fence(m, P, r)
    else: kit.hedge(m, P, np.array([ground(*p) for p in P]), 1.2, 0, r, half=.32)


def _path(m, pts, w, mat, tint=None):
    z = lambda xs, ys: ground(xs, ys) + .07
    m.ribbon(mat, pts, w, z, tint)


def build(cell, m, lod):
    if lod > 0:
        return                                     # far away the yards read as plain grass
    bx = D.cells[cell]["bounds"]
    cellbox = sbox(*bx)
    near = cellbox.buffer(30)
    bs = [b for b in D.buildings if b.cell == cell]
    houses = [b for b in bs if b["kind"] in ("house", "yes", "apartments")]
    utils = [b for b in bs if b not in houses]
    roads = [(r, LineString(r["pts"])) for r in R.drivable()
             if r["kind"] in ("residential", "service", "unclassified", "living_street", "pedestrian")
             and not r["tunnel"] and not r["bridge"]]
    S = surfaces(cell)
    hard = unary_union([S[k] for k in ("carriageway", "pavement") if k in S and not S[k].is_empty])
    # the checker's forbidden zones, a little wider: every nearby building and every lane
    bldX = unary_union([b.poly().buffer(.5) for b in D.buildings if b.poly().intersects(near)])
    laneX = unary_union([R.line(r).buffer(r["width"] / 2 + .45, cap_style=2)
                         for r in R.drivable()
                         if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
                        or [Point(1e9, 1e9)])

    def safe(line, minlen=1.2):
        """Parts of a line that stay in the cell, clear of every building and every lane.
        The lane cut is 12 cm wider: a line ending exactly on a lane border (e.g. at the
        flat cap of a road stub) would leave its last tube vertex inside the lane."""
        q = line.intersection(cellbox).difference(bldX).difference(laneX.buffer(.12, cap_style=2))
        return [np.asarray(g.coords) for g in getattr(q, "geoms", [q])
                if g.geom_type == "LineString" and g.length > minlen]

    def free(p, margin=0.0):
        """True where a point (plus its margin) is in the cell, out of buildings and lanes."""
        p = Point(float(p[0]), float(p[1]))
        if not cellbox.contains(p): return False
        q = p.buffer(margin) if margin > 0 else p
        return not bldX.contains(q) and not laneX.contains(q)

    for b in houses:
        r = rng(b["id"], "yard")
        poly = shapely.Polygon(b.ring)
        cx, cy = b["centre"]
        near_r = [(ls.distance(poly), rid, ls) for rid, ls in roads if ls.distance(poly) < 42]
        if not near_r:
            continue
        near_r.sort(key=lambda t: t[0])
        d, rid, ls = near_r[0]
        s = ls.project(Point(cx, cy))
        E = np.asarray(ls.interpolate(s).coords[0])
        outward = _n(np.array([cx, cy]) - E)
        t = _n(np.asarray(ls.interpolate(min(s + .6, ls.length)).coords[0]) - E)
        if abs(t @ outward) > .9:                  # road runs into the house: use its normal
            t = np.array([-outward[1], outward[0]])
        # front edge and door
        ring = b["ring"]
        bi, bdot = 0, -2
        for i in range(len(ring)):
            nrm = _edge_normal(ring[i], ring[(i + 1) % len(ring)])
            dot = float(nrm @ outward)
            if dot > bdot: bdot, bi = dot, i
        p, q = np.asarray(ring[bi]), np.asarray(ring[(bi + 1) % len(ring)])
        door = (p + q) / 2 + outward * .25
        wall_dir = _n(q - p)
        depth = d - rid["width"] / 2
        # how far the hard strip (road + pavement) reaches towards this house
        reach = rid["width"] / 2
        for f in np.linspace(.4, 1.0, 13):
            pt = E + outward * (rid["width"] / 2 + f * 6)
            if hard.contains(Point(*pt)):
                reach = rid["width"] / 2 + f * 6
        # the fence line stays in front of the house, never behind its own wall
        f_off = min(reach + .7, d - .9)
        p_off = min(reach + .15, d - .35)
        has_front = f_off > rid["width"] / 2 + .3
        edge_pt = E + outward * p_off
        gate = E + outward * (f_off if has_front else max(p_off - .3, rid["width"] / 2 + .1))
        u = lambda pt: float((np.asarray(pt) - E) @ t)

        # ---- worn path: door -> gate -> kerb
        ln = LineString([tuple(door), tuple(gate), tuple(edge_pt)]).intersection(cellbox).difference(bldX)
        for g in getattr(ln, "geoms", [ln]):
            if g.geom_type == "LineString" and g.length > .5:
                _path(m, [tuple(c) for c in g.coords], 1.0 + .3 * r.random(),
                      "paving" if r.random() < .45 else "soil",
                      "#c9c4b6" if r.random() < .5 else "#b7ab97")

        if depth > 3.2:
            style = r.choices([0, 1, 2, 3], [42, 26, 17, 15])[0]
            # ---- plot width from the nearest neighbours on this road
            us = sorted(u(h["centre"]) for h in houses if h["id"] != b["id"]
                        and abs(u(h["centre"]) - u(b["centre"])) < 26)
            uc = u(b["centre"])
            side = [abs(x - uc) for x in us if abs(x - uc) > 1]
            w = min(13.0, max(6.0, 2 * min(side) * .92)) if side else 9.0
            gu = min(max(u(door), -w / 2 + 1.6), w / 2 - 1.6)
            F = gate                               # the fence line runs through the gate point
            # ---- front fence with a gate gap
            if has_front:
                for a, bb in ((-w / 2, gu - 1.25), (gu + 1.25, w / 2)):
                    if bb - a > 1.2:
                        for P in safe(LineString([F + t * a, F + t * bb])):
                            _fence(m, P, style, r)
                for sgn in (-1, 1):
                    gp = F + t * (gu + sgn * 1.25)
                    if free(gp, .08):
                        z = ground(*gp)
                        m.tube("metal", [(*gp, z), (*gp, z + 1.15)], .03, 6, "#6d747a" if style != 2 else WOODF)

            # ---- side fences between neighbouring plots
            for h in houses:
                if h["id"] <= b["id"]: continue
                du = u(h["centre"]) - uc
                if not (3.5 < abs(du) < 15): continue
                if R.line(rid).distance(shapely.Polygon(h.ring)) > 30: continue
                um = uc + du / 2
                start = F + t * um
                end = start + outward * min(10.0, depth + 2.5)
                st = style if r.random() < .6 else r.choices([0, 1, 2], [5, 3, 2])[0]
                for P in safe(LineString([start, end])):
                    _fence(m, P, st, r)

            # ---- flower beds by the door
            if r.random() < .8:
                for sgn in (-1, 1):
                    if r.random() < .25: continue
                    c = door + wall_dir * sgn * (1.5 + .8 * r.random()) + outward * .55
                    wd, hd = 1.5 + .8 * r.random(), .55
                    wdire = wall_dir * wd / 2
                    ndir = outward * hd / 2
                    ringp = [c - wdire - ndir, c + wdire - ndir, c + wdire + ndir, c - wdire + ndir]
                    if not all(free(pp, .12) for pp in ringp): continue
                    m.polygon("soil", [tuple(pp) for pp in ringp], lambda xs, ys: ground(xs, ys) + .1, color=SOIL)
                    for k in range(5):
                        fp = c + wall_dir * r.uniform(-wd / 2 + .15, wd / 2 - .15) + outward * r.uniform(-.15, .25)
                        z = ground(*fp)
                        m.quad("leaf", (fp[0] - .09, fp[1], z + .1), (fp[0] + .09, fp[1], z + .1),
                               (fp[0] + .09, fp[1], z + .34), (fp[0] - .09, fp[1], z + .34),
                               color=r.choice(FLOWER))

            # ---- clothes line and vegetable bed behind the house
            back = np.array([cx, cy]) - outward * (math.hypot(*b["box"]) / 2 + 3.2)
            if depth > 4.5 and r.random() < .55:
                a, bb = back - t * 3.2, back + t * 3.2
                ln = LineString([tuple(a), tuple(bb)])
                if (free(a, .1) and free(bb, .1) and ln.within(cellbox)
                        and not ln.intersects(bldX) and not ln.intersects(laneX)):
                    za, zb = ground(*a), ground(*bb)
                    m.tube("metal", [(*a, za), (*a, za + 2.2)], .035, 5, "#8b8f92")
                    m.tube("metal", [(*bb, zb), (*bb, zb + 2.2)], .035, 5, "#8b8f92")
                    mid = (a + bb) / 2
                    for hh in (2.1, 1.8):
                        m.tube("rail", [(*a, za + hh), (*mid, ground(*mid) + hh - .12), (*bb, zb + hh)], .008, 3, "#9a9c9e")
            if depth > 6 and r.random() < .32:
                vc = np.array([cx, cy]) - outward * (math.hypot(*b["box"]) / 2 + 5.5)
                L, W = 5.0, 3.2
                nn = _n(np.array([-t[1], t[0]]))
                ringp = [vc + t * sx * L / 2 + nn * sy * W / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                if all(free(pp, .3) for pp in ringp) and free(vc, .3):
                    m.polygon("soil", [tuple(pp) for pp in ringp], lambda xs, ys: ground(xs, ys) + .09, color="#756449")
                    for k in (-1, 0, 1):
                        rp = vc + nn * k * .9
                        ang = math.degrees(math.atan2(t[1], t[0]))
                        m.box("soil", (*rp, ground(*rp) + .16), (L - .4, .3, .16), ang, "#5f5138")

    # ---- gravel / concrete yards where the garages and sheds cluster
    for b in utils:
        r = rng(b["id"], "apron")
        poly = shapely.Polygon(b.ring)
        pad = poly.buffer(1.0 + 1.2 * r.random(), join_style=2).difference(hard.buffer(.15)).intersection(cellbox)
        if pad.is_empty or pad.area < 4: continue
        mat = "gravel" if r.random() < .6 else "paving"
        m.drape(mat, pad, .05, 2.0, "#b9b4a6" if mat == "gravel" else None)

    # ---- one shared gravel yard for the garage cluster on the service lanes
    cl = [shapely.Polygon(b.ring) for b in utils
          if 7480 < b["centre"][0] < 7570 and 1040 < b["centre"][1] < 1078]
    if len(cl) > 3:
        hull = unary_union(cl).convex_hull.buffer(3.0).difference(hard.buffer(.2)).intersection(cellbox)
        if not hull.is_empty:
            m.drape("gravel", hull, .045, 3.0, "#b5b0a2")


def place(cell):
    """A few shared props the map data does not name: waste containers by the garages,
    bins at the curb of 533-та, bags by a few sheds. Nothing in a lane, in a building
    or outside the cell."""
    bx = D.cells[cell]["bounds"]
    cellbox = sbox(*bx)
    near = cellbox.buffer(30)
    hs = unary_union([b.poly().buffer(.2) for b in D.buildings if b.poly().intersects(near)])
    r = rng(cell, "props")
    bs = [b for b in D.buildings if b.cell == cell]
    utils = [b for b in bs if b["kind"] not in ("house", "yes", "apartments")]

    def ok(x, y):
        p = Point(x, y)
        return cellbox.contains(p) and not hs.contains(p) and not R.in_lane(x, y, margin=.8)

    # containers at the garage cluster
    cl = [b for b in utils if 7480 < b["centre"][0] < 7570 and 1040 < b["centre"][1] < 1078]
    for k in range(3):
        if not cl: break
        b = cl[k % len(cl)]
        x, y = b["centre"][0] + r.uniform(-6, 6), b["centre"][1] - r.uniform(4, 8)
        q = R.push_out(x, y, 1.2)
        if q and ok(*q):
            yield "furniture/container", q[0], q[1], ground(*q), r.uniform(0, 180), 1.0
    # steel bins near sheds and big houses along the lane
    n = 0
    for b in sorted(bs, key=lambda b: b["id"]):
        if n >= 6: break
        if b["kind"] in ("house", "yes") and r.random() < .25:
            x, y = b["centre"][0] + r.uniform(-8, 8), b["centre"][1] + r.uniform(-8, 8)
            q = R.push_out(x, y, 1.0)
            if q and ok(*q):
                yield "furniture/bin_steel", q[0], q[1], ground(*q), r.uniform(0, 360), 1.0
                n += 1
    # a couple of waste bags by sheds
    for b in utils[:14]:
        if r.random() < .3:
            x, y = b["centre"][0] + r.uniform(-4, 4), b["centre"][1] + r.uniform(-4, 4)
            q = R.push_out(x, y, .8)
            if q and ok(*q):
                yield "furniture/trashbag", q[0], q[1], ground(*q), r.uniform(0, 360), r.uniform(.8, 1.2)