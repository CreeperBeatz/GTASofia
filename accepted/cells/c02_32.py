"""Cell c02_32 (Модерно предградие югозапад, east): the chitalishte forecourt by
бул. Сливница gets raised flowerbeds, benches, bins and a bike rack on its paving;
the north playgrounds get a bench and a bin; the SE house row gets clothes lines in
its yards; and a worn gravel track links the western sheds.  Nothing in lanes."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces

PAVE_Z = 0.13        # path_paved height above terrain
SOIL_Z = 0.17        # flowerbed soil: 4 cm above the paving it stands on
BED_H = 0.22         # low kerb ring around the beds
DIRT_Z = 0.09        # gravel track on the yard

LIBRARY = "w166920086"
# raised flowerbeds on the chitalishte plaza (centres + half sizes)
BEDS = [(-1331.5, 4922.0, 1.1, 0.7), (-1331.0, 4930.5, 1.1, 0.7),
        (-1338.5, 4938.0, 1.3, 0.75), (-1344.5, 4921.0, 1.0, 0.7),
        (-1336.0, 4926.5, 0.9, 0.9)]
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]
CLOTHESLINES = [
    ((-1223.0, 4812.0), (-1219.5, 4810.0)),   # between the 4800/4820 houses
    ((-1213.5, 4833.0), (-1210.0, 4831.0)),   # court of Майски... Стопански дом row
]
SHED_TRACK = [(-1347.0, 4827.0), (-1362.0, 4830.5), (-1375.0, 4834.0), (-1388.0, 4838.0)]
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
DIRT = ("#b0a48e", "#a89c86", "#cfc4ac")


def _clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: a coloured flower clump."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot)
        dx, dy = ca * w / 2, sa * w / 2
        for off in (0.015, -0.015):
            ox, oy = -sa * off, ca * off
            m.quad("plastic",
                   (x - dx + ox, y - dy + oy, z), (x + dx + ox, y + dy + oy, z),
                   (x + dx + ox, y + dy + oy, z + h), (x - dx + ox, y - dy + oy, z + h), color)


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 14))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2); a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(DIRT))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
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
        drop = r.uniform(0.9, 1.15); sway = r.uniform(-0.15, 0.15)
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


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "chitalishte")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    S = surfaces(cell)

    # the chitalishte plaza: find its big paved polygon, keep the beds on it
    court = None
    pp = S.get("path_paved")
    if pp is not None:
        big = [p for p in (pp.geoms if pp.geom_type == "MultiPolygon" else [pp]) if p.area > 300]
        if big:
            court = max(big, key=lambda p: p.area)

    if court is not None and fine:
        # worn desire-lines where short-cuts cross the paving corners
        for (cx, cy) in ((-1329.5, 4918.5), (-1347.0, 4936.0), (-1334.0, 4941.0)):
            g = shapely.buffer(Point(cx, cy), r.uniform(1.2, 2.0)).intersection(court)
            if not g.is_empty and g.area > 1:
                m.drape("soil", g, PAVE_Z + .015, 2, r.choice(DIRT))
        # raised flowerbeds: soil, low kerb ring, flower clumps
        for (cx, cy, hw, hh) in BEDS:
            g = shapely.box(cx - hw, cy - hh, cx + hw, cy + hh).buffer(.5, join_style=1).intersection(court)
            if g.is_empty or g.area < 2:
                continue
            m.drape("soil", g, SOIL_Z, 4)
            m.sweep("kerb", [(-.07, 0), (.07, 0), (.07, BED_H), (-.07, BED_H)],
                    list(g.exterior.coords), closed=True,
                    z=lambda xs, ys: ground(xs, ys) + PAVE_Z, caps=False, color="#a89f8d")
            inner = g.buffer(-.22)
            if inner.is_empty:
                continue
            x0, y0, x1, y1 = inner.bounds
            for _ in range(max(6, min(30, int(g.area * 2.2)))):
                for _ in range(6):
                    px, py = r.uniform(x0, x1), r.uniform(y0, y1)
                    if inner.contains(Point(px, py)):
                        break
                else:
                    continue
                _clump(m, px, py, ground(px, py) + SOIL_Z,
                       r.uniform(.45, .8), r.uniform(.2, .38), r.choice(FLOWERS))

    # worn gravel track between the western sheds
    _ribbon(m, SHED_TRACK, 2.5, "gravel", "#c3b9a3", DIRT_Z, step, r, fine)

    if fine:
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    S = surfaces(cell)
    pav = S.get("path_paved")
    def z(x, y):
        g = ground(x, y)
        if pav is not None and pav.contains(Point(x, y)):
            g += PAVE_Z
        return g
    for n, x, y, rot in (
        # chitalishte plaza
        ("furniture/bench_iron", -1334.0, 4924.0, 250),
        ("furniture/bench_iron", -1337.0, 4934.0, 235),
        ("furniture/bench_iron", -1341.5, 4927.5, 265),
        ("furniture/bin_steel", -1332.5, 4936.5, 0),
        ("furniture/bin_steel", -1345.0, 4921.5, 0),
        ("furniture/bike_rack", -1348.5, 4932.0, 90),
        # north playgrounds
        ("furniture/bench", -1214.0, 4978.0, 160),
        ("furniture/bin_steel", -1220.5, 4977.5, 0),
    ):
        yield n, x, y, z(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()