"""c-2_36: the back yard between bul. Vladigerov and the 732-ра village houses.
Worn dirt roads between the warehouses, the retail row and the 4-floor office;
small gardens with plank fences and clothes lines around the old village houses."""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import ground, rng
from ks import roads as RO
from ks.data import D

B = box(-2200, 5600, -2000, 5800)
WOOD = "#8a7a68"
METAL = "#7e8381"

# the unnamed asphalt that fronts the retail row, and the village streets
ROW_ROAD = LineString([(-2075, 5645), (-2048, 5668), (-1994, 5739), (-1965, 5782)])
ROAD732 = LineString([(-2231, 5685), (-2217, 5676), (-2127, 5615), (-2117, 5608)])


def _path(m, pts, w, dz=.06, step=4):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(B)
    if g.is_empty: return
    m.drape("soil", g, dz, step=step)      # soil texture keeps its natural dusty colour


def _lane():
    return shapely.union_all([RO.line(x).buffer(x["width"] / 2 - .1, cap_style=2)
                              for x in RO.drivable() if not x.get("tunnel") and not x.get("bridge")
                              and RO.line(x).intersects(B.buffer(30))] or [shapely.Point(1e9, 1e9)])


def _fences(m, cell, ids, gate_line, r):
    """Garden fences that follow each plot: posts and rails, skipping anything that
    would stand in a traffic lane or inside a neighbouring building; gate gap on the
    side facing gate_line."""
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
            for z in (.55, 1.05):                       # two rails
                m.box("wood", (mx, my, gz + z), (p.distance(q), .06, .12), ang, col, bottom=False)
            m.box("wood", (p.x, p.y, ground(p.x, p.y) + .7), (.09, .09, 1.4), 0, col, bottom=False)
            if kind == "wood":                          # one plank board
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
    # ---- worn dirt roads through the yard
    _path(m, [(-2073, 5648), (-2080, 5680), (-2085, 5720), (-2088, 5756), (-2087, 5790)], 3.5)
    _path(m, [(-2079, 5682), (-2070, 5688), (-2051, 5708), (-2030, 5729)], 2.5)     # apron behind the retail row
    _path(m, [(-2085, 5724), (-2110, 5720), (-2128, 5714), (-2150, 5730)], 3.0)     # to the warehouses
    _path(m, [(-2088, 5762), (-2092, 5780), (-2090, 5792)], 2.5)                    # to the office
    if lod >= 1:
        return
    # ---- village lane through the 732-ра houses
    _path(m, [(-2117, 5610), (-2130, 5630), (-2145, 5648), (-2160, 5662), (-2172, 5678)], 2.5, step=2)
    _fences(m, cell, ["m1783225605", "m1783925624", "w26666377", "w26649732", "w26650056",
                      "w26650468", "m1786725655", "w26650009"], ROAD732, r)
    # ---- a few clothes lines in the gardens
    for p, a in [((-2140, 5641), 20), ((-2150, 5668), -35), ((-2122, 5662), 70)]:
        _clothesline(m, p, a, r)


def place(cell):
    g = ground
    # refuse: container groups where the shops and warehouses empties go
    yield "furniture/container", -2061.5, 5699.5, g(-2061.5, 5699.5), 135, 1.0
    yield "furniture/container", -2065, 5697, g(-2065, 5697), 135, 1.0
    yield "furniture/trashbag", -2060.5, 5701, g(-2060.5, 5701), 0, 1.0
    yield "furniture/trashbag", -2063.5, 5702, g(-2063.5, 5702), 0, 1.0
    yield "furniture/container_green", -2128, 5706, g(-2128, 5706), 20, 1.0
    yield "furniture/trashbag", -2126, 5704.5, g(-2126, 5704.5), 0, 1.0
    yield "furniture/container", -2140, 5727, g(-2140, 5727), 110, 1.0
    # bins along the retail row front (yard side) and at the office
    for x, y in [(-2056, 5702), (-2050, 5708), (-2044, 5713), (-2039, 5719)]:
        yield "furniture/bin_steel", x, y, g(x, y), 0, 1.0
    yield "furniture/bin_steel", -2088.1, 5770.4, g(-2088.1, 5770.4), 0, 1.0
    yield "furniture/bin_steel", -2086.6, 5768.9, g(-2086.6, 5768.9), 0, 1.0
    yield "furniture/bench", -2092.6, 5771.4, g(-2092.6, 5771.4), 200, 1.0
    # village: bin, cabinet at the cluster
    yield "furniture/bin_steel", -2146, 5648, g(-2146, 5648), 0, 1.0
    yield "furniture/bin_steel", -2158, 5612, g(-2158, 5612), 0, 1.0
    yield "furniture/cabinet", -2142, 5652, g(-2142, 5652), 65, 1.0
    # parked cars: yard edges, never in a lane
    yield "vehicles/logan", -2131, 5708, g(-2131, 5708), 20, 1.0
    yield "vehicles/hatch", -2145, 5695, g(-2145, 5695), 25, 1.0
    yield "vehicles/ducato", -2162, 5719, g(-2162, 5719), 110, 1.0
    yield "vehicles/saloon", -2094, 5747, g(-2094, 5747), 80, 1.0
    yield "vehicles/vaz", -2153.5, 5620.3, g(-2153.5, 5620.3), 55, 1.0
    yield "vehicles/hatch5", -2155, 5641, g(-2155, 5641), 240, 1.0
    yield "vehicles/suzuki", -2190, 5651, g(-2190, 5651), 120, 1.0
    yield "vehicles/compact", -2042, 5682, g(-2042, 5682), 130, 1.0
    # street lights down the yard road and the row front
    for x, y in [(-2079, 5662), (-2085, 5706), (-2091.5, 5768), (-2071, 5785),
                 (-2058, 5790), (-2078, 5652)]:
        yield "lights/lamp_conc", x, y, g(x, y), 0, 1.0