"""c-10_02: Knyazheska / Divna corner of Karpuzitsa.
Details the generic modules leave empty: the kindergarten yard (ДГ №60 „Бор"), the supermarket
corner by Divna, the apron and waste corner of the 1990 tower on Divna, the garage row on
Stefan Peshev, and the small gardens of the old houses: clothes lines, vegetable plots."""
import math
import shapely
from shapely.geometry import Point
from ks import Mesh, Wall, D, ground, rng, surfaces
from ks import roads as R

KEEP = ("building", "carriageway", "parking", "water", "path_paved", "pavement")


def _clean(g, cell, shrink=.3):
    """What is left of g once buildings, streets, parking and old paving are taken out."""
    S = surfaces(cell)
    bad = shapely.union_all([S[k] for k in KEEP if S.get(k) is not None and not S[k].is_empty]).buffer(-shrink)
    g = g.difference(bad).difference(R._lane_area(.35))
    return g.intersection(shapely.box(*D.cells[cell]["bounds"]))


def _drape(m, mat, g, dz, step=2.0):
    for p in getattr(g, "geoms", [g]):
        if p.geom_type == "Polygon" and p.area > 1.0:
            m.drape(mat, p, dz, step)


def _spot(x, y, cell, d=.06):
    """(x, y, z) where a small object may stand, or None: never in a lane, never in a building."""
    S = surfaces(cell); p = Point(x, y)
    if any(S.get(k) is not None and not S[k].is_empty and S[k].contains(p) for k in ("building", "water")): return None
    q = R.push_out(x, y, .5)
    if q is None: return None
    x, y = q
    if R.in_lane(x, y, .3): return None
    return x, y, ground(x, y) + d


def _free_poly(poly, cell):
    """True when a whole footprint (garden plot, clothes line) stays off streets and buildings."""
    S = surfaces(cell)
    bad = shapely.union_all([S[k] for k in ("building", "water", "carriageway", "parking") if S.get(k) is not None and not S[k].is_empty])
    return poly.intersection(bad.buffer(.3)).is_empty and poly.intersection(R._lane_area(.3)).is_empty


def _clothesline(m, x, y, rot, L=6.0):
    """Two steel posts and one sagging wire: every garden here has one."""
    z = ground(x, y)
    a = math.radians(rot); dx, dy = math.cos(a) * L / 2, math.sin(a) * L / 2
    for s in (-1, 1):
        px, py = x + s * dx, y + s * dy
        m.tube("metal_dark", [(px, py, ground(px, py) - .1), (px, py, z + 2.25)], .035, 5)
    top = z + 2.2
    m.tube("metal", [(x - dx, y - dy, top), (x, y, top - .18), (x + dx, y + dy, top)], .012, 4)


def _garden_plot(m, x, y, w, h, rot):
    """A dug vegetable plot: soil, low wooden boards."""
    poly = shapely.box(-w / 2, -h / 2, w / 2, h / 2)
    poly = shapely.affinity.rotate(poly, rot, origin=(0, 0))
    m.drape("soil", shapely.affinity.translate(poly, x, y), .09, 2.0)
    a = math.radians(rot)
    for u, v, ln, along in ((0, h / 2, w, rot), (0, -h / 2, w, rot), (w / 2, 0, h, rot + 90), (-w / 2, 0, h, rot + 90)):
        px, py = x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)
        m.box("wood", (px, py, ground(px, py) + .12), (ln, .08, .24), along, color="#8a7355")


