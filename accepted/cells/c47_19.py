"""c47_19 - streets and courtyards of the villa quarter (Hristo Botev north-west).

What the map leaves empty and a person here would recognise:
  * low front fences along the street (weathered pipe, concrete post + wire,
    precast panel), each plot with its own gate opening where the path crosses;
  * worn slab / gravel paths from every gate to the front door;
  * gravel aprons in front of the garage co-ops and sheds;
  * desire lines across the big vacant greens that tie the streets together,
    kitchen plots with low wooden borders on the two largest of them;
  * clothes lines in the back yards;
  * benches under the trees of the greens, bins by the garages, a picnic table.
Everything is derived from the map data at run time; nothing is placed in a
traffic lane, inside a building or outside the cell.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

RES = ("house", "residential", "yes", "apartments")
GAR = ("garage", "garages")
SHED = ("shed", "annexe", "abandoned", "static_caravan")

PIPE_COLS = ["#4c5852", "#535e57", "#5a605e", "#495357", "#566058"]   # weathered pipe fence
PANEL_COLS = ["#b9b5aa", "#ada99e", "#c2beb2", "#a6a297", "#b5b1a4"]  # precast panel fence
POST_COL = "#a9a49a"                                                  # concrete post
WOOD = "#7a6046"
GATE_COL = "#525c58"
SLAB_TINT = "#b6b2aa"
DIRT_TINT = "#d8d2c4"
SOIL_COLS = ["#8f8272", "#877a6a", "#96897a"]          # dug beds, varied per plot
CROP_COLS = ["#5f6e46", "#6a7a4c", "#77804f"]          # low rows, dusty greens
WORN_TINT = "#cfc8ba"

_ctx_cache = {}


def _ctx(cell):
    """Everything the builders need, computed once per cell: cell box, lane union,
    building polygons, roads, pavement, grass patches."""
    C = _ctx_cache.get(cell)
    if C is not None:
        return C
    cb = cell_box(cell)
    near = cb.buffer(30)
    lanes = []
    for r in R.drivable():
        if r.get("tunnel") or r.get("bridge"):
            continue
        pts = [tuple(p[:2]) for p in r.get("pts") or []]
        if len(pts) < 2:
            continue
        L = LineString(pts)
        if L.intersects(near):
            lanes.append((r, L))
    lane = shapely.union_all([L.buffer(r["width"] / 2 - .1, cap_style=2) for r, L in lanes]) \
        if lanes else Point(1e9, 1e9)
    bpolys = []
    for b in D.buildings:
        p = Polygon(b["ring"], b.get("holes") or [])
        if p.intersects(near):
            bpolys.append((b["id"], p))
    hs = shapely.union_all([p.buffer(-.3) for _, p in bpolys]) if bpolys else Point(1e9, 1e9)
    sf = surfaces(cell)
    pav = sf.get("pavement")
    g = sf.get("grass")
    greens = []
    if g is not None and not g.is_empty:
        for q in getattr(g, "geoms", [g]):
            if q.geom_type != "Polygon" or q.area <= 500:
                continue
            # keep only the open part, clear of houses and garages
            op = q.difference(hs.buffer(1.2))
            for p2 in getattr(op, "geoms", [op]):
                if p2.geom_type == "Polygon" and p2.area > 400:
                    greens.append(p2)
    C = dict(cell=cell, cb=cb, near=near, lanes=lanes, lane=lane, bpolys=bpolys, hs=hs,
             pav=pav, greens=greens)
    _ctx_cache[cell] = C
    return C


def _free(C, x, y, pad=0.0):
    """True where a small object stands clear of lanes, buildings and the cell edge."""
    p = Point(x, y)
    if not C["cb"].buffer(-.3).covers(p):
        return False
    if C["lane"].covers(p.buffer(max(pad, .02))):
        return False
    for _, bp in C["bpolys"]:
        if bp.buffer(.15 + pad).covers(p):
            return False
    return True


def _edge_frame(C, b, poly):
    """(road record, road line, Q, u_hat, n_hat, front edge index, door point, dist):
    the free edge nearest the closest road, in a frame anchored at Q on the road."""
    cen = Point(b["centre"])
    r, L = min(C["lanes"], key=lambda t: t[1].distance(cen))
    ring = b["ring"]
    E = {e["i"]: e for e in b.get("edges") or []}
    best = None
    for i in range(len(ring)):
        e = E.get(i)
        if e and e.get("party", 0) > .5:
            continue
        p, q = ring[i], ring[(i + 1) % len(ring)]
        M = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        d = L.distance(Point(M))
        if best is None or d < best[0]:
            best = (d, i, M, p, q)
    if best is None:                                     # every edge is party: take the longest
        i = max(range(len(ring)), key=lambda i: math.dist(ring[i], ring[(i + 1) % len(ring)]))
        p, q = ring[i], ring[(i + 1) % len(ring)]
        best = (L.distance(cen), i, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), p, q)
    d, ei, M, p, q = best
    t = L.project(Point(M))
    Q = np.array(L.interpolate(t).coords[0])
    a = np.array(L.interpolate(max(t - .5, 0)).coords[0])
    b2 = np.array(L.interpolate(min(t + .5, L.length)).coords[0])
    u_hat = b2 - a
    u_hat = u_hat / (np.linalg.norm(u_hat) + 1e-9)
    n = np.array(M) - Q
    nl = np.linalg.norm(n)
    if nl < .3:
        n = np.array([-(q[1] - p[1]), q[0] - p[0]])
        nl = np.linalg.norm(n)
    n = n / (nl + 1e-9)
    door = None
    for e in b.get("entrances") or []:
        if e.get("edge") == ei:
            ln = math.dist(p, q)
            at = (e.get("at") or 0) / max(1e-6, ln)
            door = (p[0] + (q[0] - p[0]) * at, p[1] + (q[1] - p[1]) * at)
            break
    if door is None:
        door = M
    return r, L, Q, u_hat, n, ei, door, d


def _fence_offset(C, Q, n):
    """Distance from the road centre to the fence line: just behind the pavement."""
    pav = C["pav"]
    last = 2.6
    if pav is not None and not pav.is_empty:
        for o in np.arange(2.0, 15.0, .25):
            pt = Point(Q[0] + n[0] * o, Q[1] + n[1] * o)
            if pav.covers(pt):
                last = o
            elif o > last + 1.2:
                break
    return float(np.clip(last + .55, 3.9, 12.0))


def _fences(m, C):
    """Low front fence per plot, frontages tiled between neighbours, gate at the path."""
    r = rng(C["cell"], "fences")
    plots = []
    for b in D.in_cell("buildings", C["cell"]):
        if b["kind"] not in RES:
            continue
        poly = Polygon(b["ring"], b.get("holes") or [])
        rr, L, Q, u_hat, n, ei, door, d = _edge_frame(C, b, poly)
        if d > 26 or r.random() < .16:
            continue
        off = _fence_offset(C, Q, n)
        P0 = np.array(L.coords[0])
        us = [(np.array(v) - P0) @ u_hat for v in b["ring"]]
        u0, u1 = min(us) - 1.8, max(us) + 1.8
        if u1 - u0 < 4:
            continue
        ugate = float(np.clip((np.array(door) - P0) @ u_hat, u0 + 1.3, u1 - 1.3))
        side = 1 if u_hat[0] * (b["centre"][1] - Q[1]) - u_hat[1] * (b["centre"][0] - Q[0]) > 0 else -1
        plots.append(dict(b=b, rr=rr, P0=P0, u=u_hat, n=n, off=off, u0=u0, u1=u1, ugate=ugate,
                          door=door, poly=poly, side=side,
                          style=r.choice(["pipe", "pipe", "wire", "panel"])))
    by_road = {}
    for pl in plots:
        by_road.setdefault((id(pl["rr"]), pl["side"]), []).append(pl)
    for group in by_road.values():
        group.sort(key=lambda p: p["u0"])
        for i in range(len(group) - 1):
            mid = (group[i]["u1"] + group[i + 1]["u0"]) / 2
            group[i]["u1"] = min(group[i]["u1"], mid)
            group[i + 1]["u0"] = max(group[i + 1]["u0"], mid)
    for pl in plots:
        _one_fence(m, C, pl)


def _one_fence(m, C, pl):
    P0, u, n, off = pl["P0"], pl["u"], pl["n"], pl["off"]
    u0, u1, ug = pl["u0"], pl["u1"], pl["ugate"]
    if u1 - u0 < 2.5:
        return
    r = rng(pl["b"]["id"], "fence")
    gw = 1.05 + r.random() * .3
    col = r.choice(PIPE_COLS) if pl["style"] != "panel" else r.choice(PANEL_COLS)
    F = lambda uu: P0 + u * uu + n * off
    # posts at an even spacing, the gate gap left open
    span = u1 - u0
    step = 2.5 + r.random() * .5
    posts = []
    uu = u0 + ((step - (span % step)) / 2 if span > step else span / 2)
    while uu <= u1 + 1e-6:
        if not (ug - gw < uu < ug + gw):
            posts.append(uu)
        uu += step
    posts = sorted(set([round(x, 2) for x in posts] + [round(ug - gw, 2), round(ug + gw, 2)]))
    kept = [(uu, F(uu)) for uu in posts if _free(C, F(uu)[0], F(uu)[1], pad=.05)]
    if len(kept) < 2:
        return
    zb = {}
    for uu, p in kept:
        g = ground(p[0], p[1])
        pav = C["pav"]
        onpav = pav is not None and not pav.is_empty and pav.covers(Point(p))
        zb[uu] = g + (.11 if onpav else -.03)
    h = 1.12 if pl["style"] != "wire" else 1.18
    if pl["style"] == "pipe":
        for uu, p in kept:
            m.tube("metal_dark", [[p[0], p[1], zb[uu]], [p[0], p[1], zb[uu] + h]], .03, 5, col, caps=False)
        for (a, pa), (b2, pb) in zip(kept, kept[1:]):
            if b2 - a > 4.6 or C["lane"].covers(Point((pa + pb) / 2)):
                continue
            for vv in (.55, 1.02):
                m.tube("metal_dark", [[pa[0], pa[1], zb[a] + vv], [pb[0], pb[1], zb[b2] + vv]], .023, 4, col, caps=False)
    elif pl["style"] == "wire":
        for uu, p in kept:
            m.box("concrete", (p[0], p[1], zb[uu] + h / 2), (.07, .07, h), 0, POST_COL, bottom=False)
        for (a, pa), (b2, pb) in zip(kept, kept[1:]):
            if b2 - a > 4.6 or C["lane"].covers(Point((pa + pb) / 2)):
                continue
            for vv in (.5, .85, 1.12):
                m.tube("metal_dark", [[pa[0], pa[1], zb[a] + vv], [pb[0], pb[1], zb[b2] + vv]], .009, 3, "#77716a", caps=False)
    else:                                                    # precast panel
        for uu, p in kept:
            m.box("concrete", (p[0], p[1], zb[uu] + h / 2), (.09, .09, h), 0, POST_COL, bottom=False)
        ang = math.degrees(math.atan2(u[1], u[0]))
        for (a, pa), (b2, pb) in zip(kept, kept[1:]):
            w = b2 - a
            if w > 4.6 or w < .4 or C["lane"].covers(Point((pa + pb) / 2)):
                continue
            c = (pa + pb) / 2
            m.box("concrete_panel", (c[0], c[1], zb[a] + .62), (w - .12, .05, .96), ang, col, bottom=False)
    # gate: two heavier posts and one leaf standing half open into the plot
    gp = F(ug)
    for s in (-1, 1):
        p = F(ug + s * gw)
        if _free(C, p[0], p[1]):
            g = ground(p[0], p[1]) - .03
            m.tube("metal_dark", [[p[0], p[1], g], [p[0], p[1], g + 1.3]], .038, 5, GATE_COL, caps=False)
    leaf_w = gw - .15
    hx, hy = F(ug - gw)
    ang = math.atan2(-n[1], -n[0]) + math.radians(38)         # swung inwards, toward the house
    ex, ey = hx + math.cos(ang) * leaf_w, hy + math.sin(ang) * leaf_w
    if _free(C, ex, ey, pad=.1):
        g0 = ground(hx, hy) + .05
        for vv in (0.0, .95):
            m.tube("metal_dark", [[hx, hy, g0 + vv], [ex, ey, g0 + vv]], .02, 4, GATE_COL, caps=False)
        for px, py in ((hx, hy), (ex, ey)):
            m.tube("metal_dark", [[px, py, g0], [px, py, g0 + .95]], .02, 4, GATE_COL, caps=False)
    # gravel apron under the gate
    apr = Polygon([gp - u * 1.3 - n * .8, gp + u * 1.3 - n * .8,
                   gp + u * 1.3 + n * .9, gp - u * 1.3 + n * .9])
    apr = apr.intersection(C["cb"]).difference(C["lane"].buffer(.2))
    if apr.area > 1.5:
        m.drape("gravel", apr, .075, 2, "#c9c3b6")


def _aprons(m, C):
    """Gravel forecourt in front of every garage / shed, kept out of the lane,
    with a worn strip to the nearest house now and then."""
    for b in D.in_cell("buildings", C["cell"]):
        if b["kind"] not in GAR + SHED:
            continue
        poly = Polygon(b["ring"], b.get("holes") or [])
        rr, L, Q, u_hat, n, ei, door, d = _edge_frame(C, b, poly)
        if d > 30:
            continue
        ring = b["ring"]
        p, q = np.array(ring[ei], dtype=float), np.array(ring[(ei + 1) % len(ring)], dtype=float)
        cen = np.array(b["centre"], dtype=float)
        c = (p + q) / 2
        nout = c - cen
        nout = nout / (np.linalg.norm(nout) + 1e-9)
        w = min(math.dist(p, q), 7.5)
        tdir = (q - p) / (math.dist(p, q) + 1e-9)
        corners = [c - tdir * w / 2, c + tdir * w / 2,
                   c + tdir * w / 2 + nout * 4.6, c - tdir * w / 2 + nout * 4.6]
        ap = Polygon([tuple(xy) for xy in corners]).intersection(C["cb"]).difference(C["lane"].buffer(.25))
        if ap.area < 5:
            continue
        m.drape("gravel", ap, .07, 2, "#c6c0b3")
        r = rng(b["id"], "apron")
        if r.random() < .5:
            best = None
            for b2 in D.in_cell("buildings", C["cell"]):
                if b2["kind"] not in RES:
                    continue
                d2 = math.dist(b2["centre"], (float(c[0]), float(c[1])))
                if best is None or d2 < best[0]:
                    best = (d2, b2)
            if best and best[0] < 26:
                b2 = best[1]
                _, _, _, _, _, _, door2, _ = _edge_frame(C, b2, Polygon(b2["ring"], b2.get("holes") or []))
                a = c + nout * 2.0
                e = np.array(door2, dtype=float)
                keep = C["cb"].buffer(-1.6)
                if keep.covers(Point(a[0], a[1])) and keep.covers(Point(e[0], e[1])):
                    m.ribbon("gravel", [tuple(a), tuple((a + e) / 2 + np.array([-nout[1], nout[0]]) * r.uniform(-2, 2)), tuple(e)],
                             .8 + r.random() * .3, lambda xs, ys: ground(xs, ys) + .085, color=DIRT_TINT)


def _paths(m, C):
    """Worn path from the gate to the front door at every lod: slabs or gravel."""
    for b in D.in_cell("buildings", C["cell"]):
        if b["kind"] not in RES:
            continue
        r = rng(b["id"], "path")
        if r.random() < .2:
            continue
        poly = Polygon(b["ring"], b.get("holes") or [])
        rr, L, Q, u_hat, n, ei, door, d = _edge_frame(C, b, poly)
        if d > 26:
            continue
        us = [(np.array(v) - Q) @ u_hat for v in b["ring"]]
        if max(us) - min(us) < 2.6:
            continue
        off = _fence_offset(C, Q, n)
        ug = float(np.clip((np.array(door) - Q) @ u_hat, min(us) + 1.3, max(us) - 1.3))
        g = Q + u_hat * ug + n * (off - .6)                  # just inside the fence line
        door = np.array(door, dtype=float)
        mid = (g + door) / 2 + np.array([-n[1], n[0]]) * r.uniform(-1.5, 1.5)
        keep = C["cb"].buffer(-1.6)
        if not (keep.covers(Point(g[0], g[1])) and keep.covers(Point(mid[0], mid[1]))
                and keep.covers(Point(door[0], door[1]))):
            continue
        mat, tint = ("paving", SLAB_TINT) if r.random() < .55 else ("gravel", DIRT_TINT)
        m.ribbon(mat, [tuple(g), tuple(mid), tuple(door)], .95 + r.random() * .3,
                 lambda xs, ys: ground(xs, ys) + .09, color=tint)


def _greens(m, C):
    """Desire lines across the big vacant greens; kitchen plots on the two largest."""
    gs = sorted(C["greens"], key=lambda g: -g.area)
    for gi, g in enumerate(gs[:4]):
        r = rng(C["cell"], "green", gi)
        cen = np.array(g.representative_point().coords[0])
        ang = r.random() * math.pi
        d = np.array([math.cos(ang), math.sin(ang)])
        line = LineString([tuple(cen - d * 90), tuple(cen + d * 90)]).intersection(g)
        segs = [s for s in getattr(line, "geoms", [line]) if s.geom_type == "LineString" and s.length > 12]
        if not segs:
            continue
        s = max(segs, key=lambda s: s.length)
        pts = [tuple(xy) for xy in s.coords]
        m.ribbon("gravel", pts, 1.15, lambda xs, ys: ground(xs, ys) + .08, color=WORN_TINT)
        # extend each end toward the nearest street, stopping clear of the lane
        for end in (pts[0], pts[-1]):
            e = np.array(end)
            best = None
            for rr, L in C["lanes"]:
                q = np.array(L.interpolate(L.project(Point(e))).coords[0])
                dd = float(np.linalg.norm(q - e))
                if best is None or dd < best[0]:
                    best = (dd, q)
            dd, q = best
            if not 6 < dd < 40:
                continue
            direction = (e - q) / dd
            stop = q + direction * 3.7
            midpt = (e + stop) / 2
            if C["hs"].covers(Point(midpt)) or C["lane"].covers(Point(midpt)):
                continue
            if not C["cb"].buffer(-1.6).covers(Point(midpt[0], midpt[1])):
                continue
            m.ribbon("gravel", [tuple(e), tuple(stop)], 1.1,
                     lambda xs, ys: ground(xs, ys) + .08, color=WORN_TINT)
        if gi < 2 and g.area > 900:
            _plots(m, C, g, gi)


def _plots(m, C, g, gi):
    """Rows of tended kitchen plots (3.2 x 5.5 m) with low wooden borders on a green."""
    r = rng(C["cell"], "plots", gi)
    mrr = g.minimum_rotated_rectangle
    co = list(mrr.exterior.coords)[:-1]
    el = [math.dist(co[i], co[(i + 1) % 4]) for i in range(4)]
    i_long = 0 if el[0] >= el[1] else 1
    o = np.array(co[i_long])
    u = (np.array(co[(i_long + 1) % 4]) - o) / el[i_long]
    v = np.array([-u[1], u[0]])
    W, H, gap = 3.2, 5.5, 1.3
    n_acc = int(min(4, (el[i_long] - 6) // (W + gap)))
    if n_acc < 1:
        return
    base = np.array(g.representative_point().coords[0]) - u * (n_acc * (W + gap)) / 2
    for k in range(n_acc):
        for side in (0, 1):
            c0 = base + u * (k * (W + gap)) + v * (side * (H + 2.4) - (H + 2.4) / 2)
            corners = [c0, c0 + u * W, c0 + u * W + v * H, c0 + v * H]
            poly = Polygon([tuple(xy) for xy in corners])
            if not g.covers(poly):
                continue
            cc = poly.representative_point()
            if not _free(C, cc.x, cc.y, pad=.4):
                continue
            zs = [ground(x, y) for x, y in corners]
            if max(zs) - min(zs) > .5:
                continue
            soil = poly.intersection(C["cb"])
            if soil.area < 6:
                continue
            m.drape("soil", soil, .09, 2, r.choice(SOIL_COLS))
            ang = math.degrees(math.atan2(u[1], u[0]))
            # three low rows of crops so the beds do not read as flat puddles
            for j in range(3):
                rc = c0 + u * (W * .25) + v * (.9 + j * 1.5)
                m.box("soil", (rc[0], rc[1], ground(rc[0], rc[1]) + .12), (W - .5, .55, .14),
                      ang, CROP_COLS[(j + k) % 3], bottom=False)
            for (a2, b2) in ((corners[0], corners[1]), (corners[2], corners[3]),
                             (corners[1], corners[2]), (corners[3], corners[0])):
                a2, b2 = np.array(a2), np.array(b2)
                mid = (a2 + b2) / 2
                ln = math.dist(a2, b2)
                rz = ground(mid[0], mid[1])
                m.box("wood", (mid[0], mid[1], rz + .14), (ln, .09, .28),
                     math.degrees(math.atan2(b2[1] - a2[1], b2[0] - a2[0])), WOOD, bottom=False)


def _lines(m, C):
    """Clothes lines in some back yards: two posts and one or two wires."""
    n_done = 0
    for b in D.in_cell("buildings", C["cell"]):
        if b["kind"] not in RES or n_done >= 9:
            continue
        r = rng(b["id"], "line")
        if r.random() > .22:
            continue
        poly = Polygon(b["ring"], b.get("holes") or [])
        rr, L, Q, u_hat, n, ei, door, d = _edge_frame(C, b, poly)
        cen = np.array(b["centre"], dtype=float)
        p = cen - n * (math.sqrt(poly.area) / 2 + 3.4)
        if not _free(C, p[0], p[1], pad=.3):
            continue
        ang = math.atan2(u_hat[1], u_hat[0]) + r.uniform(-.3, .3)
        half = 1.6 + r.random() * .8
        a = (p[0] - math.cos(ang) * half, p[1] - math.sin(ang) * half)
        b2 = (p[0] + math.cos(ang) * half, p[1] + math.sin(ang) * half)
        if not _free(C, b2[0], b2[1], pad=.3):
            continue
        ga, gb = ground(*a), ground(*b2)
        for pt, gz in ((a, ga), (b2, gb)):
            m.tube("wood", [[pt[0], pt[1], gz - .05], [pt[0], pt[1], gz + 1.95]], .04, 5, WOOD, caps=False)
        for dv in (1.85, 1.45):
            m.tube("metal_dark", [[a[0], a[1], ga + dv], [b2[0], b2[1], gb + dv]], .007, 3, "#8a8578", caps=False)
        n_done += 1


def build(cell, m, lod):
    C = _ctx(cell)
    if not C["lanes"]:
        return
    _aprons(m, C)
    _paths(m, C)
    if lod == 0:
        _fences(m, C)
        _greens(m, C)
        _lines(m, C)
    else:
        for gi, g in enumerate(sorted(C["greens"], key=lambda g: -g.area)[:3]):
            r = rng(cell, "green", gi)
            ang = r.random() * math.pi
            d = np.array([math.cos(ang), math.sin(ang)])
            cen = np.array(g.representative_point().coords[0])
            line = LineString([tuple(cen - d * 90), tuple(cen + d * 90)]).intersection(g)
            segs = [s for s in getattr(line, "geoms", [line]) if s.geom_type == "LineString" and s.length > 12]
            if not segs:
                continue
            s = max(segs, key=lambda s: s.length)
            m.ribbon("gravel", [tuple(xy) for xy in s.coords], 1.15,
                     lambda xs, ys: ground(xs, ys) + .08, color=WORN_TINT)


def place(cell):
    """Benches under the trees of the greens, bins by the garages, one picnic table."""
    C = _ctx(cell)
    r = rng(cell, "place")
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    greens = C["greens"]
    made = []
    for t in trees:
        if len(made) >= 3:
            break
        x, y = t["x"], t["y"]
        if not any(g.covers(Point(x, y)) for g in greens):
            continue
        for _ in range(6):
            a = r.random() * 2 * math.pi
            bx, by = x + math.cos(a) * 2.6, y + math.sin(a) * 2.6
            if not _free(C, bx, by, pad=.3):
                continue
            if any(math.dist((bx, by), pq) < 14 for pq in made):
                break
            made.append((bx, by))
            rot = math.degrees(math.atan2(y - by, x - bx))
            yield "furniture/bench", bx, by, ground(bx, by) + .05, rot, .95 + r.random() * .1
            break
    gar = [b for b in D.in_cell("buildings", cell) if b["kind"] in GAR]
    gar.sort(key=lambda b: -b["area"])
    for b in gar[:2]:
        poly = Polygon(b["ring"], b.get("holes") or [])
        rr, L, Q, u_hat, n, ei, door, d = _edge_frame(C, b, poly)
        ring = b["ring"]
        p, q = np.array(ring[ei], dtype=float), np.array(ring[(ei + 1) % len(ring)], dtype=float)
        c = (p + q) / 2
        nout = c - np.array(b["centre"], dtype=float)
        nout = nout / (np.linalg.norm(nout) + 1e-9)
        tdir = (q - p) / (math.dist(p, q) + 1e-9)
        for s in (-1, 1):
            bx, by = c + nout * 3.4 + tdir * s * 2.2
            if _free(C, bx, by, pad=.3):
                yield "furniture/bin_steel", bx, by, ground(bx, by) + .04, r.random() * 360, 1.0
    if greens:
        g = max(greens, key=lambda g: g.area)
        c = g.representative_point()
        for _ in range(8):
            bx, by = c.x + r.uniform(-6, 6), c.y + r.uniform(-6, 6)
            if _free(C, bx, by, pad=.8):
                yield "furniture/picnic_table", bx, by, ground(bx, by) + .05, r.random() * 360, 1.0
                break