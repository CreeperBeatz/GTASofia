"""c00_43 — streets and courtyards of the Obelya villa neighbourhood, NW cell.

Hand-made details on top of the shared ground modules:
  * the little park in the NW corner (mapped footways get benches, bins, a
    picnic corner, an info board, brick planters at the path-B entrance),
  * the garage row w546208768: concrete apron along its east wall, a
    clothesline in the garden behind, tyre stacks edging the flower bed.
Standalone: no imports from other cell files.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import ground, rng, surfaces
from ks.mesh import Mesh

# ---- named sizes -----------------------------------------------------------
POLE_H = 1.85           # clothesline poles
WIRE_R = 0.008          # clothesline wire
TYRE_R = 0.33           # stacked tyres
TYRE_H = 0.22
PLANTER = 1.1           # brick planter side
PLANTER_H = 0.45
APRON_W = 3.2           # worn dirt strip east of the garage row
DZ_APRON = 0.10
DZ = 0.09               # generic drape height above the terrain

BENCHES = [(-1728.0, 7190.0, 200), (-1738.0, 7195.6, 210), (-1764.0, 7197.0, 185), (-1774.0, 7194.5, 160)]
BINS = [(-1729.6, 7189.0, 20), (-1765.2, 7196.0, 350)]
PICNICS = [(-1730.5, 7193.0, 25), (-1723.0, 7197.0, 350), (-1734.2, 7185.4, 80)]
SHRUBS = [(-1750.6, 7185.2), (-1743.8, 7187.4), (-1747.2, 7190.6), (-1771.0, 7195.0)]


def build(cell, m, lod):
    if lod > 0:
        return                                              # far away: nothing extra
    r = rng(cell, "courtyards")
    sf = surfaces(cell)
    grass = sf.get("grass")
    yard = sf.get("yard")
    open_ground = shapely.union_all([g for g in (grass, yard) if g is not None and not g.is_empty])

    # ---- garage row w546208768: worn dirt yard strip along its east wall ----
    apron = sbox(-1759.2, 7101.8, -1759.2 + APRON_W, 7123.6)
    m.drape("soil", shapely.intersection(apron, open_ground), dz=DZ_APRON, step=2.0, color="#9d8a6e")

    # ---- garage doors along the east (yard) wall of the row w546208768 ------
    # the shared utility module only opens the wall facing the mapped road;
    # a real garage row opens onto its yard, so the cell adds that door row.
    A, B = (-1759.42, 7101.89), (-1760.66, 7123.89)        # east wall, from the ring
    d = (B[0] - A[0], B[1] - A[1]); L = math.hypot(*d)
    u = (d[0] / L, d[1] / L); n = (u[1], -u[0])            # along, outward normal
    ang = math.degrees(math.atan2(d[1], d[0]))
    nd, sp = 7, L / 7
    for k in range(nd):
        uc = (k + 0.5) * sp
        cx, cy = A[0] + u[0] * uc + n[0] * 0.05, A[1] + u[1] * uc + n[1] * 0.05
        gz = ground(cx, cy)
        wd, hh = min(2.3, sp - 0.7), 2.05
        m.box("concrete", (cx + n[0] * 0.02, cy + n[1] * 0.02, gz + hh / 2 + 0.06), (wd + 0.24, 0.10, hh + 0.12), rot=ang, color="#9b978c")
        col = r.choice(["#7e8a80", "#8a8478", "#a39d8f", "#6e7a72", "#96705a"])
        m.box("metal", (cx + n[0] * 0.09, cy + n[1] * 0.09, gz + hh / 2), (wd, 0.07, hh), rot=ang, color=col)
        for j in range(1, 4):                               # shutter grooves
            m.quad("metal_dark",
                   (cx - u[0] * wd / 2 + n[0] * 0.135, cy - u[1] * wd / 2 + n[1] * 0.135, gz + j * hh / 4),
                   (cx + u[0] * wd / 2 + n[0] * 0.135, cy + u[1] * wd / 2 + n[1] * 0.135, gz + j * hh / 4),
                   (cx + u[0] * wd / 2 + n[0] * 0.135, cy + u[1] * wd / 2 + n[1] * 0.135, gz + j * hh / 4 + 0.03),
                   (cx - u[0] * wd / 2 + n[0] * 0.135, cy - u[1] * wd / 2 + n[1] * 0.135, gz + j * hh / 4 + 0.03),
                   color="#5c564c")

    # ---- clothesline in the garden behind the garages ----------------------
    xs, y0, y1 = -1756.0, 7108.0, 7116.0
    z0 = ground(xs, (y0 + y1) / 2)
    tops = []
    for y in (y0, (y0 + y1) / 2, y1):
        gz = ground(xs, y)
        m.tube("metal_dark", [(xs, y, gz - 0.05), (xs, y, gz + POLE_H)], 0.03, sides=6, color="#5c564c")
        tops.append((xs, y, gz + POLE_H - 0.05))
    for a, b in zip(tops, tops[1:]):                       # wire with a slight sag
        pts = []
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - 0.06 * math.sin(math.pi * t)))
        m.tube("metal", pts, WIRE_R, sides=4, color="#8a8578")
    for i, y in enumerate((y0 + 1.3, y0 + 3.1, (y0 + y1) / 2 + 1.6)):   # a couple of hung cloths
        gz = ground(xs, y)
        w = 0.5 + 0.3 * r.random()
        col = r.choice(["#c8c2b2", "#aeb6bd", "#cbb8a8"])
        top = gz + POLE_H - 0.10                           # hangs just under the wire
        m.quad("fabric", (xs + 0.02, y - w / 2, top), (xs + 0.02, y + w / 2, top),
               (xs + 0.02, y + w / 2, top - 0.72), (xs + 0.02, y - w / 2, top - 0.72), color=col)

    # ---- tyre stacks edging the bed (-1750, 7122) --------------------------
    for cx, cy, n in ((-1750.0, 7122.0, 3), (-1749.2, 7122.9, 2)):
        gz = ground(cx, cy)
        for k in range(n):
            m.prism("rubber", [(cx + 0.04 * k + TYRE_R * math.cos(a), cy + 0.04 * k + TYRE_R * math.sin(a))
                               for a in [i * math.tau / 10 for i in range(10)]],
                    gz + k * TYRE_H, gz + (k + 1) * TYRE_H, color="#33312e")
        m.prism("soil", [(cx + TYRE_R * 0.75 * math.cos(a), cy + TYRE_R * 0.75 * math.sin(a))
                         for a in [i * math.tau / 10 for i in range(10)]],
                gz + n * TYRE_H, gz + n * TYRE_H + 0.02, color="#4a3b2c")

    # ---- brick planters at the path-B entrance (-1747, 7187) ---------------
    for px, py, rot in ((-1748.6, 7186.2, 15), (-1745.4, 7188.9, -10)):
        gz = ground(px, py)
        a, b2 = PLANTER / 2, PLANTER / 2
        cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        ring = [(px + u * cr - v * sr, py + u * sr + v * cr) for u, v in ((-a, -b2), (a, -b2), (a, b2), (-a, b2))]
        m.prism("brick", ring, gz - 0.05, gz + PLANTER_H, color="#9c5a42")
        inner = [(px + u * cr * 0.82 - v * sr * 0.82, py + u * sr * 0.82 + v * cr * 0.82) for u, v in ((-a, -b2), (a, -b2), (a, b2), (-a, b2))]
        m.polygon("soil", inner, gz + PLANTER_H - 0.03, color="#4a3b2c")


def _ok(x, y):
    """True where an object may stand: not in a traffic lane, not inside a building."""
    from ks import roads as R
    if R.in_lane(x, y): return False
    sf = surfaces(_CELL[0])
    for k in ("building", "carriageway", "water"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, Point(x, y)): return False
    return True


_CELL = ["c00_43"]


def place(cell):
    """Benches, bins, picnic tables and shrubs of the little park (all verified off the lanes, on grass)."""
    _CELL[0] = cell
    r = rng(cell, "place")
    gz = lambda x, y: ground(x, y) + 0.06          # standing on grass (dz .06)
    for x, y, rot in BENCHES:
        if _ok(x, y): yield "furniture/bench", x, y, gz(x, y), rot + r.uniform(-8, 8), 1.0
    for x, y, rot in BINS:
        if _ok(x, y): yield "furniture/bin_steel", x, y, gz(x, y), rot, 1.0
    for x, y, rot in PICNICS:
        if _ok(x, y): yield "furniture/picnic_table", x, y, gz(x, y), rot + r.uniform(-10, 10), 1.0
    x, y = -1749.8, 7187.8
    if _ok(x, y): yield "furniture/info_board", x, y, gz(x, y), 45, 1.0
    for x, y in SHRUBS:
        if _ok(x, y): yield r.choice(["trees/shrub", "trees/shrub_b"]), x, y, gz(x, y), r.uniform(0, 360), r.uniform(.85, 1.1)