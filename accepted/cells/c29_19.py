"""c29_19 — the town park between бул. Кн. Дондуков, бул. Янко Сакъзов and Сър Стивън Рънсиман.

The shared ground modules already lay the lawns, wood, the mapped paths, the playground, the
tennis court and its benches. What a real park adds on top, this file draws:
  * worn desire lines across the open lawns — the soil shortcuts people make where the
    pavement does not go (drape, grass_dry, 2.5 cm above the lawn);
  * four oval flowerbeds with a low kerb where the lawns meet the main paths, with shrubs;
  * a few extra benches facing the lawns, bins by the courts and a drinking fountain,
    where the map has no points.
Everything is a pure function of the cell geometry and rng(cell, ...): identical every run.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

WORN_DZ = .085          # worn paths sit 2.5 cm above the lawn (grass .06) - no flicker
SOIL_DZ = .07           # flowerbed soil
KERB_TOP = .14          # low kerb around the beds
BED_RIM = .22           # kerb thickness


# ------------------------------------------------------------------ small helpers (copied, cells stand alone)
def _ellipse(c, rx, ry, ang, n=16):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    ca, sa = math.cos(ang), math.sin(ang)
    x = c[0] + rx * np.cos(t) * ca - ry * np.sin(t) * sa
    y = c[1] + rx * np.cos(t) * sa + ry * np.sin(t) * ca
    return Polygon(np.column_stack([x, y]))


def _curve(a, b, bend, r):
    """A slightly bowed polyline a->b: the shortcut is never a straight ruler line."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    n = np.array([-d[1], d[0]]) / (L + 1e-9)
    m = (a + b) / 2 + n * bend * r.uniform(-1, 1) * min(L * .12, 4.0)
    return LineString([a, m, b])


def _spots(poly, n, sep, r, rad=3.0):
    """n well-spread points rad inside poly"""
    inner = poly.buffer(-rad)
    if inner.is_empty: inner = poly.buffer(-rad * .4)
    if inner.is_empty: return []
    x0, y0, x1, y1 = inner.bounds
    step = max(2.0, min(8.0, (x1 - x0) / 8))
    cand = []
    yy = y0 + step / 2
    while yy <= y1:
        xx = x0 + step / 2
        while xx <= x1:
            if inner.contains(Point(xx, yy)): cand.append((xx, yy))
            xx += step
        yy += step
    r.shuffle(cand)
    out = []
    for p in cand:
        if all(math.dist(p, q) > sep for q in out): out.append(p)
        if len(out) == n: break
    return out


def _free(x, y, cell, pad=.4):
    """True when a person can stand there: out of the traffic lanes and out of the buildings
    (any building of the region: the school next door belongs to the neighbouring cell)."""
    if R.in_lane(x, y, pad): return False
    pt = Point(x, y)
    for b in D.buildings:
        if b.poly().contains(pt): return False
    return True


