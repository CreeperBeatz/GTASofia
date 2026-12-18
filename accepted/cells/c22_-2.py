"""c22_-2 (south Hladilnika): the Uptown Square construction site (area w632302299, name in
data) gets what a live site has and the map does not: a tower crane over the two brick
structures w1479276801 / w1423667494, sheet-metal hoarding along the mapped site boundary
with two drive-in gaps, and the site offices - two shipping containers stacked by the
west fence. Everything else (panel block, SAP Center, shops) is already drawn."""
import math
import shapely
from shapely.geometry import Point, Polygon, box
from ks import D, ground, rng
from ks import roads as RO

# ---- tower crane (mast foot in open ground east of w1479276801) -------------------
CRANE = (2762.0, -1842.0)
MAST_W = 1.7            # square lattice mast, m
MAST_H = 32.0           # mast top above ground
JIB_L = 26.0            # jib (forward lattice boom), m
JIB_AZ = 169.0          # points WSW, over the brick structure under construction
CJIB_L = 8.0            # counter-jib
PEAK_H = 4.5            # A-frame above the slew ring
YELLOW = "#b3953f"      # sun-faded crane yellow
STEEL = "#4a4f52"

# ---- site offices: shipping containers by the west fence --------------------------
CONT = ((2641.0, -1852.0, 90.0, "#5f7488"),      # x, y, rot, colour; the second is stacked
        (2641.0, -1852.0, 90.0, "#b9bdbd"),
        (2641.0, -1844.0, 90.0, "#77828a"))
CONT_L, CONT_W, CONT_H = 6.06, 2.44, 2.59

# ---- hoarding along the mapped site ring (gaps = drive-in entrances) --------------
HOARD_H, PANEL_L, PANEL_T = 2.2, 2.4, 0.05
GATES = {0: (0.45, 0.62), 4: (0.30, 0.45)}       # segment index -> open u-fraction range
HOARD_COLS = ["#8d9aa5", "#c6c9cb", "#7e8c85"]


def _site_ring():
    return next(a for a in D.areas if a["id"] == "w632302299")["ring"]


def _clearances(cell):
    """(lane, buildings) exactly as the checker measures them."""
    nb = box(*D.cells[cell]["bounds"]).buffer(30)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                              and RO.line(r).intersects(nb)] or [Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.poly().intersects(nb)] or [Point(1e7, 1e7)])
    return lane, hs


