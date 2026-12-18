"""Cell c07_-4 (бул. България 111 and the bend to Българска легия):
the 110 kV "Камен Дел" line continues here on two metal pylons nobody else
builds (wire spans clipped to the cell, ends aimed at the neighbours' pylons),
a plain billboard on the boulevard verge, the polished apron and planters in
front of the Honda showroom (бул. България 111), a gravel pad by the
transportation hall at the Българска легия corner, and the rest stop with the
six mapped benches gets a picnic table. Nothing tall near a traffic lane."""
import math
from shapely.geometry import LineString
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

# the two pylons of this cell (D.points tower) and the wire record crossing it
PYLONS = [(-332.5, -2382.1), (-302.7, -2258.7)]
LINE = [(-359.0, -2455.0), (-333.0, -2382.0), (-303.0, -2259.0), (-282.0, -2158.0)]   # node 0 and 3 belong to neighbours

# 111: edge 0 (46 m, service side) carries the Honda at 31 m; apron along it
HONDA = {"ring0": (-286.4, -2321.5), "ring1": (-295.2, -2367.0), "n": (-0.982, 0.19)}
# transportation hall at the corner: gravel pad along its Българска легия edge
UTIL = {"ring1": (-350.5, -2300.9), "ring2": (-359.3, -2295.3), "n": (0.534, 0.845)}


# ---------------------------------------------------------------- pieces
def _pylon(m, x, y, arm_a, r):
    """Lattice pylon: 4 tapered legs, rings, two cross-arms, peak.
    arm_a = direction of the cross-arms (perpendicular to the line), degrees.
    Returns the insulator anchor points."""
    z0 = float(ground(x, y))
    a = math.radians(arm_a + r.uniform(-6, 6))
    c, s = math.cos(a), math.sin(a)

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
    # cross-arms: horizontal tubes each side at ARM1 and ARM2, with hangers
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


def _wire(m, p0, p1, z0a, z0b, sag, cell):
    """One conductor between two anchors, clipped to this cell (2D clip, z from the full span)."""
    bx = cell_box(cell)
    full = LineString([p0[:2], p1[:2]])
    g = full.intersection(bx)
    if g.is_empty:
        return
    parts = list(g.geoms) if g.geom_type == "MultiLineString" else [g]
    for ln in parts:
        pts = []
        n = max(6, int(ln.length / 12))
        for i in range(n + 1):
            q = ln.interpolate(i / n * ln.length)
            tf = full.project(q) / full.length
            z = z0a + (z0b - z0a) * tf - 4 * sag * tf * (1 - tf)
            pts.append((q.x, q.y, z))
        if len(pts) > 1:
            m.tube("metal_dark", pts, 0.022, 4, WIRE)


def _span(m, a, b, za, zb, cell):
    """All conductors + earth wire between two pylons a and b (anchor lists)."""
    L = math.dist(a[:2], b[:2])
    sag = min(4.5, max(1.2, L * 0.032))
    for (x0, y0, z0), (x1, y1, z1) in zip(za, zb):
        _wire(m, (x0, y0, z0), (x1, y1, z1), z0, z1, sag, cell)
    _wire(m, (a[0], a[1], za[0][2] + 2.2), (b[0], b[1], zb[0][2] + 2.2),
          za[0][2] + 2.2, zb[0][2] + 2.2, sag * 0.8, cell)


def _fake_anchors(xy, zg, line_a):
    """Anchor points for a pylon of a neighbouring cell: same geometry, arms
    perpendicular to the line direction (so the wires meet its arms)."""
    x, y = xy
    c, s = math.cos(math.radians(line_a)), math.sin(math.radians(line_a))
    out = []
    for z, w in ((ARM1, ARM1_W), (ARM2, ARM2_W)):
        for sgn in (-1, 1):
            for t in (0.5, 1.0):
                out.append((x + sgn * w * t * -s, y + sgn * w * t * c, zg + z - 0.75))
    return out


def _billboard(m, x, y, rot):
    """Two posts and a plain panel (no invented brands), parallel to the road."""
    z = float(ground(x, y))
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for u in (-2.2, 2.2):
        m.tube("metal_dark", [(x + u * c, y + u * s, z - 0.05), (x + u * c, y + u * s, z + 4.4)], 0.14, 6, "#7e8285")
    m.box("flat", (x, y, z + 5.9), (6.4, 0.28, 3.0), rot, "#d9d5cb")
    m.box("metal_dark", (x, y, z + 5.9), (6.6, 0.34, 3.2), rot, "#5d6165")
    m.box("flat", (x, y, z + 5.9), (6.1, 0.40, 2.7), rot, "#cfc9bd")


