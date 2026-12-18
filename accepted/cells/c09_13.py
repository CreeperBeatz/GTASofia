"""c09_13: big empty industrial blocks west, a wood over the middle, warehouses and the
ЕРМ Запад substation east. The service road dies at the wood edge; from there worn
tracks and an informal footpath reach the halls and the east yard. One bench, a litter
bin and a board mark the wood entry; a few cars stand by the warehouse doors.
"""
import math
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R


def _track(m, pts, w=1.6, dz=.045, mat="soil", color="#857a66"):
    m.ribbon(mat, pts, w, lambda xs, ys: ground(xs, ys) + dz, color)


def _board(m, x, y, rot_deg, w=2.4, h=1.0, post=1.6, color="#33566e"):
    z = float(ground(x, y))
    a = math.radians(rot_deg)
    for s in (-1, 1):
        px = x + s * (w / 2 - .25) * math.cos(a); py = y + s * (w / 2 - .25) * math.sin(a)
        m.box("metal", (px, py, z + post / 2), (.09, .09, post), rot_deg, "#63665f")
    m.box("sign", (x, y, z + post + h / 2 - .06), (w + .02, .09, h + .02), rot_deg, "#b9b7ae")
    m.box("sign", (x, y, z + post + h / 2 - .06), (w - .18, .11, h - .18), rot_deg, color)


def build(cell, m, lod):
    # ---- worn tracks: the road end, the hall door, the east yard warehouses
    _track(m, [(73, 1137), (85, 1136), (100, 1134), (106, 1132)], 1.7)         # to w389615254
    _track(m, [(40, 1180), (60, 1168), (73, 1137)], 1.5)                       # along the big block
    _track(m, [(73, 1137), (95, 1120), (120, 1100), (150, 1080), (168, 1062)], 1.6)  # east yard
    _track(m, [(160, 1060), (175, 1052), (185, 1045)], 1.4)                    # between the two halls
    _track(m, [(45, 1050), (60, 1052), (72, 1050)], 1.3)                       # to w428636795
    if lod == 0:
        from shapely.geometry import Point
        for x, y in [(106, 1132), (175, 1050), (72, 1049)]:
            m.drape("gravel", Point(x, y).buffer(2.4, 8), .05, 2.0)
        # boards: the wood entry and the east-yard plot gate
        _board(m, 73, 1150, 300, 2.4, .9, 1.5, "#4a6b52")
        _board(m, 165, 1065, 220, 2.6, 1.0, 1.6, "#31536b")


def place(cell):
    # lamps on the service road up to its end at the wood; the road is narrow
    # so push_out leaves them on alternating sides — each arm points at the
    # carriageway (computed from the road centre line)
    for x, y, rot in [(2, 1214, 42), (30, 1186, -138), (56, 1160, -138)]:
        p = R.push_out(x, y, 1.2)
        if p: yield "lights/lamp_steel", p[0], p[1], ground(p[0], p[1]) + .13, rot, 1.0
    # wood entry: bench, litter bin, an info board — on the open pavement side
    # of the fence line w624798610 (the road-end lane and the wood side are
    # both off limits), 3-6 m clear of the fence
    yield "furniture/bench_iron", 76, 1148, ground(76, 1148), 200, 1.0
    yield "furniture/bin_steel", 79, 1147, ground(79, 1147), 200, 1.0
    yield "furniture/info_board", 81, 1146, ground(81, 1146), 300, 1.0
    # (parked vehicles removed: the whole vehicles/ prop family renders as
    # disjointed geometry — front body section detached, floating roof panels;
    # reported in review.json)
    # bollards keep cars off the substation pad
    for x in (191, 192.4, 193.8):
        yield "furniture/bollard", x, 1024, ground(x, 1024), 0, 1.0