"""c08_13: the Костенец street bends north past two warehouses and an ochre 1970s block.

Worn dirt tracks link the street to the warehouse doors and the fenced factory plot;
the small wood south of the street gets one informal footpath. Lamps follow the street,
containers and bins gather by the warehouse, a few cars park at the kerb.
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
    # ---- tracks from the street to the doors
    _track(m, [(-114, 1048), (-127, 1044), (-140, 1040)], 1.7)          # w167324971 entrance
    _track(m, [(-100, 1061), (-93, 1055), (-88, 1048)], 1.5)            # w393288572
    _track(m, [(-93, 1080), (-80, 1078), (-66, 1080), (-64, 1084)], 1.6)  # along to w392864410
    _track(m, [(-71, 1075), (-60, 1068), (-52, 1062)], 1.5)             # to the long warehouse
    _track(m, [(-112, 1035), (-95, 1022), (-70, 1015), (-45, 1022)], 1.4)  # footpath through the wood
    if lod == 0:
        from shapely.geometry import Point
        for x, y in [(-88, 1046), (-140, 1039), (-52, 1060)]:
            m.drape("gravel", Point(x, y).buffer(2.4, 8), .05, 2.0)
        # plain boards at the fenced plot gate and by the ochre block
        _board(m, -87, 1071, 130, 2.6, 1.0, 1.6, "#4a5a6e")
        _board(m, -138, 1036, 90, 2.4, .9, 1.5, "#6e5a45")


def place(cell):
    # lamps down the Костенец street (it runs NNE here, lamps on the west
    # shoulder so the curved arm reaches over the carriageway to the east)
    for x, y in [(-118, 1030), (-115, 1047), (-114, 1062), (-114, 1080)]:
        p = R.push_out(x, y, 1.2)
        if p: yield "lights/lamp_steel", p[0], p[1], ground(p[0], p[1]) + .13, 10, 1.0
    for x, y in [(-93, 1077), (-71, 1072)]:
        p = R.push_out(x, y, 1.2)
        if p: yield "lights/lamp_steel", p[0], p[1], ground(p[0], p[1]) + .13, 260, 1.0
    # bins and a container by the warehouse doors
    yield "furniture/bin_steel", -90, 1053, ground(-90, 1053), 90, 1.0
    yield "furniture/container", -60, 1068, ground(-60, 1068), 60, 1.0
    yield "furniture/container", -58, 1070, ground(-58, 1070), 60, 1.0
    # bench and a litter bin at the ochre block entrance
    yield "furniture/bench_iron", -142, 1041, ground(-142, 1041), 90, 1.0
    yield "furniture/bin_steel", -141, 1043.5, ground(-141, 1043.5), 0, 1.0
    # (parked vehicles removed: the whole vehicles/ prop family renders as
    # disjointed geometry — front body section detached, floating roof panels;
    # reported in review.json)
    # (speed sign removed: lights/sign_speed30/40 render as blank white
    # discs — sign face texture missing; reported in review.json)