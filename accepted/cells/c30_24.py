"""Streets and courtyards of c30_24: the car-service row, the OMV station, the market and
the wood edge.

The transportation sheds line the south side of the quarter with their backs to the roads,
the OMV station (shop w365090828 + canopy w365090829) sits at the north-east corner, the
market hall w166925762 at the north-west and a strip of wood runs along the east. Four scenes:

- the gas station: two low concrete pump islands and oil stains on the apron. The canopy is
  itself a building for the checker, so nothing taller than 20 cm goes under it — the pumps
  themselves stay flat pads with painted stop lines;
- the market hall: crates, trash bags and a worn track on its forecourt;
- the car-service row: oil stains, pallet stacks and drums along the back walls of the sheds,
  away from the doors;
- the wood edge: benches and bins where the quarter meets the trees, and the front gardens of
  the two village houses on the west.

Everything is checked point by point against the lanes and the building footprints before it
is added.

lod0.  lod1: only the worn tracks stay readable.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- colours --------------------------------------------------------------
SOIL = "#9aa2ac"
SOIL_D = "#848c96"
DIRT = "#a89a86"
WOOD = "#7a6248"
WOOD2 = "#8a7256"
WIRE = "#8f9498"
HEDGE_C = "#4e6a42"
ROW = "#556e3e"
FLOWER = ("#a8543f", "#c9a83f", "#7d5a8c", "#b86a4a", "#c05a6a")
CLOTH = ("#c8c2b4", "#a9b4c0", "#b06a52", "#7d8d9c", "#c9b45f", "#8a9478", "#d8d2c4", "#6f7f92")
POLE = "#8f9498"
OIL = "#5c584e"
PALLET = "#8a7256"
DRUM = ("#7a4a3a", "#4a5a68", "#8c4636", "#5a6a52")
BAG = "#26262a"
CONC = "#8a8880"
CONC_D = "#7c7a74"
MARK = "#d8d4c8"

BX = cell_box("c30_24")
SF = surfaces("c30_24")
BLD = [shapely.Polygon(b.ring) for b in D.in_cell("buildings", "c30_24")]
BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
SOFT = ("grass", "yard", "path_unpaved", "bare", "industrial", "paving", "paving_slab")


def _cls(x, y):
    p = Point(x, y)
    for k in BLOCK:
        g = SF.get(k)
        if g is not None and g.covers(p):
            return k
    for k, g in SF.items():
        if k not in BLOCK and g is not None and g.covers(p):
            return k
    return None


def _free(x, y, margin=1.0, lane=1.4, soft=SOFT):
    """Inside the cell, off the roads and off the buildings, on soft ground."""
    if not (BX.bounds[0] + 2 < x < BX.bounds[2] - 2 and BX.bounds[1] + 2 < y < BX.bounds[3] - 2):
        return False
    p = Point(x, y)
    for b in BLD:
        if b.buffer(margin).covers(p):
            return False
    if R.in_lane(x, y, lane):
        return False
    return _cls(x, y) in soft


def _line_free(pts, margin=0.5, lane=0.8, soft=SOFT):
    ln = LineString(pts)
    if ln.length < 0.5:
        return False
    n = max(2, int(ln.length / 1.5) + 1)
    for s in np.linspace(0, ln.length, n):
        q = ln.interpolate(float(s))
        if not _free(q.x, q.y, margin=margin, lane=lane, soft=soft):
            return False
    return True


def _inb(x, y, k=0.5):
    return BX.bounds[0] + k < x < BX.bounds[2] - k and BX.bounds[1] + k < y < BX.bounds[3] - k


def _z(x, y):
    return float(ground(x, y))


# ---- small pieces ----------------------------------------------------------
def _dirt_path(m, pts, w=1.5, color=SOIL):
    ln = LineString(pts)
    if ln.length < 1.5:
        return
    m.drape("soil", ln.buffer(w / 2, cap_style=2, join_style=2), 0.08, step=2.0, color=color)


def _flowerbed(m, x, y, ang, r):
    ca, sa = math.cos(ang), math.sin(ang)
    z = _z(x, y)
    L, W = 1.7, 0.7
    ring = [(x + ca * u - sa * v, y + sa * u + ca * v) for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
    if not all(_free(px, py, margin=0.3, lane=0.6) for px, py in ring):
        return
    m.polygon("soil", ring, z + 0.03, color=SOIL_D)
    for i in range(4):
        u0, v0 = ring[i]
        u1, v1 = ring[(i + 1) % 4]
        m.box("hedge", ((u0 + u1) / 2, (v0 + v1) / 2, z + 0.16), (math.dist((u0, v0), (u1, v1)) + 0.06, 0.14, 0.3),
              rot=math.degrees(math.atan2(v1 - v0, u1 - u0)), color=HEDGE_C)
    for i in range(r.randint(4, 7)):
        u, v = r.uniform(-L / 2 + 0.15, L / 2 - 0.15), r.uniform(-W / 2 + 0.1, W / 2 - 0.1)
        px, py = x + ca * u - sa * v, y + sa * u + ca * v
        m.quad("leaf", (px - 0.07, py, z + 0.05), (px + 0.07, py, z + 0.05), (px + 0.05, py, z + 0.32), (px - 0.05, py, z + 0.32), color=r.choice(FLOWER))


def _clothes(m, x, y, ang, L, r):
    ca, sa = math.cos(ang), math.sin(ang)
    z = _z(x, y)
    a = (x - ca * L / 2, y - sa * L / 2)
    b = (x + ca * L / 2, y + sa * L / 2)
    if not all(_free(px, py, margin=0.5, lane=1.0) for px, py in (a, (x, y), b)):
        return
    a = (*a, z + 2.3)
    b = (*b, z + 2.3)
    for p in (a, b):
        m.tube("metal", [[p[0], p[1], z - 0.05], [p[0], p[1], z + 2.35]], 0.04, 6, color=POLE)
    pts = [[a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] - 0.2 * math.sin(math.pi * t)] for t in np.linspace(0, 1, 7)]
    m.tube("metal_dark", pts, 0.012, sides=4, color="#4a4a48", caps=False)
    for i in range(r.randint(3, 6)):
        j = min(int(r.uniform(0.08, 0.92) * 6), 5)
        px, py, pz = pts[j]
        wd, hh = r.uniform(0.6, 1.1), r.uniform(0.8, 1.3)
        du = np.array([-sa, ca]) * wd / 2
        sway = r.uniform(-0.12, 0.12)
        m.quad("fabric", (px + du[0], py + du[1], pz - 0.03), (px - du[0], py - du[1], pz - 0.03),
               (px - du[0] + sway, py - du[1] + sway, pz - hh), (px + du[0] + sway, py + du[1] + sway, pz - hh), color=r.choice(CLOTH))


def _garden(m, x, y, ang, r):
    ca, sa = math.cos(ang), math.sin(ang)
    z = _z(x, y)
    P = lambda u, v: (x + ca * u - sa * v, y + sa * u + ca * v)
    L, W = 3.4, 2.4
    ring = [P(-L / 2, -W / 2), P(L / 2, -W / 2), P(L / 2, W / 2), P(-L / 2, W / 2)]
    if not all(_free(px, py, margin=0.5, lane=1.0) for px, py in ring):
        return
    m.polygon("soil", ring, z + 0.03, color=SOIL_D)
    deg = math.degrees(ang)
    for u, v in ((-L / 2, -W / 2), (0, -W / 2), (L / 2, -W / 2), (-L / 2, W / 2), (0, W / 2), (L / 2, W / 2)):
        px, py = P(u, v)
        m.box("wood", (px, py, z + 0.5), (0.07, 0.07, 1.0), rot=deg, color=WOOD)
    for (u0, v0), (u1, v1) in (((-L / 2, -W / 2), (L / 2, -W / 2)), ((-L / 2, W / 2), (L / 2, W / 2)),
                                ((-L / 2, -W / 2), (-L / 2, W / 2)), ((L / 2, -W / 2), (L / 2, W / 2))):
        a, b = P(u0, v0), P(u1, v1)
        for h in (0.4, 0.8):
            m.box("wood", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + h), (math.dist(a, b) + 0.05, 0.04, 0.05), rot=deg, color=WOOD2)
    for v in (-W / 4, W / 4):
        a, b = P(-L / 2 + 0.3, v), P(L / 2 - 0.3, v)
        m.box("hedge", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + 0.13), (L - 0.6, 0.34, 0.26), rot=deg, color=ROW)


def _fence(m, pts, r, gate_at=None, gate_w=2.2):
    pts = [p for p in pts if _inb(p[0], p[1], 0.3)]
    if len(pts) < 2:
        return
    ln = LineString(pts)
    L = ln.length
    if L < 0.8:
        return
    n = max(2, int(round(L / 2.4)) + 1)
    ss = np.linspace(0, L, n)
    samples = [(float(ln.interpolate(float(s)).x), float(ln.interpolate(float(s)).y)) for s in ss]
    samples += [(float(ln.interpolate(float((a + b) / 2)).x), float(ln.interpolate(float((a + b) / 2)).y)) for a, b in zip(ss[:-1], ss[1:])]
    if not all(_free(px, py, margin=0.4, lane=0.7) for px, py in samples):
        return
    boards = r.random() < 0.4
    for s in ss:
        if gate_at is not None and abs(s - gate_at * L) < gate_w / 2:
            continue
        q = ln.interpolate(float(s))
        m.box("wood", (q.x, q.y, _z(q.x, q.y) + 0.55), (0.08, 0.08, 1.15), color=WOOD)
    for a, b in zip(ss[:-1], ss[1:]):
        if gate_at is not None and a < gate_at * L < b:
            continue
        pa, pb = ln.interpolate(float(a)), ln.interpolate(float(b))
        za, zb = _z(pa.x, pa.y), _z(pb.x, pb.y)
        ang = math.degrees(math.atan2(pb.y - pa.y, pb.x - pa.x))
        mx, my = (pa.x + pb.x) / 2, (pa.y + pb.y) / 2
        if boards:
            for h in (0.35, 0.72, 1.05):
                m.box("wood", (mx, my, (za + zb) / 2 + h), (L / (n - 1) + 0.05, 0.03, 0.14), rot=ang, color=WOOD2)
        else:
            for h in (0.5, 0.95):
                m.tube("metal", [[pa.x, pa.y, za + h], [pb.x, pb.y, zb + h]], 0.012, 4, WIRE, caps=False)


def _house_plot(m, b, r):
    ring = b.ring
    poly = shapely.Polygon(ring)
    for e in b.edges:
        if e.get("party", 0) > 0.5 or not e.get("road"):
            continue
        i = e["i"]
        a, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
        L = float(np.hypot(*(q - a)))
        if L < 3:
            continue
        d = (q - a) / L
        n = np.array(e["normal"], float)
        mid0 = (a + q) / 2
        if poly.covers(Point(*(mid0 + n * 0.5))):
            n = -n
        off, ext = 3.2, 2.0
        p0 = a + n * off - d * ext
        p1 = q + n * off + d * ext
        gate = 0.5 + r.uniform(-0.12, 0.12)
        _fence(m, [(p0[0], p0[1]), (p1[0], p1[1])], r, gate_at=gate)
        gp = LineString([(p0[0], p0[1]), (p1[0], p1[1])]).interpolate(gate * float(np.hypot(*(p1 - p0))))
        door = (a + q) / 2 + n * 0.6
        end = (door[0] - n[0] * 0.7, door[1] - n[1] * 0.7)
        path = [(gp.x, gp.y), (end[0], end[1])]
        if _line_free(path, margin=0.3, lane=0.6, soft=SOFT + ("pavement",)):
            _dirt_path(m, path, w=1.2)
        if r.random() < 0.7:
            fx, fy = float(door[0]) + d[0] * 1.8, float(door[1]) + d[1] * 1.8
            if _free(fx, fy, margin=0.3, lane=0.8):
                _flowerbed(m, fx, fy, math.atan2(d[1], d[0]), rng((b["id"], e["i"]), "bed"))


def _backyard(m, b, r):
    poly = shapely.Polygon(b.ring)
    c = np.array(poly.centroid.coords[0])
    best, bn = 1e18, None
    for rd in D.in_cell("roads", "c30_24"):
        if len(rd["pts"]) < 2:
            continue
        ln = LineString(rd["pts"])
        dd = ln.distance(Point(c))
        if dd < best:
            q = nearest_points(Point(c), ln)[1]
            best, bn = dd, np.array([q.x, q.y]) - c
    if bn is None or best < 6:
        return
    bn = -bn / np.linalg.norm(bn)
    x, y = c + bn * 6.5
    ang = math.atan2(bn[1], bn[0]) + math.pi / 2
    if all(_free(x + math.cos(ang) * t, y + math.sin(ang) * t, margin=0.6, lane=1.2) for t in (-3, 0, 3)):
        _clothes(m, float(x), float(y), ang, r.uniform(6, 8.5), rng((b["id"], "cloth")))
    else:
        x, y = c + bn * 4.5
        if _free(x, y, margin=0.6, lane=1.2):
            _clothes(m, float(x), float(y), ang, 6.0, rng((b["id"], "cloth")))
    x, y = c + bn * 4.2 + np.array([-bn[1], bn[0]]) * 4.5
    if _free(x, y, margin=0.8, lane=1.2):
        _garden(m, float(x), float(y), ang + r.uniform(-0.2, 0.2), rng((b["id"], "garden")))


def _workshop(m, b, r, back_only=True):
    """Oil stains, pallets and drums along a shed's yard-facing wall.
    back_only: prefer walls that do not face a road, so the clutter stays out of the doors."""
    ring = b.ring
    poly = shapely.Polygon(ring)
    cands, fallback = [], []
    for e in b.edges:
        i = e["i"]
        a, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
        L = float(np.hypot(*(q - a)))
        if L < 6:
            continue
        n = np.array(e["normal"], float)
        mid = (a + q) / 2
        if poly.covers(Point(*(mid + n * 1.5))):
            n = -n
        u = (q - a) / L
        lane = 1.6 if not e.get("road") else 2.6
        if not all(_free(mid[0] + u[0] * s + n[0] * 2.2, mid[1] + u[1] * s + n[1] * 2.2, margin=1.2, lane=lane,
                         soft=SOFT + ("paving", "paving_slab")) for s in (-L / 2 + 1, -L / 4, 0, L / 4, L / 2 - 1)):
            continue
        rec = (L, mid[0] + n[0] * 2.2, mid[1] + n[1] * 2.2, math.atan2(q[1] - a[1], q[0] - a[0]))
        (fallback if e.get("road") else cands).append(rec)
    pool = cands if (cands or not back_only) else fallback
    if not pool:
        return
    pool.sort(reverse=True)
    L, x, y, ang = pool[0]
    ca, sa = math.cos(ang), math.sin(ang)
    rad = r.uniform(1.0, 1.6)
    if all(_free(x + sx * rad, y + sy * rad, margin=0.5, lane=1.2, soft=SOFT) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))):
        m.drape("soil", shapely.Point(x, y).buffer(rad, resolution=8), 0.045, step=2.0, color=OIL)
    for k in range(r.randint(2, 4)):
        u = r.uniform(-L / 2 + 1.5, L / 2 - 1.5)
        px, py = x + ca * u, y + sa * u
        rot = math.radians(ang)
        corners = [(px + math.cos(rot) * du - math.sin(rot) * dv, py + math.sin(rot) * du + math.cos(rot) * dv)
                   for du, dv in ((-0.6, -0.5), (0.6, -0.5), (0.6, 0.5), (-0.6, 0.5))]
        if not all(_free(cx, cy, margin=0.4, lane=1.2, soft=SOFT) for cx, cy in corners):
            continue
        zz = _z(px, py)
        for s in range(r.randint(2, 5)):
            m.box("wood", (px, py, zz + 0.05 + s * 0.12), (1.15, 0.95, 0.10), rot=math.degrees(ang) + r.uniform(-8, 8), color=PALLET)
    for k in range(r.randint(1, 3)):
        u = r.uniform(-L / 2 + 1.2, L / 2 - 1.2)
        px, py = x + ca * u + r.uniform(-0.4, 0.4), y + sa * u + r.uniform(-0.4, 0.4)
        if not all(_free(px + du, py + dv, margin=0.45, lane=1.2, soft=SOFT) for du, dv in ((0.3, 0), (-0.3, 0), (0, 0.3), (0, -0.3))):
            continue
        zz = _z(px, py)
        m.revolve("metal_dark", [(0.29, 0), (0.29, 0.85), (0.27, 0.88), (0, 0.88)], (px, py, zz), 10, color=r.choice(DRUM))


def _crate_stack(m, x, y, ang, r):
    if not all(_free(x + du, y + dv, margin=0.3, lane=1.0) for du, dv in ((0.35, 0.35), (-0.35, 0.35), (0.35, -0.35), (-0.35, -0.35))):
        return
    z = _z(x, y)
    for s in range(r.randint(1, 3)):
        m.box("plastic", (x, y, z + 0.11 + s * 0.24), (0.6, 0.4, 0.22),
              rot=math.degrees(ang) + r.uniform(-6, 6),
              color=r.choice(("#6a7a52", "#7a5a42", "#5a6a78", "#8a8a82")))


def _trashbag(m, x, y, r):
    if not _free(x, y, margin=0.4, lane=1.0):
        return
    for k in range(r.randint(1, 3)):
        px = x + r.uniform(-0.5, 0.5)
        py = y + r.uniform(-0.5, 0.5)
        if not _free(px, py, margin=0.3, lane=0.8):
            continue
        h = r.uniform(0.5, 0.75)
        m.revolve("plastic", [(0.0, 0.0), (0.28, 0.06), (0.30, h * 0.55), (0.18, h * 0.9), (0.0, h)],
                  (px, py, _z(px, py)), 8, color=BAG)


# ---------------------------------------------------------------- the scenes
CANOPY = Polygon([(4350.9, 3380.6), (4359.2, 3368.7), (4369.3, 3375.9), (4371.5, 3372.9),
                  (4386.8, 3383.9), (4376.1, 3398.7)])


def gas_station(m):
    """Pump islands and stains under the OMV canopy. The canopy is a building for the
    checker, so everything here stays under 20 cm: flat concrete islands, painted
    stop lines and oil stains on the apron."""
    r = rng("c30_24", "omv")
    shop = Polygon(D.by_id["w365090828"].ring)
    for ix, iy, rot in ((4362.0, 3378.0, 32.0), (4370.0, 3384.0, 32.0)):
        # the whole island must sit under the canopy and off the service lane
        pts = [(ix + math.cos(math.radians(rot)) * du - math.sin(math.radians(rot)) * dv,
                iy + math.sin(math.radians(rot)) * du + math.cos(math.radians(rot)) * dv)
               for du, dv in ((2.3, 0.25), (-2.3, 0.25), (-2.3, -0.25), (2.3, -0.25))]
        if not all(CANOPY.covers(Point(px, py)) for px, py in pts):
            continue
        if any(R.in_lane(px, py, 0.2) for px, py in pts):
            continue
        z = _z(ix, iy)
        # flat concrete island: a drape follows the terrain, so every vertex stays
        # under the 20 cm exemption the checker applies below the canopy
        isl = Polygon(pts)
        m.drape("concrete", isl, 0.15, step=1.0, color=CONC)
        # painted stop line across the island top, 2 cm above the concrete
        ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        mk = Polygon([(ix + ca * du - sa * dv, iy + sa * du + ca * dv)
                      for du, dv in ((2.1, 0.045), (-2.1, 0.045), (-2.1, -0.045), (2.1, -0.045))])
        m.drape("marking", mk, 0.17, step=1.0, color=MARK)
    # oil stains on the apron, flat drapes
    for x, y, rad in ((4364, 3376, 1.3), (4373, 3387, 1.1), (4358, 3372, 1.5)):
        if not CANOPY.covers(Point(x, y)):
            continue
        if R.in_lane(x, y, 0.5):
            continue
        m.drape("asphalt_old", shapely.Point(x, y).buffer(rad, resolution=8), 0.03, step=2.0, color=OIL)
    # worn track from the shop's NE corner round to the islands (outside the shop walls)
    track = [(4358.0, 3373.0), (4361.0, 3376.0), (4363.0, 3378.5)]
    if not shop.covers(Point(4358.0, 3373.0)) and all(not R.in_lane(px, py, 0.4) for px, py in track):
        _dirt_path(m, track, w=1.6, color=DIRT)


def market(m):
    """Crates, bags and a worn track on the market hall's forecourt."""
    r = rng("c30_24", "mkt")
    for x, y in ((4287.0, 3377.0), (4291.5, 3377.5), (4284.0, 3379.0), (4294.0, 3379.5)):
        if _free(x, y, margin=0.5, lane=1.2):
            _crate_stack(m, x, y, r.uniform(0, 3.14), rng((x, y), "crate"))
    _trashbag(m, 4289.0, 3376.0, rng((4289, 3376), "bag"))
    _trashbag(m, 4293.0, 3376.5, rng((4293, 3376.5), "bag"))
    track = [(4285.0, 3375.0), (4289.0, 3374.0), (4293.0, 3375.0)]
    if _line_free(track, margin=0.6, lane=1.0):
        _dirt_path(m, track, w=1.6, color=DIRT)


