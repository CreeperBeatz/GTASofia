"""Cell c07_-3 (бул. България 104-106, towers and the 110 slab):
the 110 kV "Камен Дел" line on metal pylons nobody else builds (3 pylons here,
wire spans clipped to the cell), a billboard by the bend of the boulevard,
the Coffique terrace on the service side of бл.105, planters and bins on the
tower pavements, worn paths from the service road to the tower doors.
Nothing tall near a traffic lane; heights from ground(x, y)."""
import math
from shapely.geometry import LineString, box as sbox
from ks import ground, rng, D, cell_box
from ks import roads as R

PAV = 0.13          # pavement level above terrain, as ground/paths
PYL_H = 33.0        # pylon height (m), 110 kV lattice
ARM1, ARM2 = 26.5, 31.0        # cross-arm heights above ground
ARM1_W, ARM2_W = 3.3, 2.5      # half length of the arms
BASE_W = 2.4                  # half width of the pylon base
WAIST_W = 1.05                # half width at the waist
STEEL = "#8b8f92"             # galvanised steel, dusty
WIRE = "#4a4a48"

# pylons of this cell (D.points tower) and the wire record that crosses it
PYLONS = [(-282.0, -2158.0), (-258.0, -2047.0), (-250.0, -2015.0)]
LINE = [(-303.0, -2259.0), (-282.0, -2158.0), (-258.0, -2047.0), (-250.0, -2015.0)]   # includes the neighbour pylon at the start

# Coffique terrace: along edge 5 of w1507331723 (service side), cafe door at (-224.5,-2069.5)
TERRACE = ((-225.6, -2066.8), (-228.9, -2081.0))       # deck centre line, ~15 m

# worn paths: service road -> tower doors (w1507331722 / 1723) and to the 110 entrance
PATHS = [
    ([(-238.0, -2072.0), (-231.0, -2072.5), (-226.0, -2073.5)], 1.6),
    ([(-236.5, -2056.0), (-228.0, -2060.0), (-222.5, -2066.0)], 1.6),
    ([(-379.5, -2151.8), (-383.0, -2149.5), (-386.5, -2147.2), (-388.5, -2145.8)], 1.8),   # 110 entrance (e15@43) out to Бяла акация pavement
]


# ---------------------------------------------------------------- pieces
def _pylon(m, x, y, r):
    """Lattice pylon: 4 tapered legs, rings, two cross-arms, peak. Returns arm-tip anchors."""
    z0 = float(ground(x, y))
    c = math.cos(math.radians(r.uniform(-8, 8))); s = math.sin(math.radians(r.uniform(-8, 8)))
    # square corners at base, waist and top of the body
    def corners(w, z):
        pts = []
        for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            pts.append((x + (u * w * c - v * w * s), y + (u * w * s + v * w * c), z0 + z))
        return pts
    leg_b, leg_m, leg_t = corners(BASE_W, 0), corners(BASE_W * 0.62, ARM1), corners(WAIST_W, ARM2 + 1.5)
    for i in range(4):
        m.tube("metal_dark", [leg_b[i], leg_m[i], leg_t[i]], 0.09, 5, STEEL)
    for level in (0.35, 0.72):                     # horizontal rings + diagonals between legs
        ring = [tuple(leg_b[i][k] + (leg_m[i][k] - leg_b[i][k]) * level for k in range(3)) for i in range(4)]
        for i in range(4):
            m.tube("metal_dark", [ring[i], ring[(i + 1) % 4]], 0.045, 4, STEEL)
            j = (i + 1) % 4
            m.tube("metal_dark", [ring[i], leg_m[j]], 0.035, 4, STEEL)
    # cross-arms: two horizontal tubes each side at ARM1 and ARM2, with hangers
    tips = []
    for z, w, n in ((ARM1, ARM1_W, 2), (ARM2, ARM2_W, 2)):
        for sgn in (-1, 1):
            ax = x + sgn * w * c; ay = y + sgn * w * s
            az = z0 + z
            base = (x + sgn * WAIST_W * 0.7 * c, y + sgn * WAIST_W * 0.7 * s, az)
            m.tube("metal_dark", [base, (ax, ay, az)], 0.06, 4, STEEL)
            m.tube("metal_dark", [(ax, ay, az), (x, y, az + 1.6)], 0.04, 4, STEEL)
            for k in range(1, n + 1):               # insulator strings under the arm
                t = k / n
                ix, iy = x + sgn * w * t * c, y + sgn * w * t * s
                m.tube("pvc", [(ix, iy, az), (ix, iy, az - 0.75)], 0.05, 5, "#7a6f62")
                tips.append((ix, iy, az - 0.75))
    m.tube("metal_dark", [(x, y, z0 + ARM2 + 1.5), (x, y, z0 + PYL_H + 1.2)], 0.07, 4, STEEL)   # peak
    return tips


