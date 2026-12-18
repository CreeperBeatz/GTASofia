"""c43_21 - the park and playground by the Suhata reka canal, bl. 57/68/69/70 and the
old village houses along Vitinya street. Park paths of slabs, benches and bins on the
paths, shrub beds, worn dirt paths from the block entrances into the yard, clothes
lines between the house gardens. All sizes in metres, all heights from ground()."""
import math
import shapely
from shapely.geometry import Point, LineString, box
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06,
       "playground": .06, "pitch": .06, "bare": .04, "parking": .0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "steps")
CLOTH = ["#d8d3c8", "#a8b0bc", "#c4b7a4", "#8f9aa5", "#b98d7e", "#cdc4b2"]
SOFT = ("yard", "grass", "path_unpaved", "bare", "wood", "playground")
# the park: two paths of square slabs and three oval shrub beds, hand set on the mapped park
PARK_PATHS = [((6942, 2692), (6962, 2720), (6976, 2748), (6990, 2782)),
              ((6936, 2762), (6960, 2763), (6985, 2760), (6999, 2757))]
BEDS = [(6955, 2710, 4.0, 2.2, 20), (6972, 2742, 3.5, 2.0, -35), (6986, 2772, 4.2, 2.4, 15)]
PARK_BENCH = [(6950, 2704, 20), (6968, 2732, 200), (6980, 2760, 110), (6992, 2786, 20)]


def _site(cell):
    sf = surfaces(cell)
    clip = box(*D.cells[cell]["bounds"])
    parts = [sf[k] for k in SOFT if sf.get(k) is not None]
    ground_ok = shapely.union_all(parts) if parts else shapely.Point(1e9, 1e9)
    def cls(x, y):
        pt = Point(x, y)
        for k, g in sf.items():
            if g is not None and g.covers(pt):
                return k
        return None
    def free(x, y, margin=.25):
        """surface class where a person, a bench or a fence post may stand, else None"""
        if not clip.covers(Point(x, y)):
            return None
        c = cls(x, y)
        if c in _BLOCK or c is None:
            return None
        if R.in_lane(x, y, margin):
            return None
        return c
    return sf, cls, free, clip, ground_ok


def _worn(m, pts, width, ground_ok, lod):
    """a worn dirt path: the part of the ribbon that lies on soft ground, draped 8 cm up"""
    poly = LineString(pts).buffer(width / 2, cap_style=1, join_style=1).intersection(ground_ok)
    if poly.is_empty or poly.area < 4:
        return
    m.drape("soil", poly, dz=.08, step=(4.0 if lod == 0 else 6.0), color="#b2a184")


def _slab_path(m, pts, width, ground_ok, lod):
    """the park walk: square concrete slabs, 8 cm above the grass"""
    poly = LineString(pts).buffer(width / 2, cap_style=1, join_style=1).intersection(ground_ok)
    if poly.is_empty or poly.area < 4:
        return
    m.drape("paving_slab", poly, dz=.09, step=(4.0 if lod == 0 else 6.0))


def _bed(m, x, y, a, b, rot):
    """an oval shrub bed: dark soil, raised by a low kerb of stones"""
    t = math.radians(rot)
    ring = [(x + a * math.cos(t) * u - b * math.sin(t) * v, y + a * math.sin(t) * u + b * math.cos(t) * v)
            for u, v in ((math.cos(s), math.sin(s)) for s in [i * math.pi / 8 for i in range(16)])]
    m.polygon("soil", ring, ground(x, y) + .1, color="#5f4634")
    m.sweep("kerb", [(-.12, -.1), (-.12, .1), (.12, .1), (.12, -.1), (-.12, -.1)], ring, z=ground(x, y), closed=True)


def _entrance_paths(cell, m, cls, free, ground_ok, lod):
    """worn path from every block / shop entrance towards the yard"""
    for b in D.in_cell("buildings", cell):
        big = b.get("levels", 1) >= 4 or b.get("pois")
        if not big:
            continue
        for e in b.get("edges", []):
            if e["len"] < 10 or (e.get("party") or 0) > .5:
                continue
            i = e["i"]
            p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            dx, dy = q[0] - p[0], q[1] - p[1]
            L = math.hypot(dx, dy) or 1.0
            nx, ny = dy / L, -dx / L                      # outward normal of a ccw ring
            if cls(mx + nx, my + ny) == "building":
                nx, ny = -nx, -ny
            pts = [(mx + nx * 1.0, my + ny * 1.0)]
            for s in (2, 4, 6, 8, 10, 12, 14):
                x, y = mx + nx * s, my + ny * s
                if free(x, y, .1) is None:
                    break
                pts.append((x, y))
            if len(pts) >= 4:
                _worn(m, pts, 1.7, ground_ok, lod)


