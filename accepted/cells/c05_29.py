"""c05_29: the shop row, the fast-food corner and the park-edge houses.

The street furniture the modules miss here: bins at the shop-row doors, a
little terrace with picnic tables by the fast-food place, bike racks and bins
by the burger corner on the north road, and two small kitchen gardens where
the 1960s houses meet the lane. All placement is guarded: nothing in a lane,
nothing inside a building, nothing on the mapped parking.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng
from ks.data import surfaces

# ------------------------------------------------------------------ site context
def _ctx(cell):
    sf = surfaces(cell)
    blds = shapely.union_all([b.poly().buffer(.4) for b in D.in_cell("buildings", cell)])
    from ks import roads as RO
    b0, b1, b2, b3 = D.cells[cell]["bounds"]
    bx = Polygon([(b0, b1), (b2, b1), (b2, b3), (b0, b3)])
    lanes = shapely.union_all([RO.line(r).buffer(r["width"] / 2 + 1.2, cap_style=2)
                               for r in RO.drivable()
                               if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(bx)]
                              or [Point(1e9, 1e9)])
    hard = shapely.union_all([sf[k] for k in ("pavement", "path_paved", "parking", "steps", "cycleway", "industrial") if k in sf])
    free = shapely.union_all([sf[k] for k in ("yard", "grass", "bare", "path_unpaved") if k in sf])
    return dict(sf=sf, blds=blds, lanes=lanes, hard=hard, free=free, box=(b0, b1, b2, b3))

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

def _cls(ctx, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = ctx["sf"].get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in ctx["sf"].items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None

def _ok(ctx, x, y):
    return _cls(ctx, x, y) not in _BLOCK

def _free(ctx, x, y, clr=1.0):
    """True where a structure may stand: free surface class, outside every building
    buffer, clear of the cell box."""
    if not _ok(ctx, x, y): return False
    if ctx["blds"].buffer(clr).covers(Point(x, y)): return False
    b0, b1, b2, b3 = ctx["box"]
    return b0 + .6 < x < b2 - .6 and b1 + .6 < y < b3 - .6

def _find(ctx, x, y, w, d, ang, clr=1.0):
    """Nudge a w x d plot (angle ang) to the nearest place where the whole rectangle is free."""
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    def rect_ok(x, y):
        for u in (-w / 2, 0, w / 2):
            for v in (-d / 2, 0, d / 2):
                if not _free(ctx, x + u * ca - v * sa, y + u * sa + v * ca, clr): return False
        return True
    if rect_ok(x, y): return x, y
    for rad in range(2, 16, 2):
        for i in range(8):
            t = i * math.pi / 4
            px, py = x + rad * math.cos(t), y + rad * math.sin(t)
            if rect_ok(px, py): return px, py
    return None

def _front_point(b, off=1.4):
    """A point off the middle of the longest wall of a building, outside it."""
    best = None
    ring = b.ring
    for k in range(min(len(b.edges), len(ring) - 1)):
        p, q = ring[k], ring[k + 1]
        L = math.dist(p, q)
        if best is None or L > best[0]: best = (L, p, q, b.edges[k])
    if best is None: return None
    L, p, q, e = best
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    n = e.get("normal") or (0, 0)
    ln = math.hypot(*n) or 1.0
    return mx + n[0] / ln * off, my + n[1] / ln * off

# ------------------------------------------------------------------ small pieces
def _path(m, ctx, pts, w=1.5):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
    b0, b1, b2, b3 = ctx["box"]
    g = g.intersection(Polygon([(b0, b1), (b2, b1), (b2, b3), (b0, b3)]))
    for part, dz in ((g.intersection(ctx["free"]), .13), (g.intersection(ctx["hard"]), .155)):
        part = part.difference(ctx["blds"]).difference(ctx["lanes"])
        if part.is_empty or part.area < 2: continue
        m.drape("gravel", part, dz, step=2.0)

def _garden(m, cell, ctx, x, y, ang, w=4.5, d=6.0, seed="gd"):
    """A small kitchen-garden plot: wire fence on posts, dark soil inside."""
    q = _find(ctx, x, y, w + .4, d + .4, ang, .8)
    if q is None: return
    x, y = q
    r = rng(cell, seed)
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    C = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    P = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in C]
    zs = [float(ground(px, py)) for px, py in P]
    m.drape("soil", Polygon(P), .13, step=1.5)
    n_side = max(2, round(w / 1.9))
    for side in range(4):
        p0, p1 = P[side], P[(side + 1) % 4]
        z0, z1 = zs[side], zs[(side + 1) % 4]
        n = n_side if side in (0, 2) else max(2, round(d / 2.4))
        for k in range(n + 1):
            t = k / n
            px, py = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            gz = z0 + (z1 - z0) * t
            m.tube("metal_dark", [(px, py, gz), (px, py, gz + 1.02)], .024, 5, "#4c4f52")
        for h in (.35, .68, .98):
            m.tube("metal_dark", [(p0[0], p0[1], z0 + h), (p1[0], p1[1], z1 + h)], .007, 4, "#43474b")

SHOPS = ["w425628488", "w425628485", "w425628492", "w425628477", "w425628479", "w1558412296"]
BURGER = "w425628482"
HOUSE1, HOUSE2 = "w605881788", "m1934824378"

def build(cell, m, lod):
    ctx = _ctx(cell)
    if lod > 0:
        return
    # ---- worn gravel door paths from each shop front out towards the lane
    for i in SHOPS + [BURGER]:
        b = D.by_id[i]
        f = _front_point(b, .6)
        if f is None: continue
        f2 = _front_point(b, 6.0)
        if f2: _path(m, ctx, [f, f2], 1.6)
    # ---- kitchen gardens by the two houses
    for hid, seed, ang in ((HOUSE1, "gdA", 15), (HOUSE2, "gdB", 60)):
        b = D.by_id[hid]
        f = _front_point(b, 4.5)
        if f and _free(ctx, f[0], f[1], 3.5):
            _garden(m, cell, ctx, f[0], f[1], ang, 4.5, 5.5, seed)
            f2 = _front_point(b, 10.5)
            if f2 and _free(ctx, f2[0], f2[1], 3.5):
                _garden(m, cell, ctx, f2[0], f2[1], ang, 4.5, 5.5, seed + "2")

def place(cell):
    ctx = _ctx(cell)
    from ks import roads as RO
    out = []
    def add(name, x, y, rot, sc=1.0, dz=None):
        if not _free(ctx, x, y, .3) or RO.in_lane(x, y, .3): return
        q = RO.push_out(x, y, .5)
        if q is not None and math.dist(q, (x, y)) > 4: return
        if q is not None: x, y = q
        z = float(ground(x, y)) + (.16 if dz is None else dz)
        out.append((name, x, y, z, rot, sc))
    # ---- bins at the shop-row doors (just outside the front wall)
    for i in SHOPS:
        b = D.by_id[i]
        f = _front_point(b, 1.3)
        if f: add("furniture/bin_steel", f[0], f[1], 0)
    # ---- terrace with picnic tables by the fast-food place (front faces the lane)
    b = D.by_id["w425628492"]
    f = _front_point(b, 4.0)
    if f:
        a = math.atan2(f[1] - b.poly().centroid.y, f[0] - b.poly().centroid.x)
        ca, sa = math.cos(a), math.sin(a)
        for t in (-3.0, 0.0, 3.0):
            add("furniture/picnic_table", f[0] - sa * t, f[1] + ca * t, math.degrees(a) + 90)
    # ---- bike racks and bins by the burger corner on the north road
    b = D.by_id[BURGER]
    f = _front_point(b, 2.2)
    if f:
        add("furniture/bike_rack", f[0], f[1], 0)
        add("furniture/bin_steel", f[0] + 2.2, f[1] + .6, 0)
    # ---- a bench and bin by the warehouse door towards the park parking
    b = D.by_id["m1925724196"]
    f = _front_point(b, 2.0)
    if f:
        add("furniture/bin_steel", f[0], f[1], 0)
    return iter(out)