def _crane(m, lod):
    cx, cy = CRANE
    gz = ground(cx, cy)
    ca, sa = math.cos(math.radians(JIB_AZ)), math.sin(math.radians(JIB_AZ))
    # local frame: u along the jib, v across
    def P(u, v, z):
        return (cx + u * ca - v * sa, cy + u * sa + v * ca, gz + z)
    if lod >= 1:                                     # silhouette: plain boxes, far away
        m.box("metal", (cx, cy, gz + 0.45), (3.2, 3.2, 0.9), rot=JIB_AZ, color="#a6a49e")
        m.box("metal", (cx, cy, gz + MAST_H / 2), (MAST_W, MAST_W, MAST_H), rot=JIB_AZ, color=YELLOW)
        m.box("metal", P(JIB_L / 2 - 1.0, 0, MAST_H + 0.8), (JIB_L + 2.0, 1.2, 1.0), rot=JIB_AZ, color=YELLOW)
        m.box("metal", P(-CJIB_L / 2, 0, MAST_H + 0.8), (CJIB_L, 1.4, 1.0), rot=JIB_AZ, color=YELLOW)
        return
    # base block
    m.box("concrete", (cx, cy, gz + 0.25), (3.2, 3.2, 0.9), rot=JIB_AZ, color="#a6a49e")
    # lattice mast: corner posts + horizontals + diagonals
    hw = MAST_W / 2 - 0.07
    corners = [(-hw, -hw), (hw, -hw), (hw, hw), (-hw, hw)]
    for u, v in corners:
        m.tube("metal", [P(u, v, 0.7), P(u, v, MAST_H)], 0.065, 4, YELLOW)
    z = 0.7
    while z < MAST_H - 0.1:
        z2 = min(z + 2.5, MAST_H)
        for i in range(4):
            a, b = corners[i], corners[(i + 1) % 4]
            m.tube("metal", [P(a[0], a[1], z2), P(b[0], b[1], z2)], 0.045, 4, YELLOW)
            m.tube("metal", [P(a[0], a[1], z), P(b[0], b[1], z2)], 0.04, 4, YELLOW)
        z = z2
    # slew ring, cab, machinery deck
    m.tube("metal_dark", [P(0, 0, MAST_H), P(0, 0, MAST_H + 0.35)], 0.85, 8, STEEL)
    m.box("metal", P(0, 0, MAST_H + 0.75), (2.6, 2.2, 0.8), rot=JIB_AZ, color=YELLOW)
    m.box("metal", P(1.6, 1.1, MAST_H + 1.9), (1.5, 1.3, 1.7), rot=JIB_AZ, color="#d8d6d0")   # cab
    m.quad("glass", P(2.36, 0.55, MAST_H + 1.35), P(2.36, 1.65, MAST_H + 1.35),
           P(2.36, 1.65, MAST_H + 2.55), P(2.36, 0.55, MAST_H + 2.55), color="#57646c")
    m.box("metal", P(-2.2, 0, MAST_H + 1.6), (2.6, 1.6, 1.2), rot=JIB_AZ, color=YELLOW)       # machinery
    # jib: two bottom chords, one top chord, verticals + diagonals
    jb, jt = MAST_H + 0.9, MAST_H + 0.9 + 1.3
    for v in (-0.6, 0.6):
        m.tube("metal", [P(0.8, v, jb), P(JIB_L, v, jb)], 0.06, 4, YELLOW)
    m.tube("metal", [P(0.8, 0, jt), P(JIB_L, 0, jt)], 0.06, 4, YELLOW)
    u = 0.8
    while u < JIB_L - 0.1:
        u2 = min(u + 2.6, JIB_L)
        for v in (-0.6, 0.6):
            m.tube("metal", [P(u2, v, jb), P(u2, 0, jt)], 0.04, 4, YELLOW)
        m.tube("metal", [P(u, 0.6, jb), P(u2, 0, jt)], 0.035, 4, YELLOW)
        m.tube("metal", [P(u, -0.6, jb), P(u2, 0, jt)], 0.035, 4, YELLOW)
        u = u2
    # counter-jib + counterweight
    for v in (-0.7, 0.7):
        m.tube("metal", [P(-0.8, v, jb), P(-CJIB_L, v, jb)], 0.06, 4, YELLOW)
    m.tube("metal", [P(-0.8, 0, jt), P(-CJIB_L, 0, jt)], 0.06, 4, YELLOW)
    for u in (-2.0, -4.0, -CJIB_L + 0.2):
        m.tube("metal", [P(u, -0.7, jb), P(u, 0, jt)], 0.04, 4, YELLOW)
    m.box("concrete", P(-CJIB_L + 1.0, 0, jb - 0.4), (2.4, 1.5, 2.2), rot=JIB_AZ, color="#9a978f")
    # A-frame peak + pendants
    pk = MAST_H + 0.9 + PEAK_H
    for v in (-0.7, 0.7):
        m.tube("metal", [P(0.9, v, jb), P(0, 0, pk)], 0.05, 4, YELLOW)
        m.tube("metal", [P(-1.6, v, jb), P(0, 0, pk)], 0.05, 4, YELLOW)
    for u in (JIB_L * 0.45, JIB_L * 0.85):
        m.tube("metal_dark", [P(0, 0, pk), P(u, 0, jt + 0.1)], 0.025, 4, STEEL)
    m.tube("metal_dark", [P(0, 0, pk), P(-CJIB_L + 0.3, 0, jt + 0.1)], 0.025, 4, STEEL)
    # trolley, hook rope, hook block
    m.box("metal_dark", P(JIB_L * 0.6, 0, jb - 0.35), (1.0, 0.8, 0.5), rot=JIB_AZ, color=STEEL)
    m.tube("metal_dark", [P(JIB_L * 0.6, 0, jb - 0.6), P(JIB_L * 0.6, 0, jb - 15.0)], 0.02, 4, STEEL)
    m.box("metal_dark", P(JIB_L * 0.6, 0, jb - 15.4), (0.35, 0.25, 0.7), rot=JIB_AZ, color="#6d7072")


