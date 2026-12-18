"""c-12_-4: village houses along Elsha / Prof. Nikolai Derzhavin / Yavor, a forest slope to the
south-east, a small playground and a construction plot. Fills what the generic modules leave
empty: gravel drives from the pavement to each gate, worn paths across the front yards,
benches under the garden and forest-edge trees, a couple of clothes lines, the playground
set on its mapped spot and a panel fence around the construction plot."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box
from ks import D, ground, rng, surfaces
from ks import roads as R

ORDER = ("building", "cut", "carriageway", "tram_bed", "water", "steps", "cycleway",
         "pavement", "path_paved", "path_unpaved", "parking", "playground", "pitch",
         "flowerbed", "yard", "grass", "bare", "industrial", "wood")


def _cls_fn(sf):
    def cls(x, y):
        p = Point(x, y)
        for k in ORDER:
            g = sf.get(k)
            if g is not None and g.covers(p): return k
        return None
    return cls


def _strip(m, cls, a, b, width, mat, dz, keep, r, jitter=.3, step=1.6, inside=None, color=None):
    """A worn strip a->b laid on the terrain, only where the surface is in keep."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 2: return
    u = d / L; n = np.array([-u[1], u[0]])
    k = max(2, int(L / step))
    ts = np.linspace(0, 1, k + 1)
    run = []
    for t in ts:
        p = a + d * t + n * r.uniform(-jitter, jitter)
        if inside is not None and not inside.covers(Point(*p)): run = []; continue
        if cls(*p) in keep: run.append(tuple(p))
        else:
            if len(run) > 1: m.ribbon(mat, run, width * r.uniform(.85, 1.1), lambda xs, ys: ground(xs, ys) + dz, color=color)
            run = []
    if len(run) > 1: m.ribbon(mat, run, width, lambda xs, ys: ground(xs, ys) + dz, color=color)


def _drive(m, cls, b, r, inside=None):
    """Gravel drive from the yard to the street in front of a house."""
    es = [e for e in b["edges"] if e.get("road") and e["party"] < .5 and e["len"] > 3]
    if not es: return
    e = max(es, key=lambda e: e["len"]); i = e["i"]
    p, q = np.asarray(b["ring"][i]), np.asarray(b["ring"][(i + 1) % len(b["ring"])])
    mid = (p + q) / 2; dd = q - p; L = float(np.hypot(*dd)); n = np.array([dd[1], -dd[0]]) / L   # outward
    a = mid + n * .8; bpt = mid + n * 10.0
    _strip(m, cls, a, bpt, 2.3, "gravel", .05, ("yard", "grass", "bare"), r, jitter=.35, step=1.8, inside=inside, color="#9c8f76")


def _clothes(m, cls, bs, r, inside):
    """A line from the wall to a pole in the side yard, with a couple of cloths."""
    es = [e for e in bs["edges"] if e.get("road") and e["party"] < .5 and e["len"] > 3]
    if not es: return
    e = max(es, key=lambda e: e["len"]); i = e["i"]
    p, q = np.asarray(bs["ring"][i]), np.asarray(bs["ring"][(i + 1) % len(bs["ring"])])
    mid = (p + q) / 2; dd = q - p; L = float(np.hypot(*dd)); n = np.array([dd[1], -dd[0]]) / L
    side = np.array([n[1], -n[0]]) * (1 if r.random() < .5 else -1)
    pole = mid + n * 5.0 + side * 5.5
    wall = mid + n * 1.3
    if not inside.covers(Point(*pole)) or cls(*pole) not in ("yard", "grass") or R.in_lane(*pole, 1.0): return
    if any(shapely.Polygon(bb["ring"]).distance(Point(*pole)) < 1.2 for bb in D.buildings if bb["cell"] == "c-12_-4"): return
    za, zb = ground(*wall), ground(*pole)
    h = 2.0
    m.box("metal", (*pole, za + h / 2), (.09, .09, h), 0, "#8d9296")
    m.box("metal", (*wall, zb + h / 2 - .1), (.07, .07, h - .2), 0, "#8d9296")
    ang = math.degrees(math.atan2(pole[1] - wall[1], pole[0] - wall[0]))
    ln = float(math.dist(pole, wall))
    m.box("metal_dark", ((wall[0] + pole[0]) / 2, (wall[1] + pole[1]) / 2, (za + zb) / 2 + h - .06), (ln, .02, .02), ang, "#5d666c")
    for t in (.35, .62):
        cx, cy = wall[0] + (pole[0] - wall[0]) * t, wall[1] + (pole[1] - wall[1]) * t
        cz = (za + zb) / 2 + h - .55
        col = r.choice(["#c8ccd0", "#a86a5a", "#5e6970", "#d8d4c6", "#7a8894"])
        wdt = r.uniform(.8, 1.3)
        ca, sa = math.cos(math.radians(ang + 90)), math.sin(math.radians(ang + 90))
        m.quad("fabric", (cx - ca * wdt / 2, cy - sa * wdt / 2, cz + .5), (cx + ca * wdt / 2, cy + sa * wdt / 2, cz + .5),
               (cx + ca * wdt / 2, cy + sa * wdt / 2, cz - .5), (cx - ca * wdt / 2, cy - sa * wdt / 2, cz - .5), col)


