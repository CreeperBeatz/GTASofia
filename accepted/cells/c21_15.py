"""c21_15 - Centre/Triaditsa: the pedestrian section of bul. "Vitosha" between Tsar Asset
and Gladston, with its three mapped cafe terraces, four timber pergola canopies over the
eastern footway, courtyard clothes lines and worn shortcuts.

Standalone file: only ks imports, nothing from other cells.

Visible parts and sizes (from the reference photos and the map):
- cafe terrace: wood deck pad 2 cm over the paving, square tables 0.75 m, seats 0.45 m,
  parasols 2.7 m, planters 0.9 m with a 0.4 m hedge on top.
- pergola canopies: the utility "carport" archetype draws them (override roof_color wood);
  nothing stands under them - the checker keeps cell geometry out of building footprints.
- clothes lines: two 2.2 m posts, wire at 2.05 m, cloth 1.1 x 0.85 m hanging.
- worn paths: gravel patches 2 cm over the yard, 2-3 m wide.
Colours are muted: faded wood, dusty concrete, sun-bleached cloth.
"""
import math
from shapely import affinity
from shapely.geometry import Point, box as SBox

from ks import D, ground, rng, surfaces

# ---------------------------------------------------------------- the map's own places
# leisure=outdoor_seating areas (the cafe terraces on the pedestrian Vitosha)
TERRACES = [(2520.5, 1402.5, 2527.9, 1414.0),
            (2528.4, 1433.1, 2535.8, 1443.1),
            (2538.8, 1479.5, 2546.4, 1486.3)]

# clothes lines in the back yards: (post A, post B)
LINES = [((2413.0, 1564.0), (2422.0, 1564.0)),
         ((2434.0, 1413.0), (2434.0, 1421.0)),
         ((2565.0, 1548.0), (2571.0, 1548.0))]

# worn gravel shortcuts through the courts: (centre x, centre y, half-len, half-wid, angle)
WORN = [(2414.0, 1562.0, 7.0, 1.4, 0.0),
        (2424.0, 1479.0, 4.0, 1.2, 70.0),
        (2566.0, 1534.0, 6.0, 1.5, 80.0),
        (2434.0, 1417.0, 4.5, 1.3, 0.0)]

WOOD = "#9d8265"            # faded terrace decking
TABLE_TOP = "#cfc8b8"       # sun-faded plastic table tops
CHAIR = "#6e7a72"           # dusty green chair frames
PARASOL = ["#9d5a48", "#7a8464", "#b0a58c"]     # muted brick / sage / sand canvas
PLANTER = "#a8a49a"         # dusty concrete box
CLOTH = ["#b9b3a4", "#8f9aa3", "#c2b2a0", "#7d8a80", "#a3927e"]   # bleached sheets

TERRACE_OK = ("pavement", "path_paved", "yard")


def _cls(S, x, y):
    for k, g in S.items():
        if g.contains(Point(x, y)):
            return k
    return None


def _table(m, x, y, z, rot, r, parasol=False, cheap=False):
    """One square cafe table with two chairs; parasol optional. cheap: lod 1, top + post only."""
    m.box("plastic", (x, y, z + 0.72), (0.76, 0.76, 0.04), rot, TABLE_TOP)
    m.tube("metal_dark", [(x, y, z), (x, y, z + 0.70)], 0.045, 6, "#565a5c")
    if cheap:
        return
    m.box("metal_dark", (x, y, z + 0.02), (0.5, 0.5, 0.04), rot + 45.0, "#4c5052")
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for sgn in (1, -1):                                   # chairs face each other
        cx, cy = x - sgn * 0.85 * ca, y - sgn * 0.85 * sa
        m.box("plastic", (cx, cy, z + 0.44), (0.42, 0.42, 0.045), rot, CHAIR)
        m.box("plastic", (cx + sgn * 0.19 * ca, cy + sgn * 0.19 * sa, z + 0.66),
              (0.05, 0.42, 0.44), rot, CHAIR)             # back rest, on the far side
        for w in (0.17, -0.17):                           # two side plates instead of four legs
            m.box("metal_dark", (cx - w * sa, cy + w * ca, z + 0.21),
                  (0.04, 0.36, 0.42), rot, "#565a5c")
    if parasol:
        m.tube("metal_dark", [(x, y, z), (x, y, z + 2.5)], 0.03, 6, "#6a6e70")
        m.revolve("fabric", [(0.05, 2.62), (0.75, 2.38), (1.35, 2.08)], (x, y, z), 10, r.choice(PARASOL))
        m.tube("metal_dark", [(x, y, z + 2.62), (x, y, z + 2.74)], 0.02, 5, "#6a6e70")


def _planter(m, x, y, z, rot, r, cheap=False):
    m.box("concrete", (x, y, z + 0.27), (0.9, 0.9, 0.54), rot, PLANTER)
    if not cheap:
        m.box("plastic", (x, y, z + 0.72), (0.78, 0.78, 0.42), rot,
              "#5a6748" if r.random() < 0.7 else "#6b5a44")   # hedge, or dry box now and then


