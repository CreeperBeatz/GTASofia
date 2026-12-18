"""c40_14 (Христо Смирненски – север): street and courtyard life of the block quarter.

build()  worn desire paths across the big block courtyards (pavement edge to the
         playground, parking, bus stop and the yard middle), plus small vegetable
         plots with clothes lines in the old houses' yards.
place()  benches under the trees and by the bus stop, picnic tables and bins by
         the playground, container groups at the block corners, bike racks by
         the two supermarkets. Nothing stands in a traffic lane.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, roads, cell_box

# --------------------------------------------------------------- constants
PATH_W = 1.6            # worn desire-path width, m
PATH_DZ = 0.10          # laid 4 cm above the yard surface (0.06): no z-fighting
PATH_STEP = 2.0         # drape grid for lod0
GARDEN_L, GARDEN_W = 5.5, 3.2      # vegetable plot, m
PLOT_DZ = 0.115         # plot soil a little above the yard
ROW_DZ = 0.145          # planting rows on top of the plot
LINE_H = 1.85           # clothes-line post height
SAG = 0.14              # how much the wet sheets pull the wire down
LAUNDRY = ("#c8c2b4", "#7d8ca3", "#a3562e", "#5b6e52", "#d9c9a8")


def _subtract(g, sf, keys):
    for k in keys:
        q = sf.get(k)
        if q is not None and not q.is_empty:
            g = g.difference(q)
    return g


def _no_buildings(cell):
    """union of building footprints shrunk 30 cm: nothing of ours may stand there"""
    bx = cell_box(cell).buffer(30)
    g = [b.poly().buffer(-0.3) for b in D.buildings if b.poly().intersects(bx)]
    return shapely.union_all(g) if g else shapely.Point(1e9, 1e9)


def _lanes():
    return shapely.union_all([roads.line(r).buffer(r["width"] / 2 + 0.3, cap_style=2)
                              for r in roads.drivable() if not r["tunnel"] and not r["bridge"]])


def _border_points(g, step=1.5):
    """points every `step` m along a polygon's outer border"""
    b = g.exterior
    n = max(8, int(b.length / step))
    return [b.interpolate(i / n, normalized=True) for i in range(n)]


def _near(pave, p, d):
    """True when p is within d m of the paved network"""
    if pave is None or pave.is_empty:
        return False
    return p.distance(nearest_points(p, pave)[1]) <= d


def _paved(sf):
    ks = [k for k in ("pavement", "path_paved", "path_unpaved") if k in sf]
    return shapely.union_all([sf[k] for k in ks]) if ks else None


# --------------------------------------------------------------- desire paths
def _corridor(m, sf, lanes, hs, box, a, b, r, width=PATH_W, step=PATH_STEP):
    """one worn path: a straight-ish line with a slight wander, kept off the
    asphalt, the pavements, the buildings and the lanes; draped as bare soil"""
    (x0, y0), (x1, y1) = a, b
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 6:
        return
    nx, ny = -dy / L, dx / L                     # across the path
    pts = [a]
    for t in (0.33, 0.66):
        w = r.uniform(-1.4, 1.4) * min(1.0, L / 25)
        pts.append((x0 + dx * t + nx * w, y0 + dy * t + ny * w))
    pts.append(b)
    g = LineString(pts).buffer(width / 2, cap_style=1, join_style=1)
    g = _subtract(g, sf, ("building", "carriageway", "pavement", "path_paved",
                          "path_unpaved", "parking", "playground", "steps", "water", "tram_bed"))
    g = g.difference(lanes).difference(hs).intersection(box)
    if g.is_empty or g.area < 4:
        return
    m.drape("soil", g, PATH_DZ, step)


def _paths(cell, m, step, lanes, hs, box):
    sf = surfaces(cell)
    pave = _paved(sf)
    anchors = []
    for kind in ("bus_stop", "atm"):
        for p in D.points.get(kind, []):
            if p["cell"] == cell:
                anchors.append((kind, Point(p["x"], p["y"])))
    pg = sf.get("playground")
    if pg is not None:
        anchors.append(("playground", pg.centroid))
    y0 = sf.get("yard")
    yards = [q for q in (y0.geoms if y0 is not None and y0.geom_type.startswith("Multi") else [y0] if y0 is not None else [])
             if q is not None and q.area > 650]
    for yard in sorted(yards, key=lambda q: -q.area):
        r = rng(cell, "path", round(yard.centroid.x), round(yard.centroid.y))
        cands = [p for p in _border_points(yard) if _near(pave, p, 5.0)]
        if not cands:
            continue
        targets = [yard.centroid] + [pt for _, pt in anchors if yard.contains(pt)]
        for t in targets:
            # the paved edge closest to this target is where people come in
            a = min(cands, key=lambda p: p.distance(t))
            _corridor(m, sf, lanes, hs, box, (a.x, a.y), (t.x, t.y), r, step=step)


