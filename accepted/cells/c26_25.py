"""c26_25: the heart of the locomotive depot - long warehouse and repair sheds along
Опорска река and Индустриална, the Месцето fast-food row, the bus stop "Локомотивно депо",
the recycling centre in the north-east corner, rail switches everywhere.
Cell details: worn dirt paths linking stop -> shops -> recycling centre, oil stains at the
repair doors, sleepers and scrapped rail by the gate, furniture at the three meeting points.
Standalone on purpose: no imports from other gen/cells files."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, cell_box

PATH_W = .7           # worn track, half-width
SLEEPER = (2.5, .26, .14)

def _clip(g, bx):
    q = g.intersection(bx)
    return q if not q.is_empty else None

def _worn(m, pts, rr, dz=.03):
    parts = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        n = max(2, int(math.dist(a, b) / 3))
        wob = [(a[0] + (b[0] - a[0]) * f + rr.uniform(-.3, .3),
                a[1] + (b[1] - a[1]) * f + rr.uniform(-.3, .3)) for f in
               [j / n for j in range(n + 1)]]
        parts.append(LineString(wob).buffer(PATH_W * rr.uniform(.7, 1.25), resolution=4))
    g = shapely.union_all(parts)
    if m: m.drape("gravel", g, .07, 2.0, "#ccc9c0")

def _sleepers(m, x, y, rot, rr):
    z = ground(x, y); L, W, H = SLEEPER
    for i in range(rr.randrange(3, 7)):
        m.box("wood", (x + rr.uniform(-.06, .06), y + rr.uniform(-.06, .06), z + H / 2 + i * H),
              (L, W, H), rot + rr.uniform(-3, 3), "#6e6152")

def _rail_bundle(m, x, y, rot, rr):
    z = ground(x, y)
    for i in range(4):
        ox, oy = (i % 2) * .12 - .06, (i // 2) * .10 - .05
        m.box("rail", (x + ox, y + oy, z + .07), (6.0, .07, .14), rot, "#7a6a58")

def build(cell, m, lod):
    bx = cell_box(cell)
    rr = rng(cell, "detail")
    if lod > 1: return
    # trodden paths: bus stop <-> Месцето row <-> shop row, and out to the recycling centre
    _worn(m, [(3574, 3453), (3573, 3470), (3573, 3488), (3574, 3496)], rr)
    _worn(m, [(3575, 3497), (3578, 3482), (3581, 3470), (3583, 3463)], rr)
    _worn(m, [(3572, 3522), (3566, 3545), (3559, 3565), (3557, 3571)], rr)
    if lod == 0:
        _worn(m, [(3557, 3571), (3551, 3580), (3546, 3590)], rr)
        # oil stains at the repair-shop and warehouse doors
        for x, y in ((3573, 3500), (3583, 3512), (3541, 3557), (3549, 3548), (3560, 3528), (3585, 3466)):
            g = _clip(Point(x, y).buffer(rr.uniform(.6, 1.5), resolution=6), bx)
            if g: m.drape("asphalt_old", g, .035, 2.0, "#4f4b44")
        # sleepers and scrapped rail by the depot lift gate
        _sleepers(m, 3479.5, 3536.0, 55, rr)
        _rail_bundle(m, 3481.5, 3518.0, 55, rr)

def place(cell):
    z = lambda x, y: float(ground(x, y)) + .02
    # bus stop "Локомотивно депо - София": bench, bin, a bag by the sign
    yield "furniture/bench", 3572.9, 3452.6, z(3572.9, 3452.6), 300, 1.0
    yield "furniture/bin_steel", 3575.3, 3452.0, z(3575.3, 3452.0), 0, 1.0
    yield "furniture/trashbag", 3573.5, 3450.3, z(3573.5, 3450.3), 0, .9
    # Месцето terrace along the repair row frontage
    yield "furniture/bench", 3582.0, 3497.0, z(3582.0, 3497.0), 321, 1.0
    yield "furniture/picnic_table", 3585.0, 3501.0, z(3585.0, 3501.0), 321, 1.0
    yield "furniture/bench", 3588.0, 3505.0, z(3588.0, 3505.0), 321, .95
    yield "furniture/bin_steel", 3590.5, 3508.0, z(3590.5, 3508.0), 0, 1.0
    # recycling centre: the bell row, two containers, bags
    yield "furniture/bell_blue", 3554.6, 3574.4, z(3554.6, 3574.4), 215, 1.0
    yield "furniture/bell_green", 3556.0, 3575.4, z(3556.0, 3575.4), 215, 1.0
    yield "furniture/bell_yellow", 3557.4, 3576.4, z(3557.4, 3576.4), 215, 1.0
    yield "furniture/container", 3559.4, 3574.6, z(3559.4, 3574.6), 215, 1.0
    yield "furniture/container_green", 3554.9, 3571.4, z(3554.9, 3571.4), 215, 1.0
    yield "furniture/trashbag", 3553.6, 3573.2, z(3553.6, 3573.2), 0, 1.0
    yield "furniture/trashbag", 3560.4, 3572.6, z(3560.4, 3572.6), 0, .85