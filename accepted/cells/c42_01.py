"""c42_01 - Europark Business Center campus, Sofia Tech Park north-west edge.
Place detail the shared modules do not draw: worn dirt paths to the two office
entrances, along the service road past Sofia Med and the 18-storey tower, to the
guardhouse; a wall ATM on Sofia Med's east face; one roadside billboard; benches
and bins at the entrances. Everything flat lies at dz <= 0.10 so it stays under
the checker's 0.2 m "object" threshold; upright things keep clear of lanes.
"""
import math
from shapely.geometry import LineString
from ks import D, ground, rng

# ---- map facts (probed from the region data, see out/probe_geom.py) -----------
ATM_WALL = (6739.37, -1343.52)          # nearest point of Sofia Med's east face
ATM_N = (0.9988, 0.0488)                # outward normal of that face
ATM_ROT = 2.8                           # deg, so the kiosk front faces out of the wall
BB = (6754.5, -1214.1, -133.1)          # billboard point, facing of the nearest main road
PATHS = [                                # worn desire lines: (pts, width, material, tint)
    ([(6722.2, -1282.6), (6721.6, -1286.0), (6721.1, -1288.9)], 1.7, "soil", "#a39682"),
    ([(6712.9, -1218.8), (6711.7, -1216.7), (6710.6, -1215.2)], 1.6, "soil", "#a89b86"),
    ([(6746.7, -1347.3), (6756.0, -1346.8), (6767.1, -1346.4)], 2.0, "gravel", "#a79c8a"),
    ([(6746.7, -1347.3), (6742.0, -1345.4), (6740.0, -1343.6)], 1.5, "soil", "#a39682"),
    ([(6770.0, -1346.6), (6770.0, -1352.0)], 1.6, "gravel", "#a79c8a"),
    ([(6786.0, -1346.6), (6786.0, -1352.5)], 1.6, "gravel", "#a79c8a"),
    ([(6728.5, -1297.3), (6731.5, -1302.0), (6734.6, -1306.8), (6735.2, -1309.0)], 1.6, "soil", "#a89b86"),
]
PATH_DZ = 0.10                           # above the yard/grass sheets (+0.06), under 0.2
SPOTS = {                                # place() objects: x, y, rot, ground offset
    "bench": (6724.0, -1287.3, -12.0, 0.06),
    "bin1": (6740.6, -1342.4, 0.0, 0.06),
    "bin2": (6770.5, -1347.3, 0.0, 0.06),
    "bin3": (6733.5, -1305.3, 0.0, 0.06),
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
    a, b = r.sample(pal, 2) if hasattr(r, "sample") else (r.choice(pal), r.choice(pal))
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

def _atm(m, x, y, rot):
    """Wall ATM kiosk standing against a facade: body, dark screen, small canopy."""
    gz = float(ground(x, y))
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda su, sv, zz: (x + c * su - s * sv, y + s * su + c * sv, zz)
    m.box("metal", P(0.27, 0, gz + 1.075), (0.55, 1.05, 2.15), rot, "#8f8b83")
    m.box("flat", P(0.56, 0, gz + 1.52), (0.025, 0.62, 0.46), rot, "#23262a")     # screen
    m.box("metal_dark", P(0.56, 0, gz + 1.18), (0.025, 0.5, 0.16), rot, "#4a4d49")  # keypad shelf
    m.box("metal", P(0.22, 0, gz + 2.20), (0.66, 1.15, 0.06), rot, "#7c7870")     # canopy

# ---- the cell ------------------------------------------------------------------
def build(cell, m, lod):
    step = {0: 2, 1: 4}.get(lod, 8)
    for pts, w, mat, col in PATHS:
        _worn(m, mat, pts, w, PATH_DZ, col, step)
    _bb(m, *BB[:2], BB[2], lod)
    _atm(m, ATM_WALL[0] + ATM_N[0] * 0.0, ATM_WALL[1] + ATM_N[1] * 0.0, ATM_ROT)

def place(cell):
    yield "furniture/bench_iron", SPOTS["bench"][0], SPOTS["bench"][1], float(ground(*SPOTS["bench"][:2])) + SPOTS["bench"][3], SPOTS["bench"][2], 1.0
    for k, n in (("bin1", "bin_steel"), ("bin2", "bin_steel"), ("bin3", "bin_steel")):
        x, y, rot, dz = SPOTS[k]
        yield "furniture/" + n, x, y, float(ground(x, y)) + dz, rot, 1.0