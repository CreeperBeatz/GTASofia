"""c46_22 — the old village core of Krasno Selo (улици Поп Груйо, Вакарел, Дунавски лебед).
Small 1930-70 houses with big gardens, rows of garage cooperatives, a common green by the
school. What the generic modules leave empty: worn dirt paths over the common, clothes
lines and firewood in the yards, tyre dumps, and a few benches and bins on the green.
Garden fences and hedges belong to gen/ground/barriers._gardens and are not repeated here.
"""
import math
import shapely
from shapely.geometry import Polygon, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c46_22"

CLOTH = ["#d8d4c8", "#b8c4cc", "#c9b0a4", "#9db28c", "#c9c2b0", "#b0574e"]  # sheets on the line, sun-faded
TYRE = "#2b2d2c"


def _uni(cell, keys):
    sf = surfaces(cell)
    gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(gs) if gs else shapely.Polygon()


def _yards(cell):
    sf = surfaces(cell)
    g = sf.get("yard")
    if g is None or g.is_empty:
        return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def build(cell, m, lod):
    if lod > 0:
        return                                                        # far away: the buildings carry it
    bx = cell_box(cell)
    yards = [g for g in _yards(cell) if g.area > 60]
    grass = _uni(cell, ("grass", "yard"))
    hard = _uni(cell, ("carriageway", "pavement", "path_paved", "path_unpaved"))
    bld = _uni(cell, ("building",))
    shapely.prepare(hard); shapely.prepare(bld); shapely.prepare(grass)

    def free(x, y, rad=.3, hbuf=.25):
        """True where a small object stands: out of the traffic ways and out of the buildings."""
        p = Point(x, y)
        if hard.buffer(rad).contains(p) or bld.buffer(hbuf).contains(p):
            return False
        return bx.buffer(-1.0).contains(p.buffer(rad * .5))

    # ---- worn dirt paths over the common green: the feet have made these, not the planners
    PATHS = [
        [(7417, 2866), (7413, 2900), (7418, 2935), (7411, 2962), (7415, 2988)],
        [(7452, 2867), (7447, 2902), (7455, 2942), (7448, 2988)],
        [(7401, 2917), (7428, 2921), (7456, 2914), (7487, 2919)],
        [(7478, 2868), (7482, 2900), (7476, 2936), (7481, 2970)],
    ]
    for k, pts in enumerate(PATHS):
        r = rng(CELL, "path", k)
        q, runs_ = [], []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 1.2))
            for i in range(n):
                t = i / n
                x = x0 + (x1 - x0) * t + r.uniform(-.7, .7)
                y = y0 + (y1 - y0) * t + r.uniform(-.7, .7)
                if grass.contains(Point(x, y)):
                    q.append((x, y))
                elif len(q) > 3:                       # a road or a yard cut the walk: stop the ribbon here
                    runs_.append(q); q = []
        if len(q) > 3:
            runs_.append(q)
        for q in runs_:
            m.ribbon("soil", q, 1.15, lambda xs, ys: ground(xs, ys) + .035, color="#a9c1d5")

    # ---- yard life: clothes lines, firewood, tyre dumps (only in yards with a house to hang out for)
    hp = [Polygon(b["ring"]) for b in D.buildings if b["cell"] == CELL]
    for k, g in enumerate(yards):
        r = rng(CELL, "yard", k)
        if g.area < 110 or r.random() < .35:
            continue
        c = g.representative_point()
        if min(h.distance(c) for h in hp) > 30:
            continue                                    # the open common gets paths, not washing lines
        mbr = g.minimum_rotated_rectangle
        co = list(mbr.exterior.coords)[:-1]
        e = [math.dist(co[i], co[(i + 1) % 4]) for i in range(4)]
        ang = math.atan2(co[1][1] - co[0][1], co[1][0] - co[0][0]) if e[0] >= e[1] else math.atan2(co[2][1] - co[1][1], co[2][0] - co[1][0])
        L = min(6.5, max(e[0], e[1]) * .62)
        ox, oy = c.x + r.uniform(-2, 2), c.y + r.uniform(-2, 2)
        ux, uy = math.cos(ang), math.sin(ang)
        a = (ox - ux * L / 2, oy - uy * L / 2); b = (ox + ux * L / 2, oy + uy * L / 2)
        if not (free(*a) and free(*b)):
            continue
        za, zb = ground(*a), ground(*b)
        for (x, y), z in ((a, za), (b, zb)):                            # two props, sunk a little
            m.box("wood", (x, y, z + 1.0), (.09, .09, 2.3), math.degrees(ang), "#7a6a52")
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        m.tube("metal_dark", [(a[0], a[1], za + 2.08), (mid[0], mid[1], ground(*mid) + 1.94), (b[0], b[1], zb + 2.08)], .012, 3)
        for j in range(r.randint(2, 4)):                                # sheets on the line
            t = .18 + .64 * (j + r.random() * .5) / 4
            x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
            z = za + (zb - za) * t + 2.02 - .14 * math.sin(math.pi * t)     # just under the wire
            w = r.uniform(.5, .95); h = r.uniform(.7, 1.25)
            m.quad("fabric", (x - ux * w / 2, y - uy * w / 2, z), (x + ux * w / 2, y + uy * w / 2, z),
                   (x + ux * w / 2 + r.uniform(-.08, .08), y + uy * w / 2, z - h), (x - ux * w / 2 + r.uniform(-.08, .08), y - uy * w / 2, z - h),
                   color=r.choice(CLOTH))
        if r.random() < .6:                                             # firewood stack by the line
            x = ox + r.uniform(-3, 3); y = oy + r.uniform(-3, 3)
            if free(x, y, .8):
                z = ground(x, y)
                m.box("wood", (x, y, z + .21), (1.15, .72, .42), math.degrees(ang) + r.uniform(-.2, .2), "#6b5236")
                if r.random() < .5:
                    m.box("wood", (x, y, z + .5), (.9, .6, .16), math.degrees(ang) + r.uniform(-.3, .3), "#7d6244")
        if r.random() < .45:                                            # a tyre dump beside the line
            t = r.uniform(-.15, 1.15); w = r.uniform(1.5, 3.0)
            for s in (w, -w):
                x = a[0] + (b[0] - a[0]) * t - uy * s; y = a[1] + (b[1] - a[1]) * t + ux * s
                if free(x, y, .6):
                    z = ground(x, y)
                    for j in range(r.randint(2, 4)):
                        m.revolve("rubber", [(.30, 0), (.34, .05), (.34, .17), (.30, .22)], (x + r.uniform(-.05, .05), y + r.uniform(-.05, .05), z + j * .2), 9, color=TYRE)
                    break

    # Garden fences and hedges are NOT repeated here: gen/ground/barriers._gardens already
    # lays hedge / wall / bar / picket runs along the pavement-side yard edges with gates,
    # and a second fence 0.5 m behind it reads as a mistake. What this cell adds is the life
    # inside the yards and on the common that no shared module invents.


