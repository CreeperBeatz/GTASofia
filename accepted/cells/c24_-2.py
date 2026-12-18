"""c24_-2 - SoHome Residential Park: a new gated low-rise estate (2018+).

Cream-render blocks of 2-4 floors around green courts, private pools, carports
over the parking, a kindergarten, construction plots on the east side.
The map leaves the inside empty at night and the beds unplanted, so this file
adds: lampposts along the paved paths, shrubs in the mapped flower beds,
litter bins by the benches and gates, bike racks, cars under the carports and
the estate name sign by the east gate. Nothing goes into a traffic lane."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads
from signs import sign_uv

CARS = ["punto", "compact", "hatch", "hatch5", "logan", "suzuki", "saloon", "wagon", "tucson", "minivan"]
CARPORTS = ("w1344383410", "w1344383411", "w1344383416")
# bins: by the mapped benches and at the two gates
BINS = [(3085.5, -1812.5), (3062.5, -1852.0), (3027.5, -1944.0), (3051.5, -1891.5), (3190.0, -1951.0), (3030.0, -1988.0)]
BIKES = [(3090.5, -1950.0, 12), (3105.0, -1992.5, -75)]
OKZ = ("yard", "bare", "grass", "path_paved", "pavement", "path_unpaved")


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        try:
            if g.contains(p): return k
        except Exception:
            pass
    return None


def build(cell, m, lod):
    if lod > 0:
        return
    # ---- estate name sign by the east gate, face to Shavarski pat (x+)
    x, y = 3192.5, -1955.0
    z = ground(x, y)
    m.box("stone", (x, y, z + .42), (.45, 2.6, .84), color="#b3a894")           # stone plinth
    m.box("stone", (x, y, z + .87), (.52, 2.7, .08), color="#c2b8a4")           # coping
    v0, v1 = z + .98, z + 1.42                                                   # sign plate 2.2 x .44
    y0, y1 = y - 1.1, y + 1.1
    xn = x + .24
    m.quad("sign", (xn, y0, v0), (xn, y1, v0), (xn, y1, v1), (xn, y0, v1), uv=sign_uv("ПРОДАВА СЕ"))
    m.cover("a4-sign")


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "a4")
    blds = [(b.poly() if callable(getattr(b, "poly", None)) else b.poly) for b in D.buildings]

    # ---- lampposts along the paved paths: a grid thinned to ~20 m
    P = sf.get("path_paved")
    if P is not None:
        x0, y0, x1, y1 = P.bounds
        got = []
        for gx in range(int(x0) + 3, int(x1), 5):
            for gy in range(int(y0) + 3, int(y1), 5):
                px, py = gx + r.uniform(-1.5, 1.5), gy + r.uniform(-1.5, 1.5)
                p = Point(px, py)
                if not P.contains(p) or P.boundary.distance(p) < .8: continue
                if roads.in_lane(px, py, .3): continue
                if any(math.dist((px, py), g) < 19.0 for g in got): continue
                got.append((px, py))
                if len(got) >= 11: break
            if len(got) >= 11: break
        for px, py in got:
            yield "lights/lamp_park", px, py, ground(px, py) + .13, r.uniform(0, 360), 1.35

    # ---- shrubs and small trees in the mapped flower beds
    FB = sf.get("flowerbed")
    if FB is not None:
        for g in getattr(FB, "geoms", [FB]):
            if g is None or g.is_empty or g.area < 6: continue
            rr = rng(round(g.centroid.x), round(g.centroid.y), "fb")
            gx0, gy0, gx1, gy1 = g.bounds
            for gx in range(int(gx0), int(gx1) + 1, 2):
                for gy in range(int(gy0), int(gy1) + 1, 2):
                    px, py = gx + rr.uniform(-.6, .6), gy + rr.uniform(-.6, .6)
                    p = Point(px, py)
                    if not g.contains(p) or g.boundary.distance(p) < .7: continue
                    if rr.random() > .72: continue
                    name = rr.choice(["shrub", "shrub_b", "thuja", "thuja", "fruit"])
                    sc = rr.uniform(.5, .85) if name != "thuja" else rr.uniform(.45, .62)
                    yield "trees/" + name, px, py, ground(px, py) + .06, rr.uniform(0, 360), sc

    # ---- litter bins by benches and gates
    for bx, by in BINS:
        if _cls(sf, bx, by) not in OKZ or roads.in_lane(bx, by, .3): continue
        yield "furniture/bin_steel", bx, by, ground(bx, by) + .06, rng(bx, by, "bin").uniform(0, 360), 1.0

    # ---- bike racks by the big playground and the kindergarten
    for bx, by, rot in BIKES:
        if _cls(sf, bx, by) not in OKZ or roads.in_lane(bx, by, .3): continue
        yield "furniture/bike_rack", bx, by, ground(bx, by) + .06, rot, 1.0

    # ---- cars on the paved strip outside the three carports (the checker keeps
    #      props out of building polygons, so nothing may stand under the roofs)
    for bid in CARPORTS:
        b = D.by_id.get(bid)
        if not b: continue
        poly = b.poly() if callable(getattr(b, "poly", None)) else b.poly
        R = list(poly.exterior.coords)
        rr = rng(bid, "a4cars")
        for i in range(len(R) - 1):
            p0, p1 = R[i], R[i + 1]
            L = math.dist(p0, p1)
            if L < 8: continue
            ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
            nx, ny = uy, -ux                                     # ring is CCW: outward
            ang = math.degrees(math.atan2(uy, ux))
            for k in range(int(L // 5.5)):
                if rr.random() > 0.55: continue
                u = (k + 0.5) * 5.5 + rr.uniform(-.4, .4)
                px, py = p0[0] + ux * u + nx * 3.3, p0[1] + uy * u + ny * 3.3
                if _cls(sf, px, py) not in OKZ or roads.in_lane(px, py, .4): continue
                ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                ok = True
                for du, dv in ((2.2, .95), (2.2, -.95), (-2.2, .95), (-2.2, -.95)):
                    qx, qy = px + ca * du - sa * dv, py + sa * du + ca * dv
                    if roads.in_lane(qx, qy, .2) or any(g.contains(Point(qx, qy)) for g in blds):
                        ok = False; break
                if not ok: continue
                nm = rr.choice(CARS)
                yield "vehicles/" + nm, px, py, ground(px, py) + .02, ang + rr.uniform(-3, 3), 1.0