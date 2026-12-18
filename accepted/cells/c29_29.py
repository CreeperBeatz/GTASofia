"""Cell c29_29 (Catholic cemetery quarter, north edge of the dataset): the little
white chapel w669522032 and the parish hall w669522033 stand in open forest grass.
The cemetery service road runs 3.5 m off the chapel's door side, so the chapel gets
a narrow paved walkway hugging its wall, a gravel burial court on the east gable
(the one carrying the cross), flower beds and a bench; the hall gets a gravel side
yard.  A dirt pad under the sign pole at the bus stop and a dirt yard by the house
m2415524303 finish the cell.  Nothing goes into the traffic lanes."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

WALK_Z = 0.13         # paved walkway, same as a pavement, above the 0.0 carriageway
GRAVE_Z = 0.10        # gravel / dirt over the 0.06 grass
SOIL_Z = 0.09         # flower bed soil, a hair above the grass
GRAVEL = ("#c3b9a3", "#cabfa9", "#b8ad97")
PAVE = ("#b5b1a8", "#c0bcb2", "#aaa69d")
DIRT = ("#b0a48e", "#a89c86", "#bfb49c")

# chapel door side: c0 (4063.5,4299.3) -> c1 (4077.4,4292.5); the road runs 3.5 m
# out along n, so the walkway only uses the first 1.35 m of that gap
C0, C1 = (4063.5, 4299.3), (4077.4, 4292.5)
WALK = [(4064.11, 4298.72), (4076.59, 4292.62), (4076.06, 4291.54), (4063.58, 4297.64)]
# gravel burial court on the east gable side (where the cross stands)
COURT = [(4079.8, 4291.8), (4084.8, 4290.6), (4086.6, 4294.6), (4081.6, 4296.2)]
SPUR = [(4083.0, 4292.0), (4078.5, 4291.6)]          # court -> walkway end, stops short of the asphalt
# hall side yard (h1 (4087.4,4296.6) -> h2 (4090.3,4302.7), outward (0.902,-0.429))
HALL = [(4087.67, 4296.47), (4090.57, 4302.57), (4093.46, 4301.20), (4090.56, 4295.10)]
# dirt pad under the bus stop "Католически гробищен парк" (4176.6, 4206.4)
STOP_PAD = shapely.box(4173.4, 4203.6, 4179.6, 4208.4)
# dirt yard on the west side of the house m2415524303 (door edge 4153.7,4307.7-4151.1,4299.6)
HOUSE_PAD = [(4150.4, 4308.0), (4146.6, 4306.8), (4148.0, 4299.4), (4151.6, 4300.4)]
# flower beds at the burial court corners
BEDS = [((4085.6, 4295.6), 2.4, 1.1), ((4080.6, 4290.6), 2.0, 1.0)]

# cross on the chapel ridge above the east (road-facing) gable: MRR of the chapel
# ring, origin (4063.5,4299.3), long dir (0.898,-0.4395), short side 5.82
CX, CY = 4078.68, 4295.11
VX, VY = 0.4395, 0.898              # ridge-normal, horizontal
MAST0, MAST1 = -42.30, -40.55       # below the lowest possible ridge, above the highest
BAR_Z = -40.95


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 10))
    for _ in range(n):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.7, 1.8)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.3:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _pad(m, poly, mat, dz, tint, r, n=3, cols=()):
    """Flat worn pad with a few tone patches."""
    m.drape(mat, poly, dz, 4, tint)
    for _ in range(n):
        cx = r.uniform(poly.bounds[0], poly.bounds[2])
        cy = r.uniform(poly.bounds[1], poly.bounds[3])
        s = r.uniform(0.5, 1.3)
        q = shapely.Polygon([(cx - s, cy - s * .7), (cx + s, cy - s * .8), (cx + s * .9, cy + s * .7), (cx - s * .8, cy + s * .6)])
        q = q.intersection(poly)
        if not q.is_empty and q.area > .3:
            m.drape(mat, q, dz + 0.02, 2, r.choice(cols))


def _cross(m):
    """Slim metal cross standing on the chapel ridge above the east gable."""
    m.tube("metal_dark", [(CX, CY, MAST0), (CX, CY, MAST1)], 0.05, 6, "#4c4a45")
    m.tube("metal_dark", [(CX - VX * .30, CY - VY * .30, BAR_Z), (CX + VX * .30, CY + VY * .30, BAR_Z)], 0.04, 6, "#4c4a45")


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "forecourt")
    step = 4 if lod == 0 else 8
    fine = lod == 0
    m.drape("paving_slab", shapely.Polygon(WALK), WALK_Z, 2, "#b5b1a8")
    for _ in range(4):                                     # patched pours in the walkway
        cx, cy = r.uniform(4064.5, 4076.0), r.uniform(4292.0, 4298.5)
        s = r.uniform(0.6, 1.4)
        q = shapely.Polygon([(cx - s, cy - s * .5), (cx + s, cy - s * .6), (cx + s * .9, cy + s * .5), (cx - s * .8, cy + s * .6)])
        q = q.intersection(shapely.Polygon(WALK))
        if not q.is_empty and q.area > .3:
            m.drape("paving_slab", q, WALK_Z + 0.02, 2, r.choice(PAVE))
    _pad(m, shapely.Polygon(COURT), "gravel", GRAVE_Z, "#c3b9a3", r, 4, GRAVEL)
    _ribbon(m, SPUR, 1.2, "gravel", "#c3b9a3", GRAVE_Z, step, r, fine, GRAVEL)
    _pad(m, shapely.Polygon(HALL), "gravel", GRAVE_Z, "#c6bca6", r, 3, GRAVEL)
    _pad(m, STOP_PAD, "soil", GRAVE_Z, "#b09d7e", r, 3, DIRT)
    _pad(m, shapely.Polygon(HOUSE_PAD), "soil", GRAVE_Z, "#b09d7e", r, 3, DIRT)
    if fine:
        _cross(m)
        for (c, w, d) in BEDS:                             # flower beds at the court corners
            x, y = c
            ca, sa = math.cos(math.radians(32)), math.sin(math.radians(32))
            q = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
            m.drape("soil", shapely.Polygon(q), SOIL_Z, 2, "#6d5a44")
            for _ in range(9):                             # a few dusty blooms
                u, v = r.uniform(-w / 2 + .2, w / 2 - .2), r.uniform(-d / 2 + .15, d / 2 - .15)
                bx, by = x + u * ca - v * sa, y + u * sa + v * ca
                s = r.uniform(.10, .17)
                m.drape("leaves_ground", shapely.Polygon([(bx - s, by), (bx, by + s), (bx + s, by), (bx, by - s)]),
                        SOIL_Z + .05, 2, r.choice(("#9c4a3c", "#c8a24a", "#b9b3a6", "#7d8a52")))


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 4082.6, 4291.2, 300),     # burial court, facing the chapel's east gable
        ("furniture/info_board", 4085.0, 4293.6, 268),     # cemetery plan board at the court edge
        ("furniture/bin_steel", 4081.0, 4295.2, 20),       # court, by the hall side yard
        ("furniture/bike_rack", 4091.8, 4300.2, 32),       # hall side yard, for the sexton
        ("furniture/bollard", 4081.6, 4290.2, 0),          # court west corner, keeps cars off the gravel
        ("furniture/bollard", 4086.2, 4296.2, 0),          # court east corner
        ("furniture/bin_steel", 4175.0, 4204.6, 300),      # bus stop on the cemetery road
        ("furniture/bench_iron", 4173.4, 4202.6, 292),     # bus stop, a place to sit for funerals
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()