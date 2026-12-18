"""c03_22: the west half of Zapadna street - 1960s co-op blocks east of the road,
garage row + service yard + small houses west of it, forest behind.
What the camera should see at eye level: worn dirt shortcuts across the front grass,
concrete slabs at the stairwell doors, a gravel apron along the garages,
benches and bins where people stand, clothes poles in the courtyard gaps."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box

SOIL = None              # worn paths: gravel stock reads pale against the grass
GRAVEL = None            # garage / yard apron
PAD = "#a5a199"           # stairwell slab, weathered concrete
WOOD = "#8b7355"

# worn paths: (x0, y0, x1, y1, width) - clipped to grass so they never touch a road
PATHS = [
    (-1033.5, 2872.0, -1019.0, 2872.0, 2.2),     # bl.108 stairwell door
    (-1037.5, 2909.0, -1023.0, 2909.0, 2.2),     # bl.107
    (-1042.5, 2945.0, -1028.5, 2945.0, 2.2),     # bl.106
    (-1044.0, 2920.0, -1048.0, 2920.0, 1.2),     # two-storey house on the west side
    (-1035.5, 2892.0, -999.0, 2892.0, 2.0),      # courtyard gap bl.108 / bl.107
    (-1039.5, 2928.0, -999.0, 2928.0, 2.0),      # courtyard gap bl.107 / bl.106
]
APRONS = [                                    # (x0, y0, x1, y1, half width)
    (-1056.0, 2826.0, -1058.5, 2872.0, 2.2),    # along the garage row doors
    (-1065.0, 2901.0, -1067.0, 2921.0, 2.6),    # in front of the industrial hall
]
PADS = [(-1019.6, 2872.0), (-1023.6, 2909.0), (-1029.0, 2945.0)]   # stairwell slabs
POLES = [(-1012.0, 2893.6, -1006.0, 2893.6), (-1014.0, 2929.6, -1008.0, 2929.6)]  # clothes lines


def build(cell, m, lod):
    sf = surfaces(cell)
    ok = unary_union([g for k in ("grass", "yard", "bare") for g in (sf.get(k),) if g is not None])
    r = rng(cell, "yard")
    step = 4 if lod == 0 else 8
    # worn dirt shortcuts
    worn = unary_union([LineString([p[:2], p[2:4]]).buffer(p[4] / 2, cap_style=1) for p in PATHS])
    worn = worn.intersection(ok)
    for q in shapely.get_parts(worn):
        if getattr(q, "geom_type", "") == "Polygon" and q.area > 0.5:
            m.drape("gravel", q, 0.09, step, SOIL)
    # gravel aprons
    apr = unary_union([LineString([p[:2], p[2:4]]).buffer(p[4], cap_style=1) for p in APRONS]).intersection(ok)
    for q in shapely.get_parts(apr):
        if getattr(q, "geom_type", "") == "Polygon" and q.area > 0.5:
            m.drape("gravel", q, 0.08, step, GRAVEL)
    if lod > 0:
        return
    # concrete slabs at the doors
    for x, y in PADS:
        q = sbox(x - 1.4, y - 1.0, x + 1.4, y + 1.0).intersection(ok)
        if q.is_empty or q.area < 0.5:
            continue
        m.drape("concrete", q, 0.12, 2, PAD)
    # clothes poles + wire in the gaps
    for x0, y0, x1, y1 in POLES:
        for x, y in ((x0, y0), (x1, y1)):
            gz = ground(x, y)
            m.tube("wood", [(x, y, gz - 0.1), (x, y, gz + 2.2)], 0.07, 6, WOOD)
        gz0, gz1 = ground(x0, y0), ground(x1, y1)
        m.tube("metal_dark", [(x0, y0, max(gz0, gz1) + 2.05), (x1, y1, max(gz0, gz1) + 2.05)], 0.012, 4, "#6a6660")


def place(cell):
    g = lambda x, y: ground(x, y)
    yield "furniture/bench", -1031.0, 2890.5, g(-1031.0, 2890.5) + 0.06, 180, 1.0
    yield "furniture/bench_iron", -1035.0, 2927.0, g(-1035.0, 2927.0) + 0.06, 180, 1.0
    yield "furniture/bin_steel", -1026.0, 2874.5, g(-1026.0, 2874.5) + 0.12, 30, 1.0
    yield "furniture/bin_steel", -1030.0, 2911.0, g(-1030.0, 2911.0) + 0.12, 30, 1.0
    yield "furniture/bin_steel", -1036.0, 2947.0, g(-1036.0, 2947.0) + 0.12, 30, 1.0
    yield "furniture/bin_steel", -1055.5, 2848.0, g(-1055.5, 2848.0) + 0.06, 90, 1.0
    yield "furniture/container_green", -1057.0, 2896.0, g(-1057.0, 2896.0) + 0.06, 90, 1.0
    yield "furniture/bike_rack", -1024.5, 2907.0, g(-1024.5, 2907.0) + 0.12, 0, 1.0