def _planter(m, x, y, rot, r):
    """Concrete planter 1.4 x 0.6, shrubs inside (leaf cards)."""
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + 0.28), (1.4, 0.6, 0.56), rot, "#a9a59c")
    m.box("soil", (x, y, z + 0.57), (1.24, 0.46, 0.04), rot, "#6b5a44")
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for u in (-0.38, 0.0, 0.38):
        px, py = x + u * c, y + u * s
        h = r.uniform(0.5, 0.75)
        m.quad("hedge", (px - 0.3 * s, py + 0.3 * c, z + 0.55), (px + 0.3 * s, py - 0.3 * c, z + 0.55),
               (px + 0.3 * s, py - 0.3 * c, z + 0.55 + h), (px - 0.3 * s, py + 0.3 * c, z + 0.55 + h), "#5f7a4a")
        m.quad("hedge", (px + 0.3 * s, py - 0.3 * c, z + 0.55), (px - 0.3 * s, py + 0.3 * c, z + 0.55),
               (px - 0.3 * s, py + 0.3 * c, z + 0.55 + h), (px + 0.3 * s, py - 0.3 * c, z + 0.55 + h), "#55704a")


def _ribbon_along(m, p0, p1, n, off, wid, dz, color):
    """A strip parallel to the wall p0->p1, offset off along the outward normal n."""
    a = (p0[0] + n[0] * off, p0[1] + n[1] * off)
    b = (p1[0] + n[0] * off, p1[1] + n[1] * off)
    g = LineString([a, b]).buffer(wid / 2, cap_style=2, join_style=2)
    m.drape("paving_slab", g, dz, 2, color)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "c07_-4")
    # --- power line: the two pylons here, spans clipped to the cell
    if lod == 0:
        anchors = []
        for k, (x, y) in enumerate(PYLONS):
            xx, yy = (x, y)
            if R.in_lane(xx, yy, 0.4):
                q = R.push_out(xx, yy, 0.6)
                if q:
                    xx, yy = q
            # arms perpendicular to the local line direction
            a_prev = math.degrees(math.atan2(LINE[k][1] - LINE[max(0, k - 1)][1], LINE[k][0] - LINE[max(0, k - 1)][0]))
            a_next = math.degrees(math.atan2(LINE[k + 1][1] - LINE[k][1], LINE[k + 1][0] - LINE[k][0]))
            anchors.append(_pylon(m, xx, yy, (a_prev + a_next) / 2 + 90, r))
        zs = [float(ground(x, y)) for x, y in LINE]
        ours = {1: 0, 2: 1}                      # line node index -> our pylon index
        line_a = math.degrees(math.atan2(LINE[2][1] - LINE[0][1], LINE[2][0] - LINE[0][0]))
        fake = {0: _fake_anchors(LINE[0], zs[0], line_a), 3: _fake_anchors(LINE[3], zs[3], line_a)}
        for i in range(len(LINE) - 1):
            za = anchors[ours[i]] if i in ours else fake[i]
            zb = anchors[ours[i + 1]] if (i + 1) in ours else fake[i + 1]
            _span(m, LINE[i], LINE[i + 1], za, zb, "c07_-4")
        _billboard(m, -350.9, -2323.2, 72.6)
    # --- 111: showroom apron along edge 0, planters by the Honda glazing.
    # The module puts a podium + retaining wall ~3 m out from the wall, so the
    # forecourt has to start beyond it or it is hidden from every street view.
    h = HONDA
    if lod == 0:
        _ribbon_along(m, h["ring0"], h["ring1"], h["n"], 9.0, 3.6, PAV - 0.02, "#b9b5aa")
        ang = math.degrees(math.atan2(h["ring1"][1] - h["ring0"][1], h["ring1"][0] - h["ring0"][0]))
        for t in (25.0, 38.0):
            L = math.dist(h["ring0"], h["ring1"])
            px = h["ring0"][0] + (h["ring1"][0] - h["ring0"][0]) * t / L + h["n"][0] * 10.3
            py = h["ring0"][1] + (h["ring1"][1] - h["ring0"][1]) * t / L + h["n"][1] * 10.3
            if not R.in_lane(px, py, 0.4):
                _planter(m, px, py, ang + 90, r)
    # --- transportation hall: gravel pad on its street side
    u = UTIL
    if lod == 0:
        a = (u["ring1"][0] + u["n"][0] * 1.6, u["ring1"][1] + u["n"][1] * 1.6)
        b = (u["ring2"][0] + u["n"][0] * 1.6, u["ring2"][1] + u["n"][1] * 1.6)
        g = LineString([a, b]).buffer(1.3, cap_style=2, join_style=2)
        m.drape("gravel", g, 0.04, 2)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bin_steel", -301.0, -2349.5, 80),     # 111 forecourt, in front of the podium wall
        ("furniture/bike_rack", -246.5, -2329.5, 65),     # bus stop 2898 by the service road
        ("furniture/picnic_table", -241.5, -2306.5, 15),  # the rest stop with the six benches
    ):
        if R.in_lane(x, y, 0.4):
            continue
        yield n, x, y, float(ground(x, y)) + PAV, rot + r.uniform(-5, 5), 0.95 + 0.08 * r.random()