def _clothesline(m, p, q, r):
    z0, z1 = ground(*p), ground(*q)
    for x, y in (p, q):
        m.tube("metal_dark", [(x, y, ground(x, y) - .05), (x, y, ground(x, y) + 2.3)], .035, 6)
    m.tube("metal", [(p[0], p[1], z0 + 2.2), (q[0], q[1], z1 + 2.2)], .006, 4)
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy, vx, vy = dx / L, dy / L, -dy / L, dx / L
    for i in range(r.randint(2, 3)):
        t0, t1 = (i + .35) / 3.0, (i + .75) / 3.0
        col = r.choice(CLOTH)
        for sgn in (1, -1):
            a = (p[0] + ux * t0 * L + vx * .02 * sgn, p[1] + uy * t0 * L + vy * .02 * sgn, z0 + 2.15)
            b = (p[0] + ux * t1 * L + vx * .02 * sgn, p[1] + uy * t1 * L + vy * .02 * sgn, z0 + 2.15)
            c = (b[0], b[1], z0 + 1.25)
            d = (a[0], a[1], z0 + 1.25)
            m.quad("fabric", a, b, c, d, color=col)


def build(cell, m, lod):
    sf, cls, free, clip, ground_ok = _site(cell)
    if lod:
        return                                      # lod 1/2: the yard details are too small to read
    _entrance_paths(cell, m, cls, free, ground_ok, lod)
    # ---- the park by the canal: slab paths, shrub beds
    for pts in PARK_PATHS:
        _slab_path(m, [p for p in pts], 2.2, ground_ok, lod)
    for x, y, a, b, rot in BEDS:
        if free(x, y):
            _bed(m, x, y, a, b, rot)
    # ---- clothes lines in the house yards along Vitinya
    for p, q in (((6877, 2716), (6889, 2717)), ((6868, 2755), (6880, 2756)), ((6872, 2646), (6884, 2647))):
        if all(free(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for t in (0, .5, 1)):
            _clothesline(m, p, q, rng(p[0], p[1], "cloth"))
    # house garden fences: the shared barriers module already fences the street side
    # of every house yard, so this cell adds none of its own.


def place(cell):
    sf, cls, free, clip, ground_ok = _site(cell)
    out = []
    n = 0
    for p in D.points["tree"]:
        if p["cell"] != cell or n >= 7:
            continue
        x, y = p["x"], p["y"]
        if cls(x, y) not in ("grass", "yard", "wood"):
            continue
        if x > 6930:
            continue                                          # the park gets its own benches
        rr = rng(x, y, "seat")
        if rr.random() > .35:
            continue
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(2.6, 4.2)
        bx, by = x + math.cos(a) * d, y + math.sin(a) * d
        c2 = free(bx, by)
        if c2 is None:
            continue
        name = "furniture/bench_iron" if rr.random() < .4 else "furniture/bench"
        out.append((name, bx, by, ground(bx, by) + _DZ.get(c2, .06),
                    math.degrees(math.atan2(by - y, bx - x)), .95 + .1 * rr.random()))
        n += 1
    # ---- park: benches and bins on the walks, shrubs in the beds
    for x, y, rot in PARK_BENCH:
        c = free(x, y)
        if c:
            out.append(("furniture/bench_iron", x, y, ground(x, y) + _DZ.get(c, .06), rot, 1.0))
    for x, y in ((6963, 2724), (6987, 2770)):
        c = free(x, y)
        if c:
            out.append(("furniture/bin_steel", x, y, ground(x, y) + _DZ.get(c, .06), rng(x, y, "bin").uniform(0, 360), 1.0))
    r = rng(cell, "shrub")
    for x, y, a, b, rot in BEDS:
        for i in range(5):
            sx, sy = x + r.uniform(-a * .6, a * .6), y + r.uniform(-b * .6, b * .6)
            c = free(sx, sy)
            if c:
                out.append(("trees/shrub", sx, sy, ground(sx, sy) + .1, r.uniform(0, 360), .8 + .5 * r.random()))
    # ---- benches round the mapped playground
    for p in D.points.get("playground", []):
        if p["cell"] != cell:
            continue
        px, py = p["x"], p["y"]
        for k, (dx, dy, rot) in enumerate(((-4.5, -3.0, 40), (4.8, -2.0, 140), (0.5, 4.6, 260))):
            bx, by = px + dx, py + dy
            c = free(bx, by)
            if c:
                out.append(("furniture/bench", bx, by, ground(bx, by) + _DZ.get(c, .06), rot, 1.0))
        bx, by = px + 3.0, py + 3.4
        c = free(bx, by)
        if c:
            out.append(("furniture/bin_steel", bx, by, ground(bx, by) + _DZ.get(c, .06), 0, 1.0))
    return out