def build(cell, m, lod):
    S = surfaces(cell)
    cheap = lod >= 1

    # ---- the three mapped cafe terraces: deck, tables, parasols, planters
    for (x0, y0, x1, y1) in TERRACES:
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        r = rng(round(cx * 10), round(cy * 10), "terrace")
        if _cls(S, cx, cy) not in TERRACE_OK:
            continue
        z = ground(cx, cy)
        if not cheap:
            m.drape("wood", SBox(x0 + 0.2, y0 + 0.2, x1 - 0.2, y1 - 0.2), 0.15, 2.0, WOOD)
        # tables along the long axis, 2.8 m apart
        dx, dy = x1 - x0, y1 - y0
        long_v = dy >= dx                                # terrace runs north-south here
        n = max(1, int((max(dx, dy) - 1.6) // 2.8))
        rot = 0.0 if long_v else 90.0
        for i in range(n):
            t = (i + 0.5) / n
            tx = cx if long_v else x0 + 0.9 + t * (dx - 1.8)
            ty = y0 + 0.9 + t * (dy - 1.8) if long_v else cy
            _table(m, tx, ty, z + 0.15, rot + r.uniform(-6, 6), r,
                   parasol=(not cheap and i % 2 == 0), cheap=cheap)
        # a planter at each free end
        for ex, ey in ((cx, y0 + 0.55), (cx, y1 - 0.55)) if long_v else ((x0 + 0.55, cy), (x1 - 0.55, cy)):
            if _cls(S, ex, ey) in TERRACE_OK:
                _planter(m, ex, ey, z, r.uniform(0, 90), r, cheap=cheap)

    # ---- courtyard clothes lines
    if not cheap:
        for (ax, ay), (bx, by) in LINES:
            if _cls(S, (ax + bx) / 2, (ay + by) / 2) != "yard":
                continue
            r = rng(round(ax), round(ay), "line")
            za, zb = ground(ax, ay), ground(bx, by)
            for px, py, pz in ((ax, ay, za), (bx, by, zb)):
                m.tube("metal_dark", [(px, py, pz), (px, py, pz + 2.2)], 0.045, 6, "#6a6e70")
            zt = min(za, zb) + 2.05
            m.tube("metal_dark", [(ax, ay, zt), (bx, by, zt)], 0.012, 4, "#3c4147")
            L = math.hypot(bx - ax, by - ay)
            ux, uy = (bx - ax) / L, (by - ay) / L
            for i in range(r.randint(2, 4)):              # sheets and shirts on the line
                t0 = r.uniform(0.08, 0.72)
                w = min(r.uniform(0.9, 1.3), L * (0.95 - t0))
                if w < 0.5:
                    continue
                p0 = (ax + ux * t0 * L, ay + uy * t0 * L)
                p1 = (p0[0] + ux * w, p0[1] + uy * w)
                h = r.uniform(0.7, 0.95)
                m.quad("fabric", (p0[0], p0[1], zt - 0.02), (p1[0], p1[1], zt - 0.02),
                       (p1[0], p1[1], zt - 0.02 - h), (p0[0], p0[1], zt - 0.02 - h),
                       r.choice(CLOTH))

    # ---- worn gravel shortcuts, 2 cm over the yard
    if lod == 0:
        for wx, wy, hl, hw, ang in WORN:
            if _cls(S, wx, wy) != "yard":
                continue
            pad = affinity.rotate(SBox(-hl, -hw, hl, hw), ang, (0, 0))
            pad = affinity.translate(pad, wx, wy)
            m.drape("gravel", pad, 0.08, 2.0, "#a39a8b")


# ---------------------------------------------------------------- props
def place(cell):
    S = surfaces(cell)

    def spot(x, y, *want):
        """z or None: stands on one of the wanted surface classes, never in a lane."""
        k = _cls(S, x, y)
        if k not in want:
            return None
        from ks import roads
        if roads.in_lane(x, y, 0.3):
            return None
        dz = 0.13 if k in ("pavement", "path_paved", "cycleway", "steps") else 0.06
        return ground(x, y) + dz

    # waste bin beside the three mapped benches
    z = spot(2560.5, 1537.5, "yard", "path_paved", "pavement")
    if z: yield "furniture/bin_steel", 2560.5, 1537.5, z, 200.0, 1.0
    # bike racks at the two biggest terraces
    z = spot(2548.3, 1481.2, "path_paved", "pavement")
    if z: yield "furniture/bike_rack", 2548.3, 1481.2, z, 118.0, 1.0
    z = spot(2521.4, 1401.6, "path_paved", "pavement", "yard")
    if z: yield "furniture/bike_rack", 2521.4, 1401.6, z, 95.0, 1.0
    # post box where the footway bends into the pedestrian zone
    z = spot(2530.6, 1401.8, "path_paved", "pavement")
    if z: yield "furniture/postbox", 2530.6, 1401.8, z, 265.0, 1.0
    # vending cabinet against the east block
    z = spot(2563.2, 1473.5, "yard")
    if z: yield "furniture/cabinet_s", 2563.2, 1473.5, z, 90.0, 1.0
    # one extra bench under the open part of the footway
    z = spot(2551.0, 1527.0, "yard", "path_paved")
    if z: yield "furniture/bench_iron", 2551.0, 1527.0, z, 175.0, 1.0
    # bench and bin on the quiet west side of the promenade
    z = spot(2540.5, 1511.0, "yard", "path_paved")
    if z: yield "furniture/bench_iron", 2540.5, 1511.0, z, 95.0, 1.0
    z = spot(2541.9, 1513.2, "yard", "path_paved")
    if z: yield "furniture/bin_steel", 2541.9, 1513.2, z, 20.0, 1.0
    # dry shrubs in the back courts and along the promenade
    for sx, sy in ((2414.0, 1534.0), (2426.0, 1482.0), (2566.0, 1526.0),
                   (2537.5, 1500.0), (2545.5, 1522.0), (2541.0, 1495.5)):
        z = spot(sx, sy, "yard", "grass")
        if z: yield "trees/shrub", sx, sy, z, 0.0, 1.0