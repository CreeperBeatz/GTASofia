"""Streets and courtyards of c31_23 (Hadzhi Dimitar, north part): the courtyard between the two
9-storey panels (bl. 106 and 106A) with its stair-door benches, bike racks and worn soil paths,
the two 7-storey brick co-op blocks and the 6-storey modern block with their entrance furniture,
the village-house rows on three sides with their fences, clothes lines, vegetable plots and
flower beds, and the small workshop belt in the south-west with oil stains, pallets and drums.

The map data leaves the courtyards as bare lawn and the gardens as bare grass: this file puts the
everyday yard life back — worn paths from every stair door, benches and bins where people wait,
and the small-scale clutter of a mixed workshop/village edge."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- colours --------------------------------------------------------------
SOIL = "#9aa2ac"          # cool tint: worn dusty earth, not orange rust
SOIL_D = "#848c96"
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

BX = cell_box("c31_23")
SF = surfaces("c31_23")
BLD = [shapely.Polygon(b.ring) for b in D.in_cell("buildings", "c31_23")]
BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
SOFT = ("grass", "yard", "path_unpaved", "bare")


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
    """Every 1.5 m of the polyline must be free — for fences, paths, wires."""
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
def _dirt_path(m, pts, w=1.5):
    """Worn soil footpath across grass/yard: one drape above every yard patch."""
    ln = LineString(pts)
    if ln.length < 1.5:
        return
    m.drape("soil", ln.buffer(w / 2, cap_style=2, join_style=2), 0.08, step=2.0, color=SOIL)


def _flowerbed(m, x, y, ang, r):
    """1.7 x 0.7 m bed of soil with a hedge edge and a few flower leaves."""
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
    """Two poles and a sagging wire with a few garments."""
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
    """3.4 x 2.4 m fenced vegetable plot with two planting rows."""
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
    """Timber post fence along a polyline, gate_at = fraction along the length leaves a gap.
    The whole run is dropped if any post or rail span would stand on a road or in a building."""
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
    """Fenced front plot with gate, worn path to the door and a bed of flowers (village houses)."""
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
        # worn path from the gate, stopping short of the wall
        end = (float(door[0]) - n[0] * 0.0, float(door[1]) - n[1] * 0.0)
        end = (door[0] - n[0] * 0.7, door[1] - n[1] * 0.7)
        path = [(gp.x, gp.y), (end[0], end[1])]
        if _line_free(path, margin=0.3, lane=0.6, soft=SOFT + ("pavement",)):
            _dirt_path(m, path, w=1.2)
        if r.random() < 0.7:
            fx, fy = float(door[0]) + d[0] * 1.8, float(door[1]) + d[1] * 1.8
            if _free(fx, fy, margin=0.3, lane=0.8):
                _flowerbed(m, fx, fy, math.atan2(d[1], d[0]), rng((b["id"], e["i"]), "bed"))


def _backyard(m, b, r):
    """Clothes line and a vegetable plot behind the house, away from the roads."""
    poly = shapely.Polygon(b.ring)
    c = np.array(poly.centroid.coords[0])
    best, bn = 1e18, None
    for rd in D.in_cell("roads", "c31_23"):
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


def _workshop(m, b, r):
    """Oil stains, pallets and drums along the yard-facing wall of a workshop/industrial shed."""
    ring = b.ring
    poly = shapely.Polygon(ring)
    cands = []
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
        x, y = mid + n * 2.2
        # the whole wall strip must be free for the clutter
        u = (q - a) / L
        if not all(_free(mid[0] + u[0] * s + n[0] * 2.2, mid[1] + u[1] * s + n[1] * 2.2, margin=1.2, lane=1.6,
                         soft=SOFT + ("industrial", "path_unpaved", "paving", "paving_slab")) for s in (-L / 2 + 1, -L / 4, 0, L / 4, L / 2 - 1)):
            continue
        cands.append((L, x, y, math.atan2(q[1] - a[1], q[0] - a[0])))
    if not cands:
        return
    cands.sort(reverse=True)
    L, x, y, ang = cands[0]
    ca, sa = math.cos(ang), math.sin(ang)
    # oil stain: only where its whole bounding box is free
    rad = r.uniform(1.0, 1.6)
    if all(_free(x + sx * rad, y + sy * rad, margin=0.5, lane=1.2, soft=SOFT + ("industrial", "paving", "paving_slab")) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))):
        m.drape("soil", shapely.Point(x, y).buffer(rad, resolution=8), 0.045, step=2.0, color=OIL)
    # pallet stack + a drum or two, along the wall
    for k in range(r.randint(2, 4)):
        u = r.uniform(-L / 2 + 1.5, L / 2 - 1.5)
        px, py = x + ca * u, y + sa * u
        rot = math.radians(ang)
        corners = [(px + math.cos(rot) * du - math.sin(rot) * dv, py + math.sin(rot) * du + math.cos(rot) * dv)
                   for du, dv in ((-0.6, -0.5), (0.6, -0.5), (0.6, 0.5), (-0.6, 0.5))]
        if not all(_free(cx, cy, margin=0.4, lane=1.2, soft=SOFT + ("industrial", "paving", "paving_slab")) for cx, cy in corners):
            continue
        zz = _z(px, py)
        for s in range(r.randint(2, 5)):
            m.box("wood", (px, py, zz + 0.05 + s * 0.12), (1.15, 0.95, 0.10), rot=math.degrees(ang) + r.uniform(-8, 8), color=PALLET)
    for k in range(r.randint(1, 3)):
        u = r.uniform(-L / 2 + 1.2, L / 2 - 1.2)
        px, py = x + ca * u + r.uniform(-0.4, 0.4), y + sa * u + r.uniform(-0.4, 0.4)
        if not all(_free(px + du, py + dv, margin=0.45, lane=1.2, soft=SOFT + ("industrial", "paving", "paving_slab")) for du, dv in ((0.3, 0), (-0.3, 0), (0, 0.3), (0, -0.3))):
            continue
        zz = _z(px, py)
        m.revolve("metal_dark", [(0.29, 0), (0.29, 0.85), (0.27, 0.88), (0, 0.88)], (px, py, zz), 10, color=r.choice(DRUM))


def build(cell, m, lod):
    if lod > 1:
        return
    if lod == 1:                              # far away: only the worn paths remain readable
        for pts in (((4558.6, 3097.7), (4552.0, 3096.5), (4546.5, 3094.5)),
                    ((4557.7, 3116.4), (4551.0, 3118.0), (4546.0, 3122.0))):
            _dirt_path(m, pts, w=1.5)
        return
    # ---- village houses: fenced plots, clothes lines, gardens
    HOUSE = ("house", "detached", "semidetached_house", "bungalow", "yes")
    for b in D.in_cell("buildings", cell):
        lv = b.get("levels") or 0
        kind = b.get("kind")
        if lv <= 2 and kind in HOUSE and b.get("area", 0) < 320:
            _house_plot(m, b, rng((b["id"], "plot")))
            if kind in ("house", "detached", "yes"):
                _backyard(m, b, rng((b["id"], "yard")))
    # ---- workshop belt (south-west): stains, pallets, drums
    for b in D.in_cell("buildings", cell):
        if b.get("kind") == "industrial":
            _workshop(m, b, rng((b["id"], "ws")))
    # the belt's open plaza: a fixed set of clutter so the yard in front of the
    # sheds is not empty even when the wall-strip rule finds no free wall
    for x, y in ((4460.0, 3042.0), (4497.0, 3025.0), (4530.0, 3022.0)):
        r = rng((x, y), "belt")
        if not _free(x, y, margin=0.8, lane=1.6, soft=SOFT + ("industrial", "paving", "paving_slab")):
            continue
        z = _z(x, y)
        rad = r.uniform(1.0, 1.5)
        if all(_free(x + sx * rad, y + sy * rad, margin=0.5, lane=1.2, soft=SOFT + ("industrial", "paving", "paving_slab"))
               for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))):
            m.drape("soil", shapely.Point(x, y).buffer(rad, resolution=8), 0.045, step=2.0, color=OIL)
        for k in range(r.randint(2, 4)):
            px, py = x + r.uniform(-2.5, 2.5), y + r.uniform(-1.5, 1.5)
            rot = r.uniform(-0.2, 0.2)
            corners = [(px + math.cos(rot) * du - math.sin(rot) * dv, py + math.sin(rot) * du + math.cos(rot) * dv)
                       for du, dv in ((-0.6, -0.5), (0.6, -0.5), (0.6, 0.5), (-0.6, 0.5))]
            if not all(_free(cx, cy, margin=0.4, lane=1.2, soft=SOFT + ("industrial", "paving", "paving_slab")) for cx, cy in corners):
                continue
            zz = _z(px, py)
            for s in range(r.randint(2, 5)):
                m.box("wood", (px, py, zz + 0.05 + s * 0.12), (1.15, 0.95, 0.10), rot=math.degrees(rot) + r.uniform(-8, 8), color=PALLET)
        for k in range(r.randint(1, 3)):
            px, py = x + r.uniform(-3, 3), y + r.uniform(-2, 2)
            if not all(_free(px + du, py + dv, margin=0.45, lane=1.2, soft=SOFT + ("industrial", "paving", "paving_slab")) for du, dv in ((0.3, 0), (-0.3, 0), (0, 0.3), (0, -0.3))):
                continue
            m.revolve("metal_dark", [(0.29, 0), (0.29, 0.85), (0.27, 0.88), (0, 0.88)], (px, py, _z(px, py)), 10, color=r.choice(DRUM))
    # ---- worn paths in the panel courtyard: from each stair door towards the service road
    for pts in (((4558.6, 3097.7), (4552.0, 3096.5), (4546.5, 3094.5), (4544.5, 3093.2)),
                ((4557.7, 3116.4), (4551.0, 3118.0), (4546.0, 3122.0), (4545.5, 3127.0)),
                ((4559.4, 3133.8), (4552.0, 3136.0), (4545.0, 3138.0), (4540.0, 3139.0)),
                ((4584.8, 3153.3), (4579.0, 3156.0), (4574.0, 3157.0)),
                ((4572.0, 3130.0), (4580.0, 3128.0), (4587.5, 3126.2))):
        if all(_inb(x, y, 1.0) and not R.in_lane(x, y, 1.0) for x, y in pts):
            _dirt_path(m, pts, w=1.5)
    # ---- flower beds at the stair doors of the two panels
    for x, y, a in ((4557.4, 3096.0, math.pi / 2), (4556.6, 3114.6, math.pi / 2), (4558.2, 3132.0, math.pi / 2),
                    (4583.2, 3153.0, 0.0), (4558.9, 3099.6, math.pi / 2)):
        if _free(x, y, margin=0.4, lane=0.8):
            _flowerbed(m, x, y, a, rng((x, y), "bed"))


def place(cell):
    """Courtyard furniture the map data leaves out: benches and bins at the stair doors,
    bike racks, a picnic table by the panels, shrubs along the courtyard, bins at the shops."""
    out = []
    r = rng(cell, "place")
    # panel courtyard: bench + bin beside each stair door (west faces of blk. 106A, north of blk. 106)
    for x, y, rot in ((4556.6, 3099.6, 262), (4555.9, 3117.6, 268), (4557.6, 3135.2, 260), (4584.8, 3154.8, 350)):
        if _free(x, y, margin=0.5, lane=0.6):
            out.append(("furniture/bench_iron", x, y, _z(x, y) + 0.06, rot + r.uniform(-5, 5), 1.0))
    for x, y in ((4555.6, 3100.8), (4554.9, 3118.6), (4556.6, 3136.2), (4586.0, 3155.6)):
        if _free(x, y, margin=0.4, lane=0.5):
            out.append(("furniture/bin_steel", x, y, _z(x, y) + 0.06, r.uniform(0, 360), 1.0))
    # bike racks by the service road and the north stair
    for x, y, rot in ((4553.8, 3115.2, 82), (4583.0, 3156.2, 92)):
        if _free(x, y, margin=0.5, lane=0.6):
            out.append(("furniture/bike_rack", x, y, _z(x, y) + 0.06, rot, 1.0))
    # picnic table in the open ground south-east of blk. 106A
    if _free(4588.0, 3126.0, margin=0.8, lane=1.0):
        out.append(("furniture/picnic_table", 4588.0, 3126.0, _z(4588.0, 3126.0) + 0.06, 32.0, 1.0))
    # entrance furniture of the brick co-op blocks and the modern block
    for x, y, rot in ((4507.0, 3172.0, 250), (4505.0, 3113.0, 275)):
        if _free(x, y, margin=0.5, lane=0.6):
            out.append(("furniture/bench_iron", x, y, _z(x, y) + 0.06, rot + r.uniform(-5, 5), 1.0))
    for x, y in ((4508.2, 3172.8), (4506.2, 3113.8), (4473.0, 3045.5), (4502.0, 3100.0)):
        if _free(x, y, margin=0.4, lane=0.5):
            out.append(("furniture/bin_steel" if r.random() < 0.6 else "furniture/bin_stone", x, y, _z(x, y) + 0.06, r.uniform(0, 360), 1.0))
    # a few shrubs softening the panel courtyard corners
    for x, y in ((4553.0, 3094.5), (4553.0, 3139.0), (4591.0, 3138.0)):
        if _free(x, y, margin=0.6, lane=0.8):
            out.append(("trees/shrub", x, y, _z(x, y) + 0.06, r.uniform(0, 360), r.uniform(0.85, 1.15)))
    return out