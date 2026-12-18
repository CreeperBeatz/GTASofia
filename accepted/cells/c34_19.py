"""c34_19 - streets and courtyards of the low-rise block between Марица,
Васил Друмев and Люле Бургас (central Sofia, Oborishte south-east).

What this cell adds on top of the shared modules:
  * the metal tube fence of the ДГ №191 kindergarten yard (the map has the
    yard area but no fence line), with gate gaps where the yard is crossed;
  * clothes lines in the backyards of the 1930-60s houses;
  * a small playground, benches, bins and bike racks in the kindergarten yard
    and by the tower entrance.

Every piece of geometry checks itself against the traffic lanes and the
building footprints, so nothing is ever placed in the way of a car.
"""
import math
import shapely
from shapely.geometry import Point, box

from ks import D, ground, rng, surfaces
from ks import roads as RO

FENCE_H = 1.30                 # kindergarten fence: rails + bars, waist height
FENCE_STEP = 2.5               # post spacing
BAR_STEP = 0.42                # vertical bar spacing (photo 109: dense dark bars)
GATE_W = 2.4                   # opening in the fence
IRON = "#3e4245"               # dark iron, like the Sofia yard fences (photo 109)
IRON_D = "#33373a"             # gate posts, a shade darker

LINE_H = 1.85                  # clothes line posts
CLOTH = ["#e8e4da", "#9fb4c7", "#c9b8a0", "#b06f58", "#8a9b8e"]


# ---------------------------------------------------------------- helpers
def _masks(cell):
    """lane and building masks for one cell, exactly what the checker uses"""
    bx = box(*D.cells[cell]["bounds"])
    near = bx.buffer(30)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable()
                              if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
                             or [Point(1e7, 1e7)])
    bld = shapely.union_all([b.poly().buffer(-.2) for b in D.buildings
                             if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    shapely.prepare(lane)
    shapely.prepare(bld)
    return lane, bld


def _free(lane, bld, x, y, inside=None):
    p = Point(x, y)
    if inside is not None and not inside.covers(p): return False
    return not lane.contains(p) and not bld.contains(p)


def _run_segments(lane, bld, p, q, inside, step=FENCE_STEP):
    """walk one fence line, return the runs that are free of lanes, buildings
    and the cell border"""
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    if L < 1.0: return []
    n = max(2, round(L / .8))
    runs, run = [], []
    for k in range(n + 1):
        t = k / n
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        if _free(lane, bld, x, y, inside):
            run.append((x, y))
        elif run:
            runs.append(run)
            run = []
    if run: runs.append(run)
    return [r for r in runs if math.hypot(r[-1][0] - r[0][0], r[-1][1] - r[0][1]) > 2.0]


def _fence_run(m, run, lod, r):
    """one straight fence run: posts, top and mid tube rail, gate gap in the middle"""
    a, b = run[0], run[-1]
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))

    def pt(u):
        return a[0] + ca * u, a[1] + sa * u

    # gate gap in the middle of every run long enough for one
    gaps = []
    if L > 7.0:
        u = L / 2
        gaps = [(u - GATE_W / 2, u + GATE_W / 2)]
    spans = []
    u0 = 0.0
    for g0, g1 in gaps:
        spans.append((u0, g0))
        u0 = g1
    spans.append((u0, L))
    sides = 6 if lod == 0 else 4
    for u0, u1 in spans:
        if u1 - u0 < .8: continue
        Ls = u1 - u0
        n = max(1, round(Ls / FENCE_STEP))
        for k in range(n + 1):
            u = u0 + Ls * k / n
            x, y = pt(u)
            z = ground(x, y)
            w = .08 if (gaps and min(abs(u - g) for gg in gaps for g in gg) < .1) else .06
            m.box("metal_dark", (x, y, z + FENCE_H / 2), (w, w, FENCE_H), ang, IRON_D if w > .07 else IRON)
        if lod == 0:                                              # dense vertical bars
            nb = max(1, int(Ls / BAR_STEP))
            for k in range(1, nb):
                u = u0 + Ls * k / nb
                x, y = pt(u)
                zb = ground(x, y)
                m.box("metal_dark", (x, y, zb + .12 + (FENCE_H - .32) / 2), (.022, .022, FENCE_H - .32), ang, IRON)
        for h in (FENCE_H - .06, .58) if lod == 0 else (FENCE_H - .06,):
            p0, p1 = pt(u0), pt(u1)
            m.tube("metal", [(p0[0], p0[1], ground(*p0) + h), (p1[0], p1[1], ground(*p1) + h)], .028, sides, IRON)


