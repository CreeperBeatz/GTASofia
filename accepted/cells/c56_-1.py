"""c56_-1: the workshop yard off Iliya Beshkov - warehouses, a research institute
hall, garages, a fast-food pavilion and the office at the gate. The surfaces here
are one big paved industrial yard; the shared modules leave it empty. Here: worn
gravel wheel-tracks along the two hall fronts, a gravel terrace in front of the
fast-food with picnic tables, a bench at the mapped bus stop and the little
transformer hut by the gate."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "flowerbed": .06, "yard": .06, "industrial": .02, "bare": .0, "parking": .0}

# hall fronts that get a worn wheel-track: (building, edge index)
_TRACKS = (("w167326387", 2), ("w167326387", 5))
_FOOD = "m2956518299"
_GATE = (9556.05, -1614.76)                      # D.points gate
_STOP = (9533.0, -1697.5)                        # between the two mapped bus stops


def _site(cell):
    sf = surfaces(cell)
    blocks = [b.poly() for b in D.buildings if b.cell == cell]
    lanes = [LineString([p[:2] for p in r["pts"]]).buffer(r["width"] / 2 + .2, cap_style=2)
             for r in D.in_cell("roads", cell) if r["kind"] in ("service", "secondary", "primary",
                                                                "residential", "unclassified", "pedestrian", "track")]

    def cls(x, y):
        p = Point(x, y)
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and shapely.covers(g, p): return k
        for k, g in sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, p): return k
        return None

    def ok(x, y):
        c = cls(x, y)
        if c is None or c in _BLOCK or R.in_lane(x, y, .35): return False
        p = Point(x, y)
        return not any(shapely.covers(b, p) for b in blocks)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(cls(x, y) or "", 0.0)

    return cls, ok, z, blocks, lanes


def _strip(m, cell, p, q, n, off, half, width, blocks, lanes):
    """worn gravel strip parallel to a wall, offset off metres outwards, half-length centred"""
    a = (p[0] + n[0] * off, p[1] + n[1] * off)
    b = (q[0] + n[0] * off, q[1] + n[1] * off)
    L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
    u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    h = min(half, L / 2)
    c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    g = LineString([(c[0] - u[0] * h, c[1] - u[1] * h), (c[0] + u[0] * h, c[1] + u[1] * h)]).buffer(width / 2, cap_style=2)
    for bl in list(blocks) + lanes:
        g = g.difference(bl)
    g = shapely.union_all([x for x in getattr(g, "geoms", [g]) if x.geom_type == "Polygon" and x.area > 1])
    g = g.intersection(cell_box(cell)) if not g.is_empty else g
    if not g.is_empty:
        m.drape("gravel", g, dz=.075, step=1.6, color="#a89c86")


def build(cell, m, lod):
    if lod > 1: return
    cls, ok, z, blocks, lanes = _site(cell)
    r = rng(cell, "c56")

    # ---- wheel-tracks worn into the yard along the institute hall's road fronts
    for bid, ei in _TRACKS:
        b = D.by_id[bid]
        e = b.edges[ei]
        p, q = b.ring[ei], b.ring[(ei + 1) % len(b.ring)]
        nx, ny = e["normal"]
        _strip(m, cell, p, q, (nx, ny), 2.4, 16.0, 2.2, blocks, lanes)

    # ---- gravel terrace in front of the fast-food, on its Iliya Beshkov side
    b = D.by_id[_FOOD]
    e = b.edges[6]
    p, q = b.ring[6], b.ring[7]
    nx, ny = e["normal"]
    cx, cy = (p[0] + q[0]) / 2 + nx * 3.4, (p[1] + q[1]) / 2 + ny * 3.4
    if ok(cx, cy):
        pad = Point(cx, cy).buffer(3.6, resolution=20)
        for g in blocks + lanes:
            pad = pad.difference(g)
        pad = shapely.union_all([x for x in getattr(pad, "geoms", [pad]) if x.geom_type == "Polygon" and x.area > 2])
        pad = pad.intersection(cell_box(cell)) if not pad.is_empty else pad
        if not pad.is_empty:
            m.drape("gravel", pad, dz=.08, step=1.8, color="#b0a48c")

    # ---- transformer hut by the gate (the strip west of the gate is yard clipped
    # between the office and the road, so the hut stands 8 m south of the gate in
    # the clear yard, door turned north to the gate)
    hx, hy = 9556.0, -1622.8
    if ok(hx, hy):
        zg = float(ground(hx, hy))
        rot = 0.0
        m.box("concrete", (hx, hy, zg + 1.2), (2.6, 2.0, 2.4), rot, "#b0aca0")
        m.box("concrete", (hx, hy, zg + 2.47), (2.8, 2.2, .14), rot, "#9d9a92")
        ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        dx, dy = -sa * 1.01, ca * 1.01
        m.quad("metal_dark", (hx + dx - ca * .45, hy + dy - sa * .45, zg + .1),
               (hx + dx + ca * .45, hy + dy + sa * .45, zg + .1),
               (hx + dx + ca * .45, hy + dy + sa * .45, zg + 1.9),
               (hx + dx - ca * .45, hy + dy - sa * .45, zg + 1.9), color="#77857b")


def place(cell):
    cls, ok, z, blocks, lanes = _site(cell)
    r = rng(cell, "prop")

    def put(name, x, y, rot, scale=1.0):
        if not ok(x, y):
            found = None
            for rad in (1.5, 3.0, 4.5):
                for k in range(8):
                    a = math.radians(k * 45)
                    xx, yy = x + rad * math.cos(a), y + rad * math.sin(a)
                    if ok(xx, yy): found = (xx, yy); break
                if found: break
            if not found:
                q = R.push_out(x, y, .6)
                if q is None or not ok(*q): return
                found = q
            x, y = found
        yield name, x, y, z(x, y) + .02, rot, scale

    # terrace of the fast-food: two tables and a bench on the gravel pad
    b = D.by_id[_FOOD]
    e = b.edges[6]
    p, q = b.ring[6], b.ring[7]
    nx, ny = e["normal"]
    cx, cy = (p[0] + q[0]) / 2 + nx * 3.4, (p[1] + q[1]) / 2 + ny * 3.4
    ang = math.degrees(math.atan2(ny, nx))
    for (ox, oy) in ((-1.2, -.8), (1.4, .6)):
        ca, sa = math.cos(math.radians(ang + 90)), math.sin(math.radians(ang + 90))
        yield from put("furniture/picnic_table", cx + ca * ox - ny * oy, cy + sa * ox + nx * oy,
                       r.uniform(0, 180), .95 + .1 * r.random())
    yield from put("furniture/bench_iron", cx + ny * 2.2, cy - nx * 2.2, ang + r.uniform(-6, 6), .95)

    # bench and bin at the mapped bus stops
    yield from put("furniture/bench_iron", _STOP[0], _STOP[1], 20.0 + r.uniform(-6, 6), .95)
    yield from put("furniture/bin_steel", _STOP[0] + 1.6, _STOP[1] - .6, r.uniform(0, 360))