"""c56_-24: the fringe where Самоковско шосе leaves the city: OMV station + workshop row on the
service road, Renault Trucks dealer hall, and a handful of old village houses scattered in the
trees south-west of the highway. The generic modules lay the asphalt, the parking and the trees
but leave the yards empty, so this file adds what people leave behind: worn dirt paths from the
tracks and the highway to the house doors, gravel pads that settle the sheds, a concrete apron
in front of the shop row, and clothes lines in two yards.
Heights: grass/yard underneath is 0.06, parking/carriageway 0.00, pavement 0.13, so worn dirt
sits at 0.10 (above the grass, below the pavement) and pads/aprons at 0.13-0.14.
"""
import math
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks import D, ground, surfaces

SOIL_DZ = 0.10          # worn dirt across grass/yard
PAD_DZ = 0.14           # gravel settling pads under the sheds
APRON_DZ = 0.13         # concrete apron in front of the shop row (pavement height)

# house centres of the village side (for gravel aprons and clothes lines)
HOUSE_A = (9509.86, -6387.66)     # w436635078
HOUSE_B = (9505.41, -6325.91)     # m2950513674
SHED_A = (9406.2, -6394.5)        # m2940613606
SHED_B = (9432.55, -6288.56)      # m2943313711

# worn dirt: track end -> house B, track -> the house pair, house A -> highway pavement
PATHS = [
    ([(9461.7, -6329.7), (9480.0, -6327.5), (9501.0, -6326.0), (9505.0, -6325.0)], 1.4),
    ([(9501.0, -6326.0), (9503.0, -6345.0), (9506.0, -6365.0), (9509.0, -6383.0)], 1.3),
    ([(9509.0, -6383.0), (9520.0, -6390.0), (9528.0, -6393.0)], 1.2),
    ([(9509.0, -6383.0), (9505.0, -6370.0)], 1.0),
]


def _strip(pts, w):
    return LineString(pts).buffer(w / 2, cap_style=2)


def _keep_out(cell):
    """surfaces that must not be covered: buildings, asphalt, parking, water."""
    sf = surfaces(cell)
    return unary_union([sf[k] for k in ("building", "carriageway", "parking", "water") if k in sf])


def build(cell, m, lod):
    step = 2 if lod == 0 else 4
    out = _keep_out(cell)
    soil = unary_union([_strip(pts, w) for pts, w in PATHS]).difference(out.buffer(0.3))
    if not soil.is_empty:
        m.drape("soil", soil, SOIL_DZ, step)
    pads = unary_union([Point(SHED_A).buffer(5.5, resolution=12), Point(SHED_B).buffer(5.0, resolution=12)])
    pads = pads.difference(out.buffer(0.3))
    if not pads.is_empty:
        m.drape("gravel", pads, PAD_DZ, step)
    # concrete apron along the shop row's service-road side (edge of w436635099, facing SE)
    apron = LineString([(9476.6, -6250.2), (9481.2, -6238.2)]).buffer(1.2, cap_style=2).difference(out.buffer(0.3))
    if not apron.is_empty:
        m.drape("paving_slab", apron, APRON_DZ, step)
    # clothes lines: poles and a wire across the yard of HOUSE_A and HOUSE_B
    if lod == 0:
        for bid, ang in (("w436635078", 20.0), ("m2950513674", 65.0)):
            x, y = _yard_out(bid, ang)
            _clothes_line(m, x, y, ang)


def _yard_out(bid, ang):
    """step out of the building footprint along ang until 1 m clear of the walls."""
    poly = D.by_id[bid].poly()
    cx, cy = poly.centroid.x, poly.centroid.y
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for t in [4.0 + 0.5 * i for i in range(20)]:
        x, y = cx + ux * t, cy + uy * t
        if not poly.buffer(1.0).contains(Point(x, y)):
            return x, y
    return cx + ux * 14.0, cy + uy * 14.0


def _clothes_line(m, x0, y0, ang):
    """steel posts in a row, one wire between the end posts, two cloths hanging."""
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    px, py = -uy, ux
    z = float(ground(x0, y0)) + 0.06
    top = z + 2.3
    pts = [(x0 + px * t, y0 + py * t) for t in (0, 2.5, 5.0)]
    for i, (x, y) in enumerate(pts):
        zz = float(ground(x, y))
        m.tube("metal_dark", [(x, y, zz), (x, y, top)], 0.03, sides=6)
    m.tube("metal_dark", [(pts[0][0], pts[0][1], top), (pts[2][0], pts[2][1], top)], 0.012, sides=4)
    for t, col in ((1.2, "#b9b3a6"), (3.4, "#8f9aa3")):
        x, y = pts[0][0] + px * t, pts[0][1] + py * t
        m.quad("fabric", (x, y, top - 0.05), (x + px * 1.1, y + py * 1.1, top - 0.05),
               (x + px * 1.1 + ux * 0.05, y + py * 1.1 + uy * 0.05, top - 0.9),
               (x + ux * 0.05, y + uy * 0.05, top - 0.9), color=col)


def place(cell):
    g = lambda x, y: float(ground(x, y))
    # bench and bin where the two tracks meet the highway, by the light pole
    yield "furniture/bench", 9467.5, -6332.0, g(9467.5, -6332.0) + 0.06, 115, 1.0
    yield "furniture/bin_steel", 9470.5, -6330.5, g(9470.5, -6330.5) + 0.06, 20, 1.0
    # bin by the shop-row apron
    yield "furniture/bin_steel", 9478.5, -6243.0, g(9478.5, -6243.0) + 0.13, 45, 1.0