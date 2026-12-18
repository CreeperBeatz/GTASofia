"""c02_19 - kv. Fakulteta (south-east edge): a village-style quarter of single-storey
houses along Suhodolska, Drastar and 319-ta, with a big open field in the middle north.

What the shared modules leave empty here is the life of a village street:
worn dirt paths across the field where people actually walk (bus stop <-> houses <->
319-ta), low front garden fences of the three village kinds (metal tube, coloured
sheet, low plaster wall with wire on top), clothes lines in side yards, a bench or
two by the field and bins at the two open bus stops.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

MAIN = ("Суходолска", "Дръстър", "319-та")
SHEET = ["#7d8c8a", "#8c6f58", "#6f7f68", "#98918a", "#7c6a76", "#8a8478"]   # faded sheet fences
CLOTH = ["#e8e4da", "#b9c4d2", "#c96f5e", "#7d94b0", "#d9c9a0", "#8aa08a"]


def _polys(g):
    return list(getattr(g, "geoms", [g]))


def build(cell, m, lod):
    if lod >= 1:                                     # far away: the village reads as roofs only
        return
    r = rng(cell, "c02_19")
    S = surfaces(cell)
    pav = S.get("pavement")
    shapely.prepare(pav) if pav is not None and not pav.is_empty else None
    # obstacle sets identical to the checker: every drivable lane and every building
    # near the cell (neighbours included), so nothing we place can trip the check
    bx = D.cells[cell]["bounds"]
    near = sbox(bx[0] - 30, bx[1] - 30, bx[2] + 30, bx[3] + 30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .35, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                              and R.line(r).intersects(near)] or [Point(1e9, 1e9)])
    shapely.prepare(lane)
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)] or [Point(1e9, 1e9)])
    shapely.prepare(hs)
    houses = [b for b in D.in_cell("buildings", cell)
              if b.kind in ("house", "yes", "apartments") and b.area > 35]

    # ---------------- worn dirt paths across the field ----------------
    # bus stop -> north through the field to 319-ta; a branch along the field's south edge;
    # a short link from Drastar to the bus stop corner.
    paths = [
        ([(-1300.5, 2312.0), (-1298.5, 2322.0), (-1301.0, 2334.0), (-1304.0, 2346.0),
          (-1305.5, 2358.0), (-1303.0, 2370.0), (-1301.0, 2381.0), (-1299.0, 2388.0)], 1.5),
        ([(-1299.0, 2318.0), (-1288.0, 2321.0), (-1276.0, 2324.5), (-1266.0, 2327.0)], 1.3),
        ([(-1309.5, 2305.0), (-1304.0, 2308.5), (-1300.5, 2312.0)], 1.2),
        ([(-1305.5, 2358.0), (-1312.0, 2362.0), (-1318.0, 2368.0)], 1.1),
    ]
    zp = lambda x, y: ground(x, y) + .085
    for pts, w in paths:
        g = LineString(pts)
        if g.intersects(lane):                        # never over a carriageway
            g = g.difference(lane.buffer(.3))
        for q in _polys(g):
            if q.geom_type == "LineString" and q.length > 1.0:
                m.ribbon("soil", [list(c) for c in q.coords], w, zp, color="#a9b2b6")

    # ---------------- front garden fences along the two village streets ----------------
    for b in houses:
        fr = [e for e in b.edges if e.get("road") in ("Дръстър", "319-та", "Суходолска") and e["party"] < .5 and e["len"] > 5.5]
        if not fr:
            continue
        e = max(fr, key=lambda e: e["len"])
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        p, q = np.asarray(p), np.asarray(q)
        L = float(np.linalg.norm(q - p))
        u = (q - p) / L
        n = np.array([u[1], -u[0]])                    # one of the two normals; pick the garden side below
        mid0 = (p + q) / 2
        # garden side = away from the road centre line
        cl = mid0
        bd = 1e9
        for rr in D.in_cell("roads", cell):
            if rr["tags"].get("name") != e["road"]:
                continue
            ls = LineString(rr["pts"])
            d = ls.distance(Point(mid0))
            if d < bd:
                bd = d
                cl = np.asarray(ls.interpolate(ls.project(Point(mid0))).coords[0], dtype=float)
        if float(np.dot(cl - mid0, n)) < 0:
            n = -n                                # n now points from the house toward the road
        if bd > 13:                               # "road" here just means nearest road; no front yard to fence
            continue
        # stand the fence at the outer end of the clear strip before pavement / lane:
        # walk outward from the house while the line stays clear; stop at the first hit.
        cur, last = 0.4, None
        while cur < 6.0:
            g = LineString([p + n * cur, q + n * cur])
            hit = shapely.intersects(g, lane)
            if not hit and pav is not None and not pav.is_empty:
                hit = not g.intersection(pav).is_empty
            if hit:
                break
            last = cur
            cur += .2
        if last is None or last < 1.2:            # house sits right at the pavement: no front yard
            continue
        t = last
        a0, a1 = p + n * t, q + n * t
        fl = LineString([a0, a1])
        if shapely.intersects(fl, hs):              # would cut through a neighbour
            continue
        rr = rng(b["id"], "fence")
        kind = rr.choices(["tube", "sheet", "wall"], [.42, .33, .25])[0]
        gate = rr.uniform(.35, .65) * L                # driveway gap in the middle
        gw = rr.uniform(2.4, 3.2)
        spans = [(0.0, gate - gw / 2), (gate + gw / 2, L)]
        _fence(m, fl, spans, kind, rr)

    # ---------------- clothes lines in side yards ----------------
    for b in houses:
        if rng(b["id"], "line").random() > .16:
            continue
        xs = [c[0] for c in b.ring]; ys = [c[1] for c in b.ring]
        w, d = max(xs) - min(xs), max(ys) - min(ys)
        side = rng(b["id"], "line2").choice((0, 1))    # 0: east/west side, 1: north/south side
        if side == 0:
            x = max(xs) + 1.6 if rng(b["id"], "l3").random() < .5 else min(xs) - 1.6
            y0, y1 = min(ys) + 1.5, max(ys) - 1.5
            a, bb = (x, y0), (x, y1)
        else:
            y = max(ys) + 1.6 if rng(b["id"], "l4").random() < .5 else min(ys) - 1.6
            x0, x1 = min(xs) + 1.5, max(xs) - 1.5
            a, bb = (x0, y), (x1, y)
        a, bb = np.asarray(a), np.asarray(bb)
        L = float(np.linalg.norm(bb - a))
        gl = LineString([a, bb])
        if L < 4 or shapely.intersects(gl, hs) or shapely.intersects(gl, lane):
            continue
        _clothesline(m, a, bb, rng(b["id"], "cloth"))


def _fence(m, fl, spans, kind, rr):
    """One fence line with gate gaps. spans = list of (u0, u1) along the line in metres."""
    a = np.asarray(fl.coords[0]); b = np.asarray(fl.coords[-1])
    L = float(np.linalg.norm(b - a)); u = (b - a) / L
    ang = math.degrees(math.atan2(u[1], u[0]))
    col_sheet = rr.choice(SHEET)

    def P(s, v=0.0):
        q = a + u * s
        return (q[0], q[1], v)

    def box(mat, s0, s1, h0, h1, th, color):
        """a thin wall panel from s0 to s1 along the fence, z h0..h1, thickness th"""
        c = a + u * ((s0 + s1) / 2)
        sz = (s1 - s0, th, h1 - h0)
        m.box(mat, (c[0], c[1], (h0 + h1) / 2 + ground(c[0], c[1])), sz, ang, color=color)

    if kind == "tube":
        for s0, s1 in spans:
            if s1 - s0 < .3: continue
            box("metal_dark", s0, s1, .98, 1.06, .05, None)
            box("metal_dark", s0, s1, .52, .58, .05, None)
            n = max(1, round((s1 - s0) / 2.2))
            for k in range(n + 1):
                s = s0 + (s1 - s0) * k / n
                box("metal_dark", s - .03, s + .03, 0, 1.1, .06, None)
    elif kind == "sheet":
        for s0, s1 in spans:
            if s1 - s0 < .3: continue
            h = rr.uniform(1.55, 1.8)
            box("metal", s0, s1, .06, h, .045, col_sheet)
            box("metal_dark", s0, s1, h - .05, h + .03, .07, None)     # capping rail
            n = max(1, round((s1 - s0) / 2.6))
            for k in range(n + 1):
                s = s0 + (s1 - s0) * k / n
                box("wood", s - .05, s + .05, 0, h + .1, .07, "#6b5a44")
    else:                                                # low plaster wall + wire on top
        for s0, s1 in spans:
            if s1 - s0 < .3: continue
            box("plaster", s0, s1, 0, .55, .16, "#cfc8b8")
            box("metal_dark", s0, s1, 1.02, 1.06, .03, None)
            box("metal_dark", s0, s1, .78, .81, .03, None)
            n = max(1, round((s1 - s0) / 2.5))
            for k in range(n + 1):
                s = s0 + (s1 - s0) * k / n
                box("metal_dark", s - .03, s + .03, .5, 1.1, .05, None)


def _clothesline(m, a, b, rr):
    a = np.asarray(a, float); b = np.asarray(b, float)
    L = float(np.linalg.norm(b - a)); u = (b - a) / L
    ang = math.degrees(math.atan2(u[1], u[0]))
    h = 2.15
    for p in (a, b):
        m.box("metal_dark", (p[0], p[1], ground(*p) + h / 2), (.07, .07, h), 0)
    c = (a + b) / 2
    m.box("metal_dark", (c[0], c[1], ground(*c) + h), (L, .02, .02), ang)
    n = rr.randint(2, 5)
    for k in range(n):
        s = L * (k + .5) / n + rr.uniform(-.3, .3)
        if not (.4 < s < L - .4): continue
        q = a + u * s
        wdt, hgt = rr.uniform(.5, .8), rr.uniform(.6, .95)
        col = rr.choice(CLOTH)
        m.quad("fabric", (q[0] - u[0] * wdt / 2, q[1] - u[1] * wdt / 2, ground(*q) + h - .03),
               (q[0] + u[0] * wdt / 2, q[1] + u[1] * wdt / 2, ground(*q) + h - .03),
               (q[0] + u[0] * wdt / 2, q[1] + u[1] * wdt / 2, ground(*q) + h - .03 - hgt),
               (q[0] - u[0] * wdt / 2, q[1] - u[1] * wdt / 2, ground(*q) + h - .03 - hgt), col)
        m.quad("fabric", (q[0] + u[0] * wdt / 2, q[1] + u[1] * wdt / 2, ground(*q) + h - .03),
               (q[0] - u[0] * wdt / 2, q[1] - u[1] * wdt / 2, ground(*q) + h - .03),
               (q[0] - u[0] * wdt / 2, q[1] - u[1] * wdt / 2, ground(*q) + h - .03 - hgt),
               (q[0] + u[0] * wdt / 2, q[1] + u[1] * wdt / 2, ground(*q) + h - .03 - hgt), col)


def place(cell):
    """A bench by the field path, bins at the two open stops, a table where the paths meet."""
    spots = [
        ("furniture/bench", -1303.0, 2344.0, 250.0),      # by the field path, facing the field
        ("furniture/bench", -1297.5, 2325.5, 200.0),
        ("furniture/picnic_table", -1306.5, 2352.0, 20.0),
        ("furniture/bin_steel", -1299.0, 2310.0, 0.0),    # bus stop 1228
        ("furniture/bin_steel", -1248.5, 2310.0, 0.0),    # bus stop 1227
        ("furniture/bin_steel", -1317.0, 2303.5, 90.0),   # Drastar corner
    ]
    lane = R._lane_area(.3)
    hs = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    for name, x, y, rot in spots:
        if lane.contains(Point(x, y)) or hs.contains(Point(x, y)):
            q = R.push_out(x, y, .6)
            if q is None or math.dist(q, (x, y)) > 3.5:
                continue
            x, y = q
        yield name, x, y, ground(x, y), rot, 1.0