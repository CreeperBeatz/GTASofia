"""c-7_-5 — Gardova glava West, village side: worn dirt paths to the front doors,
gravel garage yards, clothes lines in the back yards. Hillside 132 -> 111 m."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

SOIL, GRAVEL = "soil", "gravel"
PATH_W, PATH_DZ, YARD_DZ = 1.5, .09, .08      # above the grass drape (.06), below pavement (.13)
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


def _gravel_yard(m, cell, bid, pad=3.5):
    b = D.by_id[bid]
    poly = shapely.geometry.Polygon(b["ring"]).buffer(pad).intersection(shapely.box(*D.cells[cell]["bounds"]))
    if poly.area > 2:
        m.drape(GRAVEL, poly, YARD_DZ, 2.0, "#c8c2b4")


def _clothesline(m, x0, y0, x1, y1):
    z0, z1 = ground(x0, y0), ground(x1, y1)
    m.tube("metal", [(x0, y0, z0 - .2), (x0, y0, z0 + POLE_H)], .035, 5)
    m.tube("metal", [(x1, y1, z1 - .2), (x1, y1, z1 + POLE_H)], .035, 5)
    m.tube("metal_dark", [(x0, y0, z0 + POLE_H - .04), (x1, y1, z1 + POLE_H - .04)], .012, 4, caps=False)


def build(cell, m, lod):
    r = rng(cell, "details")
    step = 2.0 if lod == 0 else 4.0
    roads = _near_roads(cell)
    n = 0
    for b in D.buildings:
        if b["cell"] != cell or n >= 18:
            continue
        if (b.get("area") or 0) > 350 or b.get("kind") in ("garage", "industrial"):
            continue
        _door_path(m, cell, b, roads, r, step)
        n += 1
    if lod == 0:
        for gid in ("w493127427", "w394220476", "w170845033"):
            _gravel_yard(m, cell, gid)
        # clothes lines in the back yards of the Сребриста липа / Бял равнец rows
        _clothesline(m, -3093.0, -2422.5, -3087.0, -2423.0)
        _clothesline(m, -3130.0, -2443.0, -3124.0, -2443.5)
        _clothesline(m, -3160.0, -2448.0, -3154.0, -2448.3)


_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06,
       "yard": .06, "parking": 0.0, "bare": 0.0}


def place(cell):
    sf = surfaces(cell)

    def z(x, y):
        for k, dz in _DZ.items():
            g = sf.get(k)
            if g is not None and g.contains(Point(x, y)):
                return ground(x, y) + dz
        return ground(x, y) + .06

    out = []
    # bins and a stray bag by the little shop and the garage yards
    for x, y, rot in [(-3146.2, -2538.2, 20), (-3145.4, -2539.6, -70), (-3050.2, -2519.5, 140)]:
        out.append(("furniture/bin_steel", x, y, z(x, y), rot, 1.0))
    for x, y in [(-3155.5, -2536.5), (-3048.5, -2517.5)]:
        out.append(("furniture/trashbag", x, y, z(x, y), 0, 1.0))
    # a bench and a few shrubs where the yards meet Панорамен път
    for x, y, rot in [(-3120.0, -2556.5, 115), (-3089.5, -2546.0, 60)]:
        out.append(("furniture/bench_iron", x, y, z(x, y), rot, 1.0))
    for x, y, sc in [(-3068.0, -2497.0, 1.0), (-3045.0, -2499.0, .8), (-3139.0, -2560.0, 1.1)]:
        out.append(("trees/shrub", x, y, z(x, y), 0, sc))
    return out