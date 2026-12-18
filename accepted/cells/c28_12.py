"""c28_12: the sports base inside the park - four football pitches, tennis courts,
a playground hidden in the forest strip, the club houses and the customer parking
strips along the south service road.

Hand-made here: the forest playground bed (the mapped playground areas module has
nothing to place there - the point is mapped, not an area), street lamps on the
three mapped street_lamp points (the shared lights module only reads light_pole)
and a few cars in the customer parking strips (the shared vehicles module leaves
narrow strips empty). No buildings of my own.
"""
import math
import numpy as np
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, cell_box
from ks import roads as R

PLAY_C = (3940.05, 952.09)          # mapped playground point, inside the wood
PLAY_R = 5.5


def _face_road(x, y, fallback):
    """Azimuth (deg) from (x, y) to the nearest road centre line - a lamp arm points over the road."""
    try:
        Ri, Li, Ti = R._index()
        p = Point(x, y)
        best = None
        for i in Ti.query(p.buffer(32)):
            r = Ri[i][1]
            if r.get("bridge"):
                continue
            ln = Li[i]
            d = ln.distance(p)
            if best is None or d < best[0]:
                q = ln.interpolate(ln.project(p))
                best = (d, q.x, q.y)
        if best and best[0] < 32:
            return math.degrees(math.atan2(best[2] - y, best[1] - x))
    except Exception:
        pass
    return fallback


def build(cell, m, lod):
    # --- playground bed in the forest clearing: sandy, a tone or two cooler than
    # the wood litter it sits in, kept 2 cm above it so the two never flicker
    r = rng(cell, "play")
    bed = Point(*PLAY_C).buffer(PLAY_R, 24)
    m.drape("sand", bed, 0.08, 4.0, r.choice(["#dfe3e0", "#d8dedc", "#d4dad8"]))
    if lod:
        return
    for k in range(2):                                   # worn patches on the bed
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(0.5, 2.2)
        p = Point(PLAY_C[0] + math.cos(a) * d, PLAY_C[1] + math.sin(a) * d).buffer(r.uniform(1.8, 3.0), 12)
        m.drape("sand", p.intersection(bed), 0.105, 6.0, r.choice(["#cfd6d4", "#c9d0ce"]))


def place(cell):
    cb = cell_box(cell)
    # --- street lamps on the mapped street_lamp points
    cars = []                                            # filled below, lamps dodge them
    for p in D.points.get("street_lamp", []):
        if p.get("cell") != cell or not cb.buffer(4).contains(Point(p["x"], p["y"])):
            continue
        x, y = p["x"], p["y"]
        if R.in_lane(x, y, 0.4):
            q = R.push_out(x, y, 0.6)
            if not q:
                continue
            x, y = q
        if p.get("road_dist", 99) <= 15:
            rot = _face_road(x, y, (p.get("road_dir") or 0) + 90)
            yield "lights/lamp_steel", x, y, ground(x, y) + 0.06, rot, 1.0
        else:
            yield "lights/lamp_park", x, y, ground(x, y) + 0.06, 0.0, 1.0
    # --- cars in the four customer parking strips along the service road
    trees = [(t["x"], t["y"]) for t in D.points.get("tree", [])]
    cross = [(c["x"], c["y"]) for c in D.points.get("crossing", [])]
    for a in D.in_cell("areas", cell):
        if "parking" not in (a.get("kind") or ""):
            continue
        poly = Polygon(a["ring"])
        if poly.area < 20:
            continue
        mr = poly.minimum_rotated_rectangle
        c = list(mr.exterior.coords)
        best = max(range(4), key=lambda i: math.dist(c[i], c[i + 1]))
        d = [c[best + 1][k] - c[best][k] for k in (0, 1)]
        U = math.hypot(*d) or 1.0
        u = (d[0] / U, d[1] / U)
        v = (-u[1], u[0])
        ctr = (sum(q[0] for q in c[:4]) / 4, sum(q[1] for q in c[:4]) / 4)
        rr = rng(round(ctr[0] * 10), round(ctr[1] * 10), "lot")
        fill = rr.uniform(0.6, 0.85)
        ang = math.degrees(math.atan2(v[1], v[0]))
        for s in np.arange(-U / 2 + 1.5, U / 2 - 1.2, 2.5):
            x = ctr[0] + u[0] * s
            y = ctr[1] + u[1] * s
            if not cb.contains(Point(x, y)) or not poly.buffer(-0.3).contains(Point(x, y)):
                continue
            if R.in_lane(x, y, 0.2):
                continue
            if any((x - t[0]) ** 2 + (y - t[1]) ** 2 < 2.7 ** 2 for t in trees):
                continue
            if any((x - c2[0]) ** 2 + (y - c2[1]) ** 2 < 4.0 ** 2 for c2 in cross):
                continue
            if any((x - q[0]) ** 2 + (y - q[1]) ** 2 < 2.2 ** 2 for q in cars):
                continue
            if rr.random() > fill:
                continue
            a2 = ang + (180 if rr.random() < 0.35 else 0) + rr.uniform(-2, 2)
            nm = rr.choice(["punto", "hatch", "logan", "saloon", "wagon", "compact", "tucson", "suzuki", "minivan", "hatch5"])
            x += rr.gauss(0, 0.06)
            y += rr.gauss(0, 0.06)
            cars.append((x, y))
            yield "vehicles/" + nm, x, y, ground(x, y), a2, 1.0
    # --- a little litter by two of the bins: parks are not spotless
    bins = [p for p in D.points.get("waste_basket", []) if p.get("cell") == cell]
    rr = rng(cell, "litter")
    for p in rr.sample(bins, min(2, len(bins))):
        a = rr.uniform(0, 2 * math.pi)
        x = p["x"] + math.cos(a) * 1.1
        y = p["y"] + math.sin(a) * 1.1
        yield "furniture/trashbag", x, y, ground(x, y) + 0.06, rr.uniform(0, 360), rr.uniform(0.8, 1.1)