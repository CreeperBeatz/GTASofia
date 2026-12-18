"""c55_-8 (Druzhba 2, the three courts east of bul. Koppenhagen): worn dirt paths
through each court, clothes lines between the slabs, two small gardens, benches,
picnic tables and bins - the everyday ground floor of a panel estate."""
import math
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

GRASS_OK = ("yard", "grass", "wood", "bare", "flowerbed")
CLOTH = ["#a9a496", "#7f8a95", "#96826e", "#b5ae9d", "#6f7a86", "#a2937f", "#8b9484", "#c6c1b1"]
LEAF = ["#77855c", "#83906a", "#6d7b52", "#8b9770"]


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in ("building", "cut", "carriageway", "tram_bed", "water", "pavement",
              "path_paved", "path_unpaved", "cycleway", "steps", "parking",
              "playground", "pitch", "grass", "yard", "wood", "bare", "flowerbed"):
        g = sf.get(k)
        if g is not None and g.covers(pt):
            return k
    return None


def _free(sf, x, y):
    return _cls(sf, x, y) in GRASS_OK and not R.in_lane(x, y, .25)


def _dz(c):
    return {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
            "grass": .06, "wood": .06, "playground": .06, "pitch": .06,
            "flowerbed": .06}.get(c, 0.0)


def _path(m, sf, pts, width=1.5, dz=.075):
    """worn dirt path: ribbon of soil over the grass, skipping segments that
    run into a lane, a building or the pavement"""
    keep = [p for p in pts if _free(sf, *p)]
    for a, b in zip(keep, keep[1:]):
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if not _free(sf, mx, my):
            continue
        m.ribbon("soil", [a, b], width, z=lambda xs, ys, a=a, b=b: ground(xs, ys) + dz)


def _clothes(m, sf, r, a, b, h=2.0):
    """two steel poles and three lines, one with a sag; skipped if an anchor
    or the middle stands in a lane or a building"""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    if not (_free(sf, *a) and _free(sf, *b) and _free(sf, mx, my)):
        return
    za, zb = ground(*a), ground(*b)
    for p, z in ((a, za), (b, zb)):
        m.tube("metal_dark", [(p[0], p[1], z - .05), (p[0], p[1], z + h)], .03, 5, color="#43454a")
    L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    for k in range(3):
        zz = 1.35 + .5 * k
        pts = []
        for t in (0.0, .5, 1.0):
            x = a[0] + (b[0] - a[0]) * t
            y = a[1] + (b[1] - a[1]) * t
            z = za + (zb - za) * t + zz - (.14 if k == 1 else .05) * math.sin(math.pi * t)
            pts.append((x, y, z))
        m.tube("pvc", pts, .007, 4, color="#d9d6cc")
        if k != 1:  # a couple of pieces of laundry on the straight lines
            for t in (r.uniform(.2, .4), r.uniform(.6, .82)):
                x = a[0] + (b[0] - a[0]) * t
                y = a[1] + (b[1] - a[1]) * t
                zt = za + (zb - za) * t + zz - (.14 if k == 1 else .05) * math.sin(math.pi * t)
                wd, hgt = r.uniform(.45, .85), r.uniform(.5, .9)
                sway = r.uniform(.08, .22) * r.choice((1, -1))   # hangs askew in the wind
                col = r.choice(CLOTH)
                px, py = -uy, ux                                  # perpendicular to the line
                p0 = (x - ux * wd / 2, y - uy * wd / 2, zt)
                p1 = (x + ux * wd / 2, y + uy * wd / 2, zt)
                p2 = (p1[0] + px * sway, p1[1] + py * sway, zt - hgt)
                p3 = (p0[0] + px * sway, p0[1] + py * sway, zt - hgt)
                m.quad("fabric", p0, p1, p2, p3, color=col, uv=[(0, 1), (1, 1), (1, 0), (0, 0)])


