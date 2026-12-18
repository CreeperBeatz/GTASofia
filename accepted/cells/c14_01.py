"""c14_01 - Strelbishte: the courtyards between bl.102 / 104 / 105 / 108, the school yard
and the little playground by the car park. Worn gravel paths from every door to the pavement,
benches under the old trees, soil beds by the entrances, a sandbox at the playground."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

Z = {"pavement": .13, "path_paved": .13, "steps": .13, "parking": .0, "carriageway": .0,
     "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06, "pitch": .0, "playground": .0,
     "cycleway": .0, "tram_bed": .0, "bare": .02, "industrial": .02}
ORDER = ("path_paved", "pavement", "parking", "carriageway", "pitch", "playground", "cycleway",
         "grass", "yard", "wood", "flowerbed", "steps")


def _cls(sf, x, y):
    p = Point(x, y)
    for k in ORDER:
        g = sf.get(k)
        if g is not None and g.contains(p):
            return k
    return "yard"


def _z(sf, x, y):
    return ground(x, y) + Z.get(_cls(sf, x, y), .02)


def _door(b):
    """Ground-floor door positions of one building, from entrances or shop pois."""
    ring = b.ring
    out = []
    src = b.entrances or [p for p in (b.pois or []) if p.get("level") in (0, "0", None)]
    for e in src:
        i = e["edge"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q) or 1.0
        t = min(1.0, max(0.0, e["at"] / L))
        out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))))
    return out


def _nearest(g, p):
    from shapely.ops import nearest_points
    return nearest_points(g, p)[0]


def _blocked(bpolys, line):
    n = max(3, int(line.length))
    for i in range(n + 1):
        x, y = line.interpolate(i / n, normalized=True).coords[0]
        if bpolys.buffer(-.2).contains(Point(x, y)) or R.in_lane(x, y):
            return True
    return False


def _build_paths(cell, m, lod):
    sf = surfaces(cell)
    parts = [g for k in ("path_paved", "pavement") if (g := sf.get(k)) is not None]
    if not parts:
        return
    target = shapely.union_all(parts)
    bs = [b for b in D.buildings if b.cell == cell]
    bpolys = shapely.union_all([b.poly() for b in bs])
    segs = []
    for b in bs:
        if (b.levels or 0) < 2:
            continue
        for (x, y, _a) in _door(b)[:2]:
            q = _nearest(target.boundary, Point(x, y))
            line = LineString([(x, y), (q.x, q.y)])
            if not 2.0 < line.length < 45.0 or _blocked(bpolys, line):
                continue
            segs.append((line.buffer(.7, cap_style=2), line))
    for g, line in segs:
        mx, my = line.interpolate(.5, normalized=True).coords[0]
        dz = .075 if _cls(sf, mx, my) in ("grass", "yard", "wood", "bare") else .02
        m.drape("gravel", g, dz, step=2)


def _beds(cell):
    """Soil beds beside the doors of the taller blocks: [(x, y, angle)]."""
    out = []
    for b in D.buildings:
        if b.cell != cell or (b.levels or 0) < 4:
            continue
        r = rng(b.id, "bed")
        for (x, y, a) in _door(b)[:1]:
            if r.random() < .55:
                out.append((x + 3.2 * math.cos(math.radians(a + 90)), y + 3.2 * math.sin(math.radians(a + 90)), a))
    return out


def _build(cell, m, lod):
    sf = surfaces(cell)
    if lod == 0:
        bs = shapely.union_all([b.poly() for b in D.buildings if b.cell == cell])
        for (x, y, a) in _beds(cell):
            if R.in_lane(x, y) or bs.contains(Point(x, y)):
                continue
            g = shapely.box(x - 1.6, y - .7, x + 1.6, y + .7)
            m.drape("soil", g, .10, step=2)
        for (x, y, a) in _sandboxes(cell):
            _sandbox(m, x, y, a)
    _build_paths(cell, m, lod)


def _sandboxes(cell):
    out = []
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=playground" and a.get("ring"):
            g = shapely.Polygon(a["ring"])
            out.append((g.centroid.x, g.centroid.y, 0))
    for p in D.points.get("playground", []):
        if p["cell"] == cell:
            out.append((p["x"], p["y"], 0))
    return out


def _sandbox(m, x, y, a, w=4.2, d=3.2, h=.28):
    m.drape("sand", shapely.box(x - w / 2, y - d / 2, x + w / 2, y + d / 2), .07, step=2)
    z0 = ground(x, y)
    for (cx, cy, sx, sy) in ((x, y - d / 2, w + .16, .12), (x, y + d / 2, w + .16, .12),
                             (x - w / 2, y, .12, d), (x + w / 2, y, .12, d)):
        m.box("wood", (cx, cy, z0 + h / 2), (sx, sy, h))


def build(cell, m, lod):
    if lod > 1:
        return
    _build(cell, m, lod)


def place(cell):
    sf = surfaces(cell)
    bs = shapely.union_all([b.poly() for b in D.buildings if b.cell == cell])
    r = rng(cell, "benches")
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    for p in trees:
        if r.random() > .10:
            continue
        x, y = p["x"], p["y"]
        a = r.uniform(0, 360)
        bx, by = x + 2.4 * math.cos(math.radians(a)), y + 2.4 * math.sin(math.radians(a))
        if R.in_lane(bx, by) or bs.contains(Point(bx, by)) or _cls(sf, bx, by) not in ("grass", "yard", "wood"):
            continue
        yield "furniture/bench", bx, by, _z(sf, bx, by), a + 180, 1.0
    for (x, y, a) in _beds(cell):
        for k in (-1, 0, 1):
            sx, sy = x + k * 1.0 * math.cos(math.radians(a + 90)), y + k * 1.0 * math.sin(math.radians(a + 90))
            if not R.in_lane(sx, sy) and not bs.contains(Point(sx, sy)):
                yield "trees/shrub", sx, sy, _z(sf, sx, sy), 0, .8 + .4 * rng(sx, sy, "sh").random()
    for (x, y, a) in _sandboxes(cell):
        yield "furniture/bench", x + 3.4, y, _z(sf, x + 3.4, y), 180, 1.0
        yield "furniture/swing", x - 4.0, y + 1.0, _z(sf, x - 4.0, y + 1.0), 0, 1.0