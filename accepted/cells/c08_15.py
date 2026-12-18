"""c08_15 - the workshop and garage side of the quarter: a service loop with warehouses and a
retail row, the canal with its stone banks along the south, the sports ground at the north.
The generic modules leave the dirt of this place empty, so this file adds the worn paths
between the doors and the service road, a couple of clothes lines and crates by the warehouse
doors, and the few pieces of street furniture a working quarter needs (bins by the shops,
benches on the canal bank, a container by the transport depot)."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

FREE = ("grass", "yard", "wood", "path_unpaved", "bare", "industrial", "pitch", "flowerbed")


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


def _bank_y(wat, x):
    """y of the north bank of the water at this x, or None."""
    col = shapely.LineString([(x, 1390), (x, 1480)]).intersection(wat)
    ys = []

    def collect(g):
        if g.is_empty: return
        if g.geom_type == "MultiLineString" or g.geom_type == "MultiPolygon":
            for q in g.geoms: collect(q)
        elif hasattr(g, "coords"):
            ys.extend(c[1] for c in g.coords)
    collect(col)
    return max(ys) if ys else None


def _path(m, p0, p1, w=1.2):
    """A worn dirt path where people really walk."""
    n = max(2, int(math.dist(p0, p1) / 2.5) + 1)
    pts = [(p0[0] + (p1[0] - p0[0]) * i / (n - 1), p0[1] + (p1[1] - p0[1]) * i / (n - 1)) for i in range(n)]
    m.ribbon("soil", pts, w, lambda xs, ys: ground(xs, ys) + .035)


def _clothes_line(m, x, y, ang, r):
    """Two steel poles with a wire between them and a few cloths."""
    L = 5.5 + 2.5 * r.random()
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    x0, y0 = x - ca * L / 2, y - sa * L / 2
    x1, y1 = x + ca * L / 2, y + sa * L / 2
    z = ground(x, y)
    for px, py in ((x0, y0), (x1, y1)):
        m.box("metal_dark", (px, py, ground(px, py) + 1.25), (.06, .06, 2.5))
    for i in range(2):
        zz = z + 2.32 - .05 * i
        m.box("metal_dark", (x - ca * L / 4, y - sa * L / 4, zz), (L / 2 - .1, .015, .015), rot=ang)
        m.box("metal_dark", (x + ca * L / 4, y + sa * L / 4, zz), (L / 2 - .1, .015, .015), rot=ang)
    CLOTH = ["#d8d4c8", "#b8c4cc", "#c9b8a0", "#a8b0a0", "#d0c4b0", "#8f9aa8"]
    for k in range(r.randrange(2, 5)):
        u = (k + .5) / 4.5 * L - L / 2 + r.uniform(-.4, .4)
        px, py = x + ca * u, y + sa * u
        h = r.uniform(.8, 1.3); w = r.uniform(.5, .9)
        m.box("fabric", (px, py, z + 2.26 - h / 2), (w, .02, h), rot=ang + r.uniform(-6, 6), color=r.choice(CLOTH), bottom=False)


def _crates(m, x, y, ang, r):
    """A few wooden crates and a pallet stack by a warehouse door."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for i in range(r.randrange(2, 4)):
        u = r.uniform(-1.2, 1.2); v = r.uniform(-.4, .4)
        s = r.uniform(.5, .8); h = r.uniform(.4, .7)
        px, py = x + u * ca - v * sa, y + u * sa + v * ca
        m.box("wood", (px, py, ground(px, py) + h / 2), (s, s * .8, h), rot=ang + r.uniform(-15, 15),
              color=r.choice(["#a8946f", "#9a8663", "#b3a077"]))


def build(cell, m, lod):
    if lod > 0: return
    S = surfaces(cell)
    r = rng(cell, "yards")
    rp = _road_pts(cell)
    shops = [b for b in D.in_cell("buildings", cell)
             if b.id in ("w392868328", "w392868344", "w392868346", "m163", "w392868334", "w167324831", "m20")]
    for b in shops:
        rr = rng(b.id, "walk")
        cx, cy = b.centre
        n = _nearest(rp, cx, cy)
        if n is None: continue
        px, py, w = n
        d = math.dist((cx, cy), (px, py))
        if d < 6: continue
        ux, uy = (px - cx) / d, (py - cy) / d
        half = max(b.box) / 2 + .8                       # start at the wall, end at the road edge
        p0 = (cx + ux * half, cy + uy * half)
        p1 = (px - ux * (w / 2 + 1.2), py - uy * (w / 2 + 1.2))
        if math.dist(p0, p1) > 3.5 and _free(S, *p0, .3):
            _path(m, p0, p1, 1.0 + .4 * rr.random())
        if rr.random() < .6 and _free(S, p0[0] + ux * 1.5, p0[1] + uy * 1.5, .4):
            _crates(m, p0[0] + ux * 1.8, p0[1] + uy * 1.8, math.degrees(math.atan2(uy, ux)) + 90, rr)
    # ---- a clothes line by the little shed in the loop
    for x, y, a in ((-84.5, 1467.5, 25), (-83.0, 1465.0, 110)):
        if all(_free(S, x + s * 3 * math.cos(math.radians(a)), y + s * 3 * math.sin(math.radians(a))) for s in (-1, 1)):
            _clothes_line(m, x, y, a, rng(x, y, "line"))
    # ---- a gravel walk along the canal bank, where people walk the dog
    wat = S.get("water")
    if wat is not None and not wat.is_empty:
        pts = []
        for x in range(-120, -6, 8):
            by = _bank_y(wat, x)
            if by is None: continue
            pts.append((x + r.uniform(-1, 1), by + 2.2))
        if len(pts) > 2:
            m.ribbon("gravel", pts, 1.6, lambda xs, ys: ground(xs, ys) + .04)


def place(cell):
    S = surfaces(cell)
    r = rng(cell, "place")
    rp = _road_pts(cell)
    # ---- bins by the retail row and by the shed in the loop
    for x, y in ((-100.0, 1443.5), (-98.0, 1446.0), (-85.0, 1466.0)):
        if _free(S, x, y, .4):
            yield "furniture/bin_steel", x, y, float(ground(x, y)) + .05, r.uniform(0, 360), 1.0
    # ---- a container by the transport depot
    ang = 0.0
    n = _nearest(rp, -33, 1424)
    if n is not None:
        ang = math.degrees(math.atan2(n[1] - 1424, n[0] + 33))
    for i, (x, y) in enumerate(((-33, 1424), (-31.2, 1424.6))):
        if _free(S, x, y, .5):
            yield "furniture/container", x, y, float(ground(x, y)) + .05, ang + r.uniform(-4, 4), 1.0
    # ---- two benches on the canal bank, facing the water
    wat = S.get("water")
    if wat is not None and not wat.is_empty:
        for x in (-72.0, -48.0):
            by = _bank_y(wat, x)
            if by is None: continue
            bx, by2 = x, by + 1.6
            if _free(S, bx, by2, .3):
                yield "furniture/bench", bx, by2, float(ground(bx, by2)) + .05, 270.0 + r.uniform(-6, 6), 1.0