def place(cell):
    """Benches, bins and garden trees on the common green and in the yards."""
    r = rng(CELL, "place")
    grass = _uni(cell, ("grass", "yard"))
    bld = _uni(cell, ("building",))
    hard = _uni(cell, ("carriageway", "pavement", "path_paved", "path_unpaved"))
    shapely.prepare(bld); shapely.prepare(hard)
    # benches and bins beside the worn paths on the common
    for (x, y, rot) in ((7420.5, 2886, 180), (7414.5, 2930, 0), (7419, 2966, 270),
                        (7450.5, 2896, 180), (7456, 2948, 0), (7483.5, 2912, 90)):
        if grass.contains(Point(x, y)) and not hard.buffer(.4).contains(Point(x, y)):
            yield "furniture/bench_iron", x, y, ground(x, y) + .06, rot + r.uniform(-6, 6), 1.0
    for (x, y) in ((7419, 2884), (7417.5, 2934), (7452.5, 2900), (7450, 2985), (7413, 2985)):
        if grass.contains(Point(x, y)):
            yield "furniture/bin_steel", x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0
    # two picnic tables by the big trees at the school side
    for (x, y, rot) in ((7408, 2946, 20), (7409, 2906, 100)):
        if grass.contains(Point(x, y)):
            yield "furniture/picnic_table", x, y, ground(x, y) + .06, rot, 1.0
    # fruit trees in the garden yards
    sf = surfaces(cell)
    g = sf.get("yard")
    ys = [q for q in (list(g.geoms) if g and g.geom_type.startswith("Multi") else [g] if g is not None else []) if q.area > 130]
    n = 0
    for q in ys:
        if n >= 9:
            break
        rr = rng(CELL, "fruit", round(q.centroid.x), round(q.centroid.y))
        if rr.random() < .45:
            continue
        c = q.representative_point()
        if bld.buffer(2.6).contains(c) or hard.buffer(.5).contains(c) or R.in_lane(c.x, c.y):
            continue
        yield "trees/fruit", c.x, c.y, ground(c.x, c.y), rr.uniform(0, 360), rr.uniform(.85, 1.1)
        n += 1