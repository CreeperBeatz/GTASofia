"""Cell c28_25: the workshop yard behind Кожарска / Каменоделска and the
Индустриална 11 office.  Concrete loading apron in front of the small hall,
a gravel yard pad between the workshop sheds, oil stains and wheel stops,
a few bins and bollards.  Nothing in a traffic lane or inside a building."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

APRON_Z = 0.13        # concrete apron, same as a pavement
GRAVE_Z = 0.04        # gravel yard pad over the 0.06 yard surface

# concrete aprons: box (x0, y0, x1, y1)
APRONS = [
    (3930.0, 3539.0, 3957.0, 3551.0),    # loading apron, south face of w166920896
]
# gravel yard pads between the sheds
PADS = [
    (3884.0, 3546.0, 3894.0, 3556.0),    # yard in front of the w599470391/92 sheds
    (3909.0, 3583.0, 3919.0, 3593.0),    # gap between the 393/396 sheds and the dormitory
]
STAIN = ("#8f8b83", "#9b978f", "#b6b2aa")
GRAV = ("#c3b9a3", "#b8ae98", "#cec4ae")


def _apron(m, bb, r, fine):
    x0, y0, x1, y1 = bb
    g = shapely.box(x0, y0, x1, y1)
    m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
    if not fine:
        return
    for _ in range(3):                    # oil stains and patched pours
        cx = r.uniform(x0 + .5, x1 - .5)
        cy = r.uniform(y0 + .5, y1 - .5)
        s = r.uniform(.4, 1.1)
        m.drape("concrete", shapely.box(cx - s, cy - s * .7, cx + s, cy + s * .7),
                APRON_Z + .02, 2, r.choice(STAIN))
    # wheel stops along the north edge, for trucks backing to the hall
    for i in range(3):
        x = x0 + 4 + i * 8
        gz = ground(x, y1 - .8)
        m.box("concrete", (x, y1 - .8, gz + APRON_Z + .06), (1.6, .3, .12), 0, "#b0aca2")


def _pad(m, bb, r, fine):
    x0, y0, x1, y1 = bb
    g = shapely.box(x0, y0, x1, y1)
    m.drape("gravel", g, GRAVE_Z, 4, r.choice(GRAV))
    if not fine:
        return
    for _ in range(2):
        cx = r.uniform(x0 + .5, x1 - .5)
        cy = r.uniform(y0 + .5, y1 - .5)
        s = r.uniform(.5, 1.2)
        m.drape("gravel", shapely.box(cx - s, cy - s * .8, cx + s, cy + s * .8),
                GRAVE_Z + .02, 2, r.choice(GRAV))


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard25")
    fine = lod == 0
    for bb in APRONS:
        _apron(m, bb, r, fine)
    for bb in PADS:
        _pad(m, bb, r, fine)


def place(cell):
    r = rng(cell, "place25")
    for n, x, y, rot in (
        ("furniture/bin_steel", 3920.0, 3566.0, 0),      # workshop row, by the lane
        ("furniture/container_green", 3941.0, 3550.0, 15),   # hall yard
        ("furniture/bin_steel", 3962.0, 3562.0, 0),      # dormitory entrance side
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()