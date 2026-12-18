"""c43_01 - Sofia Tech Park footbridge, bus stops and the service road along the
old fairground slope. Place detail the shared modules do not draw: six roadside
billboards (faded abstract fields, no brands), worn desire lines from the two
sheltered bus stops to the zebra crossing and from the footbridge stair foot to
the paved footway, a bench at the stair foot, and the steel bins the furniture
module leaves out beside sheltered stops (it only adds a bin at stops without a
shelter). The two mapped "elevator" points sit where the footbridge deck is level
with the ground, so a shaft there would be an empty box: left out on purpose.
"""
import math
from shapely.geometry import LineString
from ks import D, ground, rng

# ---- map facts (probed from the region data, see out/probe_geom.py) -----------
BBS = [                                     # point, facing of nearest main road
    (6814.0, -1265.7, -133.1), (6904.9, -1296.5, 46.4), (6843.4, -1292.1, -132.6),
    (6878.2, -1325.1, -132.6), (6985.6, -1375.5, 46.4), (6848.4, -1245.0, 62.2),
]
PATHS = [
    ([(6822.4, -1286.6), (6821.6, -1293.0), (6821.2, -1298.6)], 1.5, "soil", "#a39682"),
    ([(6822.0, -1316.4), (6821.4, -1308.0), (6821.2, -1302.4)], 1.5, "soil", "#a89b86"),
    ([(6947.0, -1328.2), (6955.0, -1316.0), (6964.0, -1303.0)], 1.5, "soil", "#a39682"),
]
PLAZA = ([(6900.8, -1389.6), (6903.2, -1391.5), (6905.6, -1393.4)], 1.5)   # worn pad at the stair foot
PATH_DZ = 0.10
SPOTS = {                                   # place() objects: x, y, rot, ground offset
    "bin1": (6824.4, -1286.2, 0.0, 0.06),   # end of shelter 1, on the grass
    "bin2": (6824.6, -1318.4, 0.0, 0.06),   # end of shelter 2, in the yard
    "bench": (6907.5, -1388.5, -135.0, 0.06),
}

# ---- helpers (copied into every cell file; cell files never import each other)
def _worn(m, mat, pts, width, dz, color, step):
    g = LineString(pts).buffer(width / 2, cap_style=1, join_style=1, quad_segs=6)
    m.drape(mat, g, dz, step, color)

def _bb(m, x, y, rot, lod):
    """Roadside billboard: steel posts, framed panel, two faded colour blocks, no text."""
    gz = float(ground(x, y))
    r = rng(x, y, "bb")
    W, H = r.choice([(3.2, 2.2), (4.0, 2.5), (3.6, 2.4)])
    z0 = gz + 2.05
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    u = (c, s)                                        # front normal
    v = (-s, c)                                       # along the panel
    P = lambda su, sv, zz: (x + u[0] * su + v[0] * sv, y + u[1] * su + v[1] * sv, zz)
    if lod >= 2:                                      # far away: two flat cards
        m.quad("flat", P(0, -W / 2, z0), P(0, W / 2, z0), P(0, W / 2, z0 + H), P(0, -W / 2, z0 + H), "#b6b0a4")
        return
    m.box("metal", P(0, 0, z0 + H / 2), (0.07, W, H), rot, "#8e8a82")           # panel slab
    pal = ["#8f867a", "#a79a83", "#6f7d74", "#9b8d7d", "#7d8690", "#a89f92"]
    a, b = r.sample(pal, 2)
    if r.random() < 0.5:                              # two horizontal bands
        h1 = H * r.uniform(0.38, 0.5)
        m.quad("flat", P(0.048, -W / 2, z0 + 0.06), P(0.048, W / 2, z0 + 0.06), P(0.048, W / 2, z0 + h1), P(0.048, -W / 2, z0 + h1), a)
        m.quad("flat", P(0.048, -W / 2, z0 + h1 + 0.04), P(0.048, W / 2, z0 + h1 + 0.04), P(0.048, W / 2, z0 + H - 0.06), P(0.048, -W / 2, z0 + H - 0.06), b)
    else:                                             # two vertical fields
        w1 = W * r.uniform(0.55, 0.68)
        m.quad("flat", P(0.048, -W / 2, z0 + 0.06), P(0.048, w1 - W / 2, z0 + 0.06), P(0.048, w1 - W / 2, z0 + H - 0.06), P(0.048, -W / 2, z0 + H - 0.06), a)
        m.quad("flat", P(0.048, w1 - W / 2 + 0.04, z0 + 0.06), P(0.048, W / 2, z0 + 0.06), P(0.048, W / 2, z0 + H - 0.06), P(0.048, w1 - W / 2 + 0.04, z0 + H - 0.06), b)
    top = z0 + H * 0.55                               # posts behind the panel
    for sv in (-W / 4, W / 4):
        m.box("metal_dark", P(-0.10, sv, (gz - 0.25 + top) / 2), (0.13, 0.13, top - gz + 0.25), rot, "#5d6058")
        if lod == 0:                                  # diagonal brace post foot -> panel bottom
            m.tube("metal", [P(-0.10, sv, gz + 0.15), P(-0.02, sv, z0 + 0.12)], 0.035, 4, "#5d6058")

# ---- the cell ------------------------------------------------------------------
def build(cell, m, lod):
    step = {0: 2, 1: 4}.get(lod, 8)
    for pts, w, mat, col in PATHS:
        _worn(m, mat, pts, w, PATH_DZ, col, step)
    pts, w = PLAZA
    _worn(m, "gravel", pts, w * 2, PATH_DZ, "#a79c8a", step)
    for x, y, rot in BBS:
        _bb(m, x, y, rot, lod)

def place(cell):
    for k, n in (("bin1", "bin_steel"), ("bin2", "bin_steel")):
        x, y, rot, dz = SPOTS[k]
        yield "furniture/" + n, x, y, float(ground(x, y)) + dz, rot, 1.0
    x, y, rot, dz = SPOTS["bench"]
    yield "furniture/bench_iron", x, y, float(ground(x, y)) + dz, rot, 1.0