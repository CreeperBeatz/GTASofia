"""c-7_12 (Ovcha kupel NW): worn dirt paths between the blocks, the parking, the
playground and the garage row; benches and bins at the entrances.

The ground here is grass + a mottled yard; the only paved things are the two
service roads and one footway. Everything people walk (parking -> бл.402, the
courtyard -> playground -> recycling, the houses/garages at the north end) has
no path at all, so real life wore one into the grass. We lay thin soil sheets
4 cm above the grass (2 cm above the yard apron) and clip them off the
carriageways, the parking and the building footprints.
"""
import functools
import shapely
from shapely.geometry import LineString, box as sbox
from ks import Mesh, D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-7_12"
PATH_DZ = 0.10          # grass sits at .06, the yard apron at .08: .10 clears both by >= 2 cm
SOFT = ("grass", "yard", "bare", "wood", "industrial")
HARD = ("building", "carriageway", "parking", "pavement", "path_paved", "path_unpaved",
        "steps", "water", "cycleway", "pitch", "playground", "flowerbed")


@functools.lru_cache(None)
def _clip():
    bx = cell_box(CELL)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .05, cap_style=2)
                              for r in R.drivable()
                              if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(bx)]
                             or [sbox(1e9, 1e9, 1e9 + 1, 1e9 + 1)])
    sf = surfaces(CELL)
    hard = shapely.union_all([sf[k] for k in HARD if k in sf] or [sbox(1e9, 1e9, 1e9 + 1, 1e9 + 1)])
    soft = shapely.union_all([sf[k] for k in SOFT if k in sf] or [sbox(1e9, 1e9, 1e9 + 1, 1e9 + 1)])
    return lane, hard, soft, bx


def worn(m, pts, width, dz=PATH_DZ, step=2):
    """A trodden dirt path along pts, clipped off everything that is not soft ground."""
    lane, hard, soft, bx = _clip()
    g = LineString(pts).buffer(width / 2, cap_style=1, join_style=1)
    g = g.difference(lane).difference(hard).intersection(soft).intersection(bx)
    for part in shapely.get_parts(g):
        if part.geom_type == "Polygon" and part.area > 1.0:
            m.drape("soil", part, dz, step)


def build(cell, m, lod):
    step = 2 if lod == 0 else 6
    # бл.402 entrance -> parking -> the service road at the west
    worn(m, [(-3052, 812), (-3075, 816), (-3092, 824), (-3096, 838)], 2.2, step=step)
    # бл.406А entrance -> the road between it and the parking
    worn(m, [(-3045, 868), (-3048, 856)], 2.2, step=step)
    # the courtyard of the Лавандулова block, past the playground and the
    # recycling point, on to the 2007 block at the east
    worn(m, [(-3160, 939), (-3140, 939), (-3126, 939), (-3116, 939), (-3108, 940),
             (-3080, 943), (-3050, 946)], 2.4, step=step)
    # north end: house, then round the west end of the garage row to its doors (east)
    worn(m, [(-3154, 958), (-3155, 970), (-3155, 982), (-3152, 992), (-3144, 994)], 2.0, step=step)
    # Промишлена 10 (2009) entrance to the footway
    worn(m, [(-3108, 914), (-3096, 917), (-3088, 918)], 2.0, step=step)
    # a gravel apron in front of the garage doors (east face, beside Промишлена)
    lane, hard, soft, bx = _clip()
    pad = sbox(-3144.5, 975, -3139.8, 997).difference(hard).intersection(soft).intersection(bx)
    for part in shapely.get_parts(pad):
        if part.geom_type == "Polygon" and part.area > 1.0:
            m.drape("gravel", part, 0.09, step)


def place(cell):
    z = lambda x, y: float(ground(x, y))
    r = rng("c-7_12", "place")
    # benches: one at the playground, one in the block courtyard, one by the parking
    yield "furniture/bench", -3123.0, 940.0, z(-3123, 940) + .06, 90 + r.uniform(-5, 5), 1.0
    yield "furniture/bench", -3157.0, 936.5, z(-3157, 936.5) + .06, 90 + r.uniform(-5, 5), 1.0
    yield "furniture/bin_steel", -3052.0, 814.0, z(-3052, 814) + .06, r.uniform(0, 360), 1.0
    yield "furniture/bin_steel", -3046.0, 866.0, z(-3046, 866) + .06, r.uniform(0, 360), 1.0
    yield "furniture/bin_steel", -3125.0, 943.5, z(-3125, 943.5) + .06, r.uniform(0, 360), 1.0
    yield "furniture/bin_stone", -3129.5, 950.0, z(-3129.5, 950) + .06, r.uniform(0, 360), 1.0
    yield "furniture/bin_steel", -3155.0, 940.5, z(-3155, 940.5) + .06, r.uniform(0, 360), 1.0
    yield "furniture/container", -3131.0, 951.5, z(-3131, 951.5) + .06, 20 + r.uniform(-8, 8), 1.0