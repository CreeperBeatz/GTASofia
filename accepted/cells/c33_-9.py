"""c33_-9: garage rows and small houses on the west, the Student Park on the
east and south. Worn paths through the park with benches and a picnic table, a
gravel lane between the garage rows, and one fenced house garden with a clothes
line - the only private plot in this block."""
import math

from shapely.geometry import LineString, Point, Polygon

from ks import D, ground, rng, surfaces
from ks import roads as R

TINT = {"gravel": "#a4977f", "paving": "#b6afa2", "paving_slab": "#b6afa2",
        "soil": "#9b8a72", "grass": "#7d8a55"}

DZ = {"carriageway": 0.0, "parking": 0.0, "markings": 0.015, "tram_bed": 0.0,
      "pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
      "gravel": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
      "bare": 0.0, "industrial": 0.0, "water": -0.6}
ORDER = ["building", "carriageway", "tram_bed", "water", "steps", "cycleway", "pavement",
         "path_paved", "gravel", "parking", "pitch", "playground", "flowerbed",
         "wood", "grass", "bare", "industrial", "yard"]

PARK_WALK = [(4810, -3345), (4840, -3310), (4870, -3280), (4900, -3255),
             (4930, -3235), (4960, -3215)]
PARK_BRANCH = [(4840, -3310), (4820, -3330), (4810, -3350), (4812, -3370)]
GARAGE_LANE = [(4832, -3330), (4834, -3310), (4836, -3290), (4835, -3270), (4838, -3250)]
GARDEN = "w1365682525"


def _site(cell):
    S = surfaces(cell)

    def cls(x, y):
        p = Point(x, y)
        for k in ORDER:
            g = S.get(k)
            if g is not None and g.contains(p):
                return k
        return "yard"

    def z(x, y):
        return ground(x, y) + DZ.get(cls(x, y), 0.06)

    return S, cls, z


def _drape(m, S, strip, mat, dz, step=2.0):
    for k, g in S.items():
        if g is None or k in ("building", "water"):
            continue
        for poly in getattr(strip.intersection(g), "geoms", [strip.intersection(g)]):
            if poly.geom_type == "Polygon" and poly.area > 0.4:
                m.drape(mat, poly, DZ.get(k, 0.06) + dz, step, color=TINT.get(mat))


def _spots(cell):
    S, cls, z = _site(cell)
    r = rng(cell, "spots")
    out = []
    ln = LineString(PARK_WALK)
    for i in range(4):
        s = ln.length * (0.15 + 0.7 * i / 3)
        a = ln.interpolate(min(s + 12, ln.length)); b = ln.interpolate(max(s - 12, 0))
        ang = math.degrees(math.atan2(a.y - b.y, a.x - b.x))
        p = ln.interpolate(s)
        if cls(p.x, p.y) in ("wood", "grass", "yard"):
            out.append(("furniture/bench", p.x, p.y, ang + 180 + r.uniform(-6, 6), r.uniform(0.92, 1.05)))
    for i, s in enumerate((0.1, 0.55, 0.9)):
        p = ln.interpolate(ln.length * s)
        off = 1.4 * (1 if i % 2 else -1)
        out.append(("furniture/bin_steel", p.x - off * .4, p.y + off, r.uniform(0, 360), 1.0))
    out.append(("furniture/picnic_table", 4872.0, -3282.0, 35.0, 1.0))
    out.append(("furniture/bin_steel", 4876.0, -3279.0, 120.0, 1.0))
    return [(n, x, y, z(x, y), rot, sc) for n, x, y, rot, sc in out if not R.in_lane(x, y)]


def _garden_fence(m, cell):
    """Low wire fence on wooden posts around the one house garden, + two posts
    and a line for washing inside it."""
    b = D.by_id[GARDEN]
    ring = Polygon(b["ring"])
    if not ring.is_valid:
        ring = ring.buffer(0)
    poly = ring.buffer(1.8, join_style=2)
    ext = list(poly.exterior.coords)
    ln = LineString(ext)
    step = 2.5
    n = int(ln.length // step)
    posts = [ln.interpolate(ln.length * i / n) for i in range(n)]
    zb = ground(poly.representative_point().x, poly.representative_point().y) + 0.06
    for p in posts:
        m.box("wood", (p.x, p.y, zb + .55), (.09, .09, 1.1), color="#8b765e")
    for a, b2 in zip(posts, posts[1:]):
        ang = math.degrees(math.atan2(b2.y - a.y, b2.x - a.x))
        L = math.hypot(b2.x - a.x, b2.y - a.y)
        for h in (.55, .95):
            m.box("metal_dark", ((a.x + b2.x) / 2, (a.y + b2.y) / 2, zb + h), (L, .05, .05), rot=ang, color="#6a6f74")
    # clothes line in the narrow yard strip just south of the house, inside the fence
    for x in (4879.7, 4883.4):
        m.box("wood", (x, -3281.35, zb + .8), (.1, .1, 1.6), color="#7a6a4a")
    m.tube("pvc", [(4879.7, -3281.35, zb + 1.5), (4883.4, -3281.35, zb + 1.5)], .01, 4, color="#8d8d85")


def build(cell, m, lod):
    if lod > 1:
        return
    S, cls, z = _site(cell)
    _drape(m, S, LineString(PARK_WALK).buffer(.9, cap_style=2), "gravel", .025)
    _drape(m, S, LineString(PARK_BRANCH).buffer(.7, cap_style=2), "gravel", .03)
    # the lane between the garage rows crosses unmapped ground, so drape it
    # straight onto the terrain instead of intersecting surface classes
    # 0.14 so it stays above the worn-grass patches areas.py drags at +0.115
    m.drape("gravel", LineString(GARAGE_LANE).buffer(1.1, cap_style=2), 0.14, 2.0,
            color=TINT["gravel"])
    _garden_fence(m, cell)


def place(cell):
    for n, x, y, z, rot, sc in _spots(cell):
        yield n, x, y, z, rot, sc