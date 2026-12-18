"""c-2_29 (Lyulin 9, west half): courtyards of 956/958/961/962 and the old
houses by the Ernrot street. The map has almost no entrances and no paths in
the courtyards, so the worn gravel desire-lines are synthesised from the
building walls: every non-party wall edge gets a door at its middle and a
path from there to the nearest paved surface or the playground. On top of
that: plank fences in the old houses' yards, a clothes line, kerbed waste
pens around the mapped waste disposal points, flower beds and a sandbox.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from ks import D, cell_box, ground, rng, surfaces

PATH_W = 1.0           # width of the worn gravel desire-lines
PATH_DZ = 0.09         # 3 cm above the grass drape (0.06), no z-fighting
PATH_REACH = 30.0      # a door further than this from any pavement: no path
FENCE_H = 1.5
FENCE_STEP = 2.2
CURB_H = 0.20          # kerb of the waste pens (top stays under 20 cm: not an obstacle)
PEN_L, PEN_W = 4.6, 3.0   # pen length along the road (container row), width across


# ---------------------------------------------------------------- helpers
def _foot(cell):
    return [(b, Polygon(b["ring"])) for b in D.buildings if b["cell"] == cell]


def _targets(sf):
    gs = [sf.get(k) for k in ("pavement", "path_paved", "path_unpaved", "playground")]
    gs = [g for g in gs if g is not None]
    return shapely.union_all(gs) if gs else None


def _doors(foot):
    """(x, y) just outside every non-party wall edge that is long enough for a door"""
    out = []
    for b, _ in foot:
        ring = b["ring"]
        for e in b.get("edges", []):
            if e.get("party", 0.0) > 0.5 or e["len"] < 4.0:
                continue
            p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            nx, ny = e["normal"]
            out.append(((p[0] + q[0]) / 2 + nx * 1.3, (p[1] + q[1]) / 2 + ny * 1.3))
    return out


def _path_net(cell, m, step=2):
    """gravel desire-lines: door -> nearest pavement / playground, kept off the
    carriageway, out of the buildings and off the parking asphalt"""
    from ks import roads as RO
    sf = surfaces(cell)
    tgt = _targets(sf)
    if tgt is None:
        return
    car, park = sf.get("carriageway"), sf.get("parking")
    foot = _foot(cell)
    segs = []
    for b, _ in foot:
        for (x, y) in _doors([(b, None)]):
            if RO.in_lane(x, y, 0.3):
                continue
            q = nearest_points(Point(x, y), tgt)[1]
            d = math.dist((x, y), (q.x, q.y))
            if d < 0.6 or d > PATH_REACH:
                continue
            seg = LineString([(x, y), (q.x, q.y)])
            if car is not None and seg.intersects(car.buffer(0.3)):
                continue
            if any(o.buffer(-0.2).intersects(seg) for _, o in foot if o is not _):
                continue
            segs.append(seg)
    if not segs:
        return
    g = shapely.union_all([s.buffer(PATH_W / 2, cap_style=1) for s in segs])
    for _, o in foot:
        g = g.difference(o.buffer(0.15))
    if car is not None:
        g = g.difference(car.buffer(0.15))
    if park is not None:
        g = g.difference(park)
    g = g.intersection(cell_box(cell))
    if g.is_empty:
        return
    m.drape("gravel", g, PATH_DZ, step=step, color="#c9c1b0")


def _fence(m, a, b, gaps=()):
    """wooden post-and-two-rails fence along a-b, gaps = fractions left open"""
    L = math.dist(a, b)
    if L < 1.2:
        return
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    n = max(1, int(round(L / FENCE_STEP)))

    def P(t):
        return (a[0] + ux * L * t, a[1] + uy * L * t)

    for i in range(n + 1):
        t = i / n
        if any(g0 - 0.03 < t < g1 + 0.03 for g0, g1 in gaps):
            continue
        x, y = P(t)
        m.box("wood", (x, y, ground(x, y) + FENCE_H / 2 - 0.06), (0.09, 0.09, FENCE_H), bottom=False)
    spans, t0 = [], 0.0
    for g0, g1 in sorted(gaps):
        spans.append((t0, g0))
        t0 = g1
    spans.append((t0, 1.0))
    for s0, s1 in spans:
        if s1 - s0 < 0.06:
            continue
        p, q = P(s0), P(s1)
        for zr in (0.45, 1.02):
            m.sweep("wood", [(-0.035, 0), (0.035, 0), (0.035, 0.10), (-0.035, 0.10)],
                    [p, q], z=lambda xs, ys, zr=zr: ground(xs, ys) + zr)


def _pen(m, x, y, cell):
    """kerbed waste pen, open towards the nearest road so no kerb stands in a
    lane: the mapped containers are placed along the road, so the pen is a U
    with its back away from the road"""
    from shapely.ops import nearest_points as _np
    gz = ground(x, y)
    best, bd = (1.0, 0.0), 1e9
    for r in D.in_cell("roads", cell):
        q = _np(Point(x, y), LineString(r["pts"]))[1]
        d = math.dist((x, y), (q.x, q.y))
        if d < bd:
            bd, best = d, (q.x - x, q.y - y)
    n = math.hypot(*best) or 1.0
    ux, uy = best[0] / n, best[1] / n
    vx, vy = -uy, ux
    ang = math.degrees(math.atan2(uy, ux))
    pad = Polygon([(-PEN_L / 2, -PEN_W / 2), (PEN_L / 2, -PEN_W / 2),
                   (PEN_L / 2, PEN_W / 2), (-PEN_L / 2, PEN_W / 2)])
    pad = shapely.affinity.translate(shapely.affinity.rotate(pad, ang, origin=(0, 0)), x, y)
    m.drape("gravel", pad, 0.08, step=2)
    for cu, cv, sx, sy in ((-PEN_L / 2, 0, 0.12, PEN_W), (0, -PEN_W / 2, PEN_L, 0.12), (0, PEN_W / 2, PEN_L, 0.12)):
        bx, by = x + ux * cu + vx * cv, y + uy * cu + vy * cv
        m.box("concrete", (bx, by, ground(bx, by) + CURB_H / 2 - 0.06),
              (sx, sy, CURB_H), rot=ang, bottom=False, color="#b7b3aa")


def _bed(m, x, y, w, h, rot=0.0, n=5):
    """flower bed: soil, kerb edge, a few leaf shrubs"""
    g = Polygon([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)])
    g = shapely.affinity.translate(shapely.affinity.rotate(g, rot, origin=(0, 0)), x, y)
    m.drape("soil", g, 0.10, step=2)
    r = rng(x, y, "bed")
    for i in range(n):
        t = (i + 0.5) / n - 0.5
        u, v = t * (w - 1.2), r.uniform(-h / 2 + 0.5, h / 2 - 0.5)
        cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        px, py = x + u * cr - v * sr, y + u * sr + v * cr
        s = r.uniform(0.5, 0.8)
        z0 = ground(px, py) + 0.08
        for dx, dy in ((1, 0), (0, 1)):
            m.quad("leaf", (px - dx * s, py - dy * s, z0), (px + dx * s, py + dy * s, z0),
                   (px + dx * s, py + dy * s, z0 + s * 1.4), (px - dx * s, py - dy * s, z0 + s * 1.4),
                   uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


PEN_POS = [(-2003.5, 4309.6), (-2099.5, 4317.2), (-2021.3, 4396.7)]


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod >= 2:
        return
    if lod >= 1:
        _path_net(cell, m, step=8)      # far view: only the desire-lines, within the 2500 tri budget
        return
    _path_net(cell, m, step=2)
    # old houses' yards by the west edge (bl. 961/962 corner)
    _fence(m, (-2191.5, 4298.6), (-2175.5, 4297.4), gaps=[(0.42, 0.60)])
    _fence(m, (-2192.6, 4299.0), (-2192.0, 4314.6))
    # clothes line in the front yard, clear of the door path
    for px, py in ((-2190.0, 4295.2), (-2184.6, 4295.0)):
        m.box("wood", (px, py, ground(px, py) + 0.7), (0.07, 0.07, 1.4), bottom=False)
    m.tube("metal_dark", [(-2190.0, 4295.2, ground(-2190.0, 4295.2) + 1.35),
                          (-2184.6, 4295.0, ground(-2184.6, 4295.0) + 1.35)], 0.012, 4)
    for t, col in ((0.30, "#a8b4c0"), (0.62, "#c08a76")):
        px = -2190.0 + 5.4 * t
        py = 4295.2 - 0.2 * t
        zt = ground(px, py) + 1.32
        m.quad("fabric", (px - 0.45, py, zt), (px + 0.45, py, zt),
               (px + 0.42, py, zt - 0.75), (px - 0.42, py, zt - 0.75), color=col)
    for x, y in PEN_POS:
        _pen(m, x, y, cell)
    _bed(m, -2050.0, 4245.5, 5.0, 1.6, rot=-8)
    _bed(m, -2040.0, 4316.0, 4.0, 1.5, rot=0)
    # sandbox inside the mapped playground
    m.drape("sand", Polygon([(-2110.0, 4266.0), (-2104.0, 4266.0), (-2104.0, 4272.0), (-2110.0, 4272.0)]),
            0.085, step=2)


# ---------------------------------------------------------------- place
def place(cell):
    g = ground
    yield "furniture/bench", -2099.5, 4269.5, g(-2099.5, 4269.5) + 0.06, 180.0, 1.0
    yield "furniture/bench", -2024.0, 4292.0, g(-2024.0, 4292.0) + 0.06, 180.0, 1.0
    yield "furniture/bench_iron", -2120.0, 4334.5, g(-2120.0, 4334.5) + 0.06, 270.0, 1.0
    yield "furniture/bike_rack", -2030.0, 4288.0, g(-2030.0, 4288.0) + 0.06, 0.0, 1.0
    yield "furniture/bike_rack", -2085.0, 4300.0, g(-2085.0, 4300.0) + 0.06, 90.0, 1.0
    yield "furniture/bell_green", -2022.0, 4252.0, g(-2022.0, 4252.0) + 0.06, 45.0, 1.0
    yield "furniture/picnic_table", -2106.0, 4278.0, g(-2106.0, 4278.0) + 0.06, 30.0, 1.0
    yield "furniture/cabinet_s", -2096.0, 4260.0, g(-2096.0, 4260.0) + 0.06, 90.0, 1.0
    yield "furniture/cabinet_s", -2155.0, 4300.0, g(-2155.0, 4300.0) + 0.06, 0.0, 1.0