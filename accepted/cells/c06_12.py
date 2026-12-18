"""c06_12: the warehouse yards by Житница, with the last old houses of the quarter.

Big sheds and the post office (ЛЛЦ Запад) fill the map; the empty parts are the yards
between them: dirt paths to the loading doors and to the post office door, containers
by the sheds, a transformer hut, and - where the 1950s houses still stand in a row -
a small fenced garden with a clothes line, the one domestic trace left here.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, Wall, ground, rng, surfaces
from ks import roads as R

PATH_DZ = .095
FURN_DZ = .10

PATHS = [
    # Житница lane -> post office door -> along the sheds
    ((-541, 921), (-536, 924), (-528, 926), (-520, 924)),
    ((-536, 924), (-530, 930), (-522, 936), (-516, 941)),      # towards the houses
    # between the two big sheds and the small workshops
    ((-500, 890), (-488, 896), (-474, 900), (-462, 905)),
    ((-460, 880), (-450, 892), (-444, 906)),
    # yard south of w392862132
    ((-560, 900), (-550, 908), (-540, 912)),
    # along the sheds to the north
    ((-470, 930), (-462, 940), (-456, 950)),
]
PATH_W = 2.8

HUTS = [(-466, 924, 190), (-548, 936, 350)]
HUT = dict(l=2.6, w=1.9, h=2.5)

# house row: fenced garden + clothes line between w392855185 and w392855199
GARDEN = dict(x0=-546.5, y0=950.0, x1=-536.0, y1=957.5)     # small plot south of the houses
LINE = ((-545.0, 952.0), (-538.0, 953.5))

CONTAINERS = [(-521, 928, 200), (-509, 852, 320), (-466, 862, 130), (-556, 842, 20), (-441, 800, 300)]


def _free(sf, g):
    keep = None
    for k in ("industrial", "yard"):
        if sf.get(k) is not None and not sf[k].is_empty:
            keep = sf[k] if keep is None else keep.union(sf[k])
    if keep is None:
        return None
    for k in ("building", "carriageway", "cut", "water", "tram_bed", "pavement", "path_paved",
              "path_unpaved", "steps", "cycleway", "parking"):
        g2 = sf.get(k)
        if g2 is not None and not g2.is_empty:
            keep = keep.difference(g2)
    r = g.intersection(keep)
    return r if (not r.is_empty and r.area > 2) else None


def build(cell, m, lod):
    sf = surfaces(cell)
    for pts in PATHS:
        g = LineString(pts).buffer(PATH_W / 2, cap_style=2)
        r = _free(sf, g)
        if r is None:
            continue
        m.drape("gravel", r, PATH_DZ, 4.0 if lod else 2.0)
    if lod:
        return
    # paved front for the post office: slabs from the door to the lane, a bench, a post box pad
    b = _b("w392855175")
    if b is not None:
        p = _poi_point(b, 3, 15.56)
        if p:
            px, py, nx, ny = p
            g = LineString([(px + nx * 1.2, py + ny * 1.2), (px + nx * 6.5, py + ny * 6.5)]).buffer(1.8, cap_style=2)
            r = _free(sf, g)
            if r is not None:
                m.drape("paving", r, .115, 2.0)
    for x, y, face in HUTS:
        _hut(m, x, y, face)
    if lod == 0:
        _garden(m, cell)


def _b(bid):
    if hasattr(D, "by_id") and bid in (D.by_id or {}):
        return D.by_id[bid]
    for b in D.buildings:
        if b.get("id") == bid:
            return b
    return None


def _poi_point(b, edge, at):
    R_ = b.ring
    if edge >= len(R_):
        return None
    p, q = R_[edge], R_[(edge + 1) % len(R_)]
    L = math.dist(p, q)
    t = min(max(at, 0), L) / L
    x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    n = ((q[1] - p[1]) / L, -(q[0] - p[0]) / L)
    return x, y, n[0], n[1]


def _hut(m, x, y, face):
    lx, ly, h = HUT["l"], HUT["w"], HUT["h"]
    a = math.radians(face)
    ca, sa = math.cos(a), math.sin(a)
    z = ground(x, y)
    p = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
    ring = [p(-lx / 2, -ly / 2), p(lx / 2, -ly / 2), p(lx / 2, ly / 2), p(-lx / 2, ly / 2)]
    m.drape("gravel", sbox(x - 2.2, y - 2.2, x + 2.2, y + 2.2), .04, 2.0)
    m.prism("plaster", ring, z, z + h, [], color="#c6c4b6", top_mat="flat", top_color="#8b8a86")
    w = Wall(p(-.85, -ly / 2), p(.85, -ly / 2), z, z + h)
    m.panel("metal", w, .12, .05, 1.6, 2.1, -.05, "#66716d")
    for i in range(7):
        m.block("metal_dark", w, .2, .2 + i * .26, 1.5, .12, -.07, .02, "#4a534f" if i % 2 else "#5b6460")
    m.panel("metal_dark", w, .55, h - .55, 1.4, .3, .02, "#45433d")
    s = .38
    m.tri("sign", [w.at(.95, 1.35, .03), w.at(.95 + s, 1.35, .03), w.at(.95 + s / 2, 1.35 + s * .9, .03)],
          None, "#d8b52a")


def _garden(m, cell):
    """One old house's plot: low wire fence on posts, a clothes line with laundry."""
    g0 = GARDEN
    r = rng(cell, "garden")
    corners = [(g0["x0"], g0["y0"]), (g0["x1"], g0["y0"]), (g0["x1"], g0["y1"]), (g0["x0"], g0["y1"])]
    soil = sbox(*corners[0], *corners[2])
    rs = _free(surfaces(cell), soil)
    if rs is not None:
        m.drape("grass_dry", rs, .10, 2.0, "#a8a888")
    posts = []
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        L = math.dist(p, q)
        n = max(1, round(L / 2.4))
        for k in range(n):
            t = k / n
            posts.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    for x, y in posts:                       # stakes
        z = ground(x, y)
        m.tube("wood", [(x, y, z), (x, y, z + 1.05)], .035, 5, "#7a6a50")
    for i in range(4):                       # two strands of wire per side
        p, q = corners[i], corners[(i + 1) % 4]
        for hgt in (.45, .85):
            m.tube("metal_dark", [(p[0], p[1], ground(*p) + hgt), (q[0], q[1], ground(*q) + hgt)], .012, 4, "#55565a")
    # clothes line across the plot, three pieces of laundry
    (ax, ay), (bx, by) = LINE
    za, zb = ground(ax, ay), ground(bx, by)
    for x, y, z in ((ax, ay, za), (bx, by, zb)):
        m.tube("metal", [(x, y, z), (x, y, z + 1.9)], .04, 5, "#6a6d66")
    m.tube("metal", [(ax, ay, za + 1.88), (bx, by, zb + 1.88)], .012, 4, "#8a8d90")
    for k, col in enumerate(("#d8d5cc", "#9fb4c0", "#c0a890")):
        t = .25 + k * .25
        cx, cy = ax + (bx - ax) * t, ay + (by - ay) * t
        zt = za + (zb - za) * t + 1.86
        wd, ht = .7, r.uniform(.8, 1.05)
        ang = math.atan2(by - ay, bx - ax) + math.pi / 2
        ox, oy = math.cos(ang) * wd / 2, math.sin(ang) * wd / 2
        m.quad("fabric", (cx - ox, cy - oy, zt), (cx + ox, cy + oy, zt),
               (cx + ox, cy + oy, zt - ht), (cx - ox, cy - oy, zt - ht), col)


