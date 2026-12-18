"""c-6_-5 — Gardova glava West, ravine side: a worn forest footpath from the service
road down to the pond clearing, door paths along the Сребриста липа row, gravel at
the two garages, clothes lines in the back yards, a bench and board by the pond."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

SOIL, GRAVEL = "soil", "gravel"
PATH_W, PATH_DZ, YARD_DZ = 1.6, .09, .08      # above the grass/wood drape (.06), below pavement (.13)
POLE_H = 2.1


def _near_roads(cell):
    bx = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    return [r for r in R.drivable() if R.line(r).intersects(bx)]


def _door_path(m, cell, b, roads, r, step):
    """One worn dirt ribbon from the road verge to the front door of a village house."""
    es = [e for e in b["edges"] if e.get("road_dist") and e["party"] < .5 and e["road_dist"] < 15]
    if not es:
        return
    e = min(es, key=lambda e: abs(e["road_dist"] - 6.0))
    ring = b["ring"]
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = e["normal"]
    w2 = 3.0
    for rr in roads:
        if (rr.get("tags") or {}).get("name") == e.get("road"):
            w2 = rr["width"] / 2
            break
    s0 = max(1.5, e["road_dist"] - w2 - .2)          # stop at the road edge, not in the lane
    j = (r.random() - .5) * 2.2                       # gentle S-bend, never a straight line
    mid = (mx + nx * s0 * .5 - ny * j, my + ny * s0 * .5 + nx * j)
    end = (mx + nx * s0, my + ny * s0)
    poly = LineString([(mx, my), mid, end]).buffer(PATH_W / 2, cap_style=1).intersection(
        shapely.box(*D.cells[cell]["bounds"]))
    if poly.area > 2:
        m.drape(SOIL, poly, PATH_DZ, step, "#cfc6b2")


def _gravel_yard(m, cell, bid, pad=3.0):
    b = D.by_id[bid]
    poly = shapely.geometry.Polygon(b["ring"]).buffer(pad).intersection(shapely.box(*D.cells[cell]["bounds"]))
    if poly.area > 2:
        m.drape(GRAVEL, poly, YARD_DZ, 2.0, "#c8c2b4")


def _clothesline(m, x0, y0, x1, y1):
    z0, z1 = ground(x0, y0), ground(x1, y1)
    m.tube("metal", [(x0, y0, z0 - .2), (x0, y0, z0 + POLE_H)], .035, 5)
    m.tube("metal", [(x1, y1, z1 - .2), (x1, y1, z1 + POLE_H)], .035, 5)
    m.tube("metal_dark", [(x0, y0, z0 + POLE_H - .04), (x1, y1, z1 + POLE_H - .04)], .012, 4, caps=False)


def _pond_trail(m, step):
    """Footpath: service road -> through the wood -> the pond's near bank, with a clearing."""
    pts = [(-2841.0, -2486.0), (-2842.5, -2505.0), (-2843.5, -2522.0),
           (-2845.0, -2538.0), (-2846.0, -2551.0)]
    poly = LineString(pts).buffer(PATH_W / 2, cap_style=1).union(
        Point(-2846.0, -2551.5).buffer(3.4, resolution=8))
    poly = poly.intersection(shapely.box(*D.cells["c-6_-5"]["bounds"]))
    m.drape(SOIL, poly, PATH_DZ, step, "#cfc6b2")


def build(cell, m, lod):
    r = rng(cell, "details")
    step = 2.0 if lod == 0 else 4.0
    roads = _near_roads(cell)
    _pond_trail(m, step)
    n = 0
    for b in D.buildings:
        if b["cell"] != cell or n >= 14:
            continue
        if (b.get("area") or 0) > 350 or b.get("kind") in ("garage", "industrial"):
            continue
        _door_path(m, cell, b, roads, r, step)
        n += 1
    if lod == 0:
        _gravel_yard(m, cell, "w394216965")
        _gravel_yard(m, cell, "w394216961")
        # clothes lines in the back (south) yards of the Сребриста липа row
        _clothesline(m, -2938.0, -2524.5, -2932.0, -2525.0)
        _clothesline(m, -2991.0, -2522.5, -2985.0, -2523.0)


_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06,
       "yard": .06, "wood": .06, "parking": 0.0, "bare": 0.0}


def place(cell):
    sf = surfaces(cell)

    def z(x, y):
        for k, dz in _DZ.items():
            g = sf.get(k)
            if g is not None and g.contains(Point(x, y)):
                return ground(x, y) + dz
        return ground(x, y) + .06

    out = []
    # the pond: a bench at the clearing and a trail info board at the water's edge
    out.append(("furniture/bench_iron", -2848.5, -2548.0, z(-2848.5, -2548.0), 200, 1.0))
    out.append(("furniture/info_board", -2843.5, -2547.5, z(-2843.5, -2547.5), 160, 1.0))
    # waste container by the service road, bin by the Студен кладенец houses
    out.append(("furniture/container_green", -2849.0, -2474.0, z(-2849.0, -2474.0), 15, 1.0))
    out.append(("furniture/bin_steel", -2837.5, -2444.0, z(-2837.5, -2444.0), 210, 1.0))
    # shrubs along the wood edge and the trail
    for x, y, sc in [(-2843.0, -2535.0, .9), (-2852.5, -2546.5, 1.1), (-2841.5, -2495.0, .8)]:
        out.append(("trees/shrub", x, y, z(x, y), 0, sc))
    return out