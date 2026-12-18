"""c09_15 - the north half of the quarter: the school "ChSU Evrostar" with its mapped mural
on the north-east wall, the karting track and the PIT STOP burger bar by the canal, warehouses
and a garage co-op. The generic modules leave these walls and yards bare, so this file adds
the abstract graffiti mural on the school wall, worn dirt paths where the feet have made them,
a few cones and crates by the karting pit, and the street furniture a school and a canal bank
need (bike racks, bins, benches facing the water)."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

FREE = ("grass", "yard", "wood", "path_unpaved", "bare", "industrial", "pitch", "flowerbed", "path_paved")


def _cls(S, x, y):
    for k, g in S.items():
        if g is not None and g.contains(Point(x, y)): return k
    return None


def _free(S, x, y, lane=.6):
    """True where a person or a bin may stand: on open ground, out of the traffic lanes."""
    if R.in_lane(x, y, lane): return False
    return _cls(S, x, y) in FREE


def _road_pts(cell):
    """All road centre line points of the cell, sampled every ~1.5 m."""
    out = []
    for r in D.in_cell("roads", cell):
        pts = r["pts"]
        for i in range(len(pts) - 1):
            n = max(1, int(math.dist(pts[i], pts[i + 1]) / 1.5))
            for k in range(n):
                t = k / n
                out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t,
                            pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t,
                            r.get("width") or 4.0))
    return out


def _nearest(rp, x, y):
    best, bd = None, 1e9
    for px, py, w in rp:
        d = math.dist((x, y), (px, py))
        if d < bd: bd, best = d, (px, py, w)
    return best


def _path(m, p0, p1, w=1.2):
    """A worn dirt path where people really walk."""
    n = max(2, int(math.dist(p0, p1) / 2.5) + 1)
    pts = [(p0[0] + (p1[0] - p0[0]) * i / (n - 1), p0[1] + (p1[1] - p0[1]) * i / (n - 1)) for i in range(n)]
    m.ribbon("soil", pts, w, lambda xs, ys: ground(xs, ys) + .035)


def _crates(m, x, y, ang, r):
    """A few wooden crates and a pallet stack by a warehouse door."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for i in range(r.randrange(2, 4)):
        u = r.uniform(-1.2, 1.2); v = r.uniform(-.4, .4)
        s = r.uniform(.5, .8); h = r.uniform(.4, .7)
        px, py = x + u * ca - v * sa, y + u * sa + v * ca
        m.box("wood", (px, py, ground(px, py) + h / 2), (s, s * .8, h), rot=ang + r.uniform(-15, 15),
              color=r.choice(["#a8946f", "#9a8663", "#b3a077"]))


def _cone(m, x, y):
    z = ground(x, y)
    m.box("plastic", (x, y, z + .02), (.34, .34, .04), color="#b05a24")
    m.revolve("plastic", [(.15, 0), (.10, .18), (.055, .34), (.03, .46)], (x, y, z + .04), 8, color="#c2662c")


def _mural(m, b):
    """The mapped graffiti mural on school edge 0: abstract colour fields, no figures, no logos."""
    e = next(e for e in b.edges if e["i"] == 0)
    p, q = b.ring[0], b.ring[1]
    L = e["len"]
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nx, ny = e["normal"]
    z0 = b.zg
    def P(u, v, off):
        return (p[0] + ux * u + nx * off, p[1] + uy * u + ny * off, z0 + v)
    PANELS = [(3.0, 10.5, 0.9, 4.3, "#a8492c"), (11.0, 17.0, 1.5, 4.2, "#35608a"),
              (17.5, 24.0, 0.9, 3.0, "#bf9c3a"), (4.0, 9.5, 4.6, 5.5, "#466030"),
              (18.0, 23.0, 3.3, 4.4, "#6e4258")]
    for u0, u1, v0, v1, col in PANELS:
        m.quad("plaster_rough", P(u0, v0, .06), P(u1, v0, .06), P(u1, v1, .06), P(u0, v1, .06), color=col)
    for u0, u1, v0, v1, col in ((12.2, 13.6, 3.1, 4.0, "#d8d4c8"), (19.0, 20.4, 3.5, 4.2, "#8a8f92"),
                                (6.0, 7.2, 1.4, 2.6, "#2e2b28")):
        m.quad("plaster_rough", P(u0, v0, .10), P(u1, v0, .10), P(u1, v1, .10), P(u0, v1, .10), color=col)
    for u, v0, v1 in ((5.2, 1.0, 4.2), (13.0, 1.6, 4.1), (21.5, 1.0, 2.9)):   # paint runs down the wall
        m.quad("plaster_rough", P(u, v0, .08), P(u + .12, v0, .08), P(u + .12, v1, .08), P(u, v1, .08), color="#8f887c")