def place(cell):
    r = rng(cell, "a12")
    for x, y, rot in CONTAINERS:
        x, y = R.push_out(x, y) or (x, y)
        if not _clear(cell, x, y):
            continue
        yield "furniture/container", x, y, ground(x, y) + FURN_DZ, rot + r.uniform(-8, 8), 1.0
    # post office front: post box and a bench
    b = _b("w392855175")
    if b is not None:
        p = _poi_point(b, 3, 15.56)
        if p:
            px, py, nx, ny = p
            x, y = px + nx * 2.2, py + ny * 2.2
            x, y = R.push_out(x, y) or (x, y)
            yield "furniture/postbox", x, y, ground(x, y) + FURN_DZ, math.degrees(math.atan2(-nx, -ny)) + 90, 1.0
            x2, y2 = px + nx * 5.0 - ny * 2.0, py + ny * 5.0 + nx * 2.0
            x2, y2 = R.push_out(x2, y2) or (x2, y2)
            yield "furniture/bench_iron", x2, y2, ground(x2, y2) + FURN_DZ, math.degrees(math.atan2(-nx, -ny)) + 90, 1.0
    # a bench under the trees where the houses used to face the lane
    for x, y, rot in ((-533, 939, 30), (-508, 946, 120)):
        x, y = R.push_out(x, y) or (x, y)
        if not _clear(cell, x, y):
            continue
        yield "furniture/bench_iron", x, y, ground(x, y) + FURN_DZ, rot, 1.0


def _clear(cell, x, y, gap=1.0):
    for b in D.buildings:
        if b.cell == cell and b.poly().buffer(gap).contains(Point(x, y)):
            return False
    return True