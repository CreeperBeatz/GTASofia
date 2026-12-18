"""c36_-6: '10-ти блок' and the faculty buildings east of it, with the side street to the
houses on Проф. Борис Боровски. Added here: a gravel landing in front of the block-10
entrance that reaches over the yard to the pavement, a worn line along the faculty
frontage from the bike racks, a bench and bin by the entrance, shrubs by the racks."""
from shapely.geometry import LineString, box
from ks import D, ground, rng, kit

# ---- worn line along the faculties east of 10-ти блок, metres
PATH_FAC = [(5462, -2742), (5470, -2742.5), (5478, -2743), (5486, -2742.5), (5492, -2742), (5496, -2741)]
PATH_W = 2.0
DZ_PATH = 0.08
SOIL = "#8f8069"                                       # worn earth, darker than the dry grass it runs through
GRAVEL_DOOR = box(5417, -2738.2, 5423, -2733.8)          # 10-ти блок entrance landing
DZ_GRAVEL = 0.10

# ---- furniture the OSM points do not carry: (name, x, y, rot, on_pavement)
SPEC = [
    ("furniture/bench", 5436.0, -2735.5, 180, True),     # by the entrance, facing the doors
    ("furniture/bin_steel", 5432.0, -2735.8, 0, True),
]
SHRUBS = [(5408.0, -2735.5), (5412.0, -2735.5)]         # by the bike racks


def build(cell, m, lod):
    step = 2.0 if lod == 0 else 4.0
    m.drape("soil", LineString(PATH_FAC).buffer(PATH_W / 2, cap_style=1, join_style=1), DZ_PATH, step, color=SOIL)
    m.drape("gravel", GRAVEL_DOOR, DZ_GRAVEL, step)
    r = rng(cell, "shrubs")
    for x, y in SHRUBS:
        kit.add(m, "tree/shrub" if r.random() < .6 else "tree/shrub_b", lod,
                pos=(x, y, ground(x, y)), rot=r.uniform(0, 360), scale=r.uniform(.7, .9))


def place(cell):
    for name, x, y, rot, paved in SPEC:
        yield name, x, y, ground(x, y) + (.13 if paved else 0.0), rot, 1.0