def _garden(m, sf, r, x0, y0, x1, y1):
    """small flat's garden: low wire fence on posts, soil bed, a few bushes"""
    if not all(_free(sf, x, y) for x in (x0, (x0 + x1) / 2, x1) for y in (y0, (y0 + y1) / 2, y1)):
        return
    z0 = ground(x0, y0)
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    # posts every ~2.5 m
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]
        n = max(1, round(math.dist(a, b) / 2.5))
        for k in range(n):
            t = k / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            m.box("metal_dark", (x, y, ground(x, y) + .4), (.06, .06, .8), color="#43454a")
    # two wire rails
    for zz in (.45, .8):
        for i in range(4):
            a, b = ring[i], ring[(i + 1) % 4]
            pts = [(a[0], a[1], ground(*a) + zz), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, ground((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) + zz), (b[0], b[1], ground(*b) + zz)]
            m.tube("metal_dark", pts, .006, 4, color="#43454a")
    # soil bed
    m.polygon("soil", ring, z=z0 + .05)
    # bushes: crossed leaf cards
    for k in range(7):
        x = x0 + (x1 - x0) * r.uniform(.12, .88)
        y = y0 + (y1 - y0) * r.uniform(.12, .88)
        z = ground(x, y) + .05
        s = r.uniform(.6, 1.1)
        for ang in (0, 90):
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            m.quad("leaf", (x - ca * s, y - sa * s, z), (x + ca * s, y + sa * s, z),
                   (x + ca * s, y + sa * s, z + s * 1.2), (x - ca * s, y - sa * s, z + s * 1.2),
                   uv=[(0, 0), (1, 0), (1, 1), (0, 1)], color=r.choice(LEAF))


# ---- anchors read off the plan and probed point by point (all grass/yard, none
# ---- in a lane or a building): one path per court, two clothes lines in the
# ---- west court, two gardens, benches and bins at the slab entrances.
PATHS = [
    [(9226, -3148), (9224, -3156), (9226, -3172), (9232, -3176)],
    [(9214, -3150), (9216, -3160), (9218, -3170)],
    [(9240, -3158), (9248, -3164), (9256, -3170)],
    [(9362, -3146), (9366, -3156), (9370, -3166)],
    [(9384, -3144), (9388, -3154), (9392, -3164)],
    [(9240, -3062), (9244, -3074), (9248, -3086)],
    [(9248, -3086), (9244, -3088), (9237, -3090), (9233, -3092), (9233, -3098), (9234, -3102)],
]
CLINES = [
    ((9216, -3164), (9228, -3164)),
    ((9246, -3162), (9254, -3162)),
]
GARDENS = [(9222, -3152, 9232, -3147), (9240, -3060, 9250, -3055)]
BENCHES = [(9230, -3166, 0), (9252, -3166, 90), (9214, -3158, 0), (9364, -3158, 0), (9390, -3152, 90), (9264, -3078, 0), (9230, -3090, 0)]
PICNICS = [(9236, -3156), (9376, -3158), (9246, -3076)]
BINS = [(9228, -3156), (9370, -3150), (9250, -3066), (9242, -3068)]


def build(cell, m, lod):
    if lod > 1:
        return
    sf = surfaces(cell)
    r = rng(cell, "a11")
    for p in PATHS:
        _path(m, sf, p, width=1.5 if r.random() < .6 else 1.2)
    if lod == 0:
        for a, b in CLINES:
            _clothes(m, sf, r, a, b)
        for g in GARDENS:
            _garden(m, sf, r, *g)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "a11b")
    for x, y, rot in BENCHES:
        c = _cls(sf, x, y)
        if c not in GRASS_OK:
            continue
        name = "furniture/bench_iron" if r.random() < .45 else "furniture/bench"
        yield name, x, y, ground(x, y) + _dz(c), rot + r.uniform(-6, 6), r.uniform(.92, 1.08)
    for x, y in PICNICS:
        if not _free(sf, x, y):
            continue
        yield "furniture/picnic_table", x, y, ground(x, y) + .06, r.uniform(0, 180), 1.0
    for x, y in BINS:
        if not _free(sf, x, y):
            continue
        yield "furniture/bin_steel", x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0