# --------------------------------------------------------------- house yards
def _garden(m, yd, lanes, hs, box, cx, cy, ang, r):
    """a raised vegetable plot with planting rows and a clothes line beside it"""
    ca, sa = math.cos(ang), math.sin(ang)

    def P(u, v):
        return (cx + u * ca - v * sa, cy + u * sa + v * ca)

    plot = Polygon([P(-GARDEN_L / 2, -GARDEN_W / 2), P(GARDEN_L / 2, -GARDEN_W / 2),
                    P(GARDEN_L / 2, GARDEN_W / 2), P(-GARDEN_L / 2, GARDEN_W / 2)])
    plot = plot.intersection(yd).difference(lanes).difference(hs).intersection(box)
    if plot.is_empty or plot.area < 8:
        return
    m.drape("soil", plot, PLOT_DZ, 1.0)
    rows = 3 if GARDEN_W > 2.6 else 2
    for i in range(rows):
        v = -GARDEN_W / 2 + (i + 0.5) * GARDEN_W / rows
        q = Polygon([P(-GARDEN_L / 2 + 0.3, v - 0.16), P(GARDEN_L / 2 - 0.3, v - 0.16),
                     P(GARDEN_L / 2 - 0.3, v + 0.16), P(-GARDEN_L / 2 + 0.3, v + 0.16)])
        q = q.intersection(yd).difference(lanes).difference(hs).intersection(box)
        if not q.is_empty and q.area > 0.5:
            m.drape("grass", q, ROW_DZ, 1.0, color="#54683f")
    if r.random() < 0.75:                          # the clothes line beside the plot
        v0 = GARDEN_W / 2 + 1.2
        p0, p1 = P(-1.6, v0), P(1.6, v0)
        if not all(yd.contains(Point(p)) for p in (p0, p1)):
            return
        if roads.in_lane(*p0, 0.5) or roads.in_lane(*p1, 0.5):
            return
        z0, z1 = ground(*p0), ground(*p1)
        for (x, y), z in ((p0, z0), (p1, z1)):
            m.tube("wood", [(x, y, z + 0.02), (x, y, z + LINE_H)], 0.045, 5, color="#6b4a33")
        n = 6
        wire = [(p0[0] + (p1[0] - p0[0]) * t / n, p0[1] + (p1[1] - p0[1]) * t / n,
                 z0 + (z1 - z0) * t / n + LINE_H - 0.07 - SAG * math.sin(math.pi * t / n)) for t in range(n + 1)]
        m.tube("metal", wire, 0.011, 4, color="#9a9a94")
        for k in range(3):                          # a sheet or two hanging
            if r.random() < 0.45:
                continue
            t = r.uniform(0.15, 0.75)
            i = min(int(t * n), n - 1)
            x, y, z = wire[i]
            h = r.uniform(0.7, 1.1)
            ax, ay = (p1[0] - p0[0]) / 3.2, (p1[1] - p0[1]) / 3.2
            m.quad("fabric", (x - ax / 2, y - ay / 2, z), (x + ax / 2, y + ay / 2, z),
                   (x + ax / 2, y + ay / 2, z - h), (x - ax / 2, y - ay / 2, z - h),
                   color=r.choice(LAUNDRY))


def _house_yards(cell, m, lanes, hs, box):
    sf = surfaces(cell)
    yard = sf.get("yard")
    if yard is None:
        return
    geoms = yard.geoms if yard.geom_type.startswith("Multi") else [yard]
    for b in D.buildings:
        if b["cell"] != cell or b["kind"] not in ("house", "detached", "semidetached_house", "bungalow"):
            continue
        if b["levels"] > 2 or b["area"] > 260:
            continue
        r = rng(b["id"], "garden")
        if r.random() < 0.45:
            continue
        poly = b.poly()
        near = [q for q in geoms if q.intersects(poly.buffer(6)) and q.area > 35]
        if not near:
            continue
        yd = max(near, key=lambda q: q.intersection(poly.buffer(8)).area)
        c = yd.centroid
        # stand in the yard, on the far side of the house from its centre
        hx, hy = poly.centroid.x, poly.centroid.y
        dx, dy = c.x - hx, c.y - hy
        L = math.hypot(dx, dy)
        if L < 3:
            continue
        cx, cy = hx + dx / L * (L * 0.62), hy + dy / L * (L * 0.62)
        if not yd.buffer(-0.6).covers(Point(cx, cy)):
            continue
        # long side of the plot along the house wall
        R = b["ring"]
        e = max(range(len(R)), key=lambda i: math.dist(R[i], R[(i + 1) % len(R)]))
        ang = math.atan2(R[(e + 1) % len(R)][1] - R[e][1], R[(e + 1) % len(R)][0] - R[e][0])
        _garden(m, yd, lanes, hs, box, cx, cy, ang, r)