def build(cell, m, lod):
    if lod > 0: return
    S = surfaces(cell)
    r = rng(cell, "yards")
    rp = _road_pts(cell)
    school = D.by_id.get("w167324864")
    if school is not None and school.get("edges"):
        _mural(m, school)
    # ---- worn paths: garage co-op to the boulevard, karting pit to the footway
    for bid in ("w392868339", "w427874968", "w1300223443", "w393288578", "w392868322", "w392868337"):
        b = D.by_id.get(bid)
        if b is None: continue
        rr = rng(bid, "walk")
        cx, cy = b.centre
        n = _nearest(rp, cx, cy)
        if n is None: continue
        px, py, w = n
        d = math.dist((cx, cy), (px, py))
        if d < 6 or d > 40: continue
        ux, uy = (px - cx) / d, (py - cy) / d
        half = max(b.box) / 2 + .8
        p0 = (cx + ux * half, cy + uy * half)
        p1 = (px - ux * (w / 2 + 1.2), py - uy * (w / 2 + 1.2))
        if math.dist(p0, p1) > 3.5 and _free(S, *p0, .3):
            _path(m, p0, p1, 1.0 + .4 * rr.random())
        if rr.random() < .6 and _free(S, p0[0] + ux * 1.5, p0[1] + uy * 1.5, .4):
            _crates(m, p0[0] + ux * 1.8, p0[1] + uy * 1.8, math.degrees(math.atan2(uy, ux)) + 90, rr)
    # ---- a few cones at the karting pit entrance
    for x, y in ((84.5, 1516.5), (86.5, 1515.5), (88.0, 1514.0)):
        if _free(S, x, y, .3): _cone(m, x, y)


def _compass_rot(dx, dy):
    """rot (deg) so that a prop whose front is +x at rot 0 looks along (dx, dy)."""
    return (90.0 - math.degrees(math.atan2(dx, dy))) % 360.0


def place(cell):
    S = surfaces(cell)
    r = rng(cell, "place")
    # ---- bike racks and bins by the school wall on the street side (edge 4)
    school = D.by_id.get("w167324864")
    if school is not None:
        e = next((e for e in school.edges if e["i"] == 4), None)
        if e is not None:
            p, q = school.ring[4], school.ring[5]
            L = e["len"]; ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            nx, ny = e["normal"]
            for u in (8.0, 12.5):
                bx, by = p[0] + ux * u + nx * 2.2, p[1] + uy * u + ny * 2.2
                if _free(S, bx, by, .4):
                    yield "furniture/bike_rack", bx, by, float(ground(bx, by)) + .05, math.degrees(math.atan2(uy, ux)), 1.0
            for u in (5.0, 16.0):
                bx, by = p[0] + ux * u + nx * 1.6, p[1] + uy * u + ny * 1.6
                if _free(S, bx, by, .4):
                    yield "furniture/bin_steel", bx, by, float(ground(bx, by)) + .05, r.uniform(0, 360), 1.0
    # ---- a bin by the burger bar
    for x, y in ((87.0, 1516.0),):
        if _free(S, x, y, .4):
            yield "furniture/bin_steel", x, y, float(ground(x, y)) + .05, r.uniform(0, 360), 1.0
    # ---- benches on the canal bank, facing the water
    wat = S.get("water")
    if wat is not None and not wat.is_empty:
        for x in (40.0, 90.0, 140.0):
            col = shapely.LineString([(x, 1440), (x, 1590)]).intersection(wat)
            if col.is_empty: continue
            by = max(c[1] for g in (col.geoms if col.geom_type == "MultiLineString" else [col]) for c in g.coords)
            bx, by2 = x, by + 1.6
            if not _free(S, bx, by2, .3): continue
            wpt = wat.exterior.interpolate(wat.exterior.project(Point(bx, by2)))
            yield "furniture/bench", bx, by2, float(ground(bx, by2)) + .05, _compass_rot(wpt.x - bx, wpt.y - by2), 1.0