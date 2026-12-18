"""c38_18 - Юндола / Велчо Атанасов / Кадин връх houses and the modern blocks along
Боян Магесник, with the rail cut in the north.

build(): worn soil paths from the house doors to the street, clotheslines in the
back yards, a gravel landing and worn stubs around the steps at (5932, 2078) that
join the two levels of the street.
place(): benches, a bin and a park lamp by the steps and on the grass triangle
between Кадин връх and Боян Магесник, plus a few shrubs.

Standalone: no imports from other gen/cells files.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

_CLS = ("building", "cut", "carriageway", "tram_bed", "pavement", "path_paved",
        "path_unpaved", "steps", "grass", "yard", "wood", "industrial", "bare")
SOIL_TINT = "#a6b9cb"
GRAVEL_TINT = "#d5d3cd"
WOOD_COL = "#7d6a52"
FABRICS = ("#c6bfb2", "#a8b0b8", "#b0867d", "#93a089", "#bbae9a")


def cls_at(sf, x, y):
    pt = Point(x, y)
    for k in _CLS:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def roads_of(cell):
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in ("rail_rail",):
            continue
        pts = r.get("pts") or []
        if len(pts) > 1:
            out.append((LineString([p[:2] for p in pts]), r))
    return out


def front(b, roads):
    c = b.poly().centroid
    bd, bq, br = 1e18, None, None
    for l, r in roads:
        q = nearest_points(c, l)[1]
        d = c.distance(q)
        if d < bd:
            bd, bq, br = d, q, r
    ring = LineString(list(b.ring) + [b.ring[0]])
    dp = nearest_points(bq, ring)[1]
    return dp, bq, br


def in_cell(cell, x, y, margin=1.0):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return x0 + margin <= x <= x1 - margin and y0 + margin <= y <= y1 - margin


def door_paths(m, cell, sf, roads, houses, r):
    others = [o.poly() for o in D.in_cell("buildings", cell)]
    for b in houses:
        dp, rp, rd = front(b, roads)
        vx, vy = rp.x - dp.x, rp.y - dp.y
        L = math.hypot(vx, vy)
        if L < 4.0:
            continue
        ux, uy = vx / L, vy / L
        ln = L - rd["width"] / 2 - .7
        if ln < 2.5:
            continue
        mid = Point(dp.x + ux * ln / 2, dp.y + uy * ln / 2)
        end = Point(dp.x + ux * ln, dp.y + uy * ln)
        if any(o.contains(mid) or o.contains(end) for o in others if o is not b.poly()):
            continue
        if cls_at(sf, mid.x, mid.y) in ("carriageway", "building", "cut"):
            continue
        w = 1.2 + .4 * r.random()
        soil = r.random() < .6
        m.ribbon("soil" if soil else "gravel",
                 [(dp.x, dp.y), (end.x, end.y)], w,
                 z=lambda xs, ys: ground(xs, ys) + .09,
                 color=SOIL_TINT if soil else GRAVEL_TINT)


def clothesline(m, sf, cell, others, b, roads, r):
    dp, rp, rd = front(b, roads)
    ring = LineString(list(b.ring) + [b.ring[0]])
    pts = list(ring.coords)[:-1]
    bp = max(pts, key=lambda p: math.dist(p, (dp.x, dp.y)))
    vx, vy = bp[0] - dp.x, bp[1] - dp.y
    L = math.hypot(vx, vy)
    if L < 6:
        return
    ux, uy = vx / L, vy / L
    cx, cy = bp[0] + ux * 2.6, bp[1] + uy * 2.6
    half = 3.0 + 1.5 * r.random()
    px, py = -uy, ux
    p1 = (cx + px * half, cy + py * half)
    p2 = (cx - px * half, cy - py * half)
    zc = ground(cx, cy)
    for (x, y) in (p1, p2, (cx, cy)):
        if not in_cell(cell, x, y):
            return
        if cls_at(sf, x, y) not in ("yard", "grass"):
            return
        if R.in_lane(x, y, .4):
            return
        if any(o.buffer(-.3).covers(Point(x, y)) for o in others):
            return
    h = 2.0
    for (x, y) in (p1, p2):
        m.box("wood", (x, y, ground(x, y) + h / 2), (.09, .09, h), rot=math.degrees(math.atan2(py, px)), color=WOOD_COL)
    sag = .12
    wire = [(p1[0], p1[1], zc + h - .08), (cx, cy, zc + h - .08 - sag), (p2[0], p2[1], zc + h - .08)]
    m.tube("metal_dark", wire, .018, sides=5, caps=False)
    n = r.choice((1, 2, 2, 3))
    for t in sorted(r.sample([.2, .35, .5, .65, .8], n)):
        wd = .7 + .4 * r.random()
        hh = .9 + .4 * r.random()
        if t < .5:
            a, bb, u = wire[0], wire[1], t * 2
        else:
            a, bb, u = wire[1], wire[2], (t - .5) * 2
        wx = a[0] + (bb[0] - a[0]) * u
        wy = a[1] + (bb[1] - a[1]) * u
        wz = a[2] + (bb[2] - a[2]) * u
        col = r.choice(FABRICS)
        q = [(wx - px * wd / 2, wy - py * wd / 2, wz), (wx + px * wd / 2, wy + py * wd / 2, wz),
             (wx + px * wd / 2, wy + py * wd / 2, wz - hh), (wx - px * wd / 2, wy - py * wd / 2, wz - hh)]
        m.quad("fabric", q[0], q[1], q[2], q[3], color=col)
        m.quad("fabric", q[3], q[2], q[1], q[0], color=col)


def steps_area(m, sf, r):
    """Gravel landing at the foot of the steps at (5932.5, 2075) and worn stubs
    towards the grass and the pavement landing."""
    cx, cy = 5932.4, 2074.6
    # gravel oval under and around the foot of the flight
    a = [Point(cx + 2.6 * math.cos(t), cy + 1.9 * math.sin(t)) for t in [i * math.pi / 6 for i in range(12)]]
    m.polygon("gravel", [(p.x, p.y) for p in a], z=lambda xs, ys: ground(xs, ys) + .05, color=GRAVEL_TINT)
    # worn stubs: west into the grass, east under the block gap
    for (ex, ey) in ((5926.0, 2072.0), (5936.5, 2073.5)):
        if cls_at(sf, ex, ey) in ("grass", "yard", "wood") and not R.in_lane(ex, ey, .6):
            mx, my = (cx + ex) / 2, (cy + ey) / 2
            if cls_at(sf, mx, my) in ("carriageway", "building", "cut"):
                continue
            m.ribbon("soil", [(cx, cy), (ex, ey)], 1.1,
                     z=lambda xs, ys: ground(xs, ys) + .09, color=SOIL_TINT)


def build(cell, m, lod):
    sf = surfaces(cell)
    roads = roads_of(cell)
    r = rng(cell, "detail")
    houses = [b for b in D.in_cell("buildings", cell)
              if (b.get("levels") or 1) <= 2 and (b.get("levels") or 0) >= 1]
    houses.sort(key=lambda b: b.id)
    others = [o.poly() for o in D.in_cell("buildings", cell)]
    door_paths(m, cell, sf, roads, houses, rng(cell, "paths"))
    steps_area(m, sf, r)
    if lod == 0:
        n = 0
        for b in houses:
            if n >= 6:
                break
            if r.random() < .4:
                continue
            before = m.tris
            clothesline(m, sf, cell, others, b, roads, rng(b.id, "line"))
            if m.tris > before:
                n += 1


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "place")
    # benches by the steps and on the grass triangle
    for (x, y, rot, name) in ((5930.2, 2078.5, 0.0, "furniture/bench_iron"),
                              (5910.0, 2070.0, 250.0, "furniture/bench"),
                              (5920.5, 2065.0, 200.0, "furniture/bench")):
        if cls_at(sf, x, y) in ("grass", "yard", "wood") and not R.in_lane(x, y, .8):
            yield name, x, y, ground(x, y) + .06, rot, 1.0
    # bins near the steps and the grass
    for (x, y) in ((5929.0, 2080.5), (5914.5, 2068.0)):
        if cls_at(sf, x, y) in ("grass", "yard", "pavement") and not R.in_lane(x, y, .8):
            yield "furniture/bin_steel", x, y, ground(x, y) + (.13 if cls_at(sf, x, y) == "pavement" else .06), r.uniform(0, 360), 1.0
    # a park lamp by the steps
    lx, ly = 5928.0, 2082.0
    if cls_at(sf, lx, ly) in ("wood", "grass", "yard") and not R.in_lane(lx, ly, .8):
        yield "lights/lamp_park", lx, ly, ground(lx, ly) + .06, 30.0, 1.0
    # shrubs edging the grass triangle
    for (x, y) in ((5905.0, 2058.0), (5908.5, 2056.0), (5925.0, 2060.0), (5927.5, 2062.5),
                   (5917.0, 2082.0), (5912.0, 2079.5)):
        if cls_at(sf, x, y) in ("grass", "yard") and not R.in_lane(x, y, .8) and r.random() < .75:
            yield "trees/shrub", x, y, ground(x, y) + .06, r.uniform(0, 360), .8 + .3 * r.random()