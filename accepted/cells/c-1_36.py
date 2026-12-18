"""c-1_36: 367-ма village row in the south, the 6-floor panel of w197908731 above it,
wood and scrub in the middle, the retail-park car park at the SW corner.
Garden fences and clothes lines along the village road, worn dirt paths to the panel
and through the wood to the parking."""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import ground, rng
from ks import roads as RO
from ks.data import D

B = box(-2000, 5600, -1800, 5800)
WOOD = "#8a7a68"
METAL = "#7e8381"

ROAD367 = LineString([(-1796, 5602), (-1843, 5624), (-1863, 5629), (-1884, 5629),
                      (-1941, 5629), (-1952, 5630), (-1985, 5632), (-1996, 5630), (-2004, 5624)])


def _path(m, pts, w, dz=.06, step=4):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(B)
    if g.is_empty: return
    m.drape("soil", g, dz, step=step)      # soil texture keeps its natural dusty colour


def _lane():
    return shapely.union_all([RO.line(x).buffer(x["width"] / 2 - .1, cap_style=2)
                              for x in RO.drivable() if not x.get("tunnel") and not x.get("bridge")
                              and RO.line(x).intersects(B.buffer(30))] or [shapely.Point(1e9, 1e9)])


def _fences(m, cell, ids, gate_line, r):
    lane = _lane()
    shapely.prepare(lane)
    near = B.buffer(30)
    polys = [(b.id, b.poly()) for b in D.buildings if b.poly().intersects(near)]
    for _, p in polys: shapely.prepare(p)
    safe = B.buffer(.8)                    # stay well inside the cell
    for bid in ids:
        poly = next((p for i, p in polys if i == bid), None)
        if poly is None: continue
        ring = poly.buffer(2.8, join_style=2).exterior
        gp = gate_line.interpolate(gate_line.project(poly.centroid))
        n = max(8, int(ring.length / 2.2))
        pts = [ring.interpolate(i * ring.length / n) for i in range(n + 1)]
        kind = r.choice(["wood", "wood", "metal"])
        col = WOOD if kind == "wood" else METAL
        for i in range(n):
            p, q = pts[i], pts[i + 1]
            mid = Point((p.x + q.x) / 2, (p.y + q.y) / 2)
            if mid.distance(gp) < 1.3: continue
            ok = True
            for t in (p, mid, q):           # both ends and the middle must be clear
                if lane.contains(t) or not safe.contains(t): ok = False; break
                if any(o.contains(t) for j, o in polys if j != bid): ok = False; break
            if not ok: continue
            ang = math.degrees(math.atan2(q.y - p.y, q.x - p.x))
            mx, my = mid.x, mid.y
            gz = ground(mx, my)
            for z in (.55, 1.05):
                m.box("wood", (mx, my, gz + z), (p.distance(q), .06, .12), ang, col, bottom=False)
            m.box("wood", (p.x, p.y, ground(p.x, p.y) + .7), (.09, .09, 1.4), 0, col, bottom=False)
            if kind == "wood":
                m.box("wood", (mx, my, gz + .85), (p.distance(q), .04, .5), ang, col, bottom=False)


def _clothesline(m, p, ang, r):
    g = ground(*p)
    d = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
    a = (p[0] - d[0] * 2.2, p[1] - d[1] * 2.2); b = (p[0] + d[0] * 2.2, p[1] + d[1] * 2.2)
    for q in (a, b):
        m.tube("wood", [(*q, ground(*q)), (*q, ground(*q) + 2.0)], .04, 5)
    m.tube("plastic", [(*a, ground(*a) + 1.95), (*b, ground(*b) + 1.95)], .012, 4)
    for t in (.3, .62):
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        m.quad("fabric", (x, y, ground(x, y) + 1.9), (x + d[0] * .8, y + d[1] * .8, ground(x, y) + 1.9),
               (x + d[0] * .8, y + d[1] * .8, ground(x, y) + 1.1), (x, y, ground(x, y) + 1.1),
               r.choice(["#b9c4cc", "#c9c2b4", "#8f9aa3"]))


def build(cell, m, lod):
    r = rng(cell, "details")
    # ---- worn paths: service road -> panel block, around it, and through the wood
    _path(m, [(-1879, 5637), (-1862, 5636), (-1848, 5634)], 2.5)
    _path(m, [(-1846, 5634), (-1852, 5646), (-1858, 5660)], 2.0)
    _path(m, [(-1866, 5700), (-1856, 5728), (-1844, 5756), (-1832, 5780)], 2.0)
    if lod >= 1:
        return
    _fences(m, cell, ["w518921472", "w518921473", "w518921455", "w518921407",
                      "w518921470", "w518921450", "w518921471", "w518921454"], ROAD367, r)
    for p, a in [((-1918, 5620), 15), ((-1935, 5618), -20), ((-1898, 5648), 60)]:
        _clothesline(m, p, a, r)


def place(cell):
    g = ground
    # bins and benches along 367-ма (south side, clear of the carriageway)
    for x, y in [(-1932, 5623), (-1900, 5623), (-1872, 5624)]:
        yield "furniture/bin_steel", x, y, g(x, y), 0, 1.0
    yield "furniture/bench", -1905, 5637, g(-1905, 5637), 190, 1.0
    # at the panel block: bench, bin, small playground on the grass north of it
    yield "furniture/bench", -1848, 5650, g(-1848, 5650), 250, 1.0
    yield "furniture/bin_steel", -1845, 5649, g(-1845, 5649), 0, 1.0
    yield "furniture/slide", -1856, 5652, g(-1856, 5652), 210, 1.0
    yield "furniture/swing", -1861, 5650, g(-1861, 5650), 30, 1.0
    # shed and car park at the SW corner
    yield "furniture/trashbag", -1826, 5767, g(-1826, 5767), 0, 1.0
    yield "furniture/container", -1830.5, 5781, g(-1830.5, 5781), 160, 1.0
    yield "vehicles/compact", -1832, 5782, g(-1832, 5782), 115, 1.0
    yield "vehicles/logan", -1826, 5784, g(-1826, 5784), 115, 1.0
    yield "vehicles/hatch", -1820, 5786, g(-1820, 5786), 115, 1.0
    yield "furniture/bollard", -1840, 5787, g(-1840, 5787), 0, 1.0
    yield "furniture/bollard", -1837, 5785, g(-1837, 5785), 0, 1.0
    # street lights: 367-ма (north side) and the Vladigerov corner in the cell
    for x, y in [(-1930, 5634), (-1900, 5634), (-1872, 5633), (-1950, 5776), (-1940, 5790)]:
        yield "lights/lamp_conc", x, y, g(x, y), 0, 1.0
    # village clutter
    yield "furniture/cabinet", -1927, 5605, g(-1927, 5605), 200, 1.0
    yield "furniture/trashbag", -1934, 5610, g(-1934, 5610), 0, 1.0