def wood_edge(m):
    """A worn path along the tree line and a couple of benches — for the walk home."""
    path = [(4370.0, 3325.0), (4372.0, 3332.0), (4373.0, 3340.0), (4376.0, 3347.0)]
    if _line_free(path, margin=0.6, lane=1.0, soft=SOFT + ("wood",)):
        _dirt_path(m, path, w=1.4, color=DIRT)


def build(cell, m, lod):
    if lod > 1:
        return
    if lod == 1:                              # far away: only the worn tracks stay readable
        for pts in (((4285.0, 3375.0), (4289.0, 3374.0), (4293.0, 3375.0)),
                    ((4370.0, 3325.0), (4372.0, 3332.0), (4373.0, 3340.0), (4376.0, 3347.0))):
            if all(_inb(x, y, 1.0) and not R.in_lane(x, y, 1.0) for x, y in pts):
                _dirt_path(m, pts, w=1.6, color=DIRT)
        return
    gas_station(m)
    market(m)
    wood_edge(m)
    # village-house front gardens on the west
    HOUSE = ("house", "detached", "semidetached_house", "bungalow", "yes")
    for b in D.in_cell("buildings", "c30_24"):
        lv = b.get("levels") or 0
        kind = b.get("kind")
        if lv <= 2 and kind in HOUSE and b.get("area", 0) < 320:
            _house_plot(m, b, rng((b["id"], "plot")))
            if kind in ("house", "detached", "yes"):
                _backyard(m, b, rng((b["id"], "yard")))
    # car-service row: clutter on the back walls
    for b in D.in_cell("buildings", "c30_24"):
        if b.get("kind") in ("industrial", "transportation"):
            _workshop(m, b, rng((b["id"], "ws")))


