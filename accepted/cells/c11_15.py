"""Cell c11_15 (Бизнес център Сердика, three kindergartens by Гюешево, the OMV forecourt
side, the basketball pitch): worn slab walk from the customers' parking to the office
doors, a playground in the kindergarten yard, concrete aprons at the car wash and the
old sheds, and benches by the pitch. Cars, lamps and trees are placed by their own
modules; this file only adds what OSM does not map."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13
YARD_Z = 0.06        # playground surface over the yard grass

# worn slab walk: parking А.1 -> between the sheds -> the office entrance
# (the last stretch ends under the lobby canopy; the third walk was deleted --
#  it lay entirely inside the business centre's footprint)
WALK = [
    ([(452.0, 1489.0), (462.0, 1496.0), (472.0, 1503.0), (478.0, 1507.0)], 2.4, "#c8c4ba"),
    ([(433.0, 1457.0), (442.0, 1460.0), (452.0, 1467.0)], 2.0, "#c6c2b8"),
]

# concrete aprons: car wash entrance, the old Сграда 4, the parking pad by the car wash
APRONS = [
    ((549.0, 1500.0), (556.0, 1489.0)),    # car wash, west side
    ((543.0, 1446.5), (551.0, 1451.0)),    # Сграда 4 south side
    ((556.0, 1478.0), (566.0, 1476.0)),    # parking pad south of the car wash
]

PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


def _ribbon(m, pts, w, tint, dz, step, r, patches):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape("paving_slab", g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 16))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.8, 1.8)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape("paving_slab", poly, dz + 0.02, 2, r.choice(PATCH_DARK + PATCH_LIGHT))


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "biz")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, tint in WALK:
        _ribbon(m, pts, w, tint, PAVE_Z, step, r, fine)
    if fine:
        for (x0, y0), (x1, y1) in APRONS:
            g = LineString([(x0, y0), (x1, y1)]).buffer(2.2, cap_style=1, join_style=1)
            m.drape("concrete", g, PAVE_Z, 8, "#a9a59d")
            for _ in range(2):
                line = LineString([(x0, y0), (x1, y1)])
                p = line.interpolate(r.random() * line.length)
                s = r.uniform(0.3, 0.8)
                m.drape("concrete", shapely.box(p.x - s, p.y - s * 0.7, p.x + s, p.y + s * 0.7),
                        PAVE_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, dz in (
        # kindergarten yard (ДЦЛМУ „Света Марина"): the open wedge south-west of the
        # annex chain, inside the mapped school yard w552091054
        ("furniture/swing", 394.0, 1551.0, 200, YARD_Z),
        ("furniture/slide", 398.0, 1554.0, 210, YARD_Z),
        ("furniture/climbing_frame", 402.0, 1557.0, 195, YARD_Z),
        ("furniture/seesaw", 404.5, 1554.0, 160, YARD_Z),
        ("furniture/bench", 411.0, 1564.0, 25, PAVE_Z),          # yard bench by the annex
        # basketball pitch edges (the pitch itself ends in the next cell)
        ("furniture/bench_iron", 489.0, 1596.0, 118, YARD_Z),
        ("furniture/bin_steel", 492.0, 1593.0, 0, YARD_Z),
        # business centre: bins and racks where the walks meet the parking
        ("furniture/bin_steel", 455.0, 1491.0, 0, PAVE_Z),
        ("furniture/bin_steel", 476.0, 1505.0, 0, PAVE_Z),
        ("furniture/bike_rack", 458.0, 1494.0, 40, PAVE_Z),
        ("furniture/bollard", 434.5, 1455.8, 0, PAVE_Z),
        ("furniture/bollard", 438.0, 1461.5, 0, PAVE_Z),
        # car wash and the cafe corner
        ("furniture/bin_steel", 552.0, 1498.0, 0, PAVE_Z),
        ("furniture/picnic_table", 574.0, 1494.0, 115, YARD_Z),
        ("furniture/bench_iron", 562.0, 1481.0, 300, YARD_Z),
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()