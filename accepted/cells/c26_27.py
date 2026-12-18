"""c26_27 - the boulevard edge of the ritual complex: fuel-station apron, shop
forecourt, a pair of waste bins. The boulevard, kerbs, pavement and trees belong
to the ground modules; here only the hard surfaces the map does not carry."""
import math
from shapely.geometry import Polygon, LineString, box as sbox
from shapely.ops import unary_union
from ks import ground, rng
from ks import roads as RO

PAV = "#b4afa7"          # muted forecourt paving
CONC = "#b7b3ab"         # concrete apron under the canopy
JOINT = "#8f8b83"        # expansion joints
KERB = "#a5a199"

CANOPY = [(3475.32, 3799.13), (3485.04, 3794.3), (3495.19, 3814.63), (3485.47, 3819.45)]
SHOP = [(3497.22, 3797.07), (3505.96, 3792.92), (3511.39, 3804.26), (3502.65, 3808.41)]


def _box(cell):
    from ks.data import D
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return sbox(x0 - 2, y0 - 2, x1 + 2, y1 + 2)


def _lanes(cell):
    """Carriageways + a little margin near this cell, for clipping paved surfaces."""
    from ks.data import D
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    near = sbox(x0 - 30, y0 - 30, x1 + 30, y1 + 30)
    ls = []
    for r in RO.drivable():
        if r["bridge"] or r["tunnel"]:
            continue
        ln = LineString([p[:2] for p in r["pts"]])
        if ln.intersects(near):
            ls.append(ln.buffer(r["width"] / 2 + .3, cap_style=2))
    return unary_union(ls) if ls else None


def build(cell, m, lod):
    if cell != "c26_27":
        return
    r = rng(cell, "edge")
    clip = _box(cell)
    lane = _lanes(cell)

    # ---- fuel station: concrete apron around the canopy, clipped to the cell
    apron = Polygon(CANOPY).buffer(1.6).intersection(clip)
    if lane is not None:
        apron = apron.difference(lane)
    if not apron.is_empty:
        m.drape("paving", apron, .05, 4, CONC)
        if lod == 0:
            ang = math.atan2(CANOPY[1][1] - CANOPY[0][1], CANOPY[1][0] - CANOPY[0][0])
            u = (math.cos(ang), math.sin(ang)); v = (-u[1], u[0])
            c = (3485.25, 3806.88)
            for s in (-9.0, -4.5, 0.0, 4.5, 9.0):                     # expansion joints
                p0 = (c[0] + u[0] * s - v[0] * 14, c[1] + u[1] * s - v[1] * 14)
                p1 = (c[0] + u[0] * s + v[0] * 14, c[1] + u[1] * s + v[1] * 14)
                jp = LineString([p0, p1]).buffer(.05).intersection(apron)
                if jp.is_empty or jp.area < .05:
                    continue
                for q in (jp.geoms if jp.geom_type == "MultiPolygon" else [jp]):
                    if q.area >= .05:
                        m.drape("concrete", q, .062, 1, JOINT)
            band = apron.difference(apron.buffer(-.4))                # darker edge strip
            if not band.is_empty:
                m.drape("concrete", band, .07, 2, KERB)

    # ---- shop forecourt along the west and south corners
    fc = LineString([SHOP[3], SHOP[0], SHOP[1]]).buffer(3.4, cap_style=2)
    fc = fc.difference(Polygon(SHOP)).intersection(clip)
    if lane is not None:
        fc = fc.difference(lane)
    if not fc.is_empty:
        m.drape("paving", fc, .10, 4, PAV)
        if lod == 0:
            g = fc if fc.geom_type == "Polygon" else max(fc.geoms, key=lambda q: q.area)
            m.drape("concrete", g.difference(g.buffer(-.35)), .115, 2, KERB)


def place(cell):
    if cell != "c26_27":
        return
    for n, x, y, rot in (("furniture/bin_steel", 3494.8, 3799.8, 25),
                         ("furniture/bin_steel", 3507.6, 3795.6, 155)):
        if RO.in_lane(x, y, .3):
            q = RO.push_out(x, y, .6)
            if q is None:
                continue
            x, y = q
        yield n, x, y, ground(x, y), rot, 1.0