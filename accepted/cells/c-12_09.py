"""c-12_09 — hillside village quarter, Gorna banja north-east (streets Лотос,
Синьо езеро, Перуника).

What the shared modules leave empty here, and what this file adds:
- worn dirt desire-lines across the community green between the apartment
  rows and the two playgrounds / basketball court (people cut corners the
  paved footway does not reach);
- a gravel apron in front of and around the garage row on Перуника, minus
  the carriageway;
- benches under the trees of the green, bins at the playgrounds, a picnic
  table by the small playground (place).

Nothing else: the houses, the kindergarten yard and the streets are the
generic modules' job; this cell only fills the gaps they leave.
"""
import math
from shapely.geometry import Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m) ---------------------------------------------------------------
PATH_W = 1.5        # worn dirt path width
PATH_DZ = 0.10      # sits over the yard/grass drape (0.06), under pavement (0.13)
APRON = 3.0         # gravel strip around the garage row
GRAVEL_DZ = 0.10

# desire lines across the green: from the paved footway ends to the play areas
PATHS = [
    [(-4062.5, 325.2), (-4055.0, 333.0), (-4047.5, 341.5)],   # footway -> big playground
    [(-4062.5, 325.2), (-4052.0, 326.5), (-4044.5, 327.5)],   # footway -> small playground
    [(-4051.3, 361.8), (-4044.0, 365.5), (-4038.5, 367.5)],   # footway -> basketball court
    [(-4027.4, 313.2), (-4031.0, 320.0), (-4036.5, 325.5)],   # east footway -> small playground
]

GARAGE = "w442131702"

# benches / bins / table: x, y, facing (deg, 0 = +x)
FURNITURE = [
    ("furniture/bench", -4029.6, 334.8, -35, 1.0),     # under the tree at -4026.9,332.9
    ("furniture/bench", -4027.3, 346.6, -60, 1.0),     # under the tree at -4024.8,343.9
    ("furniture/bench", -4053.8, 352.5, 10, 1.0),      # west edge of the big playground
    ("furniture/bench", -4041.0, 333.5, 80, 1.0),      # between the two playgrounds
    ("furniture/bin_steel", -4050.2, 340.8, 0, 1.0),   # big playground corner
    ("furniture/bin_steel", -4036.8, 366.2, 0, 1.0),   # by the court
    ("furniture/bin_steel", -4058.6, 322.6, 0, 1.0),   # footway end
    ("furniture/picnic_table", -4046.8, 322.8, 25, 1.0),
]


def build(cell, m, lod):
    if lod > 1:
        return                                                    # far view: the green reads fine without
    # worn dirt paths
    for pts in PATHS:
        m.ribbon("soil", pts, PATH_W, lambda xs, ys: ground(xs, ys) + PATH_DZ)
    # gravel apron around the garage row, minus everything a car drives on
    b = D.by_id[GARAGE]
    pad = Polygon(b["ring"]).buffer(APRON, join_style=1)
    near = R.drivable_near(b["centre"][0], b["centre"][1], 40)
    if near:
        from shapely.ops import unary_union
        pad = pad.difference(unary_union([R.line(r).buffer(r["width"] / 2 + .2, cap_style=2) for r in near]))
    if not pad.is_empty:
        m.drape("gravel", pad, GRAVEL_DZ, 3.0)


def place(cell):
    for name, x, y, rot, k in FURNITURE:
        yield name, x, y, ground(x, y) + .02, rot, k