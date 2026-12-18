"""c22_17: the west half of the Garibaldi square, the Vitosha pedestrian boulevard
and its two cafe terraces. Hand-made details: cafe tables with parasols and chairs
on the two terraces, flower planters, and benches around the Garibaldi statue.
Trees, benches from OSM and the statue itself are placed by the generic props."""
import math
import shapely
from ks import ground, surfaces

# ---- terrace A: the little paved square east of the corner house at (2619,1829)
TA_TABLES = [(2620.0, 1830.0), (2624.0, 1831.0), (2628.0, 1833.0)]
TA_PARASOL = (0, 2)
TA_PLANTERS = [(2629.0, 1839.0), (2625.0, 1837.0)]
# ---- terrace B: the paved square south of the tram loop at (2652,1923)
TB_TABLES = [(2646.0, 1916.0), (2650.5, 1919.5), (2647.0, 1924.5), (2652.5, 1926.0)]
TB_PARASOL = (0, 3)
TB_PLANTERS = [(2643.0, 1912.0)]

CANOPY = "#4d5a44"          # dusty green canvas, not fire-engine red
TOP = "#a9ada7"             # sun-faded plastic table top
CHAIR = "#84888a"           # grey-green cafe chair
HEDGE = "#4a6a3a"           # tinted over the grass texture: olive, not moss yellow


def _circ(r, n=12):
    return [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _at(m, ring, x, y, z0, z1, mat, color=None):
    m.prism(mat, [(x + px, y + py) for px, py in ring], z0, z1, color=color)


def _table(m, x, y, z):
    _at(m, _circ(0.22), x, y, z, z + 0.03, "metal_dark")
    _at(m, _circ(0.045, 8), x, y, z, z + 0.72, "metal_dark")
    _at(m, _circ(0.36), x, y, z + 0.72, z + 0.76, "plastic", TOP)


def _parasol(m, x, y, z):
    _at(m, _circ(0.035, 8), x, y, z, z + 2.45, "metal_dark")
    m.revolve("fabric", [(0.0, 2.50), (1.35, 2.12), (0.0, 2.06)], (x, y, z), sides=12, color=CANOPY)


def _chair(m, x, y, z, rot):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)

    def pt(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)

    for du in (-0.16, 0.16):
        for dv in (-0.16, 0.16):
            cx, cy = pt(du, dv)
            m.box("metal", (cx, cy, z + 0.225), (0.035, 0.035, 0.45), rot=rot)
    cx, cy = pt(0.0, 0.0)
    m.box("plastic", (cx, cy, z + 0.465), (0.40, 0.40, 0.035), rot=rot, color=CHAIR)
    cx, cy = pt(-0.18, 0.0)
    m.box("plastic", (cx, cy, z + 0.66), (0.04, 0.40, 0.38), rot=rot, color=CHAIR)


def _planter(m, x, y, z):
    _at(m, _circ(0.70, 14), x, y, z, z + 0.45, "stone")
    _at(m, _circ(0.60, 14), x, y, z + 0.40, z + 0.46, "soil")
    m.revolve("grass", [(0.0, 0.44), (0.50, 0.70), (0.36, 0.95), (0.0, 1.02)], (x, y, z), sides=10, color=HEDGE)


def _terrace(m, tables, paras, planters, z):
    for i, (x, y) in enumerate(tables):
        _table(m, x, y, z)
        _chair(m, x - 0.75, y, z, 0.0)
        _chair(m, x + 0.75, y, z, 180.0)
        if i in paras:
            _parasol(m, x, y, z)
    for x, y in planters:
        _planter(m, x, y, z)


def build(cell, m, lod):
    sf = surfaces(cell)

    def zz(x, y):
        g = ground(x, y)
        q = sf.get("path_paved")
        if q is not None and not q.is_empty and q.contains(shapely.Point(x, y)):
            return g + 0.13
        return g

    _terrace(m, TA_TABLES, TA_PARASOL, TA_PLANTERS, zz(2620, 1830))
    _terrace(m, TB_TABLES, TB_PARASOL, TB_PLANTERS, zz(2646, 1916))


# benches of the Garibaldi square, turned towards the statue at (2795.9,1819.5)
_BENCHES = [(2790.8, 1810.5, 60.0), (2796.2, 1809.0, 92.0), (2799.6, 1813.0, 120.0), (2788.6, 1815.0, 32.0)]


def place(cell):
    sf = surfaces(cell)
    for x, y, rot in _BENCHES:
        g = ground(x, y)
        q = sf.get("path_paved")
        z = g + (0.13 if q is not None and not q.is_empty and q.contains(shapely.Point(x, y)) else 0.0)
        yield "furniture/bench", x, y, z, rot, 1.0