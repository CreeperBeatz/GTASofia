"""c11_20 - the old village quarter east of Индже войвода: worn lanes between the
1920s-50s houses, small fenced gardens with clothes lines, paths from the stairwells
of бл. 77/78/81 and the new Troyan blocks, seats and a bike rack by the corner shop."""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = 0.11
PATH_W = 1.6
BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}


def _site(cell):
    sf = {k: g for k, g in surfaces(cell).items() if g is not None}
    def cls(x, y):
        pt = Point(x, y)
        for k in BLOCK:
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in sf.items():
            if k not in BLOCK and g is not None and shapely.covers(g, pt): return k
        return None
    def z(x, y, c=None):
        if c is None: c = cls(x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    return sf, cls, z


def _edge_pts(b, edge, at):
    """point on ring edge `edge` at `at` metres + outward normal angle (deg)"""
    Rr = b.ring
    if edge is None or edge >= len(Rr): return None
    p, q = Rr[edge], Rr[(edge + 1) % len(Rr)]
    L = math.dist(p, q)
    if not (0 < at < L): return None
    t = at / L
    x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    return x, y, math.degrees(math.atan2(-dx, dy))


def build(cell, m, lod):
    if lod > 0: return
    bx = cell_box(cell)
    sf, cls, z = _site(cell)
    r = rng(cell, "details")
    road = unary_union([sf[k] for k in ("carriageway", "tram_bed", "water") if k in sf])
    keep = unary_union([sf[k] for k in ("grass", "yard", "bare", "parking", "playground", "pitch") if k in sf])
    bldg = sf.get("building")

    def worn(pts, w=PATH_W, mat="soil", dz=PATH_DZ):
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
        g = g.intersection(keep).difference(road)
        if bldg is not None: g = g.difference(bldg.buffer(0.5))
        g = g.intersection(bx)
        if g.is_empty or g.area < 2: return
        m.drape(mat, g, dz, 2, None if r.random() < .5 else "#cfc9bd")

    # ---- worn tracks from every stairwell door (bl. 77/78/81, the Troyan blocks)
    for b in D.in_cell("buildings", cell):
        if (b.levels or 0) < 6: continue
        for e in b.entrances or []:
            p = _edge_pts(b, e.get("edge"), e.get("at"))
            if not p: continue
            x, y, a = p
            for da in (-20, 15):
                ar = math.radians(a + da)
                L = 4.5 + 2.0 * r.random()
                worn([(x + math.cos(ar) * 1.0, y + math.sin(ar) * 1.0),
                      (x + math.cos(ar) * L, y + math.sin(ar) * L)], w=1.4)

    # ---- old quarter: worn lanes between the houses, off the Troyan pavement
    worn([(576, 2409), (560, 2416), (546, 2421), (538, 2412)])
    worn([(556, 2418), (558, 2432), (572, 2440), (588, 2438)])
    worn([(546, 2422), (540, 2434), (537, 2444)])
    # ---- by the corner shop (Еконт, convenience) on Троян
    worn([(520, 2552), (526, 2546), (534, 2544)], w=1.8)

    # ---- small fenced gardens with clothes lines in the old quarter
    for rect in (((558, 2425), (568, 2435)), ((548, 2404), (558, 2414))):
        _garden(m, rect[0], rect[1], r)
    _clothesline(m, (560, 2428), (566, 2431), r)
    _clothesline(m, (550, 2407), (556, 2410), r)

    m.cover(cell)


def _garden(m, c0, c1, r):
    """low wire-and-post fence around a small plot, one gate gap on the south side"""
    (x0, y0), (x1, y1) = c0, c1
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    gate = ((x0 + x1) / 2 - 0.6, (x0 + x1) / 2 + 0.6)
    for a, b in zip(corners, corners[1:]):
        L = math.dist(a, b)
        n = max(1, round(L / 2.2))
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            if a[1] == y0 and b[1] == y0:                       # south side: leave the gate
                if not (t1 * L < gate[0] - min(a[0], b[0]) or t0 * L > gate[1] - min(a[0], b[0])): continue
            p = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
            q = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            zg = float(ground(*p))
            m.tube("wood", [(p[0], p[1], zg), (p[0], p[1], zg + 0.95)], 0.04, 5, "#7a6a52")
            for h in (0.45, 0.85):
                m.tube("metal_dark", [(p[0], p[1], zg + h), (q[0], q[1], float(ground(*q)) + h)], 0.008, 4, "#55504a")


def _clothesline(m, p0, p1, r, h=2.0):
    for p in (p0, p1):
        zg = float(ground(*p))
        m.tube("wood", [(p[0], p[1], zg), (p[0], p[1], zg + h)], 0.045, 5, "#7a6a52")
    for dv in (-0.3, -0.65):
        a = (p0[0], p0[1], float(ground(*p0)) + h + dv)
        b = (p1[0], p1[1], float(ground(*p1)) + h + dv)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 - 0.15)
        m.tube("metal_dark", [a, mid, b], 0.012, 4, "#4a4642")


def place(cell):
    sf, cls, z = _site(cell)
    r = rng(cell, "props")
    out = []

    def seat(x, y, rot):
        c = cls(x, y)
        if c in BLOCK: return
        out.append(("furniture/bench_iron", x, y, z(x, y, c) + 0.02, rot, 1.0))

    seat(521, 2551, 0)          # by the corner shop
    seat(528, 2545, 0)
    seat(437, 2532, 90)         # court of бл. 77
    seat(492, 2520, -90)        # between 78 and the Troyan blocks
    seat(560, 2418, 90)         # old quarter, under the trees
    for x, y in ((523, 2548), (440, 2528), (497, 2517)):
        c = cls(x, y)
        if c not in BLOCK:
            out.append(("furniture/bin_steel", x, y, z(x, y, c), r.uniform(0, 360), 1.0))
    c = cls(524, 2546)
    if c not in BLOCK:
        out.append(("furniture/bike_rack", 524, 2546, z(524, 2546, c), 10, 1.0))
    for q in out:
        x, y = q[1], q[2]
        if R.in_lane(x, y, .25):
            p = R.push_out(x, y, .55)
            if p is None: continue
            x, y = p
            q = (q[0], x, y, float(ground(x, y)) + _DZ.get(cls(x, y), 0), q[4], q[5])
        yield tuple(q)