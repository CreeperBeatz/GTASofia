"""Cell c29_26: the Бизнес и логистичен център and Светомаркет side street.
A concrete truck court along the north face of the logistics block with wheel
stops, a gravel pad round the two sheds, and bins / a bench by the restaurant.
Nothing in a traffic lane or inside a building."""
import math
import shapely
from ks import ground, rng

APRON_Z = 0.13        # concrete apron, same as a pavement
GRAVE_Z = 0.04        # gravel yard pad

APRONS = [
    (4092.0, 3719.0, 4132.0, 3729.0),    # truck court, north face of w166922671
]
PADS = [
    (4130.0, 3758.0, 4143.0, 3770.0),    # round the w599048230 shed
    (4145.0, 3763.0, 4155.0, 3774.0),    # round the w599048227 hut
]
STAIN = ("#8f8b83", "#9b978f", "#b6b2aa")
GRAV = ("#c3b9a3", "#b8ae98", "#cec4ae")


def _apron(m, bb, r, fine):
    x0, y0, x1, y1 = bb
    m.drape("concrete", shapely.box(x0, y0, x1, y1), APRON_Z, 8, "#a9a59d")
    if not fine:
        return
    for _ in range(4):
        cx = r.uniform(x0 + .5, x1 - .5)
        cy = r.uniform(y0 + .5, y1 - .5)
        s = r.uniform(.5, 1.3)
        m.drape("concrete", shapely.box(cx - s, cy - s * .7, cx + s, cy + s * .7),
                APRON_Z + .02, 2, r.choice(STAIN))
    for i in range(3):                    # wheel stops, trucks back north to the dock
        x = x0 + 8 + i * 10
        gz = ground(x, y0 + 1.0)
        m.box("concrete", (x, y0 + 1.0, gz + APRON_Z + .06), (1.6, .3, .12), 0, "#b0aca2")
        # faded white bay lines running north from each wheel stop
        gz = ground(x + 2.4, y0 + 5)
        for dy in range(2, 9, 2):         # dashed, worn
            m.box("marking", (x + 2.47, y0 + dy, gz + APRON_Z + .03), (.14, 1.2, .02), 0, "#d9d6cc")
    # one long guide line along the dock face
    gz = ground(x0 + 20, y0 + 8.66)
    m.box("marking", ((x0 + x1) / 2, y0 + 8.66, gz + APRON_Z + .03), (x1 - x0 - 6, .12, .02), 0, "#d9d6cc")


def _pad(m, bb, r, fine):
    x0, y0, x1, y1 = bb
    m.drape("gravel", shapely.box(x0, y0, x1, y1), GRAVE_Z, 4, r.choice(GRAV))


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard29")
    for bb in APRONS:
        _apron(m, bb, r, lod == 0)
    for bb in PADS:
        _pad(m, bb, r, lod == 0)


def place(cell):
    r = rng(cell, "place29")
    for n, x, y, rot in (
        ("furniture/bin_steel", 4010.0, 3762.0, 0),      # restaurant front, on the grass
        ("furniture/bench", 4016.5, 3761.0, 160),        # restaurant front
        ("furniture/bin_steel", 4090.0, 3724.0, 0),      # truck court head
        ("furniture/bollard", 4092.5, 3718.5, 0),        # court corner, keep trucks off the grass
        ("furniture/bollard", 4131.5, 3729.5, 0),
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()