def _offices(m, lod):
    if lod >= 1:
        return
    r = rng("c22_-2", "offices")
    for i, (x, y, rot, col) in enumerate(CONT):
        gz = ground(x, y)
        z = gz + CONT_H / 2 + (CONT_H if i == 1 else 0.0)     # the second one is stacked
        m.box("metal", (x, y, z), (CONT_L, CONT_W, CONT_H), rot=rot, color=col)
        m.box("metal_dark", (x, y, z + CONT_H / 2 - 0.03), (CONT_L + 0.06, CONT_W + 0.06, 0.1), rot=rot, color="#6d7072")
        # door end: two leaves + handles
        for s in (-1, 1):
            px = x + (CONT_L / 2 + 0.02) * math.cos(math.radians(rot)) - s * (CONT_W / 4) * math.sin(math.radians(rot))
            py = y + (CONT_L / 2 + 0.02) * math.sin(math.radians(rot)) + s * (CONT_W / 4) * math.cos(math.radians(rot))
            m.box("metal", (px, py, z), (0.04, CONT_W / 2 - 0.06, CONT_H - 0.15), rot=rot, color=r.choice(["#8f969b", col]))
            hx, hy = px + 0.06 * math.cos(math.radians(rot)), py + 0.06 * math.sin(math.radians(rot))
            m.tube("metal_dark", [(hx, hy, gz + 0.9), (hx, hy, gz + 1.7)], 0.02, 4, STEEL)


def _hoarding(m, lod, lane, hs):
    if lod >= 1:
        return
    ring = _site_ring()
    n = len(ring)
    # only the stretches inside (or touching) this cell matter; the rest is a neighbour's
    r = rng("c22_-2", "hoard")
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        L = math.dist(p, q)
        if L < 1.2 or max(p[1], q[1]) > -1798:            # north of the cell edge: skip
            continue
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        u = 0.0
        gates = GATES.get(i)
        while u < L - 0.2:
            mid_u = min(u + PANEL_L / 2, L)
            gu = (mid_u / L)
            if gates and gates[0] < gu < gates[1]:
                u += PANEL_L
                continue
            x, y = p[0] + (q[0] - p[0]) * mid_u / L, p[1] + (q[1] - p[1]) * mid_u / L
            pz = Point(x, y)
            if not (2600.5 <= x <= 2799.0 and -1999.5 <= y <= -1801.0):   # panel must stay in the cell
                u += PANEL_L
                continue
            if lane.distance(pz) < 0.3 or hs.distance(pz) < 0.2:
                u += PANEL_L
                continue
            gz = ground(x, y)
            m.box("metal", (x, y, gz + HOARD_H / 2), (PANEL_L - 0.04, PANEL_T, HOARD_H), rot=ang, color=r.choice(HOARD_COLS))
            m.box("metal_dark", (x, y, gz + HOARD_H / 2 - 0.1), (0.09, 0.09, HOARD_H + 0.2), rot=ang, color=STEEL)
            u += PANEL_L


def build(cell, m, lod):
    _crane(m, lod)
    if not lod:
        _offices(m, lod)
        _hoarding(m, lod, *_clearances(cell))