def _kindergarten_fence(cell, m, lod):
    if lod >= 2: return
    areas = [a for a in D.in_cell("areas", cell) if a.get("kind") == "amenity=kindergarten"]
    if not areas: return
    ring = areas[0]["ring"]
    bx = D.cells[cell]["bounds"]
    inside = box(bx[0] + 1.5, bx[1] + 1.5, bx[2] - 1.5, bx[3] - 1.5)
    lane, bld = _masks(cell)
    r = rng(cell, "kdg fence")
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        for run in _run_segments(lane, bld, p, q, inside):
            _fence_run(m, run, lod, r)


def _clothes_line(m, x0, y0, x1, y1, lane, bld, r):
    """two wooden posts, a wire between them and a few pieces of laundry"""
    if not (_free(lane, bld, x0, y0) and _free(lane, bld, x1, y1)): return
    L = math.hypot(x1 - x0, y1 - y0)
    if not 4.0 < L < 12.0: return
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    for x, y in ((x0, y0), (x1, y1)):
        z = ground(x, y)
        m.box("wood", (x, y, z + LINE_H / 2), (.09, .09, LINE_H), ang, "#6b4a33")
    z = ground(x0, y0)
    m.tube("metal_dark", [(x0, y0, z + LINE_H - .05), (x1, y1, z + LINE_H - .05)], .006, 4, "#55585b")
    for k in range(r.randrange(2, 4)):
        t = .18 + .64 * (k + .5) / 3
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        wd, hg = r.uniform(.55, .8), r.uniform(.7, .95)
        m.box("fabric", (x, y, z + LINE_H - .08 - hg / 2), (wd, .03, hg), ang,
              r.choice(CLOTH) if r.random() < .8 else "#d9d9d9")


def _clothes_lines(cell, m, lod):
    if lod >= 2: return
    lane, bld = _masks(cell)
    r = rng(cell, "clothes")
    # backyards between the small houses: west of the kindergartens and south of Марица
    for x0, y0, x1, y1 in ((5038.0, 2245.0, 5044.5, 2243.5), (5010.5, 2247.5, 5016.0, 2246.0),
                           (5019.0, 2250.5, 5024.5, 2249.5)):
        _clothes_line(m, x0, y0, x1, y1, lane, bld, r)


# ---------------------------------------------------------------- entry points
def build(cell, m, lod):
    _kindergarten_fence(cell, m, lod)
    _clothes_lines(cell, m, lod)


_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "pitch": .06, "flowerbed": .06}


def place(cell):
    """playground, benches, bins, bike racks - all self-checked against lanes
    and buildings, so the checker never sees something in the way"""
    lane, bld = _masks(cell)
    sf = surfaces(cell)

    def ok(x, y):
        return _free(lane, bld, x, y)

    def z(x, y):
        p = Point(x, y)
        for k in ("building", "cut", "carriageway", "tram_bed", "water"):
            g = sf.get(k)
            if g is not None and g.covers(p): return None
        for k in _DZ:
            g = sf.get(k)
            if g is not None and g.covers(p): return float(ground(x, y)) + _DZ[k]
        return float(ground(x, y)) + .06

    out = []

    def put(name, x, y, rot, dz=None):
        if not ok(x, y): return
        zz = z(x, y)
        if zz is None: return
        out.append((name, x, y, zz + (dz or 0.0), rot, 1.0))

    # ---- playground in the yard between the two kindergartens (ДГ №191)
    put("furniture/swing", 5061.0, 2229.0, 15)
    put("furniture/swing", 5064.0, 2231.5, 15)
    put("furniture/slide", 5069.0, 2229.0, 200)
    put("furniture/climbing_frame", 5066.0, 2226.0, 0)
    put("furniture/seesaw", 5072.0, 2231.0, 90)
    put("furniture/spring_rider", 5059.0, 2227.0, 120)
    # ---- benches: in the yard, at the tower entrance, by the waste containers
    put("furniture/bench", 5057.0, 2225.0, 30)
    put("furniture/bench", 5074.5, 2226.5, 190)
    put("furniture/bench_iron", 5066.0, 2255.0, 90)
    put("furniture/bench_iron", 5150.0, 2247.0, 180)
    # ---- bins and bike racks
    put("furniture/bin_steel", 5055.0, 2231.0, 0)
    put("furniture/bin_steel", 5147.5, 2246.0, 0)
    put("furniture/bike_rack", 5146.0, 2246.0, 90)
    put("furniture/bike_rack", 5058.5, 2224.5, 0)
    return out