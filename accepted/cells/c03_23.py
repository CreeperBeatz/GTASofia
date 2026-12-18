"""c03_23: the north half of Zapadna street - bl.100 at the corner with Najcho Canov,
bl.99/101/88/89 further north, small 1960s houses and two warehouses in the forest edge.
Eye level: dirt shortcuts from the pavement to every stairwell door, slabs under the doors,
gravel in front of the warehouses, benches and bins along the pavement."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box

SOIL = None
GRAVEL = None
PAD = "#a5a199"

PATHS = [                                    # from the pavement to the stairwell door
    (-1055.5, 3045.0, -1047.5, 3045.0, 2.2),  # bl.100 west face
    (-1033.0, 2986.0, -1033.0, 2991.5, 1.8),  # bl.100 corner door on Najcho Canov
    (-1061.5, 3091.0, -1053.0, 3091.0, 2.2),  # bl.99 west face
    (-1028.0, 3130.0, -1028.0, 3123.0, 1.6),  # bl.101 from the cross street
    (-1055.0, 3130.0, -1055.0, 3136.0, 1.6),  # bl.88 south door
    (-1006.0, 3137.0, -1006.0, 3142.5, 1.6),  # bl.89 south door
]
APRONS = [
    (-1092.0, 3129.0, -1092.0, 3138.0, 2.4),  # warehouse east face
    (-1097.0, 3191.0, -1088.0, 3191.0, 2.4),  # warehouse south face
    (-1076.0, 3168.0, -1082.0, 3168.0, 1.6),  # little lane to the 1960 houses
]
PADS = [(-1047.8, 3045.0), (-1033.0, 2992.0), (-1052.8, 3091.0), (-1055.0, 3136.5), (-1006.0, 3143.0)]


def build(cell, m, lod):
    sf = surfaces(cell)
    ok = unary_union([g for k in ("grass", "yard", "bare") for g in (sf.get(k),) if g is not None])
    step = 4 if lod == 0 else 8
    worn = unary_union([LineString([p[:2], p[2:4]]).buffer(p[4] / 2, cap_style=1) for p in PATHS]).intersection(ok)
    for q in shapely.get_parts(worn):
        if getattr(q, "geom_type", "") == "Polygon" and q.area > 0.5:
            m.drape("gravel", q, 0.09, step, SOIL)
    apr = unary_union([LineString([p[:2], p[2:4]]).buffer(p[4], cap_style=1) for p in APRONS]).intersection(ok)
    for q in shapely.get_parts(apr):
        if getattr(q, "geom_type", "") == "Polygon" and q.area > 0.5:
            m.drape("gravel", q, 0.08, step, GRAVEL)
    if lod > 0:
        return
    for x, y in PADS:
        q = sbox(x - 1.4, y - 1.0, x + 1.4, y + 1.0).intersection(ok)
        if not q.is_empty and q.area > 0.5:
            m.drape("concrete", q, 0.12, 2, PAD)


def place(cell):
    g = lambda x, y: ground(x, y)
    yield "furniture/bench", -1053.0, 3042.5, g(-1053.0, 3042.5) + 0.06, 180, 1.0
    yield "furniture/bench_iron", -1059.5, 3089.5, g(-1059.5, 3089.5) + 0.06, 180, 1.0
    yield "furniture/bench", -1050.0, 3133.5, g(-1050.0, 3133.5) + 0.06, 270, 1.0
    yield "furniture/bin_steel", -1049.5, 3047.5, g(-1049.5, 3047.5) + 0.12, 30, 1.0
    yield "furniture/bin_steel", -1054.5, 3093.5, g(-1054.5, 3093.5) + 0.12, 30, 1.0
    yield "furniture/bin_steel", -1053.5, 3134.5, g(-1053.5, 3134.5) + 0.12, 30, 1.0
    yield "furniture/bin_steel", -1004.5, 3139.5, g(-1004.5, 3139.5) + 0.12, 30, 1.0
    yield "furniture/container", -1090.5, 3141.5, g(-1090.5, 3141.5) + 0.06, 0, 1.0
    yield "furniture/bike_rack", -1049.5, 3042.5, g(-1049.5, 3042.5) + 0.12, 0, 1.0