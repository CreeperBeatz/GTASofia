"""c12_03 - Strelbishte side of bul. Gotse Delchev: yard details the generic modules leave empty.

Worn dirt paths where residents actually walk (block doors -> bus stops -> the shop row),
a small playground at the mapped node, clothes lines between the 40s, benches by the
kindergarten gate, flowerbeds at the block entries, vegetable strips by the old houses.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c12_03"
PATH_DZ = 0.09          # a worn path lies ~3 cm above the yard/grass drape (0.06)
PATH_W = 1.3


def _allowed(cell):
    """Ground where a worn path may lie: yard + grass, minus buildings, roads and paved things."""
    sf = surfaces(cell)
    g = unary_union([sf[k] for k in ("yard", "grass") if k in sf and sf[k] is not None])
    for k in ("building", "cut", "carriageway", "tram_bed", "pavement", "path_paved", "path_unpaved",
              "cycleway", "steps", "parking", "water", "pitch", "playground", "flowerbed"):
        v = sf.get(k)
        if v is not None: g = g.difference(v.buffer(0.25))
    bx = cell_box(cell)
    return g.intersection(bx.buffer(-1.0))


def path(m, allowed, pts, width=PATH_W, taper=True):
    """A worn path along pts, clipped to allowed ground, draped on the terrain."""
    poly = LineString(pts).buffer(width / 2, cap_style=2, join_style=1)
    g = poly.intersection(allowed)
    if g.is_empty or g.area < 1.0: return
    m.drape("soil", g, PATH_DZ, step=2.0, color="#c4b294")


def clothesline(m, a, b, r, h=2.3):
    """Two metal poles with two sagging wires between them (laundry lines of the 40s)."""
    for p in (a, b):
        m.tube("metal_dark", [(p[0], p[1], ground(*p) - 0.1), (p[0], p[1], ground(*p) + h)], 0.035, sides=6)
    za, zb = ground(*a) + h, ground(*b) + h
    for f in (0.0, 0.25):
        pts = []
        for t in np.linspace(0, 1, 7):
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            pts.append((x, y, za + (zb - za) * t - 4 * f * t * (1 - t)))
        m.tube("metal", pts, 0.008, sides=4, caps=False)


def bed(m, cx, cy, rx, ry, r):
    """A small kerbed flowerbed by an entrance: low concrete rim, soil, a few shrub balls."""
    th = np.linspace(0, 2 * math.pi, 14, endpoint=False)
    ring = [(cx + rx * math.cos(t) * r.uniform(.92, 1.08), cy + ry * math.sin(t) * r.uniform(.92, 1.08)) for t in th]
    z = ground(cx, cy)
    m.polygon("soil", ring, z + 0.16)
    m.sweep("kerb", [(-.09, 0), (-.09, .22), (.09, .22), (.09, 0)], ring + [ring[0]], z, closed=True)
    for i in range(r.randrange(2, 5)):
        x, y = cx + r.uniform(-.5, .5) * rx, cy + r.uniform(-.5, .5) * ry
        m.revolve("leaf", [(0, 0), (.32, .18), (.42, .5), (.3, .72), (0, .78)], (x, y, z + 0.14), sides=7,
                  color=r.choice(["#4c6b3c", "#5a7a45", "#46603a"]), smooth=False)


def build(cell, m, lod):
    r = rng(cell, "details")
    allowed = _allowed(cell)
    if lod > 0:
        # far away only the paths read at all, and even those barely
        pass

    # ---- worn paths: door -> bus stop, kindergarten -> playground node, along the houses
    path(m, allowed, [(706, -903), (714, -898), (722, -893), (731, -889), (739, -888)])
    path(m, allowed, [(646, -934), (649, -918), (652, -900), (654, -884), (654, -875)])
    path(m, allowed, [(722, -893), (727, -886), (731, -878)])
    path(m, allowed, [(616, -842), (611, -858), (609, -874), (612, -890), (618, -903)])
    path(m, allowed, [(655, -845), (650, -860), (652, -875)])
    path(m, allowed, [(700, -985), (706, -972), (712, -958)], width=1.1)

    # ---- the little playground at the mapped node (654,-872): worn sand circle
    if lod == 0:
        cx, cy = 654, -872
        th = np.linspace(0, 2 * math.pi, 16, endpoint=False)
        ring = [(cx + 3.2 * math.cos(t) * r.uniform(.9, 1.1), cy + 3.0 * math.sin(t) * r.uniform(.9, 1.1)) for t in th]
        g = Polygon(ring).intersection(allowed.buffer(2.0))
        if not g.is_empty and g.area > 5:
            m.drape("sand", g, 0.10, step=2.0)

    if lod == 0:
        # ---- clothes lines in the yard between bl. 40 and the service road
        for a, b in (((694, -946), (698, -942)), ((688, -952), (692, -948))):
            if allowed.contains(Point(*a)) and allowed.contains(Point(*b)) and not R.in_lane(*a) and not R.in_lane(*b):
                clothesline(m, a, b, r)

        # ---- flowerbeds by two block entries and the kindergarten gate
        for cx, cy in ((703, -900), (645, -930), (757, -886)):
            if allowed.contains(Point(cx, cy)):
                bed(m, cx, cy, 1.1, 0.7, r)

        # ---- vegetable strips behind the old houses of Zlatishki prohod
        for x, y, ang in ((613, -897, 35), (620, -902, 35), (627, -893, 35)):
            p = Point(x, y)
            if not allowed.contains(p): continue
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            ring = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in ((-1.6, -.55), (1.6, -.55), (1.6, .55), (-1.6, .55))]
            g = Polygon(ring).intersection(allowed)
            if not g.is_empty and g.area > 2:
                m.drape("soil", g, 0.12, step=2.0)
                for t in np.linspace(-1.3, 1.3, 6):                       # rows of vegetables
                    px, py = x + t * ca, y + t * sa
                    m.revolve("leaf", [(0, 0), (.16, .1), (.2, .22), (0, .26)], (px, py + .2 * sa, ground(px, py) + 0.12),
                              sides=5, color="#5f7d43", smooth=False)
                    m.revolve("leaf", [(0, 0), (.16, .1), (.2, .22), (0, .26)], (px, py - .2 * sa, ground(px, py) + 0.12),
                              sides=5, color="#6b8a4d", smooth=False)
    m.cover("c12_03-details")


def place(cell):
    # benches: one by the kiosk, one more under the trees near the mapped pair, one by the bus stop
    for x, y, rot in ((755, -891, 135), (723, -903, 135), (745, -891, 300)):
        yield "furniture/bench_iron", x, y, ground(x, y) + .06, rot, .95
    # the little playground at the node
    for name, x, y, rot in (("swing", 651, -869, 210), ("slide", 657, -875, 30), ("spring_rider", 656, -868, 150)):
        yield f"furniture/{name}", x, y, ground(x, y) + .10, rot, .9


_cache = {}
def _ok(cell, x, y):
    if cell not in _cache:
        _cache[cell] = _allowed(cell)
    return _cache[cell].contains(Point(x, y)) and not R.in_lane(x, y, .3)