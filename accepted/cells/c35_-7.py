"""c35_-7: the sports corner of the campus - hall of the mining university, two pitches,
the 'Baroko' lake and the crossing by the main road. What the maps do not know yet:
the worn desire lines between parking, hall steps and the crossing, a gravel landing
at the hall doors, benches by the steps and on the lake promenade, a few shrubs."""
from shapely.geometry import LineString, box
from ks import D, ground, rng, kit

# ---- the desire lines, metres. Worn dirt: soil draping 8 cm above the terrain,
#      above the grass (6 cm) and below the pavement (13 cm) so it reads as a footpath
PATH_HALL = [(5236, -2919), (5252, -2928), (5262, -2935), (5276, -2943), (5288, -2949), (5300, -2954), (5308, -2958), (5312, -2960)]
PATH_CROSS = [(5316.5, -2959.5), (5314.5, -2948), (5313.2, -2938), (5313.2, -2925), (5313.8, -2912), (5314.8, -2900), (5316, -2893), (5319, -2887.5), (5322.5, -2883)]
PATH_W = 2.2
GRAVEL_STEPS = box(5311, -2964, 5323, -2957.5)          # landing in front of the hall doors
DZ_PATH, DZ_GRAVEL = 0.08, 0.10
SOIL = "#8f8069"                                       # worn earth, darker than the dry grass it runs through

# ---- furniture that OSM does not place yet: (name, x, y, rot, on_pavement)
SPEC = [
    ("furniture/bench", 5308.5, -2961.5, 0, False),      # west of the steps, facing the doors
    ("furniture/bench", 5325.0, -2961.5, 180, False),    # east of the steps, same
    ("furniture/bin_steel", 5326.5, -2963.5, 0, False),
    ("furniture/bench_iron", 5360.0, -2889.5, 270, True),   # lake promenade, facing the water
    ("furniture/bench_iron", 5372.0, -2889.5, 270, True),
    ("furniture/bin_steel", 5366.0, -2890.2, 0, True),
]
# ---- shrub clusters: (x, y) on bare ground by the lake corner
SHRUBS = [(5329.5, -2891.5), (5331.0, -2892.6), (5330.0, -2893.6)]


def _drape_paths(m, lod):
    step = 2.0 if lod == 0 else 4.0
    for pts in (PATH_HALL, PATH_CROSS):
        m.drape("soil", LineString(pts).buffer(2.0 / 2, cap_style=1, join_style=1), DZ_PATH, step, color=SOIL)
    m.drape("gravel", GRAVEL_STEPS, DZ_GRAVEL, step)


def build(cell, m, lod):
    _drape_paths(m, lod)
    r = rng(cell, "shrubs")
    for x, y in SHRUBS:
        kit.add(m, "tree/shrub" if r.random() < .6 else "tree/shrub_b", lod,
                pos=(x, y, ground(x, y)), rot=r.uniform(0, 360), scale=r.uniform(.7, 1.0))


def place(cell):
    for name, x, y, rot, paved in SPEC:
        z = ground(x, y) + (.13 if paved else 0.0)
        yield name, x, y, z, rot, 1.0