def build(cell, m, lod):
    if lod > 0: return
    S = surfaces(cell)
    r = rng(cell)
    box = shapely.box(*D.cells[cell]["bounds"])

    # ---- kindergarten yard: worn path from the street parking to the door, sand pit, play corner
    kp = shapely.Polygon([(-3670, -1090), (-3667.6, -1090), (-3667.6, -1072.5), (-3705, -1072.5), (-3705, -1074.7), (-3669.4, -1074.7), (-3669.4, -1089.5), (-3670, -1089.5)])
    _drape(m, "paving", kp.intersection(box.difference(S.get("parking", shapely.Polygon()))), .135, 2.0)
    m.drape("sand", shapely.box(-3702, -1081.5, -3696.5, -1077.5), .11, 2.0)
    for a, b, c, d in ((-3702.3, -1081.8, -3696.2, -1081.5), (-3702.3, -1077.5, -3696.2, -1077.2), (-3702.3, -1081.8, -3702.0, -1077.2), (-3696.5, -1081.8, -3696.2, -1077.2)):
        m.wall("wood", Wall((a, b), (c, d), ground(a, b) - .05, ground(a, b) + .30), color="#8a7355")
    # gravel under the play equipment so it does not sink into the grass
    m.drape("gravel", shapely.box(-3696, -1086, -3684, -1076).intersection(box), .10, 2.0)

    # ---- supermarket corner: paving in front of the shops, kept clear of the entrance
    _drape(m, "paving_slab", _clean(shapely.box(-3624, -1122, -3597, -1085), cell, .2), .135, 2.0)

    # ---- tower on Divna: concrete apron along its street face, to the pavement
    tw = D.by_id["w176766074"]
    _drape(m, "paving", _clean(shapely.Polygon(tw["ring"]).buffer(2.5, quad_segs=2), cell), .11, 2.0)

    # ---- garage row on Stefan Peshev: apron in front of the doors
    b = D.by_id["w176767706"]
    _drape(m, "paving_slab", _clean(shapely.Polygon(b["ring"]).buffer(3.5, quad_segs=2), cell), .10, 2.0)

    # ---- the old houses' gardens: clothes lines and vegetable plots off Divna and Knyazheska
    a = math.radians
    for x, y, rot in ((-3681, -1117, 20), (-3674, -1108, -35), (-3660, -1131, 60), (-3688, -1128, 80), (-3652, -1103, 10)):
        L = 5 + 2 * r.random(); dx, dy = math.cos(a(rot)) * L / 2, math.sin(a(rot)) * L / 2
        if _spot(x, y, cell, .0) and _free_poly(shapely.LineString([(x - dx, y - dy), (x + dx, y + dy)]).buffer(.4), cell):
            _clothesline(m, x, y, rot, L)
    for x, y, w, h, rot in ((-3686, -1122, 4, 6, 20), (-3672, -1112, 5, 4, -35), (-3657, -1128, 4, 5, 60), (-3690, -1132, 6, 4, 80), (-3649, -1106, 4, 4, 10), (-3666, -1098, 5, 4, 0)):
        poly = shapely.affinity.translate(shapely.affinity.rotate(shapely.box(-w / 2 - .3, -h / 2 - .3, w / 2 + .3, h / 2 + .3), rot, origin=(0, 0)), x, y)
        if _spot(x, y, cell, .0) and _free_poly(poly, cell): _garden_plot(m, x, y, w, h, rot)


def place(cell):
    r = rng(cell, "props")
    out = []

    def put(name, x, y, rot, d=.06, sc=1.0):
        s = _spot(x, y, cell, d)
        if s: out.append((name, s[0], s[1], s[2], rot, sc))

    # kindergarten: play equipment, benches for the parents, waste
    put("furniture/slide", -3694, -1082, 200, .10)
    put("furniture/climbing_frame", -3688, -1079, 20, .10)
    put("furniture/swing", -3690, -1085, 90, .10)
    put("furniture/bench_iron", -3674, -1073.6, 180, .135)
    put("furniture/bench_iron", -3680, -1073.6, 180, .135)
    put("furniture/container_green", -3706, -1074.5, 0)
    put("furniture/bin_steel", -3671.5, -1075.5, 0, .135)
    put("furniture/info_board", -3670.6, -1076.5, 205, .135)
    put("furniture/bell_green", -3704.5, -1075.5, 0, .10)
    # supermarket corner
    put("furniture/bike_rack", -3617, -1120, 90, .135)
    put("furniture/bike_rack", -3604, -1120, 90, .135)
    put("furniture/bin_steel", -3612, -1120.5, 0, .135)
    put("furniture/bin_steel", -3607.5, -1120.5, 0, .135)
    put("furniture/picnic_table", -3597, -1096, 90)
    put("furniture/picnic_table", -3597, -1100.5, 90)
    put("furniture/bollard", -3620, -1122, 0, .135)
    put("furniture/bollard", -3616, -1122.5, 0, .135)
    put("furniture/bollard", -3605, -1122.5, 0, .135)
    put("furniture/bollard", -3601, -1122, 0, .135)
    # tower on Divna: waste corner and a bench by the entrance
    put("furniture/container", -3745, -1112.5, 0, .11)
    put("furniture/container", -3742.5, -1112.5, 0, .11)
    put("furniture/bin_steel", -3740, -1112.5, 0, .11)
    put("furniture/bench_iron", -3752, -1112.5, 180, .11)
    # garage row
    put("furniture/bin_steel", -3790, -1189.5, 0, .10)
    # gardens: shrubs where the plots are
    put("trees/shrub", -3684.5, -1124, r.uniform(0, 360))
    put("trees/shrub", -3659, -1126, r.uniform(0, 360))
    put("trees/shrub", -3691, -1130, r.uniform(0, 360))
    return out