def _z(x, y, sf):
    """Prop base height: pavement level on paving, lawn level on grass."""
    pt = Point(x, y)
    for k in ("path_paved", "pavement", "steps"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(pt): return ground(x, y) + .13
    return ground(x, y) + .06


# ------------------------------------------------------------------ the worn lines and the beds
def _lawns(cell):
    """The big open lawns, biggest first."""
    sf = surfaces(cell)
    g = sf.get("grass")
    if g is None or g.is_empty: return []
    parts = [g] if g.geom_type == "Polygon" else list(g.geoms)
    return sorted((p for p in parts if p.area > 450), key=lambda p: -p.area)


def _nearest(a, b):
    """Closest point pair between a (any geometry) and a point b (shapely 1.x has no nearest)."""
    geoms = [a] if a.geom_type in ("Polygon", "LineString", "Point") else list(a.geoms)
    best = None
    for g in geoms:
        ring = list(g.exterior.coords) if g.geom_type == "Polygon" else list(g.coords)
        for p in ring:
            q = Point(p); d = b.distance(q)
            if best is None or d < best[0]: best = (d, q)
    return best


def _worn(cell):
    """Worn dirt where people actually go: a scuffed spot and a short bowed link from the
    nearest mapped path to every focal point of the park - the statues, the playground gate,
    the tennis courts, the fountain - plus a scuff under each new bench."""
    sf = surfaces(cell)
    paths = sf.get("path_paved")
    lawns = _lawns(cell)
    if not lawns: return []
    lawn = unary_union(lawns)
    car = sf.get("carriageway")
    foci = []
    for p in D.points.get("artwork", ()):
        if p["cell"] == cell and p["tags"].get("artwork_type") in ("sculpture", "statue"):
            foci.append((p["x"], p["y"]))
    foci += [(4094.5, 2240.0), (4133.0, 2209.0), (4098.0, 2276.0),        # play gate, courts, fountain
             (4132.0, 2262.0), (4172.0, 2254.0), (4139.0, 2316.0), (4115.0, 2332.0)]   # the new benches
    out = []
    for k, (fx, fy) in enumerate(foci):
        r = rng(cell, "worn", k)
        u = _ellipse((fx, fy), r.uniform(2.0, 2.8), r.uniform(1.4, 2.0), r.uniform(0, math.pi), 12)
        if paths is not None and not paths.is_empty:
            d, pp = _nearest(paths, Point(fx, fy))
            if 4 < d < 45:
                line = _curve((fx, fy), (pp.x, pp.y), .3, r)
                if car is None or not line.intersects(car):
                    u = unary_union([u, line.buffer(r.uniform(.7, 1.0), resolution=4)])
        u = u.intersection(lawn.buffer(.8))
        if u.area > 8: out.append(u)
    return out


def _beds(cell):
    """Oval flowerbeds where a big lawn meets the mapped paths: [(cx, cy, rx, ry, ang)]."""
    sf = surfaces(cell)
    paths = sf.get("path_paved")
    if paths is None or paths.is_empty: return []
    near = paths.buffer(5.0)
    out = []
    for i, g in enumerate(_lawns(cell)[:6]):
        if len(out) >= 4: break
        edge = g.intersection(near)
        if edge.is_empty or edge.area < 4: continue
        c = edge.representative_point()
        r = rng(cell, "bed", i)
        # push the bed centre into the lawn, 3 m off the path
        inside = g.representative_point()
        vx, vy = inside.x - c.x, inside.y - c.y
        L = math.hypot(vx, vy) or 1.0
        cx, cy = c.x + vx / L * 3.2, c.y + vy / L * 3.2
        rx, ry = r.uniform(2.6, 3.6), r.uniform(1.5, 2.1)
        ang = math.atan2(vy, vx)
        bed = _ellipse((cx, cy), rx + BED_RIM, ry + BED_RIM, ang)
        if not g.contains(bed):                     # shrink until it fits the lawn
            for s in (.8, .65, .5):
                bed = _ellipse((cx, cy), (rx + BED_RIM) * s, (ry + BED_RIM) * s, ang)
                if g.contains(bed): break
            else: continue
        if not _free(cx, cy, cell, 1.0): continue
        out.append((cx, cy, rx, ry, ang))
    return out


# ------------------------------------------------------------------ the mesh
def build(cell, m, lod):
    sf = surfaces(cell)
    step = 2 if lod == 0 else 4
    for u in _worn(cell):
        m.drape("grass_dry", u, WORN_DZ, step)
    for (cx, cy, rx, ry, ang) in _beds(cell):
        zc = ground(cx, cy)
        inner = _ellipse((cx, cy), rx, ry, ang)
        outer = _ellipse((cx, cy), rx + BED_RIM, ry + BED_RIM, ang)
        m.drape("soil", inner, SOIL_DZ, step)
        if not lod:
            m.prism("kerb", list(outer.exterior.coords)[:-1], zc - .1, zc + KERB_TOP,
                    holes=[list(inner.exterior.coords)[:-1]], top_color="#b9b4ab")
    return m


# ------------------------------------------------------------------ the props
def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "extras")
    # shrubs in the beds
    for (cx, cy, rx, ry, ang) in _beds(cell):
        rr = rng(cell, "bedplant", round(cx), round(cy))
        for k in range(3 + int(rr.random() * 3)):
            t = rr.uniform(0, 2 * math.pi); u = rr.random() ** .5
            x, y = cx + math.cos(t) * rx * .72 * u, cy + math.sin(t) * ry * .72 * u
            nm = "trees/shrub" if rr.random() < .6 else "trees/shrub_b"
            yield nm, x, y, ground(x, y) + SOIL_DZ, rr.uniform(0, 360), rr.uniform(.4, .62)
    # benches facing the lawns, away from the mapped ones (they line the tennis courts)
    mapped = [p for p in D.points.get("bench", ()) if p["cell"] == cell]
    n = 0
    for i, g in enumerate(_lawns(cell)):
        if n >= 6: break
        rr = rng(cell, "parkbench", i)
        for (x, y) in _spots(g, 2, 18.0, rr, rad=2.5):
            if n >= 6: break
            if any(math.dist((x, y), (p["x"], p["y"])) < 13 for p in mapped): continue
            if not _free(x, y, cell, .5): continue
            # turn towards the middle of the lawn
            c = g.representative_point()
            rot = math.degrees(math.atan2(c.y - y, c.x - x))
            yield "furniture/bench", x, y, _z(x, y, sf), rot, 1.0
            n += 1
    # bins where the map has none: by the tennis courts, the playground and the statues
    for (x, y) in ((4124.5, 2247.0), (4177.0, 2220.0), (4094.5, 2254.0), (4143.0, 2257.0)):
        if _free(x, y, cell, .5): yield "furniture/bin_steel", x, y, _z(x, y, sf), r.uniform(0, 360), 1.0
    # one drinking fountain on the main path through the middle of the park
    x, y = 4098.0, 2276.0
    if _free(x, y, cell, .5): yield "furniture/drinking_fountain", x, y, _z(x, y, sf), 90.0, 1.0
