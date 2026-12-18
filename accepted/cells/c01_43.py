"""c01_43 — streets and courtyards of the Obelya villa neighbourhood, NE cell.

Hand-made details:
  * a desire path (worn soil, 1.4 m) from the Anastas Razboynikov pavement
    south across the big grass field to the 24-ta pavement,
  * a gravel track along the garage-and-shed row north of the field,
  * a gravel yard apron in front of the small industrial hall w546208622
    with two bins, and a plastered transformer kiosk (ТП) on a gravel pad.
Standalone: no imports from other cell files.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import ground, rng, surfaces
from ks.mesh import Mesh

# ---- named sizes -----------------------------------------------------------
PATH_W = 1.4            # desire path width
TRACK_W = 3.0           # gravel track between the sheds
KIOSK_W, KIOSK_D, KIOSK_H = 2.6, 1.8, 2.4      # transformer kiosk
KIOSK_AT = (-1560.0, 7100.0)
DZ_DIRT = 0.09          # soil over grass (.06) — never coplanar
DZ_GRAVEL = 0.08

DESIRE = [(-1516.2, 7155.5), (-1514.6, 7143.0), (-1513.2, 7128.0), (-1512.2, 7112.0),
          (-1511.3, 7096.0), (-1510.4, 7080.0), (-1509.6, 7062.0), (-1508.9, 7047.0), (-1508.3, 7033.0)]
TRACK = [(-1595.0, 7172.0), (-1570.0, 7172.3), (-1545.0, 7172.0), (-1528.0, 7171.6), (-1512.0, 7171.9)]
CELL = [-1600, 7000, -1400, 7200]


def _clip(g):
    """Keep only the part inside this cell's box (geometry must not leave it)."""
    return shapely.intersection(g, sbox(CELL[0] + 1, CELL[1] + 1, CELL[2] - 1, CELL[3] - 1))


def build(cell, m, lod):
    if lod > 0:
        return                                              # far away: nothing extra
    r = rng(cell, "fields")
    sf = surfaces(cell)
    grass, yard = sf.get("grass"), sf.get("yard")
    soft = shapely.union_all([g for g in (grass, yard) if g is not None and not g.is_empty])

    # ---- desire path across the field --------------------------------------
    strip = _clip(LineString(DESIRE).buffer(PATH_W / 2, cap_style=2))
    m.drape("soil", shapely.intersection(strip, grass), dz=DZ_DIRT, step=2.0, color="#8a7358")
    for t in (0.18, 0.52, 0.83):                            # a few worn darker patches
        x, y = LineString(DESIRE).interpolate(t, normalized=True).coords[0]
        w = 0.5 + 0.4 * r.random()
        m.drape("soil", shapely.buffer(Point(x + r.uniform(-.3, .3), y), w), dz=DZ_DIRT + 0.012, step=1.0, color="#6f5c46")

    # ---- gravel track along the shed row ------------------------------------
    strip = _clip(LineString(TRACK).buffer(TRACK_W / 2, cap_style=2, join_style=2))
    m.drape("gravel", shapely.intersection(strip, soft), dz=DZ_GRAVEL, step=2.0, color="#a8a294")

    # ---- apron in front of the industrial hall w546208622 --------------------
    # the hall is a tilted box; its long wall runs (-1546.97,7127.28) -> (-1528.97,7103.71)
    # with the yard on the south-west side (normal [-0.795,-0.607])
    p1, p2 = (-1546.97, 7127.28), (-1528.97, 7103.71)
    nx, ny = -0.795 * 4.5, -0.607 * 4.5
    apron = _clip(shapely.Polygon([p1, p2, (p2[0] + nx, p2[1] + ny), (p1[0] + nx, p1[1] + ny)]))
    m.drape("gravel", shapely.intersection(apron, soft), dz=DZ_GRAVEL, step=2.0, color="#a29c8e")

    # ---- transformer kiosk (ТП) on a gravel pad ------------------------------
    kx, ky = KIOSK_AT
    gz = ground(kx, ky)
    pad = _clip(sbox(kx - KIOSK_W / 2 - 0.5, ky - KIOSK_D / 2 - 0.5, kx + KIOSK_W / 2 + 0.5, ky + KIOSK_D / 2 + 0.5))
    m.drape("gravel", _clip(pad), dz=DZ_GRAVEL - 0.01, step=1.0, color="#a8a294")
    rot = 90.0                                              # long side east-west
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    a, b2 = KIOSK_W / 2, KIOSK_D / 2
    ring = [(kx + u * cr - v * sr, ky + u * sr + v * cr) for u, v in ((-a, -b2), (a, -b2), (a, b2), (-a, b2))]
    m.prism("plaster", ring, gz - 0.1, gz + KIOSK_H - 0.15, color="#cfc8b4")
    m.prism("concrete", ring, gz + KIOSK_H - 0.15, gz + KIOSK_H, color="#9d9a92")   # flat lid
    # door on the south face, recessed
    m.quad("door", (kx - 0.45 * cr + b2 * sr, ky - 0.45 * sr - b2 * cr, gz + 0.05),
           (kx + 0.45 * cr + b2 * sr, ky + 0.45 * sr - b2 * cr, gz + 0.05),
           (kx + 0.45 * cr + b2 * sr, ky + 0.45 * sr - b2 * cr, gz + 1.9),
           (kx - 0.45 * cr + b2 * sr, ky - 0.45 * sr - b2 * cr, gz + 1.9), color="#5f6a63")
    m.prism("concrete", [(kx + u * cr - v * sr, ky + u * sr + v * cr) for u, v in
                         ((-a - 0.12, -b2 - 0.12), (a + 0.12, -b2 - 0.12), (a + 0.12, b2 + 0.12), (-a - 0.12, b2 + 0.12))],
            gz + KIOSK_H, gz + KIOSK_H + 0.08, color="#8f8c84")     # drip edge


def _ok(x, y):
    from ks import roads as R
    if R.in_lane(x, y): return False
    sf = surfaces(_CELL[0])
    for k in ("building", "carriageway", "water"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, Point(x, y)): return False
    return True


_CELL = ["c01_43"]


def place(cell):
    """Two bins by the industrial hall, a bench facing the shed track, shrubs by the kiosk."""
    _CELL[0] = cell
    r = rng(cell, "place")
    gz = lambda x, y: ground(x, y) + 0.06
    for x, y, rot in ((-1543.5, 7100.5, 180), (-1537.5, 7100.8, 180)):
        if _ok(x, y): yield "furniture/bin_steel", x, y, gz(x, y), rot, 1.0
    x, y = -1571.0, 7169.4
    if _ok(x, y): yield "furniture/bench", x, y, gz(x, y), 90 + r.uniform(-6, 6), 1.0
    for x, y in ((-1556.5, 7097.5), (-1563.0, 7102.8), (-1549.0, 7098.0)):
        if _ok(x, y): yield r.choice(["trees/shrub", "trees/shrub_b"]), x, y, gz(x, y), r.uniform(0, 360), r.uniform(.85, 1.05)