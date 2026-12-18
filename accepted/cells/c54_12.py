"""c54_12: the logistics yard on Mim Balkanska / Rayna Kasabova. The generic modules
leave the aprons bare, so this adds what a working yard has: gravel pads under the
waste-container rows, a bollard line in front of the office entrances, benches and
bike racks by the offices, bins at the warehouse doors."""
import math
import shapely
from ks import D, ground, rng
from ks import roads as R

# gravel pads under the container rows (verified clear of lanes and buildings)
PAD_S = [(9009, 901.5), (9047, 901.5), (9047, 908.0), (9009, 908.0)]     # by w603654640
PAD_N = [(9134, 984.0), (9156, 984.0), (9156, 993.0), (9134, 993.0)]     # by w299115014
PAD_STEP = 2


def build(cell, m, lod):
    step = PAD_STEP if lod == 0 else 8
    for pad in (PAD_S, PAD_N):
        m.drape("gravel", shapely.Polygon(pad).buffer(.4, join_style=2), .06, step)
    if lod == 0:
        # concrete wheel stops at the end of each container row
        for x, y, a in ((9011.5, 904.6, 0), (9044.5, 904.6, 0), (9136.5, 988.4, 0), (9153.5, 988.4, 0)):
            z = ground(x, y)
            m.box("concrete", (x, y, z + .09), (2.2, .3, .18), a, "#a19d93")


def place(cell):
    out = []
    # waste containers on the gravel pads, mixed grey / green
    for x, y, n in ((9013.0, 904.6, "container"), (9021.5, 904.6, "container_green"),
                    (9030.0, 904.6, "container"), (9038.5, 904.6, "container_green"),
                    (9138.0, 988.4, "container"), (9146.5, 988.4, "container_green")):
        out.append((f"furniture/{n}", x, y, ground(x, y) + .05, 0, 1.0))
    # bollard line in front of the office block (Мими Балканска 140)
    for x, y in ((9092.0, 914.0), (9092.0, 918.0), (9092.0, 922.0), (9092.0, 926.0), (9092.0, 930.0)):
        out.append(("furniture/bollard", x, y, ground(x, y) + .05, 0, 1.0))
    # bins and benches where office staff sit
    for n, x, y, rot in (("bin_steel", 9117.5, 901.0, 0), ("bench_iron", 9121.0, 901.0, 180),
                         ("bin_steel", 9124.0, 947.0, 0), ("bench_iron", 9127.5, 948.5, 90),
                         ("bike_rack", 9093.5, 933.0, 0)):
        out.append((f"furniture/{n}", x, y, ground(x, y) + .05, rot, 1.0))
    return [t for t in out if not R.in_lane(t[1], t[2])]