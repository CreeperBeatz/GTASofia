"""Gardens and worn paths of the old village streets of c-15_10 (Дон, 755-та, 646-та).
The generic modules leave the plots between the houses empty grass. Here every house
gets what a person walking there expects: a worn earth path from the street gate to the
door, a low front fence (profiled sheet, wood pickets, concrete posts with wire or a
brick wall - per the rng), a clothes line behind the sheds, a stack of firewood and one
transformer hut by the garage row. The one bus stop on Дон street gets its sign and a
bench. Heights always from ground(x, y); nothing in the traffic lanes, nothing inside
a building. lod 1: only the paths (step 4 m)."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

OPEN_KEYS = ("grass", "yard", "bare", "industrial", "path_unpaved")   # ground a person walks / a fence stands on
ROAD_KINDS = ("residential", "service", "track", "unclassified", "tertiary", "primary")
FENCE_OFF = 2.4              # fence line beyond the carriageway edge (pavement + bank)
GATE_HALF = 1.5              # half width of the gate gap in the fence
PATH_W = .8                  # half width of the worn path
SHEET = ["#9aa8a6", "#93a09e", "#a0a49a", "#8e9a9c", "#a49e92", "#969c94",
         "#8a9498", "#a8a49a", "#8d6f56", "#7c8873"]           # faded profile sheet, close hues only
WOODP = ["#8a6a48", "#7a5c3e", "#94744e", "#6f5638"]                       # weathered pickets
BRICKC = ["#a87e64", "#9e755c", "#ab8268"]                                  # garden wall brick
CLOTH = ["#c8c2b4", "#9fb0ba", "#b48f86", "#8f9d8a", "#d0c8b8"]            # laundry, muted
SOIL = "#d9d2c4"                                                            # worn earth path, light warm tint


def _open(cell):
    sf = surfaces(cell)
    g = [sf[k] for k in OPEN_KEYS if k in sf and not sf[k].is_empty]
    return shapely.union_all(g) if g else shapely.Polygon()


def _near_roads(cell):
    bx = sbox(*D.cells[cell]["bounds"]).buffer(40)
    out = []
    for r in D.roads:
        if r["kind"] not in ROAD_KINDS or r.get("bridge"): continue
        L = LineString([p[:2] for p in r["pts"]])
        if L.intersects(bx): out.append((L, r["width"] / 2, r))
    shapely.prepare([L for L, *_ in out])
    return out


def _doorpoint(b):
    """The front door: mapped entrance if any, else the middle of the main edge."""
    ed = b.get("entrances") or []
    R_ = b.ring
    if ed:
        e = ed[0]["edge"]; p, q = np.array(R_[e]), np.array(R_[(e + 1) % len(R_)])
        return p + (q - p) / np.linalg.norm(q - p) * min(ed[0]["at"], np.linalg.norm(q - p))
    e = b.main_edge(); i = e["i"]; p, q = np.array(R_[i]), np.array(R_[(i + 1) % len(R_)])
    return (p + q) / 2


def _poly(b):
    return shapely.Polygon(b.ring)


def _runs(ts, ok):
    """Consecutive stretches of True in a boolean array of samples ts -> [(t0, t1)]."""
    out, s, last = [], None, None
    for t, o in zip(ts, ok):
        if o and s is None: s = t
        if not o and s is not None: out.append((s, last)); s = None
        if o: last = t
    if s is not None: out.append((s, last))
    return [(a, b) for a, b in out if b - a >= 1.4]


def _garden_segs(cell):
    """The yard edges the shared barriers module will fence itself: yard polygons big
    enough, near a building, whose edge lies on the pavement side. Copied from the
    acceptance test of ground/barriers.py so a front fence is never built twice."""
    sf = surfaces(cell)
    yards, pav = sf.get("yard"), sf.get("pavement")
    if yards is None or pav is None: return []
    hp = [Polygon(b.ring) for b in D.in_cell("buildings", cell)]
    pb = pav.buffer(0.9)
    mapped = [LineString(l["pts"]) for l in D.in_cell("lines", cell) if str(l.get("kind", "")).startswith("barrier")]
    parts = list(yards.geoms) if yards.geom_type == "MultiPolygon" else ([yards] if yards.geom_type == "Polygon" else [])
    out = []
    for y in parts:
        if y.geom_type != "Polygon" or y.area < 60: continue
        if not any(y.distance(h) < 14 for h in hp): continue
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString": continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                ls = LineString([p, q])
                if ls.length < 3 or ls.intersection(pb).length <= 1.0: continue
                if any(ls.distance(mp) < 1.3 for mp in mapped): continue
                out.append(ls)
    return out


def _fence_sheet(m, p, q, z, r, col):
    """Profiled steel sheet panels, ~2.2 m wide, 1.4-1.6 m high, patchwork colours on posts."""
    L = math.dist(p, q); n = max(1, round(L / 2.2)); a = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    d = np.array([q[0] - p[0], q[1] - p[1]]) / L
    for i in range(n):
        t0, t1 = i * L / n + .04, (i + 1) * L / n - .04
        h = 1.42 + r.uniform(0, .18)
        c = (p[0] + d[0] * (t0 + t1) / 2, p[1] + d[1] * (t0 + t1) / 2, z + h / 2 + .04)
        m.box("metal", c, (t1 - t0, .045, h), a, r.choice(SHEET))
        cp = (p[0] + d[0] * i * L / n, p[1] + d[1] * i * L / n, z + .78)
        m.box("metal_dark", cp, (.09, .09, 1.62), a, "#6a6e70")


def _fence_wood(m, p, q, z, r, col):
    """Wood picket fence: posts every 2.8 m, vertical boards 0.11 m wide with gaps."""
    L = math.dist(p, q); a = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    d = np.array([q[0] - p[0], q[1] - p[1]]) / L
    npost = max(2, math.ceil(L / 2.8) + 1)
    for i in range(npost):
        t = min(i * L / (npost - 1), L)
        m.box("wood", (p[0] + d[0] * t, p[1] + d[1] * t, z + .62), (.1, .1, 1.34), a, r.choice(WOODP))
    n = max(1, round(L / .30))
    for i in range(n + 1):
        t = i * L / n
        if min(abs(t - k * L / (npost - 1)) for k in range(npost)) < .09: continue
        m.box("wood", (p[0] + d[0] * t, p[1] + d[1] * t, z + .58), (.115, .025, 1.16), a, col)
    for hz in (.35, 1.02):                                        # horizontal rails behind the boards
        m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + hz), (L, .05, .09), a, r.choice(WOODP))


def _fence_wire(m, p, q, z, r, col):
    """Concrete posts every 3 m with two strands of wire."""
    L = math.dist(p, q); a = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    d = np.array([q[0] - p[0], q[1] - p[1]]) / L
    npost = max(2, math.ceil(L / 3.0) + 1)
    ts = [min(i * L / (npost - 1), L) for i in range(npost)]
    for t in ts:
        m.box("concrete", (p[0] + d[0] * t, p[1] + d[1] * t, z + .68), (.12, .12, 1.42), a, "#9d998e")
    for t0, t1 in zip(ts[:-1], ts[1:]):
        for hz in (.42, .72, 1.02, 1.30):                             # four strands, a slight sag between posts
            m.tube("metal_dark",
                   [(p[0] + d[0] * t0, p[1] + d[1] * t0, z + hz),
                    (p[0] + d[0] * (t0 + t1) / 2, p[1] + d[1] * (t0 + t1) / 2, z + hz - .05),
                    (p[0] + d[0] * t1, p[1] + d[1] * t1, z + hz)], .013, 4, "#565b5d")


def _fence_wall(m, p, q, z, r, col):
    """Low brick garden wall, 0.95 m, with a plastered coping."""
    L = math.dist(p, q); a = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    d = np.array([q[0] - p[0], q[1] - p[1]]) / L
    n = max(1, round(L / 1.3))
    for i in range(n):
        t0, t1 = i * L / n, (i + 1) * L / n
        c = (p[0] + d[0] * (t0 + t1) / 2, p[1] + d[1] * (t0 + t1) / 2, z + .47)
        m.box("brick", c, (t1 - t0, .26, .94), a, col)
        m.box("plaster", (c[0], c[1], z + .97), (t1 - t0 + .02, .34, .07), a, "#c9c2b2")


def _clothesline(m, cx, cy, z, ang, r):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    P = lambda u, v: (cx + u * ca - v * sa, cy + u * sa + v * ca)
    for u, v in ((-2.2, -1.3), (2.2, -1.3), (-2.2, 1.3), (2.2, 1.3)):
        m.box("wood", (*P(u, v), z + .85), (.09, .09, 1.7), ang, r.choice(WOODP))
    for v, hz in ((-1.3, 1.66), (1.3, 1.58)):
        pts = [(*P(-2.2 + 4.4 * t / 4, v), z + hz - .13 * math.sin(math.pi * t / 4)) for t in range(5)]
        m.tube("metal_dark", pts, .009, 4, "#5f6365")
    for i in range(3):                                             # a few pieces of laundry
        u = -1.5 + i * 1.4 + r.uniform(-.2, .2); col = r.choice(CLOTH)
        a1, a2 = (*P(u, -1.3), z + 1.62), (*P(u + .68, -1.3), z + 1.60)
        b1, b2 = (*P(u, -1.3), z + .74), (*P(u + .68, -1.3), z + .78)
        m.quad("fabric", b1, b2, a2, a1, col); m.quad("fabric", a1, a2, b2, b1, col)


def _woodpile(m, x, y, z, ang, r):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    rows = ((0, 3), (.24, 2), (.48, 1))
    for hz, n in rows:
        for i in range(n):
            u = (i - (n - 1) / 2) * .27
            px, py = x + u * ca, y + u * sa
            m.tube("wood", [(px - .42 * sa, py + .42 * ca, z + hz + .12), (px + .42 * sa, py - .42 * ca, z + hz + .12)],
                   .125, 5, r.choice(["#7a5c3e", "#8a6a48", "#6f5638"]))


def _huts(m, x, y, z, ang, r):
    """Transformer hut: concrete plinth, faded metal cabinet, dark door."""
    m.box("concrete", (x, y, z + .08), (1.4, 1.1, .16), ang, "#b0aca2")
    m.box("metal", (x, y, z + .95), (1.15, .85, 1.6), ang, "#8a9a92")
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    m.box("metal_dark", (x + .585 * ca, y + .585 * sa, z + .92), (.03, .7, 1.42), ang, "#5d666c")
    m.box("metal", (x, y, z + 1.82), (1.25, .95, .1), ang, "#7d8288")


def build(cell, m, lod):
    r = rng(cell)
    cellbox = sbox(*D.cells[cell]["bounds"])
    OPEN = _open(cell)
    shapely.prepare(OPEN)
    roads = _near_roads(cell)
    gseg = _garden_segs(cell)          # front edges the shared barriers module fences
    blds = [(b, _poly(b)) for b in D.buildings if sbox(*D.cells[cell]["bounds"]).buffer(60).contains(shapely.Point(b.centre))]
    houses = [b for b in D.in_cell("buildings", cell) if b["kind"] not in ("garages", "shed", "warehouse")]
    UTIL = [b for b in D.in_cell("buildings", cell) if b["kind"] in ("garages", "shed", "warehouse")]

    def ok(x, y, lane=.8, bself=None, bclear=.35, bl=None):
        if not cellbox.buffer(1.0).contains(Point(x, y)): return False
        if not shapely.contains(OPEN, Point(x, y)): return False
        if R.in_lane(x, y, lane): return False
        for L, hw, _ in roads:
            if L.distance(Point(x, y)) < hw + .8: return False
        dmin, who = 1e9, None
        for bb, p in (bl if bl is not None else blds):
            d = p.distance(Point(x, y))
            if d < dmin: dmin, who = d, bb
        if dmin < bclear: return False
        if bself is not None and who is not bself: return False
        return True

    # ---- worn earth paths: door -> gate -> kerb, and a fence with a gate gap per house
    for b in houses + UTIL:
        nearb = [(bb, p) for bb, p in blds if p.distance(Point(*b.centre)) < 40]
        door = _doorpoint(b)
        near = min(((L.distance(Point(*door)), L, hw) for L, hw, _ in roads), key=lambda t: t[0], default=None)
        if near is None or near[0] > 45: continue
        d0, L, hw = near
        s = L.project(Point(*door)); F = np.array(L.interpolate(s).coords[0])
        nside = door - F; nside = nside / (np.linalg.norm(nside) or 1)
        dvec = np.array(L.interpolate(min(s + .5, L.length)).coords[0]) - np.array(L.interpolate(max(s - .5, 0)).coords[0])
        dvec = dvec / (np.linalg.norm(dvec) or 1)
        C = F + nside * (hw + FENCE_OFF)
        ts = [float((np.array(pt) - F) @ dvec) for pt in b.ring]
        Lf = min(max(max(ts) - min(ts) + 3.5, 7), 24); tc = (max(ts) + min(ts)) / 2
        t_door = float((door - C) @ dvec)
        t_door = min(max(t_door, tc - Lf / 2 + 1.2), tc + Lf / 2 - 1.2)
        # path (and fence) only where the shared barriers module leaves this frontage open:
        # a worn path would otherwise run straight into their hedge, which has no gate here
        t0, t1 = tc - Lf / 2, tc + Lf / 2
        fline = LineString([tuple(C + dvec * t0), tuple(C + dvec * t1)])
        shared = any(fline.distance(g) < 2.2 for g in gseg)
        if not (shared or b in UTIL):
            G = C + dvec * t_door
            line = LineString([tuple(door), tuple(G), tuple(F)])
            strip = line.buffer(PATH_W, cap_style=2).intersection(OPEN).intersection(cellbox.buffer(1.5))
            if not strip.is_empty:
                m.drape("soil", strip, dz=.09, step=2 if lod == 0 else 4, color=SOIL)
        if b in UTIL or lod or shared: continue
        # fence samples
        tsamp = np.arange(t0, t1 + .01, .5)
        pts = [tuple(C + dvec * t) for t in tsamp]
        okv = [ok(x, y, .8, b, bl=nearb) and abs(t - t_door) > GATE_HALF for (x, y), t in zip(pts, tsamp)]
        style = r.choices(["sheet", "wood", "wire", "wall"], [.42, .26, .22, .10])[0]
        col = r.choice(SHEET if style == "sheet" else WOODP if style == "wood" else BRICKC if style == "wall" else ["#6a6e70"])
        fn = {"sheet": _fence_sheet, "wood": _fence_wood, "wire": _fence_wire, "wall": _fence_wall}[style]
        for a, bb in _runs(tsamp, okv):
            p = tuple(C + dvec * a); q = tuple(C + dvec * bb)
            fn(m, p, q, ground(*p), r, col)
        for gt in (t_door - GATE_HALF, t_door + GATE_HALF):          # gate posts at both sides of the gap
            if t0 + .3 < gt < t1 - .3:
                gp = C + dvec * gt
                if not ok(gp[0], gp[1], .8, b, bl=nearb): continue
                m.box("concrete", (gp[0], gp[1], ground(*gp) + .7), (.16, .16, 1.5), math.degrees(math.atan2(dvec[1], dvec[0])), "#b5b1a6")

    if lod: return

    # ---- clothes lines behind the sheds and garages
    nl = 0
    for b in UTIL:
        if nl >= 2: break
        c = np.array(b.centre); r2 = rng(b.id, "line")
        for k in range(10):
            ang = r2.uniform(0, 360); dist = r2.uniform(5, 9)
            x, y = c + np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]) * dist
            if all(ok(x + du, y + dv, 2.0, None, 1.2) for du, dv in ((-2.2, -1.3), (2.2, -1.3), (-2.2, 1.3), (2.2, 1.3))):
                _clothesline(m, x, y, ground(x, y), ang, r2); nl += 1; break

    # ---- firewood stack beside a shed
    for b in UTIL:
        if b["kind"] == "shed":
            c = np.array(b.centre); r2 = rng(b.id, "wood")
            for k in range(10):
                ang = r2.uniform(0, 360)
                x, y = c + np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]) * r2.uniform(4, 7)
                if ok(x, y, 1.5, None, 1.0):
                    _woodpile(m, x, y, ground(x, y), ang, r2); break
            break

    # ---- one transformer hut by the garage row
    for b in UTIL:
        if b["kind"] != "garages": continue
        c = np.array(b.centre); r2 = rng(b.id, "hut")
        for k in range(14):
            ang = r2.uniform(0, 360)
            x, y = c + np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]) * r2.uniform(5, 10)
            if ok(x, y, 2.0, None, 1.6):
                _huts(m, x, y, ground(x, y), ang, r2); break
        break


def place(cell):
    """Fruit trees in the big open gardens. The bus stop on Дон street is left to the
    shared furniture module, which puts a shelter (bench + sign on the post) or a sign
    pole there by itself - adding another sign or bench beside it only clutters."""
    cellbox = sbox(*D.cells[cell]["bounds"])
    sf = surfaces(cell)
    OPEN = _open(cell)
    roads = _near_roads(cell)
    blds = [_poly(b) for b in D.buildings if cellbox.buffer(20).contains(shapely.Point(b.centre))]
    r = rng(cell, "fruit")
    got = []
    for _ in range(600):
        if len(got) >= 5: break
        x, y = cellbox.bounds[0] + r.random() * 200, cellbox.bounds[1] + r.random() * 200
        p = Point(x, y)
        if not shapely.contains(OPEN, p): continue
        if R.in_lane(x, y, 3): continue
        if any(L.distance(p) < hw + 6 for L, hw, _ in roads): continue
        if any(q.distance(p) < 8 for q in blds): continue
        if any(math.dist((x, y), g) < 15 for g in got): continue
        got.append((x, y))
        yield "trees/fruit", x, y, ground(x, y) + .02, r.uniform(0, 360), r.uniform(.75, 1.05)