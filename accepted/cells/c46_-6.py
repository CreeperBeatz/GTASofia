"""c46_-6: Mladost 1A west end - towers 42/42A, the clay tennis courts, the school and
the retail row on bul. Alexandar Malinov.

What the generic modules leave empty: the two mapped billboards (plain panels, no brand),
benches around the tennis courts, bike racks and a bench at the school yard, bins at the
retail row and the sports centre.
"""
import math
import shapely
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

BLOCK = ("carriageway", "pavement", "building", "parking", "playground", "steps", "tram_bed", "pitch")
HARD = ("building", "carriageway", "parking", "playground", "steps", "tram_bed")   # what really blocks furniture
SCHOOL = "m2759317277"
SPORTS = "w166110580"
RETAIL = ("m2752117214", "m2752917220")
BILLBOARDS = ((7572.46, -2638.27), (7513.19, -2672.29))


def _sf(cell):
    return surfaces(cell)


def _blocked(sf, x, y, pad=0.0):
    p = Point(x, y) if pad <= 0 else Point(x, y).buffer(pad, quad_segs=8)
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and (g.covers(Point(x, y)) if pad <= 0 else g.intersects(p)):
            return True
    return False


def _hard(sf, x, y, pad=0.0):
    """only buildings / roads / parking block furniture; pavement, yard and grass do not"""
    p = Point(x, y) if pad <= 0 else Point(x, y).buffer(pad, quad_segs=8)
    for k in HARD:
        g = sf.get(k)
        if g is not None and (g.covers(Point(x, y)) if pad <= 0 else g.intersects(p)):
            return True
    return False


def _road_dir(cell, x, y):
    """direction (deg) of the nearest vehicle road at (x, y)"""
    best, bd = None, 1e18
    for r in D.in_cell("roads", cell):
        if r["kind"] not in ("residential", "service", "tertiary", "primary") or len(r["pts"]) < 2:
            continue
        g = LineString(r["pts"])
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd = d
            loc = shapely.line_locate_point(g, q)
            a = shapely.line_interpolate_point(g, max(0, loc - 2))
            b = shapely.line_interpolate_point(g, min(g.length, loc + 2))
            best = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
    return best


def _road_pt(cell, x, y):
    """nearest point of the nearest vehicle road, or None"""
    best, bd = None, 1e18
    for r in D.in_cell("roads", cell):
        if r["kind"] not in ("residential", "service", "tertiary", "primary") or len(r["pts"]) < 2:
            continue
        g = LineString(r["pts"])
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd = d
            best = (q.x, q.y)
    return best


def _spiral_ok(sf, B, x, y, radii=(0, 1.5, 3, 4.5, 6, 8)):
    """first free spot near (x, y): rings of increasing radius, deterministic"""
    for r in radii:
        if r == 0:
            if B.covers(Point(x, y)) and not _hard(sf, x, y, 0.4):
                return x, y
            continue
        for k in range(8):
            a = math.radians(k * 45 + r * 17)
            px, py = x + r * math.cos(a), y + r * math.sin(a)
            if B.covers(Point(px, py)) and not _hard(sf, px, py, 0.4):
                return px, py
    return None


def build(cell, m, lod):
    if lod > 0:
        return
    # ---- the two mapped billboards: two steel poles and a plain blank panel,
    #      long axis along the road, nothing invented on the face
    for (bx, by) in BILLBOARDS:
        r = rng(bx, by, "billboard")
        if RO.in_lane(bx, by, 0.2):
            q = RO.push_out(bx, by, 0.8)
            if q is None:
                continue
            bx, by = q
        z = float(ground(bx, by))
        ang = _road_dir(cell, bx, by)
        if ang is None:
            ang = r.uniform(0, 180)
        ang += r.uniform(-8, 8)
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        side = (-sa, ca)
        w = 4.0 + r.uniform(-0.4, 0.6)
        for s in (-1, 1):
            px, py = bx + ca * s * w * 0.32, by + sa * s * w * 0.32
            m.tube("metal", [(px, py, z - 0.1), (px, py, z + 3.35)], 0.055, color="#8d9296")
        m.box("flat", (bx, by, z + 4.1), (w, 0.12, 1.5), rot=ang, color="#c9c6ba")
        m.box("metal_dark", (bx, by, z + 3.32), (w, 0.16, 0.06), rot=ang, color="#6f7478")   # bottom rail
        m.box("metal_dark", (bx, by, z + 4.88), (w, 0.16, 0.06), rot=ang, color="#6f7478")   # top rail


