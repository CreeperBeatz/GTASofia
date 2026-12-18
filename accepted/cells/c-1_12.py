"""c-1_12 - ж.к. Овча купел 1: the courtyards of бл. 601-604, towers 8 and 65 and the
houses of the north-east quarter.

The generic modules give the yards their patchwork ground; what is missing is the life
people left on it: worn concrete paths from every staircase to the street and to each
other, parking rows by the tower courts, a sand box under the trees, clothes lines and
small fenced gardens around the houses. Everything is placed from the real surfaces and
entrances, never inside a lane or a building."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "parking": .0, "flowerbed": .06, "playground": .06}
_PAVE = ("pavement", "path_paved", "cycleway")

_WALK_W = 1.7            # worn courtyard path width
_PATH_DZ = .13           # pavement level: above the worn-grass patches (.09-.115)
_PARK_L, _PARK_W, _BAY = 12.5, 2.6, 2.5        # one parking row: length, width, bay pitch
_LINE_W = .12


def _polys(g):
    if g is None or g.is_empty:
        return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    """surfaces + the free ground everything may stand on (yards, grass, bare ground, minus roads and buildings)."""
    sf = surfaces(cell)

    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + _PAVE + ("parking", "industrial"))
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p):
            return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p):
            return k
    return None


def _ok(free, x, y, lane=.5):
    return free.contains(Point(x, y)) and not R.in_lane(x, y, lane)


def _entrance_pts(b, off=.9):
    """world points just outside every staircase entrance of a building"""
    out = []
    ring = b["ring"]
    for e in b.get("entrances") or []:
        if e.get("kind") not in ("staircase", "yes", None):
            continue
        i = e.get("edge")
        if i is None or i >= len(ring):
            continue
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q)
        if L < .5:
            continue
        d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        n = (d[1], -d[0])                                  # ring is CCW: right of travel = outward
        at = e.get("at") or L / 2
        x, y = p[0] + d[0] * at + n[0] * off, p[1] + d[1] * at + n[1] * off
        out.append((x, y, n))
    return out


def _walk(m, free, pts, r, w=_WALK_W, pours=True):
    """a worn concrete path along pts, clipped to the free ground"""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1).intersection(free)
    if g.is_empty or g.area < 4:
        return
    m.drape("paving", g, _PATH_DZ, 2.0, "#b9b5ab")
    if not pours:
        return
    for _ in range(max(1, int(g.area / 60))):              # a couple of darker patched pours
        p = g.representative_point()
        q = g.buffer(-.4)
        if q.is_empty:
            continue
        p = q.representative_point()
        s = r.uniform(.35, .8)
        gg = shapely.box(p.x - s, p.y - s * .7, p.x + s, p.y + s * .7).intersection(g)
        if not gg.is_empty and gg.area > .5:
            m.drape("paving", gg, _PATH_DZ + .012, 2.0, "#a5a199")


def _clothesline(m, x0, y0, x1, y1, r, h=1.7):
    """two steel poles, a sagging line and a few pieces of laundry"""
    n = 6
    tops = []
    for t in (0.0, 1.0):
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = ground(x, y)
        m.tube("metal", [(x, y, z), (x, y, z + h)], .03, 5, "#8f9294")
        tops.append((x, y, z + h - .06))
    FAB = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0", "#8fa3b8"]
    for k in range(3):
        t = .2 + .3 * k
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        za = tops[0][2] + (tops[1][2] - tops[0][2]) * t - .18 - r.uniform(0, .06)
        m.tube("metal", [tops[0], (x, y, za), tops[1]], .012, 4, "#77726a") if k == 1 else None
    m.tube("metal", [tops[0], ((tops[0][0] + tops[1][0]) / 2, (tops[0][1] + tops[1][1]) / 2,
                               min(tops[0][2], tops[1][2]) - .22), tops[1]], .012, 4, "#77726a")
    for _ in range(r.randrange(2, 5)):                     # laundry on the line
        t = r.uniform(.15, .85)
        x = tops[0][0] + (tops[1][0] - tops[0][0]) * t
        y = tops[0][1] + (tops[1][1] - tops[0][1]) * t
        z = min(tops[0][2], tops[1][2]) - .22 - .02
        wd, hh = r.uniform(.5, .9), r.uniform(.6, 1.0)
        dx, dy = (tops[1][0] - tops[0][0]), (tops[1][1] - tops[0][1])
        L = math.hypot(dx, dy) or 1
        px, py = -dy / L * wd / 2, dx / L * wd / 2
        m.quad("fabric", (x - px, y - py, z), (x + px, y + py, z),
               (x + px * .8, y + py * .8, z - hh), (x - px * .8, y - py * .8, z - hh),
               r.choice(FAB))


def _fence(m, x0, y0, x1, y1, r, h=1.05):
    """low garden fence: steel posts + two rails, faded paint"""
    L = math.dist((x0, y0), (x1, y1))
    n = max(2, round(L / 2.5))
    col = r.choice(["#8a9a94", "#a3968a", "#7d8a94", "#9a8f7d"])
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        m.box("metal", (x, y, ground(x, y) + h / 2), (.05, .05, h), color=col)
    for hv in (.45, .9):
        m.tube("metal", [(x0, y0, ground(x0, y0) + hv), (x1, y1, ground(x1, y1) + hv)], .02, 4, col)


def _sandbox(m, x, y, r):
    """a 3.4 m square frame of painted boards with sand inside, by the tower court"""
    s = 3.4
    z = ground(x, y)
    g = shapely.box(x - s / 2, y - s / 2, x + s / 2, y + s / 2)
    m.drape("sand", g, .10, 2.0, "#cbb98f")
    for i, (dx, dy) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
        cx, cy = x + dx * (s / 2 - .06), y + dy * (s / 2 - .06)
        m.box("wood", (cx, cy, z + .16), (s if dx == 0 else .12, s if dy == 0 else .12, .32),
              color=r.choice(["#9a8f7d", "#8a9a94", "#a3968a"]))


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    sf, free = _site(cell)
    far = lod == 1
    byid = {b["id"]: b for b in D.buildings if b.get("cell") == cell or True}

    # ---- worn paths: from every staircase entrance out into the courtyard
    for b in D.buildings:
        cx, cy = b["centre"]
        if not (-2005 < cx < -1795 and 795 < cy < 1005):
            continue
        if not (b.get("entrances")):
            continue
        for (x, y, n) in _entrance_pts(b):
            pts = [(x, y)]
            for step in (1.2, 2.4, 3.8, 5.4, 7.2, 9.0):
                jx = r.uniform(-.25, .25) * step / 4
                jy = r.uniform(-.25, .25) * step / 4
                nx, ny = x + n[0] * step + n[1] * jx, y + n[1] * step - n[0] * jy
                if not _ok(free, nx, ny):
                    break
                pts.append((nx, ny))
            if len(pts) >= 3:
                _walk(m, free, pts, r, pours=not far)

    # ---- connector paths across the tower court: the staircase doors of 601 end in
    #      the grass, so worn lines lead on to the towers and to бл. 963
    for pts in (
        [(-1983.5, 903.0), (-1978.0, 916.0), (-1970.0, 930.0), (-1963.0, 945.0)],
        [(-1965.5, 906.0), (-1955.0, 915.0), (-1944.0, 924.0), (-1934.0, 932.0)],
        [(-1948.5, 909.0), (-1939.0, 917.0), (-1930.0, 926.0)],
        [(-1926.5, 913.0), (-1919.0, 928.0), (-1912.0, 944.0), (-1905.0, 962.0)],
    ):
        _walk(m, free, pts, r, 1.5, pours=not far)
    # small paved aprons where the towers and 963 meet the ground (no entrance data on them)
    for (x0, y0, x1, y1) in ((-1977, 945.0, -1943, 951.5), (-1930, 929.0, -1917, 935.5)):
        g = shapely.box(x0, y0, x1, y1).intersection(free)
        if g.area > 8:
            m.drape("paving", g, _PATH_DZ, 2.0, "#b9b5ab")

    # ---- parking rows in the tower courts and by the 602 corner (checked against lanes)
    for (x, y, ang) in ((-1950, 947, 8), (-1972, 952, 96), (-1911, 967, 62), (-1846, 848, -14), (-1836, 972, 8)):
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        px, py = -sa, ca
        corners = [(x + ca * u * _PARK_L / 2 + px * v * _PARK_W / 2, y + sa * u * _PARK_L / 2 + py * v * _PARK_W / 2)
                   for u in (-1, 1) for v in (-1, 1)]
        if not all(free.contains(Point(*c)) and not R.in_lane(*c, .4) for c in corners):
            continue
        g = shapely.Polygon(corners)
        m.drape("asphalt", g, .125, 2.0 if not far else 4.0, "#909194")
        if far:
            continue
        for i in range(6):
            t = -_PARK_L / 2 + i * _PARK_L / 5
            bx, by = x + ca * t, y + sa * t
            seg = LineString([(bx - px * (_PARK_W / 2 - .15), by - py * (_PARK_W / 2 - .15)),
                              (bx + px * (_PARK_W / 2 - .15), by + py * (_PARK_W / 2 - .15))]).buffer(_LINE_W / 2)
            m.drape("marking", seg, .14, 1.0, "#d8d6ce")

    # ---- sand box and clothes lines in the courts, fenced gardens round the houses
    if free.contains(Point(-1935, 958)) and not R.in_lane(-1935, 958, .4):
        _sandbox(m, -1935, 958, r)
    for (x0, y0, x1, y1) in ((-1878, 940, -1871, 946), (-1856, 962, -1849, 967), (-1833, 946, -1826, 951)):
        if all(_ok(free, xx, yy, .3) for xx, yy in ((x0, y0), (x1, y1), ((x0 + x1) / 2, (y0 + y1) / 2))):
            _clothesline(m, x0, y0, x1, y1, r)
    # gardens: fence lines offset from the house outlines, only where free
    for bid in ("w174967899", "w174967850", "w174967863"):
        b = byid.get(bid)
        if not b:
            continue
        rr = r
        ring = b["ring"]
        e = max(b["edges"], key=lambda e: e["len"])
        i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        n = e["normal"]
        off = 7.0
        ax, ay = p[0] + n[0] * off, p[1] + n[1] * off
        bx, by = q[0] + n[0] * off, q[1] + n[1] * off
        if all(_ok(free, xx, yy, .3) for xx, yy in ((ax, ay), (bx, by))):
            _fence(m, ax, ay, bx, by, rr)


# ---------------------------------------------------------------- place
def place(cell):
    sf, free = _site(cell)

    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    r = rng(cell, "place")
    out = []
    for n, x, y, rot in (
        ("furniture/bench", -1937.2, 955.5, 200),        # sand box, under the trees
        ("furniture/bench", -1932.6, 960.8, 20),
        ("furniture/bench_iron", -1955.0, 945.5, 170),   # tower 8 court
        ("furniture/bench", -1986.0, 940.5, 60),         # west of the towers, by tree (-1985,943)
        ("furniture/bench_iron", -1951.5, 907.5, 180),   # 601 north entrance
        ("furniture/bench", -1889.0, 928.5, 90),         # 602 / 601 corner, tree (-1891,931)
        ("furniture/bench", -1876.5, 936.5, 30),         # house street, tree (-1875,938)
        ("furniture/bench", -1841.0, 952.0, 120),        # house quarter
        ("furniture/bench_iron", -1913.5, 852.0, 80),    # 603 side, tree (-1915,848)
    ):
        if free.contains(Point(x, y)) and not R.in_lane(x, y, .3):
            out.append((n, x, y, z(x, y), rot + r.uniform(-6, 6), .95 + .1 * r.random()))
    for x, y in ((-1957.0, 948.0), (-1949.5, 906.0), (-1888.0, 926.0), (-1843.5, 949.5), (-1933.0, 954.5)):
        if free.contains(Point(x, y)) and not R.in_lane(x, y, .3):
            out.append(("furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0))
    for x, y, rot in ((-1953.0, 906.0, 0), (-1950.5, 905.6, 0)):       # bikes by the 601 entrance
        if free.contains(Point(x, y)) and not R.in_lane(x, y, .3):
            out.append(("furniture/bike_rack", x, y, z(x, y), rot, 1.0))
    return out