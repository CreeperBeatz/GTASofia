# Cell c25_02 — Lozenets SE: the sports centre's forecourt, the pitch-side path,
# gravel yards by the two 9-storey towers and the substation pad.
from ks import ground, rng, cell_box

X0, Y0, X1, Y1 = cell_box('c25_02').bounds


def _g(x, y):
    return float(ground(x, y))


def build(cell, m, lod):
    r = rng(cell, 'c25_02')
    gy = lambda xs, ys: ground(xs, ys) + 0.09

    # pitch-side path: along the west and the north edge of the pitch
    m.ribbon('gravel', [(3204, -1186), (3204, -1150), (3205, -1116), (3211, -1107), (3219, -1105)], 1.8, gy, color='#c9c0b0')
    # sports centre forecourt along its north face (KFC blocks the east end)
    m.ribbon('paving_slab', [(3235, -1057), (3243, -1053), (3255, -1047), (3267, -1045), (3279, -1043)], 2.4,
             lambda xs, ys: ground(xs, ys) + 0.11)
    if lod == 0:
        # tower 5B south yard and tower 5C south yard: worn gravel
        m.ribbon('gravel', [(3285, -1187), (3295, -1187), (3305, -1183), (3313, -1187)], 3.0, gy, color='#c9c0b0')
        m.ribbon('gravel', [(3317, -1147), (3325, -1145), (3335, -1145), (3343, -1147)], 3.0, gy, color='#c9c0b0')
        # substation: gravel pad on three sides
        m.ribbon('gravel', [(3323, -1125), (3331, -1129), (3339, -1125)], 2.0, gy, color='#c4bbac')
        # KFC corner: a couple of picnic spots on the grass south of it
        m.box('paving_slab', (3289, -1077, _g(3289, -1077) + 0.05), (3.2, 3.2, 0.1))


def place(cell):
    r = rng(cell, 'c25_02-place')
    spots = [
        # forecourt
        ('furniture/bench', 3245, -1051, 90),
        ('furniture/bench', 3257, -1047, 90),
        ('furniture/bin_steel', 3269, -1045, 0),
        ('furniture/bike_rack', 3279, -1043, 0),
        # pitch side
        ('furniture/bench', 3212, -1105, 0),
        ('furniture/bin_steel', 3205, -1140, 0),
        # tower yards
        ('furniture/bin_steel', 3297, -1185, 0),
        ('furniture/bench', 3305, -1183, 180),
        ('furniture/bin_steel', 3321, -1143, 0),
        ('furniture/bin_steel', 3333, -1143, 0),
        ('furniture/bench_iron', 3327, -1141, 0),
        # KFC corner
        ('furniture/picnic_table', 3289, -1077, 30),
        ('furniture/bin_steel', 3293, -1079, 0),
    ]
    for name, x, y, rot in spots:
        z = _g(x, y) + (0.10 if name.endswith('picnic_table') else 0.0)   # on the little slab
        yield name, x, y, z, rot + r.uniform(-8, 8), 1.0