def place(cell):
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])
    z = lambda x, y, dz=0.06: float(ground(x, y)) + dz

    # ---- benches around the clay tennis courts, facing the courts
    g = sf.get("pitch")
    if g is not None:
        geoms = list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
        comp = geoms[0]
        for gg in geoms[1:]:
            comp = comp.union(gg)
        if comp.geom_type == "MultiPolygon":
            comp = max(comp.geoms, key=lambda gg: gg.area)
        comp = shapely.geometry.polygon.orient(comp, 1.0)
        co = list(comp.exterior.coords)[:-1]
        edges = sorted(((math.dist(co[i], co[(i + 1) % len(co)]), i) for i in range(len(co))), reverse=True)
        placed = 0
        for L, i in edges:                                # the four longest sides of the complex
            if placed >= 4 or L < 12:
                break
            p, q = co[i], co[(i + 1) % len(co)]
            d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
            nx, ny = d[1], -d[0]                          # outward (ring is ccw)
            for t in (0.35, 0.65):
                cx, cy = p[0] + (q[0] - p[0]) * t + nx * 2.4, p[1] + (q[1] - p[1]) * t + ny * 2.4
                if not (B.covers(Point(cx, cy)) and not _hard(sf, cx, cy, 0.4)
                        and not g.intersects(Point(cx, cy).buffer(0.5, quad_segs=8))):
                    continue
                ang = math.degrees(math.atan2(-ny, -nx))  # face the courts
                yield "furniture/bench", cx, cy, z(cx, cy), ang, 1.0
                placed += 1
                if placed >= 4:
                    break

    # ---- school yard: three bike racks and a bench on the road side
    b = D.by_id[SCHOOL]
    cx, cy = b.centre
    q = _road_pt(cell, cx, cy)
    if q is not None:
        a = math.atan2(q[1] - cy, q[0] - cx)
        poly = b.poly()
        x, y = cx, cy
        while poly.covers(Point(x, y)):
            x += 0.5 * math.cos(a)
            y += 0.5 * math.sin(a)
        x += 1.5 * math.cos(a)
        y += 1.5 * math.sin(a)
        ca, sa = math.cos(a), math.sin(a)
        r = rng(SCHOOL, "yard")
        for k in (-1, 0, 1):                             # along the frontage
            p = _spiral_ok(sf, B, x - sa * k * 1.8, y + ca * k * 1.8)
            if p:
                yield "furniture/bike_rack", p[0], p[1], z(p[0], p[1]), math.degrees(a), 1.0
        p = _spiral_ok(sf, B, x - sa * 4.5, y + ca * 4.5)
        if p:
            yield "furniture/bench", p[0], p[1], z(p[0], p[1]), math.degrees(a) + 90, 1.0

    # ---- one bin each in front of the retail row buildings and the sports centre
    for bid in RETAIL + (SPORTS,):
        b = D.by_id[bid]
        cx, cy = b.centre
        ang = _road_dir(cell, cx, cy)
        if ang is None:
            ang = 0.0
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for s in (6.0, -6.0, 10.0, -10.0):               # beside the door, along the frontage
            p = _spiral_ok(sf, B, cx + ca * s, cy + sa * s)
            if p:
                yield "furniture/bin_steel", p[0], p[1], z(p[0], p[1]), 0, 1.0
                break