# --------------------------------------------------------------- entry points
def build(cell, m, lod):
    box = cell_box(cell).buffer(-1.5)
    lanes = _lanes()
    hs = _no_buildings(cell)
    _paths(cell, m, PATH_STEP if lod == 0 else 4.0, lanes, hs, box)
    if lod == 0:
        _house_yards(cell, m, lanes, hs, box)


def _bench(x, y, face_to=None):
    """a bench on the ground by a tree, turned towards what it looks at"""
    if roads.in_lane(x, y, 0.4):
        return None
    return "furniture/bench", x, y, ground(x, y) + 0.06, (math.degrees(math.atan2(face_to[1] - y, face_to[0] - x)) if face_to else 0.0), 1.0


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    out = []

    # ---- benches: a few under the yard trees, looking at the path they serve
    pave = _paved(sf)
    yands = ("yard", "grass")
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    r.shuffle(trees)
    n = 0
    for p in trees:
        if n >= 6:
            break
        x, y = p["x"], p["y"]
        if not any(sf.get(k) is not None and sf[k].contains(Point(x, y)) for k in yands):
            continue
        # only where someone would actually sit: near paved ground
        if not _near(pave, Point(x, y), 9.0):
            continue
        q = nearest_points(Point(x, y), pave)[1] if pave is not None else None
        it = _bench(x + 1.2, y + 0.4, face_to=(q.x, q.y) if q is not None else None)
        if it:
            out.append(it)
            n += 1

    # ---- bus stop: one bench and a bin just off the shelter
    for p in [q for q in D.points.get("bus_stop", []) if q["cell"] == cell]:
        it = _bench(p["x"] + 2.2, p["y"] + 1.2, face_to=(p["x"], p["y"]))
        if it:
            out.append(it)
        x, y = p["x"] + 1.6, p["y"] - 1.4
        if not roads.in_lane(x, y, 0.3):
            out.append(("furniture/bin_steel", x, y, ground(x, y) + 0.06, r.uniform(0, 360), 1.0))

    # ---- the playground: picnic tables and a bin at its edge
    pg = sf.get("playground")
    if pg is not None:
        c = pg.centroid
        for dx, dy, rot in ((-6.5, -3.0, 20), (7.0, 4.5, 195)):
            x, y = c.x + dx, c.y + dy
            if not roads.in_lane(x, y, 0.4):
                out.append(("furniture/picnic_table", x, y, ground(x, y) + 0.06, rot, 1.0))
        x, y = c.x - 8.0, c.y + 1.0
        if not roads.in_lane(x, y, 0.3):
            out.append(("furniture/bin_steel", x, y, ground(x, y) + 0.06, 90.0, 1.0))

    # ---- container groups at two block corners, out of the lanes
    yd = sf.get("yard")
    for x, y, rot in ((6288, 1246, 12), (6318, 1372, 96)):
        if yd is None or not yd.contains(Point(x, y)):
            continue
        if roads.in_lane(x, y, 0.6) or roads.prop_blocks_lane("furniture/container", x, y, rot, 1):
            continue
        out.append(("furniture/container_green" if r.random() < 0.5 else "furniture/container", x, y, ground(x, y) + 0.06, rot, 1.0))
        bx, by = x + 3.2, y + 0.4
        if not roads.in_lane(bx, by, 0.3):
            out.append(("furniture/bin_steel", bx, by, ground(bx, by) + 0.06, r.uniform(0, 360), 1.0))

    # ---- bike racks on the pavement by the two supermarkets
    for bid in ("w1181741147", "w1181741145"):
        b = D.by_id.get(bid)
        if b is None:
            continue
        e = min(b["edges"], key=lambda e: e.get("road_dist", 99))
        R = b["ring"]
        p0, p1 = R[e["i"]], R[(e["i"] + 1) % len(R)]
        nx, ny = e["normal"]
        x, y = (p0[0] + p1[0]) / 2 + nx * 1.3, (p0[1] + p1[1]) / 2 + ny * 1.3
        if roads.in_lane(x, y, 0.3):
            continue
        out.append(("furniture/bike_rack", x, y, ground(x, y) + 0.13, math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0])), 1.0))

    return out