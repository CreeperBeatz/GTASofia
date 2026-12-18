"""Cell c40_04 (Tsarigradsko shose, north-west side): the two 10-floor tower slabs of
zh. k. Iztock / Slatina with their worn courtyard paths and the bench row by the
frontage road, the 1969 BЦ Aktiv and the 1980s office on Tsarigradsko 99 with concrete
service aprons, the 1960s brick block with its kiosk "Zhaltyat magazin" and clothes
lines in the court, and the guard hut at the lift gate.  Nothing tall goes near a
carriageway or into a building footprint; all heights from ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

DZ_PAVE = 0.13        # paved ribbon, same height as ground/paths pavement
DZ_SOIL = 0.09        # worn dirt over grass/yard (0.06)
DZ_APRON = 0.13       # concrete apron
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")

# courtyard ribbons: polyline, width, material, base tint (never crossing a lane or a building)
PAVE_RIBBONS = [
    # blk. 25 tower (w113514910) south entrance -> down the court to the bench row
    ([(6215.0, -772.0), (6218.0, -761.0), (6221.0, -751.0), (6223.0, -744.0)], 1.8, "paving_slab", "#c6c2b8"),
    # the bench row itself, tree to tree
    ([(6211.0, -737.0), (6220.0, -734.0), (6228.0, -738.0), (6234.0, -745.0)], 1.6, "paving_slab", "#c9c5bb"),
    # blk. 115 tower (w166204888) entrance -> towards the zebra crossing
    ([(6314.5, -688.5), (6309.0, -685.0), (6304.5, -683.0)], 1.8, "paving_slab", "#c4c0b6"),
    # brick block court -> kiosk Zhaltyat magazin
    ([(6380.0, -628.0), (6384.0, -624.5), (6387.0, -621.5)], 1.4, "paving_slab", "#c7c3b9"),
]

# clothes lines in the brick-block court (guarded against lanes and buildings)
CLOTHESLINES = [
    ((6372.0, -633.0), (6376.0, -629.5)),
    ((6374.0, -637.0), (6378.5, -633.5)),
]


def _ctx(cell):
    sf = surfaces(cell)
    pick = lambda names: unary_union([sf[n] for n in names if n in sf and not sf[n].is_empty]) \
        if any(n in sf and not sf[n].is_empty for n in names) else shapely.GeometryCollection()
    near = sbox(*D.cells[cell]["bounds"]).buffer(30)
    lane = unary_union([R.line(r).buffer(r["width"] / 2 + .25, cap_style=2)
                        for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                        and R.line(r).intersects(near)] or [Point(1e7, 1e7)])
    hs = unary_union([b.poly() for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    return dict(sf=sf, free=pick(("grass", "yard", "bare")), hs=hs, lane=lane,
                paved=pick(("pavement", "path_paved", "path_unpaved", "parking", "cycleway")),
                cb=sbox(*D.cells[cell]["bounds"]))


def _front(b):
    """(p, q, outward normal) of the edge that faces the nearest street."""
    Rg = b["ring"]
    best = None
    for e in b.get("edges") or []:
        if not e.get("road"):
            continue
        d = e.get("road_dist", 99)
        if best is None or d < best[0]:
            best = (d, e)
    if best is None:
        return None
    e = best[1]; i = e["i"]
    p = np.asarray(Rg[i], float); q = np.asarray(Rg[(i + 1) % len(Rg)], float)
    return p, q, np.asarray(e["normal"], float)


def _ribbon(m, ctx, pts, w, mat, tint, dz, step, r, patches):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    g = g.intersection(ctx["cb"]).difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 16))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(PATCH_DARK + PATCH_LIGHT))


def _apron(m, ctx, b, depth=3.2, w=2.2, mat="concrete", color="#a9a59d"):
    """Concrete / gravel strip in front of the building edge that faces the nearest road."""
    f = _front(b)
    if not f:
        return
    p, q, (nx, ny) = f
    L = float(np.hypot(*(q - p)))
    u = (q - p) / max(1e-6, L)
    n = np.array([nx, ny], float)
    a = p + u * (L * 0.08) + n * depth
    c = p + u * (L * 0.92) + n * depth
    g = LineString([a, c]).buffer(w / 2, cap_style=1, join_style=1)
    g = g.intersection(ctx["cb"]).difference(ctx["hs"].buffer(.3)).difference(ctx["lane"])
    if g.is_empty or g.area < 2.0:
        return
    m.drape(mat, g, DZ_APRON, 2, color)


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    for (x, y) in ((x0, y0), (x1, y1), ((x0 + x1) / 2, (y0 + y1) / 2)):
        if R.in_lane(x, y, .3) or any(b.poly().buffer(.3).covers(Point(x, y)) for b in D.buildings if b.cell == "c40_04"):
            return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def build(cell, m, lod):
    if lod >= 1:                      # far tiles: nothing, the 2500-tri budget stays for the buildings
        return
    ctx = _ctx(cell)
    r = rng(cell, "court")
    for pts, w, mat, tint in PAVE_RIBBONS:
        _ribbon(m, ctx, pts, w, mat, tint, DZ_PAVE, 2, r, True)
    # service aprons: BЦ Aktiv, Tsarigradsko 99, the small retail and the guard hut
    for bid, dep, wdt, mat, col in (
        ("w166203937", 3.2, 2.4, "concrete", "#a9a59d"),
        ("w207898584", 3.2, 2.4, "concrete", "#aca8a0"),
        ("w364815103", 2.6, 1.8, "concrete", "#a9a59d"),
    ):
        b = D.by_id.get(bid)
        if b:
            _apron(m, ctx, b, dep, wdt, mat, col)
    # gravel pad by the guard hut and the lift gate
    g = Point(6358.5, -606.0).buffer(2.2, 12).intersection(ctx["cb"]).difference(ctx["hs"]).difference(ctx["lane"])
    if not g.is_empty:
        m.drape("gravel", g, 0.10, 2, "#c3b9a3")
    for p0, p1 in CLOTHESLINES:
        _clothesline(m, p0, p1, rng(p0, "line"))


def place(cell):
    r = rng(cell, "props")
    cb = sbox(*D.cells[cell]["bounds"])
    hs = [b.poly() for b in D.buildings if b.cell == cell]
    sf = surfaces(cell)
    grass = sf.get("grass")

    def ok(x, y):
        if not cb.buffer(-2.0).covers(Point(x, y)):
            return False
        if R.in_lane(x, y, .5):
            return False
        if any(p.covers(Point(x, y)) for p in hs):
            return False
        return True

    for n, x, y, rot in (
        ("furniture/bench_iron", 6231.0, -735.0, 120),      # under the court tree (6230,-734)
        ("furniture/bin_steel", 6313.0, -687.0, 30),        # blk. 115 tower entrance
        ("furniture/bin_steel", 6316.0, -686.0, 30),
        ("furniture/bike_rack", 6272.0, -663.5, 90),        # by the mapped bicycle parking (6272,-665)
        ("furniture/bin_steel", 6372.5, -614.0, 0),         # by the mapped waste disposal (6371,-615)
        ("furniture/bollard", 6359.8, -605.6, 0),           # guard hut passage
        ("furniture/bollard", 6359.8, -608.4, 0),
    ):
        if ok(x, y):
            yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()