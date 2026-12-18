"""c39_17 - villa street district (Борисова / Блага Димитрова / Иларион Драгостинов area).

1-3 floor houses from the 1930s-2000s with front gardens and back yards, plus a few
5-8 floor brick/panel blocks and one construction site on the east side.

build(): worn soil/gravel paths from the house doors to the street, clotheslines in
the back yards, the construction-site hoarding with a gate, a site container and
gravel/soil heaps, and a footpath into the wood at the north edge.
place(): a few shrubs in the front gardens, a postbox, wood-edge benches and a park lamp.

Standalone: no imports from other gen/cells files.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ helpers
_CLS = ("building", "cut", "carriageway", "tram_bed", "pavement", "path_paved",
        "path_unpaved", "steps", "grass", "yard", "wood", "industrial", "bare")
SOIL_TINT = "#a6b9cb"          # cool tint: kills the rust of the soil texture (see terrain.py)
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
    """Nearest road to the building centre, the road point, and the ring point (door) closest to it."""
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


# ------------------------------------------------------------------ worn door paths
def door_paths(m, cell, sf, roads, houses, r):
    """A worn strip of soil or gravel from each house door to the street edge."""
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
        mid = Point(dp.x + ux * ln / 2, dp.y + uy / 2 * ln)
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


# ------------------------------------------------------------------ clotheslines
def clothesline(m, sf, cell, others, b, roads, r):
    """Two wooden posts and a sagging wire with a bit of laundry, in the back yard."""
    dp, rp, rd = front(b, roads)
    ring = LineString(list(b.ring) + [b.ring[0]])
    pts = list(ring.coords)[:-1]
    bp = max(pts, key=lambda p: math.dist(p, (dp.x, dp.y)))
    vx, vy = bp[0] - dp.x, bp[1] - dp.y
    L = math.hypot(vx, vy)
    if L < 6:
        return
    ux, uy = vx / L, vy / L                    # door -> back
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
    # laundry hanging on the wire, spread along it
    n = r.choice((1, 2, 2, 3))
    for t in sorted(r.sample([.2, .35, .5, .65, .8], n)):
        wd = .7 + .4 * r.random()
        hh = .9 + .4 * r.random()
        # point on the two-segment wire at fraction t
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


# ------------------------------------------------------------------ construction site
SITE_PANELS = ("#82887f", "#8b9188", "#797f78")


def site_fence(m, sf, roads, r):
    """Sheet-metal hoarding around the bare construction plot, with a gate gap
    towards the nearest street."""
    bare = sf.get("bare")
    if bare is None:
        return
    ring = bare.buffer(-.4).exterior
    line = LineString(list(ring.coords))
    n = max(8, int(line.length // 2.6))
    step = line.length / n
    gate_s = None
    bd = 1e18
    for l, _ in roads:
        q = nearest_points(line, l)[1]
        d = line.distance(q)
        if d < bd:
            bd, gate_s = d, line.project(q)
    for i in range(n):
        s0, s1 = i * step, (i + 1) * step
        if gate_s is not None and abs((s0 + s1) / 2 - gate_s) < 3.4:
            continue                                    # the gate
        p, q = line.interpolate(s0), line.interpolate(s1)
        z0 = min(ground(p.x, p.y), ground(q.x, q.y)) + .02
        h = 1.8
        m.quad("metal", (p.x, p.y, z0), (q.x, q.y, z0), (q.x, q.y, z0 + h), (p.x, p.y, z0 + h),
               color=r.choice(SITE_PANELS))
    # posts every few panels
    for i in range(0, n, 4):
        p = line.interpolate(i * step)
        m.box("metal_dark", (p.x, p.y, ground(p.x, p.y) + .95), (.1, .1, 1.9), rot=0, color="#6f746d")


def site_objects(m, sf, roads, r):
    """A site container and gravel / soil heaps inside the plot."""
    bare = sf.get("bare")
    if bare is None:
        return
    inner = bare.buffer(-3.5)
    c = inner.centroid
    # container aligned with the long side of the plot
    mbr = bare.minimum_rotated_rectangle
    co = list(mbr.exterior.coords)
    best, ang = -1, 0.0
    for i in range(len(co) - 1):
        d = math.dist(co[i], co[i + 1])
        if d > best:
            best = d
            ang = math.degrees(math.atan2(co[i + 1][1] - co[i][1], co[i + 1][0] - co[i][0]))
    ox, oy = c.x, c.y
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ok = True
    for u, v in ((-3, -1.2), (3, -1.2), (3, 1.2), (-3, 1.2)):
        x, y = ox + u * ca - v * sa, oy + u * sa + v * ca
        if not inner.contains(Point(x, y)) or R.in_lane(x, y, .5):
            ok = False
    if ok:
        m.box("metal", (ox, oy, ground(ox, oy) + 1.3), (6.0, 2.4, 2.6), rot=ang, color="#6a737a")
    # heaps
    spots = []
    tries = 0
    while len(spots) < 3 and tries < 40:
        tries += 1
        x, y = r.uniform(*bare.bounds[0::2]), r.uniform(*bare.bounds[1::2])
        p = Point(x, y)
        if not inner.contains(p) or R.in_lane(x, y, 1.0):
            continue
        if any(math.dist((x, y), s) < 7 for s in spots):
            continue
        spots.append((x, y))
    for i, (x, y) in enumerate(spots):
        rad = 1.8 + .8 * r.random()
        hgt = .9 + .5 * r.random()
        prof = [(rad, 0), (rad * .62, hgt * .72), (rad * .18, hgt), (0, hgt + .05)]
        z = ground(x, y)
        if i % 2:
            m.revolve("soil", prof, (x, y, z), sides=10, color=SOIL_TINT, smooth=False)
        else:
            m.revolve("gravel", prof, (x, y, z), sides=10, color=GRAVEL_TINT, smooth=False)


# ------------------------------------------------------------------ wood footpath
def wood_path(m, sf, r):
    """A worn footpath from the steps at the north edge into the wood."""
    wood = sf.get("wood")
    if wood is None:
        return
    wp = [(6072.5, 1994.0), (6078.0, 1988.5), (6085.0, 1983.0), (6093.0, 1978.0), (6102.0, 1974.0)]
    pts = [(x, y) for x, y in wp if wood.contains(Point(x, y))]
    if len(pts) < 3:
        return
    # jitter the middle points a little so it is not a ruler
    rr = rng("c39_17", "woodpath")
    pts = [(x + rr.uniform(-.8, .8), y + rr.uniform(-.8, .8)) for x, y in pts]
    m.ribbon("soil", pts, 1.2, z=lambda xs, ys: ground(xs, ys) + .09, color=SOIL_TINT)


# ------------------------------------------------------------------ entry points
def build(cell, m, lod):
    sf = surfaces(cell)
    roads = roads_of(cell)
    r = rng(cell, "detail")
    houses = [b for b in D.in_cell("buildings", cell)
              if (b.get("levels") or 1) <= 3 and b.get("arch") != "utility"
              and not (sf.get("bare") and sf["bare"].buffer(2).covers(b.poly().centroid))]
    houses.sort(key=lambda b: b.id)
    others = [o.poly() for o in D.in_cell("buildings", cell)]
    door_paths(m, cell, sf, roads, houses, rng(cell, "paths"))
    site_fence(m, sf, roads, r)
    site_objects(m, sf, roads, rng(cell, "site"))
    wood_path(m, sf, r)
    if lod == 0:
        # clotheslines: houses with a yard or grass behind them
        n = 0
        for b in houses:
            if n >= 7:
                break
            if r.random() < .45:
                continue
            before = m.tris
            clothesline(m, sf, cell, others, b, roads, rng(b.id, "line"))
            if m.tris > before:
                n += 1


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "place")
    # shrubs in front gardens, away from the street furniture that D.points already places
    cands = [(6108.5, 1810.0), (6114.0, 1811.5), (6043.5, 1845.5), (6047.0, 1843.0),
             (6064.0, 1858.5), (6112.0, 1911.0), (6091.5, 1917.5), (6082.5, 1918.5),
             (6062.0, 1948.0), (6077.0, 1938.0), (6100.5, 1948.5)]
    for (x, y) in cands:
        c = cls_at(sf, x, y)
        if c not in ("grass", "yard") or R.in_lane(x, y, .8):
            continue
        if r.random() < .3:
            continue
        yield "trees/shrub_b" if r.random() < .4 else "trees/shrub", x, y, ground(x, y) + .06, r.uniform(0, 360), .8 + .4 * r.random()
    # postbox by the crossroads of Блага Димитрова / Иларион Драгостинов
    px, py = 6093.0, 1913.0
    if cls_at(sf, px, py) in ("grass", "yard", "pavement") and not R.in_lane(px, py, .8):
        yield "furniture/postbox", px, py, ground(px, py) + .06, 180.0, 1.0
    # benches at the wood edge near the steps
    for (x, y, rot) in ((6076.5, 1987.5, 20.0), (6086.0, 1980.0, 35.0)):
        if cls_at(sf, x, y) == "wood" and not R.in_lane(x, y, .8):
            yield "furniture/bench_iron", x, y, ground(x, y) + .06, rot, 1.0
    # a park lamp by the steps
    lx, ly = 6074.5, 1992.0
    if cls_at(sf, lx, ly) in ("steps", "wood", "grass", "yard") and not R.in_lane(lx, ly, .8):
        yield "lights/lamp_park", lx, ly, ground(lx, ly) + .06, 90.0, 1.0