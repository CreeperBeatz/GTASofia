"""c35_-3 - the north part of the campus: 11-ти / 12-ти blocks, the dormitory slab,
Alberentino kindergarten, Wave Residence under construction and the sports pitch.

Place details: a paved courtyard in the 11-ти block's light well with benches and
a flower bed, street furniture by the dormitory and the 12-ти block entrance.
"""
import math
from shapely.geometry import Point, Polygon, box
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box
from ks import roads as R

# --- 11-ти block courtyard (the building's own light well, inset 0.4 m) ----------
_WELL = [(5357.7, -2105.3), (5345.8, -2104.2), (5347.3, -2089.2), (5359.1, -2090.3)]
_cx = sum(p[0] for p in _WELL) / 4; _cy = sum(p[1] for p in _WELL) / 4
WELL = [(x + (_cx - x) * .05, y + (_cy - y) * .05) for x, y in _WELL]
BED = (5350.8, -2098.6, 5354.2, -2095.8)          # flower bed in the middle
DZ_COURT = 0.12
DZ_BED = 0.17

# --- furniture: (name, x, y, facing deg). 0 = faces +x (east) --------------------
FURN = [
    ("furniture/bench", 5349.6, -2093.5, 90.0),    # courtyard
    ("furniture/bench", 5355.6, -2100.5, 270.0),
    ("furniture/picnic_table", 5352.2, -2101.5, 20.0),
    ("furniture/bin_steel", 5354.2, -2093.0, 0.0),
    ("furniture/bench", 5228.5, -2117.0, 135.0),   # dormitory front
    ("furniture/bike_rack", 5233.0, -2120.0, 135.0),
    ("furniture/bench", 5315.0, -2142.0, 270.0),   # 12-ти block entrance
    ("furniture/bike_rack", 5321.0, -2142.0, 0.0),
    ("furniture/bin_steel", 5318.0, -2142.2, 0.0),
]
DZ = {"pavement": .13, "path_paved": .13, "steps": .13, "cycleway": .13,
      "yard": .06, "grass": .06, "wood": .06, "pitch": .06,
      "parking": .0, "carriageway": .0}


def _surface_z(S, x, y):
    p = Point(x, y)
    for cls, dz in DZ.items():
        g = S.get(cls)
        if g is not None and g.contains(p):
            return ground(x, y) + dz + 0.02
    return ground(x, y) + 0.02


def build(cell, m, lod):
    if lod > 1:
        return m
    m.drape("paving_slab", Polygon(WELL), DZ_COURT, 2.0)
    m.drape("soil", box(*BED), DZ_BED, 2.0)
    return m


def place(cell):
    S = surfaces(cell)
    for name, x, y, rot in FURN:
        if R.in_lane(x, y, .3):
            continue
        r = rng(x, y, "cell-furn")
        yield name, x, y, _surface_z(S, x, y), rot + r.uniform(-5, 5), 1.0