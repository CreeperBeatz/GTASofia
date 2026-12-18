"""Cell c41_04 (Tsarigradsko shose, north-west side, east of c40_04): the garage and
warehouse colony of the 1970-80s (rows of single-storey concrete boxes with metal doors),
the two big commercial boxes (w166204767 with its loading front, w166203662 the 3-storey
office / market), the industrial hall w1459578130 and the shed w166204566.  Added here:
gravel aprons in front of the garage doors, a concrete loading strip along the commercial
fronts, worn dirt paths between the rows, a few clothes lines and the odd container.
Heights from ground(x, y); nothing in a traffic lane or inside a building."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

DZ_SOIL = 0.09
DZ_APRON = 0.11
SOIL = "#c9beaa"
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")

# worn dirt connectors between the garage rows (guarded below)
PATHS = [
    ([(6436.0, -621.0), (6444.0, -620.0), (6452.0, -618.0)], 1.3),
    ([(6448.0, -606.0), (6456.0, -604.0), (6466.0, -604.0), (6476.0, -606.0)], 1.3),
    ([(6530.0, -646.0), (6536.0, -640.0), (6540.0, -632.0)], 1.2),
]

CLOTHESLINES = [
    ((6432.0, -634.0), (6436.0, -631.0)),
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
    """(midpoint, outward normal) of the edge that faces the nearest street."""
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
    return (p + q) / 2, np.asarray(e["normal"], float)


def worn(m, ctx, pts, width=1.3, dz=DZ_SOIL, color=SOIL):
    ls = LineString(pts).buffer(width / 2, cap_style=1, join_style=2)
    piece = ls.intersection(ctx["cb"]).difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    if piece.is_empty or piece.area < 2.5:
        return
    m.drape("soil", piece, dz, 2.0, color)


def pad(m, ctx, x, y, rad, mat="gravel", dz=0.10, color=None):
    piece = Point(x, y).buffer(rad, 12).intersection(ctx["cb"]).difference(ctx["hs"]).difference(ctx["lane"])
    if piece.is_empty or piece.area < 2:
        return
    m.drape(mat, piece, dz, 2.0, color)


def _clothesline(m, p0, p1, r, hs):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    for (x, y) in ((x0, y0), (x1, y1), ((x0 + x1) / 2, (y0 + y1) / 2)):
        if R.in_lane(x, y, .3) or hs.buffer(.3).covers(Point(x, y)):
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
    if lod >= 1:
        return
    ctx = _ctx(cell)
    r = rng(cell, "colony")

    # worn dirt paths: front doors of the big buildings to the pavement they use
    for bid in ("w166204767", "w166203662", "w1459578130", "w467648193", "w166204566"):
        b = D.by_id.get(bid)
        if not b or ctx["paved"].is_empty:
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        start = (mx + nx * 1.0, my + ny * 1.0)
        _, q = nearest_points(Point(start), ctx["paved"])
        if math.dist(start, (q.x, q.y)) > 60:
            continue
        worn(m, ctx, [start, (q.x, q.y)])

    # worn connectors between the garage rows
    for pts, w in PATHS:
        worn(m, ctx, pts, width=w)

    # gravel aprons in front of every garage / shed / warehouse door
    for b in D.buildings:
        if b.cell != cell or b["kind"] not in ("utility", "industrial", "warehouse", "service"):
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        pad(m, ctx, mx + nx * 2.4, my + ny * 2.4, 2.0 + 1.2 * r.random())

    # concrete loading strip along the two big commercial fronts
    for bid in ("w166204767", "w166203662"):
        b = D.by_id.get(bid)
        if not b:
            continue
        for e in b.get("edges") or []:
            if e.get("road") and e.get("road_dist", 99) < 5.0:
                Rg = b["ring"]; i = e["i"]
                p = np.asarray(Rg[i], float); q = np.asarray(Rg[(i + 1) % len(Rg)], float)
                L = float(np.hypot(*(q - p)))
                if L < 8:
                    continue
                u = (q - p) / max(1e-6, L)
                n = np.asarray(e["normal"], float)
                a = p + u * (L * 0.1) + n * 2.6
                c = p + u * (L * 0.9) + n * 2.6
                g = LineString([a, c]).buffer(1.9, cap_style=1, join_style=1)
                g = g.intersection(ctx["cb"]).difference(ctx["hs"].buffer(.3)).difference(ctx["lane"])
                if not g.is_empty and g.area > 8:
                    m.drape("concrete", g, DZ_APRON, 2, "#a9a59d")

    for p0, p1 in CLOTHESLINES:
        _clothesline(m, p0, p1, rng(p0, "line"), ctx["hs"])


def place(cell):
    r = rng(cell, "props")
    cb = sbox(*D.cells[cell]["bounds"])
    hs = [b.poly() for b in D.buildings if b.cell == cell]

    def ok(x, y):
        if not cb.buffer(-2.0).covers(Point(x, y)):
            return False
        if R.in_lane(x, y, .5):
            return False
        if any(p.covers(Point(x, y)) for p in hs):
            return False
        return True

    for n, x, y, rot in (
        ("furniture/container_green", 6449.0, -771.0, 15),    # by the industrial hall w1459578130
        ("furniture/container", 6491.0, -772.0, 100),         # by the commercial box w166204767
        ("furniture/bin_steel", 6407.0, -668.0, 60),          # by w166203662 front
        ("furniture/cabinet", 6447.0, -631.0, 0),             # transformer cabinet in the colony
        ("furniture/cabinet_s", 6516.0, -652.0, 90),
        ("furniture/trashbag", 6441.0, -622.0, 0),
        ("furniture/trashbag", 6462.0, -607.0, 40),
    ):
        if ok(x, y):
            yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()