def build(cell, m, lod):
    if lod > 1: return
    sf = surfaces(cell); cls = _cls_fn(sf)
    r = rng(cell, "details")
    bx = box(*D.cells[cell]["bounds"])
    inside = bx.buffer(-1.0)

    # gravel drives and worn front paths for the houses
    for b in D.in_cell("buildings", cell):
        if b["kind"] in ("garage", "garages", "industrial") or (b.get("roof") or {}).get("shape") == "flat" and b["levels"] < 2: continue
        if not shapely.intersects(bx, shapely.Polygon(b["ring"])): continue
        _drive(m, cls, b, r, inside)
        es = [e for e in b["edges"] if e.get("road") and e["party"] < .5 and e["len"] > 3]
        if es and r.random() < .6:
            e = max(es, key=lambda e: e["len"]); i = e["i"]
            p, q = np.asarray(b["ring"][i]), np.asarray(b["ring"][(i + 1) % len(b["ring"])])
            mid = (p + q) / 2; dd = q - p; L = float(np.hypot(*dd)); n = np.array([dd[1], -dd[0]]) / L
            side = np.array([n[1], -n[0]]) * (1 if r.random() < .5 else -1)
            _strip(m, cls, mid + n * 1.0 + side * 4.0, mid + n * 1.0 - side * 4.0, .9, "soil", .04,
                   ("yard", "grass"), r, jitter=.2, step=1.4, inside=inside, color="#8a7660")

    # clothes lines in a few side yards
    bs = [b for b in D.in_cell("buildings", cell) if b["kind"] == "house" or b.get("name")]
    for b in r.sample(bs, min(4, len(bs))):
        _clothes(m, cls, b, r, inside)

    # the playground plot gets a worn gravel apron; the swing and slide come from place()
    px, py = -4034, -2333
    if cls(px, py) in ("playground", "grass", "yard", "bare", "wood"):
        m.drape("gravel", shapely.Point(px, py).buffer(4.5, 8), .08, color="#9a8e72")

    # panel fence around the construction plot (clipped to this cell), gate on the street side
    for a in D.in_cell("areas", cell):
        if a["kind"] != "landuse=construction": continue
        plot = shapely.Polygon(a["ring"]).intersection(inside)
        ring = list(plot.exterior.coords)[:-1] if plot.geom_type == "Polygon" else []
        for i in range(len(ring)):
            p, q = np.asarray(ring[i]), np.asarray(ring[(i + 1) % len(ring)])
            d = q - p; L = float(np.hypot(*d))
            if L < 2: continue
            u = d / L; n = max(1, int(L / 2.6))
            for k in range(n):
                if i == 0 and k == n // 2: continue                        # the gate
                a0 = p + d * (k / n); a1 = p + d * ((k + 1) / n)
                z0 = ground(*a0); z1 = ground(*a1)
                if R.in_lane(*((a0 + a1) / 2), .4): continue
                ang = math.degrees(math.atan2(d[1], d[0]))
                col = r.choice(["#7a8894", "#8d9296", "#5f7a68", "#6f7a80"])
                m.quad("metal", (*a0, z0), (*a1, z1), (*a1, z1 + 1.9), (*a0, z0 + 1.9), col)
                m.box("metal_dark", (*a0, z0 + .95), (.09, .09, 1.9), ang, "#5d666c")
        # a heap of soil and a site cabin inside
        cx, cy = np.mean(ring, 0)
        m.revolve("soil", [(0, 0), (2.2, .5), (3.4, .3), (4.6, 0)], (cx + 3, cy + 3, ground(cx + 3, cy + 3)), 10, smooth=False)


def place(cell):
    sf = surfaces(cell); cls = _cls_fn(sf)
    r = rng(cell, "place")
    # the small playground plot: swing, slide, a bench and a bin on its edges
    px, py = -4034, -2333
    if cls(px, py) in ("playground", "grass", "yard", "bare", "wood"):
        z = ground(px, py) + .06
        yield "furniture/swing", px - 1.8, py, z, r.uniform(0, 180), .9
        yield "furniture/slide", px + 2.6, py + 1.0, z, r.uniform(0, 360), .9
        yield "furniture/bench_flat", px - 1.0, py + 3.2, z, 180, 1.0
        yield "furniture/bin_steel", px + 3.6, py - 1.6, z, 0, 1.0
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    mapped = [(p["x"], p["y"]) for p in D.points.get("bench", []) if p["cell"] == cell]
    taken = []
    for p in trees:
        x, y = p["x"], p["y"]
        if cls(x, y) not in ("grass", "yard"): continue
        if any(math.dist((x, y), t) < 16 for t in mapped + taken): continue
        if R.in_lane(x, y, 1.2): continue
        if any(shapely.Polygon(b["ring"]).covers(Point(x, y)) for b in D.in_cell("buildings", cell)): continue
        # stand the bench 1.6 m from the trunk, looking back at it from the open side
        dx, dy = r.uniform(-1, 1), r.uniform(-1, 1); l = math.hypot(dx, dy) or 1
        bx, by = x + dx / l * 1.7, y + dy / l * 1.7
        if cls(bx, by) not in ("grass", "yard") or R.in_lane(bx, by, .8): continue
        taken.append((x, y))
        yield "furniture/bench_flat", bx, by, ground(bx, by) + .06, math.degrees(math.atan2(y - by, x - bx)) + 180, 1.0
        if len(taken) >= 6: break