"""c35_-6: the north end of the campus - '8-ми блок' and the small faculties to the south,
with the zebra crossing on Росарио street where everyone actually walks. The maps give
pavement along the road; what is missing is the worn line along the block frontage from
the crossing to its entrance, benches and a bin for the students, and a hedge of shrubs
under the windows."""
from shapely.geometry import LineString
from ks import D, ground, rng, kit

# ---- worn desire line along the front of 8-ми блок (south face), metres
PATH_BLOCK8 = [(5331, -2737), (5342, -2739), (5352, -2740), (5365, -2741), (5378, -2741), (5388, -2741), (5394, -2742)]
PATH_W = 2.2
DZ_PATH = 0.08
SOIL = "#8f8069"                                       # worn earth, darker than the dry grass it runs through

# ---- furniture the OSM points do not carry: (name, x, y, rot, on_pavement)
SPEC = [
    ("furniture/bench_iron", 5334.5, -2736.8, 270, False),   # by the crossing, facing the road
    ("furniture/bin_steel", 5337.0, -2736.5, 0, False),
    ("furniture/bench", 5360.0, -2743.2, 270, False),        # under the windows, facing the path
    ("furniture/bench", 5380.0, -2743.2, 270, False),
    ("furniture/bin_steel", 5370.0, -2743.0, 0, False),
]
# ---- shrub hedge under the south windows of 8-ми блок
SHRUBS = [(5352.0, -2744.6), (5355.5, -2744.6), (5359.0, -2744.6)]


def build(cell, m, lod):
    step = 2.0 if lod == 0 else 4.0
    m.drape("soil", LineString(PATH_BLOCK8).buffer(PATH_W / 2, cap_style=1, join_style=1), DZ_PATH, step, color=SOIL)
    r = rng(cell, "shrubs")
    for x, y in SHRUBS:
        kit.add(m, "tree/shrub" if r.random() < .6 else "tree/shrub_b", lod,
                pos=(x, y, ground(x, y)), rot=r.uniform(0, 360), scale=r.uniform(.75, .95))


def place(cell):
    for name, x, y, rot, paved in SPEC:
        yield name, x, y, ground(x, y) + (.13 if paved else 0.0), rot, 1.0