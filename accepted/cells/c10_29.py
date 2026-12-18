"""Cell c10_29 (Sveta Troitsa, north band): the courtyard of blk.46А between
the slab and the service loop, the entrance of the ОЦ Инжстрой office centre,
the dirt yard paths between the two big warehouses and the industrial sheds,
the bollards along the retail wing and the parked cars by the Strabag office.
No freight tracks here - the rails stay south in c11_28.  Nothing tall goes
into a traffic lane or into a building footprint."""
import math
import shapely
from shapely.geometry import LineString, box as SBox
from ks import ground, rng

PAVE_Z = 0.13        # paved court / apron top above terrain
UNPAVE_Z = 0.10      # dirt path: above the 0.06 yard, below the pavement
DIRT_DARK = ("#a89a80", "#9d9184", "#b0a48e")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


# ---------------------------------------------------------------- helpers (copied, cell files stand alone)
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


# ---------------------------------------------------------------- ground plan
# worn paths and paved courts (all drapes at <= 0.15: they may cross lanes)
PATHS = [
    # blk.46А court: strip along the east face of the slab, and a link to the loop
    ([(223.5, 4331.5), (203.9, 4384.4)], 6.0, "paving_slab", "#c6c2b8", PAVE_Z, False),
    ([(223.5, 4332.0), (234.0, 4342.0), (242.0, 4354.0)], 3.0, "paving_slab", "#c9c5bb", PAVE_Z, False),
    # ОЦ Инжстрой: entrance from the residential road + concrete strip on its west face
    ([(222.0, 4207.5), (232.0, 4210.0), (242.5, 4213.0)], 2.5, "paving_slab", "#c8c4ba", PAVE_Z, False),
    ([(240.6, 4209.5), (245.0, 4227.2)], 3.6, "concrete", "#a9a59d", PAVE_Z, False),
    # warehouse yard: path to the south face, corner path of the big shed, dirt link between the sheds
    ([(250.0, 4232.0), (262.0, 4231.5)], 3.0, "gravel", "#c3b9a3", UNPAVE_Z, True),
    ([(310.0, 4231.0), (322.0, 4234.5), (330.0, 4238.0)], 3.0, "gravel", "#c3b9a3", UNPAVE_Z, True),
    ([(283.0, 4298.0), (290.0, 4288.0), (297.0, 4276.0)], 2.5, "gravel", "#bfae90", UNPAVE_Z, True),
]


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "kvartal")
    step = 4 if lod == 0 else 16
    if lod == 0:
        for pts, w, mat, tint, dz, patches in PATHS:
            _ribbon(m, pts, w, mat, tint, dz, step, r, patches, DIRT_DARK + DIRT_LIGHT)
        # a few dry-grass patches in the blk.46А court, where the paving is cracked
        for cx, cy in ((216, 4344), (212, 4360), (219, 4372), (232, 4346)):
            g = SBox(cx - 1.2, cy - 0.9, cx + 1.2, cy + 0.9)
            m.drape("grass_dry", g, PAVE_Z + 0.01, 2, "#a8a06a")


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        # blk.46А court
        ("furniture/bench_iron", 218.0, 4352.0, 68),
        ("furniture/bench_iron", 208.0, 4376.0, 112),
        ("furniture/bin_steel", 213.0, 4366.0, 30),
        ("furniture/bin_steel", 238.0, 4355.0, 210),
        ("furniture/info_board", 230.0, 4356.0, 250),
        # ОЦ Инжстрой entrance
        ("furniture/info_board", 236.0, 4215.0, 270),
        ("furniture/bollard", 238.0, 4211.5, 0),
        ("furniture/bollard", 234.0, 4210.5, 0),
        # retail wing front, between the wall and the service road
        ("furniture/bollard", 294.5, 4334.1, 0),
        ("furniture/bollard", 303.3, 4331.4, 0),
        ("furniture/bollard", 310.0, 4329.4, 0),
        # warehouse yard
        ("furniture/bin_steel", 292.0, 4284.0, 15),
        ("furniture/bin_steel", 330.0, 4229.5, 200),
        # Strabag office: cars parked along its south-west face
        ("vehicles/saloon", 300.0, 4390.0, 316),
        ("vehicles/compact", 304.5, 4392.5, 316),
        ("vehicles/vaz", 297.5, 4386.0, 316),
    ):
        yield n, x, y, ground(x, y) + 0.10, rot + r.uniform(-6, 6), 0.95 + .1 * r.random()