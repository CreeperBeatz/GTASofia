"""Cell c28_26: the south-east corner of Централни софийски гробища.
Worn gravel footpaths between the tram stop, the inner gate and the memorial
ossuary, stone / metal gate posts at the mapped gates, an info board and a
bench by the memorial ossuary.  Nothing in a traffic lane or inside a building."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

UNPAVE_Z = 0.02       # worn gravel on grass, like an unpaved path
GATE_H = 1.25         # stone gate post height
POST_H = 1.8          # metal gate posts

# worn gravel ribbons inside the cemetery (polyline, width)
PATHS = [
    # from the pavement by the tram stop to the inner gate
    ([(3946, 3746), (3936, 3740), (3928, 3737)], 2.0),
    # inner gate along the memorial ossuary to the south, towards the chapel
    ([(3896, 3696), (3885, 3702), (3870, 3706), (3856, 3709)], 2.0),
]

DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")

# mapped gates: (post points, kind)
GATES = [
    # main gate by the tram: posts just off the carriageway, gate opens between them
    ([(3971.0, 3791.5), (3973.9, 3796.2)], "stone"),
    ([(3997.8, 3720.4), (3997.8, 3721.6)], "metal"),   # east metal gate
]


def _ribbon(m, pts, w, r, fine, patches):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape("gravel", g, UNPAVE_Z, 2, "#c3b9a3")
    if not patches:
        return
    n = max(2, int(line.length / 12))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.8, 1.8)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        col = r.choice(DIRT_DARK + DIRT_LIGHT)
        m.drape("gravel", poly, UNPAVE_Z + 0.02, 2, col)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "cemetery")
    fine = lod == 0
    for pts, w in PATHS:
        _ribbon(m, pts, w, r, fine, fine)
    if not fine:
        return
    for pts, kind in GATES:
        if kind == "stone":
            for (x, y) in pts:
                gz = ground(x, y)
                m.box("stone", (x, y, gz + GATE_H / 2), (.42, .42, GATE_H), 0, "#c9c2b0")
                m.box("stone", (x, y, gz + GATE_H + .06), (.54, .54, .12), 0, "#b5ae9c")
        else:
            for (x, y) in pts:
                gz = ground(x, y)
                m.tube("metal_dark", [(x, y, gz - .05), (x, y, gz + POST_H)], .06, 6, "#5d6360")
            # one open leaf, swung inside the cemetery
            (x0, y0), (x1, y1) = pts
            gx, gy = ground(x0, y0), ground(x1, y1)
            tip = (x0 - 1.55, y0 + 0.55, gx + POST_H - .15)
            m.tube("metal_dark", [(x0, y0, gx + POST_H - .15), tip], .03, 4, "#5d6360")
            m.tube("metal_dark", [(x0, y0, gx + .5), (tip[0], tip[1], tip[2] - .35)], .03, 4, "#5d6360")
            for i in range(1, 6):
                t = i / 6
                mx, my = x0 + (tip[0] - x0) * t, y0 + (tip[1] - y0) * t
                mz0, mz1 = gx + .5 - .35 * t, gx + POST_H - .15 - .15 * t
                m.tube("metal_dark", [(mx, my, mz0), (mx, my, mz1)], .02, 4, "#5d6360")
def place(cell):
    r = rng(cell, "place26")
    for n, x, y, rot in (
        ("furniture/info_board", 3926.0, 3743.0, 214),  # memorial ossuary front
        ("furniture/bench_iron", 3929.5, 3746.5, 214),  # memorial ossuary front
        ("furniture/bin_steel", 3932.0, 3743.5, 0),
        ("furniture/bin_steel", 3944.5, 3639.5, 0),     # recycling centre, by the carport
        ("furniture/bench_iron", 3962.0, 3772.0, 300),  # tram stop side, under the trees
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()