def _wire(m, p0, p1, z0a, z0b, sag, mskip=None):
    """One conductor between two pylon anchors, clipped to this cell (2D clip, z from the full span)."""
    bx = cell_box("c07_-3")
    full = LineString([p0[:2], p1[:2]])
    g = full.intersection(bx)
    if g.is_empty:
        return
    parts = list(g.geoms) if g.geom_type == "MultiLineString" else [g]
    for ln in parts:
        pts = []
        n = max(6, int(ln.length / 12))
        for i in range(n + 1):
            t = i / n
            # parameter along the FULL span for this clipped piece
            q = ln.interpolate(t * ln.length)
            tf = full.project(q) / full.length
            z = z0a + (z0b - z0a) * tf - 4 * sag * tf * (1 - tf)
            pts.append((q.x, q.y, z))
        if len(pts) > 1:
            m.tube("metal_dark", pts, 0.022, 4, WIRE)


def _span(m, a, b, za, zb):
    """All conductors + earth wire between two pylons a and b (anchor lists)."""
    L = math.dist(a[:2], b[:2])
    sag = min(4.5, max(1.2, L * 0.032))
    for (x0, y0, z0), (x1, y1, z1) in zip(za, zb):
        _wire(m, (x0, y0, z0), (x1, y1, z1), z0, z1, sag)
    _wire(m, (a[0], a[1], za[0][2] + 2.2), (b[0], b[1], zb[0][2] + 2.2), za[0][2] + 2.2, zb[0][2] + 2.2, sag * 0.8)


def _billboard(m, x, y, rot):
    """Two posts and a plain panel (no invented brands), facing the road."""
    z = float(ground(x, y))
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for u in (-2.2, 2.2):
        m.tube("metal_dark", [(x + u * c, y + u * s, z - 0.05), (x + u * c, y + u * s, z + 4.4)], 0.14, 6, "#7e8285")
    m.box("flat", (x, y, z + 5.9), (6.4, 0.28, 3.0), rot, "#d9d5cb")
    m.box("metal_dark", (x, y, z + 5.9), (6.6, 0.34, 3.2), rot, "#5d6165")
    m.box("flat", (x, y, z + 5.9), (6.1, 0.40, 2.7), rot, "#cfc9bd")


def _planter(m, x, y, rot, r):
    """Concrete planter 1.4 x 0.6, shrub inside (leaf card)."""
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + 0.28), (1.4, 0.6, 0.56), rot, "#a9a59c")
    m.box("soil", (x, y, z + 0.57), (1.24, 0.46, 0.04), rot, "#6b5a44")
    for u in (-0.38, 0.0, 0.38):
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        px, py = x + u * c, y + u * s
        h = r.uniform(0.5, 0.75)
        m.quad("hedge", (px - 0.3 * s, py + 0.3 * c, z + 0.55), (px + 0.3 * s, py - 0.3 * c, z + 0.55),
               (px + 0.3 * s, py - 0.3 * c, z + 0.55 + h), (px - 0.3 * s, py + 0.3 * c, z + 0.55 + h), "#5f7a4a")
        m.quad("hedge", (px + 0.3 * s, py - 0.3 * c, z + 0.55), (px - 0.3 * s, py + 0.3 * c, z + 0.55),
               (px - 0.3 * s, py + 0.3 * c, z + 0.55 + h), (px + 0.3 * s, py - 0.3 * c, z + 0.55 + h), "#55704a")


def _table(m, x, y, z, r):
    """Round cafe table + 2 chairs."""
    m.revolve("metal", [(0.03, 0), (0.03, 0.72), (0.38, 0.73), (0.38, 0.77), (0.0, 0.77)], (x, y, z), 10, "#8f9294")
    for a in (r.uniform(0, 360), r.uniform(0, 360)):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        cx, cy = x + ca * 0.75, y + sa * 0.75
        rot = math.degrees(math.atan2(-sa, -ca))
        m.box("plastic", (cx, cy, z + 0.44), (0.42, 0.40, 0.05), rot, "#7d8a8f")
        m.box("plastic", (cx + ca * 0.19, cy + sa * 0.19, z + 0.66), (0.05, 0.40, 0.44), rot, "#7d8a8f")
        for du, dv in ((-0.16, -0.15), (-0.16, 0.15), (0.16, -0.15), (0.16, 0.15)):
            m.tube("metal_dark", [(cx + du * math.cos(math.radians(rot)) - dv * math.sin(math.radians(rot)),
                                   cy + du * math.sin(math.radians(rot)) + dv * math.cos(math.radians(rot)), z),
                                  (cx + du * math.cos(math.radians(rot)) - dv * math.sin(math.radians(rot)),
                                   cy + du * math.sin(math.radians(rot)) + dv * math.cos(math.radians(rot)), z + 0.42)], 0.015, 4, "#6f7274")


