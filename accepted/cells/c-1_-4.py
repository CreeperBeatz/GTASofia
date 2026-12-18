"""Street and courtyard detail for c-1_-4 (bul. Aleksăr Pushkin, Simeon Radov, Kamchatka,
Ostrica, Dăbova gora). The cell is mostly gardens between the boulevard and the low
housing rows, so the detail is domestic: worn dirt footpaths between the plots, gravel
pads at the garage clusters, mint palissade garden fences, clothes lines and little
flower beds by the front doors. Only at lod 0; from far away the ground modules carry it.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = .09            # worn paths 3 cm above the yard surface (yard dz .06)
PAD_DZ = .09             # gravel pads over the yard
BED_DZ = .12             # flower beds a little higher, with a soil mound feel
FENCE_H = 1.5
PALISSADE = ("#79a988", "#6f9a80", "#84a88e", "#7aa78f")     # painted palissade, as in barriers.py
WOOD = ("#98826a", "#8b765e", "#a18d73")
CLOTH = ("#b04a4a", "#4e6a86", "#d8d3c8", "#7a5aa0", "#c9a13b", "#5f7a5a")


def _u(gs):
    gs = [g for g in gs if g is not None and not g.is_empty]
    return unary_union(gs) if gs else shapely.Polygon()


def _free(cell):
    """Ground the cell detail may cover: yards/grass/bare minus buildings, streets and pavements."""
    bx = sbox(*D.cells[cell]["bounds"])
    sf = {k: (g.intersection(bx) if g is not None else None) for k, g in surfaces(cell).items()}
    foot = _u([Polygon(b["ring"]) for b in D.buildings if Polygon(b["ring"]).intersects(bx.buffer(5))])
    solid = _u([sf.get(k) for k in ("building", "carriageway", "pavement", "path_paved", "path_unpaved",
                                    "parking", "tram_bed", "water", "steps", "cycleway", "industrial")])
    soft = _u([sf.get(k) for k in ("yard", "grass", "bare", "wood")])
    return soft.difference(solid).difference(foot), sf


def _parts(g):
    if g is None or g.is_empty: return []
    return [p for p in (g.geoms if g.geom_type.startswith("Multi") else [g])
            if p.geom_type == "Polygon" and p.area > .3]


def _clear(cell, free):
    """Where 0.2-3.2 m tall things may stand: off the buildings and out of the traffic lanes."""
    bx = sbox(*D.cells[cell]["bounds"]).buffer(30)
    hs = _u([Polygon(b["ring"]) for b in D.buildings if Polygon(b["ring"]).intersects(bx)])
    lane = _u([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in R.drivable()
               if not r.get("tunnel") and not r.get("bridge") and R.line(r).intersects(bx)])
    return free.difference(hs).difference(lane.buffer(.25))


def _run_ok(clear, a, b, step=.5):
    """True when every point along a-b is clear (for fences and clothes lines)."""
    L = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(2, int(L / step) + 1)
    return all(clear.contains(Point(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)) for i in range(n + 1))


def _blob(cx, cy, r, rr, n=11, wob=.35, sq=1.0, ang=0.0):
    a0 = rr.uniform(0, 2 * math.pi); ca, sa = math.cos(ang), math.sin(ang); pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad = r * (1 + wob * (rr.random() * 2 - 1))
        pts.append((cx + rad * math.cos(a) * ca - rad * math.sin(a) * sa * sq,
                    cy + rad * math.cos(a) * sa + rad * math.sin(a) * ca * sq))
    return Polygon(pts)


def _path(m, pts, w, rr, free, mat="soil", tint=None):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=2).intersection(free)
    for p in _parts(g):
        m.drape(mat, p, PATH_DZ, 2.0, color=tint)


def _fence(m, a, b, rr, clear, h=FENCE_H, palisade=True):
    """Short garden fence: concrete foot, posts, two rails, spaced boards (mint palissade or wood)."""
    col = rr.choice(PALISSADE) if palisade else rr.choice(WOOD)
    P = np.array([a, b], float); L = float(np.hypot(*(b[0] - a[0], b[1] - a[1])))
    if L < 1.5 or not _run_ok(clear, a, b): return
    n = max(2, int(L / .22)); hw = .055
    d = (P[1] - P[0]) / L; nrm = np.array([-d[1], d[0]])
    for k in range(n + 1):
        p = P[0] + d * (L * k / n)
        z = ground(p[0], p[1])
        q0, q1 = p - nrm * hw, p + nrm * hw
        m.quad("wood", (q0[0], q0[1], z + .1), (q1[0], q1[1], z + .1),
               (q1[0], q1[1], z + h + rr.uniform(-.04, .04)), (q0[0], q0[1], z + h + rr.uniform(-.04, .04)), col)
    for f in (.35, .8):                       # two rails behind the boards
        p0, p1 = P[0], P[1]; z0, z1 = ground(*p0), ground(*p1)
        m.quad("wood", (p0[0], p0[1], z0 + h * f), (p1[0], p1[1], z1 + h * f),
               (p1[0], p1[1], z1 + h * f + .09), (p0[0], p0[1], z0 + h * f + .09), "#6f5f4c")
    for k in range(int(L / 2.5) + 1):         # concrete posts
        p = P[0] + d * min(L, 2.5 * k + .4); z = ground(*p)
        m.box("concrete", (p[0], p[1], z + .55), (.14, .14, 1.1), math.degrees(math.atan2(d[1], d[0])), "#b2aea5")


def _clothes(m, a, b, rr, clear):
    """Two steel poles and a sagging wire with a few things hanging on it."""
    if not _run_ok(clear, a, b): return
    for (x, y) in (a, b):
        z = ground(x, y)
        m.tube("metal_dark", [(x, y, z), (x, y, z + 2.15)], .035, 6, "#666c72")
    za, zb = ground(*a) + 2.05, ground(*b) + 2.05
    ts = np.linspace(0, 1, 9); pts = []
    for t in ts:
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        pts.append((x, y, za + (zb - za) * t - .28 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .012, 4, "#565c62")
    for t in [rr.uniform(.15, .85) for _ in range(int(rr.uniform(2, 4)))]:
        i = int(np.searchsorted(ts, t)); x, y, z = pts[min(i, 8)]
        w, h = rr.uniform(.5, .8), rr.uniform(.6, .9)
        dx, dy = (b[0] - a[0]), (b[1] - a[1]); L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        col = rr.choice(CLOTH)
        m.quad("fabric", (x - nx, y - ny, z), (x + nx, y + ny, z),
               (x + nx + rr.uniform(-.06, .06), y + ny + rr.uniform(-.06, .06), z - h),
               (x - nx + rr.uniform(-.06, .06), y - ny + rr.uniform(-.06, .06), z - h), col)


def build(cell, m, lod):
    if lod: return
    rr = rng(cell, "cells")
    free, sf = _free(cell)
    clear = _clear(cell, free)

    # ---- worn footpaths through the shared yards between Pushkin and Simeon Radov
    _path(m, [(-1866, -2392), (-1863, -2370), (-1867, -2348), (-1862, -2326), (-1866, -2304), (-1861, -2282)], 1.5, rr, free)
    _path(m, [(-1863, -2370), (-1878, -2374)], 1.2, rr, free)          # spurs to the Pushkin-side doors
    _path(m, [(-1867, -2348), (-1880, -2355)], 1.2, rr, free)
    _path(m, [(-1862, -2326), (-1846, -2330), (-1838, -2340)], 1.2, rr, free)   # ... and the Simeon Radov side
    _path(m, [(-1866, -2304), (-1848, -2300), (-1836, -2306)], 1.2, rr, free)
    # Kamchatka row: short worn tracks in front of the low blocks
    _path(m, [(-1810, -2216), (-1830, -2222), (-1852, -2230), (-1872, -2234)], 1.4, rr, free)
    _path(m, [(-1852, -2230), (-1853, -2244)], 1.1, rr, free)
    # round the two modern blocks on the west side of the boulevard
    _path(m, [(-1922, -2344), (-1929, -2338), (-1936, -2344), (-1936, -2356), (-1928, -2362), (-1921, -2356), (-1922, -2344)], 1.3, rr, free)

    # ---- gravel pads at the garage clusters
    for (gx, gy, r) in ((-1861, -2367, 5.5), (-1939, -2255, 6.0), (-1909, -2201, 5.0),
                        (-1966, -2242, 4.0), (-1872, -2209, 4.5), (-1968, -2324, 3.5)):
        g = _blob(gx, gy, r, rr, sq=rr.uniform(.7, 1.0), ang=rr.uniform(0, 3.14)).intersection(free)
        for p in _parts(g):
            m.drape("gravel", p, PAD_DZ, 2.0, color=rr.choice(("#dcd8d0", "#c8c4bc", "#b8b4ac")))
        if rr.random() < .6:                                    # a worn dirt track through the gravel
            _path(m, [(gx - r, gy + rr.uniform(-2, 2)), (gx + r, gy + rr.uniform(-2, 2))], 2.2, rr, free)

    # ---- mint palissade garden fences dividing the deep plots
    _fence(m, (-1874, -2372), (-1856, -2368), rr, clear)
    _fence(m, (-1876, -2332), (-1858, -2328), rr, clear)
    _fence(m, (-1872, -2296), (-1855, -2292), rr, clear)
    _fence(m, (-1946, -2250), (-1932, -2248), rr, clear, palisade=False)     # wood, by the garage

    # ---- clothes lines in the sunny gaps
    _clothes(m, (-1869, -2356), (-1860, -2352), rr, clear)
    _clothes(m, (-1871, -2312), (-1862, -2309), rr, clear)
    _clothes(m, (-1944, -2262), (-1936, -2259), rr, clear)

    # ---- little flower beds by the front doors along Pushkin and Kamchatka
    for (fx, fy) in ((-1884, -2372), (-1885, -2353), (-1887, -2314), (-1892, -2293),
                     (-1897, -2260), (-1858, -2237), (-1810, -2218)):
        g = _blob(fx, fy, rr.uniform(1.0, 1.5), rr, sq=rr.uniform(.6, .9)).intersection(free)
        for p in _parts(g):
            m.drape("soil", p, BED_DZ, 2.0, color="#8a7a62")

    # ---- a few flat stones / kerb scraps at the door steps (cheap, reads as repair patches)
    for _ in range(10):
        x = rr.uniform(-1900, -1810); y = rr.uniform(-2395, -2210)
        if not free.contains(Point(x, y)): continue
        z = ground(x, y)
        m.box("concrete", (x, y, z + .05), (rr.uniform(.5, .9), rr.uniform(.4, .7), .1), rr.uniform(0, 180), "#a8a49b")


def place(cell):
    rr = rng(cell, "cells-place")
    sf = {k: g for k, g in surfaces(cell).items() if g is not None}
    pave = _u([sf.get(k) for k in ("pavement", "path_paved")])
    shapely.prepare(pave)
    yard = _u([sf.get(k) for k in ("yard", "grass", "bare")])
    shapely.prepare(yard)
    bx = sbox(*D.cells[cell]["bounds"])
    hs = _u([Polygon(b["ring"]) for b in D.buildings if Polygon(b["ring"]).intersects(bx)])
    shapely.prepare(hs)

    def ok(x, y, g):
        return g.contains(Point(x, y)) and not R.in_lane(x, y, .3) and not hs.contains(Point(x, y))

    # benches on the Pushkin pavement, facing the boulevard
    for (x, y) in ((-1899, -2341), (-1897, -2301), (-1901, -2261)):
        if ok(x, y, pave):
            yield "furniture/bench_iron", x, y, round(ground(x, y) + .13, 2), 192.0, 1.0
    # waste bins by the yard gates
    for (x, y) in ((-1896, -2347), (-1894, -2307), (-1837, -2352), (-1836, -2312), (-1856, -2226)):
        if ok(x, y, pave) or ok(x, y, yard):
            yield rr.choice(("furniture/bin_steel", "furniture/bin_stone")), x, y, round(ground(x, y) + .13, 2), rr.uniform(0, 360), 1.0
    # two container groups, aligned with their streets
    for (x, y, ang) in ((-1838, -2322, 95.0), (-1858, -2224, 100.0)):
        if ok(x, y, yard) or ok(x, y, pave):
            for i in range(2):
                xx, yy = x + math.cos(math.radians(ang)) * 1.7 * i, y + math.sin(math.radians(ang)) * 1.7 * i
                if ok(xx, yy, yard) or ok(xx, yy, pave):
                    yield "furniture/container", round(xx, 2), round(yy, 2), round(ground(xx, yy) + .13, 2), ang + rr.uniform(-4, 4), 1.0
    # postbox near the tailor, picnic table in a garden west of the boulevard
    if ok(-1898, -2244, pave): yield "furniture/postbox", -1898, -2244, round(ground(-1898, -2244) + .13, 2), 270.0, 1.0
    if ok(-1974, -2332, yard): yield "furniture/picnic_table", -1974, -2332, round(ground(-1974, -2332) + .09, 2), 30.0, 1.0
    # a bin near the garage cluster
    if ok(-1934, -2252, yard): yield "furniture/bin_steel", -1934, -2252, round(ground(-1934, -2252) + .09, 2), 120.0, 1.0