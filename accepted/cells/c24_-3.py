"""c24_-3 - the warehouse/industry quarter west of Сребърна street, plus
SoHome бл.8 with its shops on the corner.

The map already carries the 50+ street trees, the lamps and the three cars;
this file only adds what a working quarter is missing: a row of parked cars
along бл.8's shop front, waste-container groups by the big warehouses, and
shrubs filling the unplanted grass strips between the road and the yards.
build() adds nothing: the halls and the ribbon-front office are the archetypes'
work, and a bare yard should stay bare."""
import math
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads

CARS = ["punto", "compact", "hatch", "hatch5", "logan", "suzuki", "saloon", "merc", "wagon", "tucson", "minivan", "vaz", "ducato"]
BLO8 = "w1046967316"                                    # SoHome block 8, shops on Сребърна
# waste-container groups: two by the big west warehouse (w166217290), two by the east sheds
CONTAINERS = [(3017.0, -2110.0, 2.0), (3022.5, -2111.5, -4.0), (3186.0, -2101.0, 92.0), (3189.5, -2096.0, 84.0)]
OKZ = ("yard", "bare", "grass", "industrial", "pavement", "path_paved", "path_unpaved")


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        try:
            if g.contains(p): return k
        except Exception:
            pass
    return None


def _poly(b):
    return b.poly() if callable(getattr(b, "poly", None)) else b.poly


def build(cell, m, lod):
    return                                          # the quarter needs no extra geometry


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "a4")
    mapped = [(p["x"], p["y"]) for p in D.points.get("tree", [])
              if 2995 <= p["x"] <= 3205 and -2200 < p["y"] <= -2000]
    blds = [(_poly(b), b.id) for b in D.buildings]

    # ---- cars along the shop front of бл.8 (its south-facing edges, 5.5 m off the wall)
    b = D.by_id.get(BLO8)
    if b:
        poly = _poly(b)
        R = list(poly.exterior.coords)
        cx, cy = poly.centroid.x, poly.centroid.y
        rr = rng(BLO8, "a4cars")
        for i in range(len(R) - 1):
            p0, p1 = R[i], R[i + 1]
            L = math.dist(p0, p1)
            if L < 9: continue
            ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
            nx, ny = uy, -ux                                     # ring is CCW: this is outward
            if ny > -0.3: continue                               # only faces turned to the street
            ang = math.degrees(math.atan2(uy, ux))
            n = int(L // 5.5)
            for k in range(n):
                if rr.random() > 0.62: continue
                u = (k + 0.5) * L / n + rr.uniform(-.4, .4)
                px, py = p0[0] + ux * u + nx * 5.5, p0[1] + uy * u + ny * 5.5
                if _cls(sf, px, py) not in OKZ or roads.in_lane(px, py, .4): continue
                ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                ok = True
                for du, dv in ((2.2, .95), (2.2, -.95), (-2.2, .95), (-2.2, -.95)):
                    qx, qy = px + ca * du - sa * dv, py + sa * du + ca * dv
                    if roads.in_lane(qx, qy, .2) or any(g.buffer(.3).contains(Point(qx, qy)) for g, _ in blds):
                        ok = False; break
                if not ok: continue
                yield "vehicles/" + rr.choice(CARS), px, py, ground(px, py) + .02, ang + rr.uniform(-3, 3), 1.0

    # ---- waste-container groups by the warehouses
    for cx, cy, rot in CONTAINERS:
        if _cls(sf, cx, cy) not in OKZ or roads.in_lane(cx, cy, .4): continue
        rr = rng(cx, cy, "cont")
        nm = "container_green" if rr.random() < 0.3 else "container"
        yield "furniture/" + nm, cx, cy, ground(cx, cy) + .02, rot + rr.uniform(-4, 4), 1.0
        if rr.random() < 0.55:                                   # a second, offset one
            ox, oy = cx + math.cos(math.radians(rot)) * 1.7, cy + math.sin(math.radians(rot)) * 1.7
            if _cls(sf, ox, oy) in OKZ and not roads.in_lane(ox, oy, .4):
                nm = "container_green" if rr.random() < 0.3 else "container"
                yield "furniture/" + nm, ox, oy, ground(ox, oy) + .02, rot + rr.uniform(-6, 6), 1.0
            if rr.random() < 0.4:                                 # bags that did not fit
                bx, by = ox + rr.uniform(-1, 1), oy + rr.uniform(-1.2, 1.2)
                if not roads.in_lane(bx, by, .3):
                    yield "furniture/trashbag", bx, by, ground(bx, by) + .02, rr.uniform(0, 360), rr.uniform(.8, 1.15)

    # ---- shrubs in the two big unplanted grass strips along Сребърна
    G = sf.get("grass")
    if G is not None:
        for g in getattr(G, "geoms", [G]):
            if g is None or g.is_empty or g.area < 400: continue
            gx0, gy0, gx1, gy1 = g.bounds
            if gy0 < -2200 or gy1 > -2000: continue
            rr = rng(round(gx0), round(gy0), "gb")
            n = 0
            for gx in range(int(gx0) + 1, int(gx1), 3):
                for gy in range(int(gy0) + 1, int(gy1), 3):
                    if n >= 15: break
                    px, py = gx + rr.uniform(-1, 1), gy + rr.uniform(-1, 1)
                    p = Point(px, py)
                    if not g.contains(p) or g.boundary.distance(p) < 1.1: continue
                    if roads.in_lane(px, py, .5): continue
                    if any(math.dist((px, py), t) < 4.5 for t in mapped): continue
                    if rr.random() > 0.42: continue
                    name = rr.choice(["shrub", "shrub_b", "thuja", "thuja"])
                    sc = rr.uniform(.5, .8) if name != "thuja" else rr.uniform(.42, .58)
                    yield "trees/" + name, px, py, ground(px, py) + .06, rr.uniform(0, 360), sc
                    n += 1