def place(cell):
    """Furniture the engine places itself: bins at the station, benches on the wood edge,
    a bench and a bin in the modern block's yard."""
    out = []
    r = rng(cell, "place")
    # OMV: bins at the open south corner of the shop, away from the pumps
    for x, y in ((4352.0, 3355.5), (4353.5, 3354.8)):
        if _free(x, y, margin=0.5, lane=0.8):
            out.append(("furniture/bin_steel", x, y, _z(x, y) + 0.06, r.uniform(0, 360), 1.0))
    # wood edge: two benches facing the trees
    for x, y, rot in ((4372.0, 3340.0, 95.0), (4368.0, 3326.0, 80.0)):
        if _free(x, y, margin=0.6, lane=1.0, soft=SOFT + ("wood",)):
            out.append(("furniture/bench_iron", x, y, _z(x, y) + 0.06, rot + r.uniform(-5, 5), 1.0))
    # modern block (w315686050): bench and bin in its front yard
    if _free(4352.0, 3295.0, margin=0.6, lane=1.0):
        out.append(("furniture/bench_iron", 4352.0, 3295.0, _z(4352.0, 3295.0) + 0.06, 170.0 + r.uniform(-5, 5), 1.0))
    if _free(4353.5, 3295.8, margin=0.5, lane=0.8):
        out.append(("furniture/bin_steel", 4353.5, 3295.8, _z(4353.5, 3295.8) + 0.06, r.uniform(0, 360), 1.0))
    # shrubs softening the wood edge
    for x, y in ((4370.0, 3330.0), (4374.5, 3343.0)):
        if _free(x, y, margin=0.6, lane=0.9, soft=SOFT + ("wood",)):
            out.append(("trees/shrub", x, y, _z(x, y) + 0.06, r.uniform(0, 360), r.uniform(0.85, 1.1)))
    return out