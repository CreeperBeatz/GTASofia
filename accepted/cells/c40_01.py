"""Cell c40_01 (Младост 1, north-west of the Боян Дановски / Въртопо cross): the
back sides of бл. 87/89/90/91 and the little park with the sculpture "Жена",
the football pitch and the café "The XperimenT" in its shed. Here: gravel
desire-lines from every staircase door to the service road, the paved square
around the sculpture with benches, a bench under the trees by the pitch, the
pitch gate path, and the café terrace with its tables in the yard."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

try:
    from signs import resolve as _sresolve, sign_uv as _ssign_uv
except Exception:
    _sresolve = _ssign_uv = None

GRAVEL_Z = 0.09          # above the grass drape (0.06), reads as a worn path
PAVE_Z = 0.12            # the sculpture square
CAFE_Z = 0.10            # café terrace pad
_PATH_W = 1.6
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
ROADY = ("primary", "secondary", "tertiary", "residential", "service",
         "unclassified", "living_street", "pedestrian")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _obstacles(cell):
    """buildings, roads and paved surfaces: desire-lines are cut away from all of them"""
    x0, y0, x1, y1 = cell_box(cell).bounds
    obs = [Polygon(b.ring).buffer(0.4) for b in D.buildings
           if x0 - 60 <= b.centre[0] <= x1 + 60 and y0 - 60 <= b.centre[1] <= y1 + 60]
    for rd in D.in_cell("roads", cell):
        if rd["kind"] not in ROADY:
            continue
        w = rd.get("width") or 3.0
        obs.append(LineString([(p[0], p[1]) for p in rd["pts"]]).buffer(w / 2 + 0.4))
    sf = surfaces(cell)
    for k in ("pavement", "path_paved"):
        g = sf.get(k)
        if g is not None and not g.is_empty:
            obs.append(g.buffer(0.05))
    return shapely.union_all(obs)


def _ribbon(m, pts, w, mat, tint, dz, step, obs, cb):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(cb).difference(obs)
    for gg in getattr(g, "geoms", [g]):
        if not gg.is_empty and gg.area > 0.5:
            m.drape(mat, gg, dz, step, tint)


def _door_path(m, cell, obs, cb, step, r, x, y, nx, ny, maxd=26.0):
    """gravel desire-line from a staircase door towards the nearest road,
    only when the door faces it and the line stays inside the cell"""
    if not (cb.buffer(-1.5).covers(Point(x, y))):
        return
    best, bd = None, 1e9
    for rd in D.in_cell("roads", cell):
        if rd["kind"] not in ROADY:
            continue
        ln = LineString([(p[0], p[1]) for p in rd["pts"]])
        d = ln.distance(Point(x, y))
        if d < bd:
            bd, best = d, ln.interpolate(ln.project(Point(x, y)))
    if best is None or bd > maxd:
        return
    tx, ty = best.x - x, best.y - y
    if (tx * nx + ty * ny) / max(math.hypot(tx, ty), 1e-6) < 0.3:
        return                                    # the door faces away from it
    mx, my = x + tx * 0.55, y + ty * 0.55
    L = math.hypot(tx, ty) or 1.0
    off = r.uniform(-0.7, 0.7)
    pts = [(x + nx * 0.4, y + ny * 0.4),
           (mx - ty / L * off, my + tx / L * off),
           (x + tx, y + ty)]
    _ribbon(m, pts, _PATH_W, "gravel", "#c3b9a3", GRAVEL_Z, step, obs, cb)


def _table(m, x, y, z):
    """round café table: disc top, slim pedestal, flat foot"""
    m.revolve("metal", [(0, 0), (0.20, 0), (0.20, 0.03), (0.045, 0.05), (0.045, 0.70),
                        (0.07, 0.71), (0.36, 0.72), (0.36, 0.75), (0, 0.75)],
              (x, y, z), 10, "#8b877e")


def _chair(m, x, y, z, rot, color):
    """simple metal café chair, sitter looks along +x at rot 0"""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
    m.box("plastic", (x, y, z + 0.44), (0.36, 0.36, 0.035), rot, color)
    for u, v in ((-0.15, -0.15), (0.15, -0.15), (0.15, 0.15), (-0.15, 0.15)):
        px, py = P(u, v)
        m.tube("metal_dark", [(px, py, z), (px, py, z + 0.43)], 0.014, 4)
    for v in (-0.16, 0.16):
        px, py = P(-0.17, v)
        m.tube("metal_dark", [(px, py, z + 0.43), (px, py, z + 0.86)], 0.014, 4)
    a, b = P(-0.17, -0.16), P(-0.17, 0.16)
    m.quad("plastic", (*a, z + 0.62), (*b, z + 0.62), (*b, z + 0.84), (*a, z + 0.84), color)
    m.quad("plastic", (*b, z + 0.62), (*a, z + 0.62), (*a, z + 0.655), (*b, z + 0.655), color)


def _aboard(m, x, y, z, rot, uv, key):
    """A-frame chalk board leaning 15 degrees, front towards rot"""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    ax, ay = -sa, ca                              # panel axis (across)
    nx, ny = ca, sa                               # front normal
    hw, h = 0.30, 0.92
    lean = 0.24                                   # top edge this far forward
    def P(s, zz, off):
        o = off - lean * zz / h
        return (x + ax * s * hw + nx * o, y + ay * s * hw + ny * o, z + zz)
    mat, col = ("sign", None) if uv else ("plastic", "#3c463e")
    m.quad(mat, P(-1, 0, 0.02), P(1, 0, 0.02), P(1, h, 0.02), P(-1, h, 0.02), col, uv)
    if not uv:
        m.quad("flat", P(-1, 0.18, 0.045), P(1, 0.18, 0.045), P(1, 0.72, 0.045), P(-1, 0.72, 0.045), "#c9c4b2")
    m.quad(mat, P(-1, 0, -0.02), P(-1, h, -0.02), P(-1, h, -0.02 - lean * 0), P(-1, 0, -0.02), col or "#4a443c")
    for s in (-1, 1):
        m.tube("wood", [P(s, 0, 0.02), P(s, h, 0.02)], 0.02, 4, "#6d5b43")
    m.tube("wood", [P(-1, h, 0.02), P(1, h, 0.02)], 0.02, 4, "#6d5b43")


def _fascia_uv(key):
    if _sresolve is None:
        return None
    try:
        k = _sresolve(key)
        return _ssign_uv(k) if k else None
    except Exception:
        return None


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    cb = cell_box(cell)
    obs = _obstacles(cell)

    # ---- desire-lines from the staircase doors of бл. 87, 89, 90, 91, 91Б
    for b in D.buildings:
        if b.cell != cell or b.kind not in ("apartments",):
            continue
        for e in (b.entrances or []):
            ring = b.ring
            k = e["edge"] % len(ring)
            p, q = ring[k], ring[(k + 1) % len(ring)]
            dx, dy = q[0] - p[0], q[1] - p[1]
            L = math.hypot(dx, dy) or 1.0
            t = min(max(e["at"], 0.0), L)
            x, y = p[0] + dx * t / L, p[1] + dy * t / L
            _door_path(m, cell, obs, cb, step, r, x, y, dy / L, -dx / L)

    # ---- worn path from the footway to the pitch gate at its south-west corner
    _ribbon(m, [(6292.8, -1274.2), (6300.0, -1273.2), (6309.4, -1271.2)],
            1.3, "gravel", "#c3b9a3", GRAVEL_Z, step, obs, cb)

    # ---- paved square around the sculpture "Жена" (statue itself is placed by furniture)
    ax, ay = 6367.08, -1261.33
    g = Point(ax, ay).buffer(3.2, 16).intersection(cb).difference(obs)
    for gg in getattr(g, "geoms", [g]):
        if not gg.is_empty and gg.area > 0.5:
            m.drape("paving", gg, PAVE_Z, step, "#b7b0a0")

    if lod == 0:
        # ---- café terrace of "The XperimenT" in front of its shed (edge 5 of the ring)
        shed = D.by_id["m2633318797"]
        ring = shed.ring
        p, q = ring[5], ring[0]                   # edge 5 -> 0, the restaurant front
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1.0
        d, n = (dx / L, dy / L), (dy / L, -dx / L)
        rot = math.degrees(math.atan2(d[1], d[0]))
        shed_poly = Polygon(ring)
        def free(x, y):
            return (not shed_poly.buffer(0.3).covers(Point(x, y)) and not R.in_lane(x, y, 0.4)
                    and cb.buffer(-1.0).covers(Point(x, y)))
        # concrete pad along the front
        pad = Polygon([(p[0] + n[0] * 0.5, p[1] + n[1] * 0.5),
                       (q[0] + n[0] * 0.5, q[1] + n[1] * 0.5),
                       (q[0] + n[0] * 3.4, q[1] + n[1] * 3.4),
                       (p[0] + n[0] * 3.4, p[1] + n[1] * 3.4)])
        pad = pad.intersection(cb).difference(shed_poly.buffer(0.25))
        for gg in getattr(pad, "geoms", [pad]):
            if not gg.is_empty and gg.area > 0.5:
                m.drape("concrete", gg, CAFE_Z, 2, "#a9a59d")
        # three round tables with two chairs each, standing on the pad
        for u, off in ((1.4, 1.7), (3.3, 2.5), (5.2, 1.8)):
            x, y = p[0] + d[0] * u + n[0] * off, p[1] + d[1] * u + n[1] * off
            if not free(x, y):
                continue
            z = float(ground(x, y)) + CAFE_Z
            _table(m, x, y, z)
            for s in (-1, 1):
                cx, cy = x - n[0] * 0.0 + d[0] * s * 0.72, y + d[1] * s * 0.72
                if not free(cx, cy):
                    continue
                _chair(m, cx, cy, z, math.degrees(math.atan2(y - cy, x - cx)),
                       "#5f6b63" if s < 0 else "#6d6257")
        # A-board with the café name, near the door
        bx, by = p[0] + d[0] * 0.4 + n[0] * 1.1, p[1] + d[1] * 0.4 + n[1] * 1.1
        if free(bx, by):
            _aboard(m, bx, by, float(ground(bx, by)) + CAFE_Z,
                    math.degrees(math.atan2(n[1], n[0])) + 180, _fascia_uv("The XperimenT"), "The XperimenT")


def place(cell):
    sf = surfaces(cell)
    cb = cell_box(cell)
    hs = [Polygon(b.ring) for b in D.buildings if b.cell == cell]
    r = rng(cell, "props")

    def ok(x, y, margin=1.2):
        if not cb.buffer(-margin).covers(Point(x, y)):
            return False
        if R.in_lane(x, y, 0.4):
            return False
        if _cls(sf, x, y) in ("pitch", "playground", "parking"):
            return False
        return not any(p.covers(Point(x, y)) for p in hs)

    def face(x, y, tx, ty):
        return round(math.degrees(math.atan2(ty - y, tx - x)), 1)

    # ---- benches on the sculpture square, facing the statue
    ax, ay = 6367.08, -1261.33
    for (bx, by) in ((6364.6, -1263.2), (6369.8, -1259.6)):
        if ok(bx, by):
            yield "furniture/bench_iron", bx, by, round(float(ground(bx, by)) + PAVE_Z, 2), face(bx, by, ax, ay), 1.0
    # ---- bin on the square edge
    if ok(6365.2, -1262.8):
        yield "furniture/bin_steel", 6365.2, -1262.8, round(float(ground(6365.2, -1262.8)) + PAVE_Z, 2), r.uniform(0, 360), 1.0

    # ---- benches under the three trees by the pitch
    for (bx, by, tx, ty) in ((6356.6, -1257.2, 6357.5, -1257.8),
                             (6353.9, -1267.6, 6354.8, -1268.2),
                             (6328.8, -1237.0, 6329.9, -1237.6)):
        if ok(bx, by):
            yield "furniture/bench", bx, by, round(_z(sf, bx, by), 2), face(bx, by, tx, ty) + r.uniform(-6, 6), 0.95 + 0.1 * r.random()

    # ---- bench by the pitch corner, looking over the footway at the pitch
    if ok(6356.8, -1245.0):
        yield "furniture/bench_iron", 6356.8, -1245.0, round(_z(sf, 6356.8, -1245.0), 2), face(6356.8, -1245.0, 6330.5, -1252.7), 1.0

    # ---- bins: by the pitch gate and by the café
    if ok(6294.2, -1275.2):
        yield "furniture/bin_steel", 6294.2, -1275.2, round(_z(sf, 6294.2, -1275.2), 2), r.uniform(0, 360), 1.0
    if ok(6325.5, -1201.6):
        yield "furniture/bin_steel", 6325.5, -1201.6, round(float(ground(6325.5, -1201.6)) + CAFE_Z, 2), r.uniform(0, 360), 1.0