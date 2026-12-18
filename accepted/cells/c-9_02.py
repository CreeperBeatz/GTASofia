"""c-9_02: the villa quarter east of Knyazheska (Velikan, Polk. Stoyno Bachiyiski, Podnozhie, Omaya).
Old gardens with clothes lines and vegetable plots, aprons in front of the garage rows, a gravel
deck around the private pool, and street furniture under the trees of Velikan and by the new
apartment block cluster on Omaya."""
import math
import shapely
from shapely.geometry import Point
from ks import Mesh, Wall, D, ground, rng, surfaces
from ks import roads as R

KEEP = ("building", "carriageway", "parking", "water", "path_paved", "pavement")


def _clean(g, cell, shrink=.3):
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
    S = surfaces(cell)
    if any(S.get(k) is not None and not S[k].is_empty and S[k].contains(Point(x, y)) for k in ("building", "water")): return None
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
    z = ground(x, y)
    a = math.radians(rot); dx, dy = math.cos(a) * L / 2, math.sin(a) * L / 2
    for s in (-1, 1):
        px, py = x + s * dx, y + s * dy
        m.tube("metal_dark", [(px, py, ground(px, py) - .1), (px, py, z + 2.25)], .035, 5)
    top = z + 2.2
    m.tube("metal", [(x - dx, y - dy, top), (x, y, top - .18), (x + dx, y + dy, top)], .012, 4)


def _garden_plot(m, x, y, w, h, rot):
    poly = shapely.box(-w / 2, -h / 2, w / 2, h / 2)
    poly = shapely.affinity.rotate(poly, rot, origin=(0, 0))
    m.drape("soil", shapely.affinity.translate(poly, x, y), .09, 2.0)
    a = math.radians(rot)
    for u, v, ln, along in ((0, h / 2, w, rot), (0, -h / 2, w, rot), (w / 2, 0, h, rot + 90), (-w / 2, 0, h, rot + 90)):
        px, py = x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)
        m.box("wood", (px, py, ground(px, py) + .12), (ln, .08, .24), along, color="#8a7355")


def build(cell, m, lod):
    if lod > 0: return
    r = rng(cell)

    # ---- the private pool: gravel deck and a table in the shade
    areas = D.in_cell("areas", cell)
    if areas:
        _drape(m, "gravel", _clean(shapely.Polygon(areas[0]["ring"]).buffer(2.4, quad_segs=2), cell, .2), .09)

    # ---- garage rows: apron in front of the doors
    for bid in ("w519040713", "w519040716", "w519115411"):
        b = D.by_id.get(bid)
        if not b: continue
        _drape(m, "paving_slab", _clean(shapely.Polygon(b["ring"]).buffer(3.2, quad_segs=2), cell), .10)

    # ---- gardens: clothes lines and vegetable plots between Velikan and the older houses
    a = math.radians
    for x, y, rot in ((-3549, -1122, 15), (-3584, -1130, -40), (-3510, -1108, 30), (-3497, -1105, 60), (-3559, -1122, 80), (-3524, -1112, 100), (-3441, -1159, 25), (-3425, -1150, -15)):
        L = 5 + 2 * r.random(); dx, dy = math.cos(a(rot)) * L / 2, math.sin(a(rot)) * L / 2
        if _spot(x, y, cell, .0) and _free_poly(shapely.LineString([(x - dx, y - dy), (x + dx, y + dy)]).buffer(.4), cell):
            _clothesline(m, x, y, rot, L)
    for x, y, w, h, rot in ((-3546, -1128, 4, 5, 15), (-3588, -1134, 5, 4, -40), (-3507, -1106, 4, 4, 30), (-3494, -1103, 4, 5, 60), (-3556, -1120, 5, 4, 80), (-3438, -1163, 4, 4, 25), (-3422, -1147, 5, 4, -15)):
        poly = shapely.affinity.translate(shapely.affinity.rotate(shapely.box(-w / 2 - .3, -h / 2 - .3, w / 2 + .3, h / 2 + .3), rot, origin=(0, 0)), x, y)
        if _spot(x, y, cell, .0) and _free_poly(poly, cell): _garden_plot(m, x, y, w, h, rot)


def place(cell):
    r = rng(cell, "props")
    out = []

    def put(name, x, y, rot, d=.06, sc=1.0):
        s = _spot(x, y, cell, d)
        if s: out.append((name, s[0], s[1], s[2], rot, sc))

    # benches and bins under the trees of Velikan (facing the street)
    for x, y, rot in ((-3563.2, -1112.6, 287), (-3590.6, -1117.2, 287), (-3509.8, -1096.0, 287), (-3486.2, -1099.8, 287), (-3523.8, -1112.8, 107)):
        put("furniture/bench_iron", x, y, rot + r.uniform(-5, 5))
        put("furniture/bin_steel", x + 1.8, y - .6, 0)
    # the new apartment cluster on Omaya: post box, bins, a bench by the walk
    put("furniture/postbox", -3468, -1021.5, 200, .13)
    put("furniture/bin_steel", -3472, -1022, 0, .13)
    put("furniture/bench_iron", -3476.5, -1021, 190, .13)
    put("furniture/container", -3443.5, -1044, 0)
    # pool deck
    put("furniture/picnic_table", -3489, -1058, 30, .09)
    put("furniture/bench_iron", -3487.5, -1066.5, 20, .09)
    # garage rows: bins
    put("furniture/bin_steel", -3592, -1161.5, 0, .10)
    put("furniture/bin_steel", -3565.5, -1122, 0, .10)
    # garden shrubs
    for x, y in ((-3548, -1126), (-3586, -1128), (-3506, -1104), (-3496, -1107), (-3557, -1118)):
        put("trees/shrub", x, y, r.uniform(0, 360))
    # softening shrubs at the pool deck and a post box on Velikan
    for x, y in ((-3486, -1055), (-3490, -1068), (-3477, -1066)):
        put("trees/shrub", x, y, r.uniform(0, 360))
    put("furniture/postbox", -3526.5, -1112.5, 287, .13)
    return out