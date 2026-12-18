"""c54_13: the park between Mim Balkanska and the airport fence: football pitch, pond,
car park and the Airport Training Centre. The data gives grass and a few footways; this
adds the worn dirt paths people actually cut across it, benches and bins along them,
picnic tables by the pond and a board at the park entrance."""
import math
import shapely
from ks import D, ground, rng
from ks import roads as R

PATH_DZ = .09          # worn dirt a little above the grass drape (0.06)
PATH_W = .95           # half width of the worn paths

# parking / south -> along the pitch's east edge, north through the park
P_PITCH = [(9122, 1090), (9112, 1096), (9107, 1106), (9106, 1125), (9107, 1150), (9110, 1175)]
# parking -> Airport Training Centre entrance (SW corner of the building)
P_CENTRE = [(9150, 1098), (9154, 1104), (9153, 1112), (9156.5, 1119)]
# loop around the pond + two links to the pitch path and the centre path
POND_C = (9139.0, 1162.0)
P_LOOP = [(9110, 1172), (9120, 1166), (9126, 1162)]
P_LINK = [(9152, 1150), (9153, 1135), (9153, 1120)]


def _paths(lod):
    out = [shapely.LineString(P_PITCH).buffer(PATH_W, cap_style=2, join_style=2),
           shapely.LineString(P_CENTRE).buffer(PATH_W, cap_style=2, join_style=2),
           shapely.LineString(P_LOOP).buffer(PATH_W, cap_style=2, join_style=2),
           shapely.LineString(P_LINK).buffer(PATH_W, cap_style=2, join_style=2)]
    ring = shapely.Point(*POND_C).buffer(14.5, resolution=12).difference(
        shapely.Point(*POND_C).buffer(12.5, resolution=12))
    out.append(ring)
    return shapely.union_all(out)


def build(cell, m, lod):
    step = 2 if lod == 0 else 8
    m.drape("soil", _paths(lod), PATH_DZ, step)
    if lod == 0:
        # gravel apron at the centre entrance where the path meets the wall
        m.drape("gravel", shapely.Point(9157.0, 1119.5).buffer(1.8, resolution=10), .1, step)


def place(cell):
    out = []
    # benches: along the pitch path looking at the game, by the pond, by the centre
    for n, x, y, rot in (("bench_iron", 9104.5, 1112.0, 180), ("bench_iron", 9099.0, 1132.0, 180),
                         ("bench_iron", 9103.0, 1160.0, 180), ("bench_iron", 9127.0, 1148.0, 55),
                         ("bench_iron", 9150.0, 1168.0, 235), ("bench_iron", 9156.5, 1101.0, 0)):
        out.append((f"furniture/{n}", x, y, ground(x, y) + PATH_DZ, rot, 1.0))
    # bins at the busy corners
    for x, y in ((9121.0, 1092.0), (9146.0, 1157.0), (9157.5, 1098.0), (9108.0, 1172.0)):
        out.append(("furniture/bin_steel", x, y, ground(x, y) + PATH_DZ, 0, 1.0))
    # picnic tables on the grass by the pond
    for x, y, rot in ((9132.0, 1149.0, 20), (9145.0, 1152.0, -30)):
        out.append(("furniture/picnic_table", x, y, ground(x, y) + .06, rot, 1.0))
    # park entrance: info board and bike racks where the footway starts
    out.append(("furniture/info_board", 9149.5, 1096.5, ground(9149.5, 1096.5) + .06, 200, 1.0))
    out.append(("furniture/bike_rack", 9141.0, 1099.0, ground(9141.0, 1099.0) + .06, 65, 1.0))
    return [t for t in out if not R.in_lane(t[1], t[2])]