def _parasol(m, x, y, z, r):
    m.tube("wood", [(x, y, z), (x, y, z + 2.35)], 0.03, 5, "#8a6a4a")
    m.revolve("fabric", [(1.35, 0), (1.15, 0.16), (0.55, 0.34), (0.06, 0.42)], (x, y, z + 2.0), 10,
              r.choice(("#b3543f", "#8a9a6b", "#c2b280")), smooth=False)


def _deck(m, p0, p1, wid, r):
    """Timber terrace deck between two points."""
    g = LineString([p0, p1]).buffer(wid / 2, cap_style=2, join_style=2)
    m.drape("wood", g, PAV - 0.02, 2, "#8a6f52")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "c07_-3")
    # --- power line: pylons here, wire spans clipped to the cell
    if lod == 0:
        anchors = []
        for (x, y) in PYLONS:
            xx, yy = (x, y)
            if R.in_lane(xx, yy, 0.4):
                q = R.push_out(xx, yy, 0.6)
                if q: xx, yy = q
            anchors.append(_pylon(m, xx, yy, r))
        line = [(-303.0, -2259.0)] + PYLONS
        zs = [float(ground(x, y)) for x, y in line]
        for i in range(len(line) - 1):
            a, b = line[i], line[i + 1]
            # anchor lists: reuse the pylon anchors when both pylons are ours, else estimate
            za = anchors[i] if 0 <= i - 1 < len(anchors) else _fake_anchors(a, zs[i])
            zb = anchors[i + 1] if i + 1 < len(anchors) else _fake_anchors(b, zs[i + 1])
            _span(m, a, b, za, zb)
        _billboard(m, -247.0, -2150.0, 79.0)
    # --- terrace of Coffique (west side of бл.105, service road side)
    (x0, y0), (x1, y1) = TERRACE
    _deck(m, (x0, y0), (x1, y1), 3.4, r)
    if lod == 0:
        L = math.dist((x0, y0), (x1, y1)); ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        nx, ny = math.sin(math.radians(ang)), -math.cos(math.radians(ang))     # outwards (west)
        for t in (0.25, 0.5, 0.75):
            tx, ty = x0 + (x1 - x0) * t + nx * 0.5, y0 + (y1 - y0) * t + ny * 0.5
            _table(m, tx, ty, float(ground(tx, ty)) + PAV, r)
        for t in (0.32, 0.68):
            px, py = x0 + (x1 - x0) * t - nx * 0.4, y0 + (y1 - y0) * t - ny * 0.4
            _parasol(m, px, py, float(ground(px, py)) + PAV, r)
        _planter(m, x0 - nx * 0.2, y0 - ny * 0.2, ang + 90, r)
        _planter(m, x1 + nx * 0.2, y1 + ny * 0.2, ang + 90, r)
    # --- planters along the tower pavement (service side of 105)
    if lod == 0:
        for (px, py, rot) in ((-230.5, -2065.5, 100), (-232.5, -2084.5, 100), (-226.0, -2088.5, 15)):
            if not R.in_lane(px, py, 0.5):
                _planter(m, px, py, rot, r)
    # --- worn paths to the doors
    for pts, w in PATHS:
        g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
        m.drape("paving_slab", g, PAV - 0.02, 2, "#c3bfb5")
        if lod == 0:
            ln = LineString(pts)
            for _ in range(max(2, int(ln.length / 10))):
                p = ln.interpolate(r.random() * ln.length)
                s = r.uniform(0.5, 1.1)
                q = sbox(p.x - s, p.y - s * 0.7, p.x + s, p.y + s * 0.7).intersection(g)
                if not q.is_empty and q.area > 0.3:
                    m.drape("paving_slab", q, PAV, 2, r.choice(("#b4b0a6", "#cdc9bf")))


def _fake_anchors(xy, zg):
    """Anchor points for a pylon of the neighbouring cell (same geometry, estimated)."""
    x, y = xy
    out = []
    for z, w in ((ARM1, ARM1_W), (ARM2, ARM2_W)):
        for sgn in (-1, 1):
            for t in (0.5, 1.0):
                out.append((x + sgn * w * t, y, zg + z - 0.75))
    return out


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", -231.5, -2069.0, 105),     # tower pavement, by the terrace
        ("furniture/bin_steel", -229.0, -2066.5, 0),        # 105 entrance
        ("furniture/bin_steel", -233.0, -2083.0, 0),        # 105 south corner
        ("furniture/bike_rack", -387.3, -2146.6, 56),        # 110 entrance, by the pavement
        ("furniture/bin_steel", -386.3, -2147.7, 0),
        ("furniture/bench_iron", -236.0, -2044.0, 260),     # strip between the roads, by the trees
    ):
        if R.in_lane(x, y, 0.4):
            continue
        yield n, x, y, float(ground(x, y)) + PAV, rot + r.uniform(-5, 5), 0.95 + 0.08 * r.random()