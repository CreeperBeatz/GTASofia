"""c-12_-5: the 713-ta / Yavor / Elsha streets of the village: old houses, two garage
co-ops on Elsha, a workshop, and the forest edge to the east. Fills what the generic modules
leave empty: concrete aprons and worn gravel in front of the garage doors, drives from the
pavement to each gate, clothes lines between the garages, benches where the forest path
starts."""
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


def _strip(m, cls, a, b, width, mat, dz, keep, r, jitter=.3, step=1.6, color=None):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 2: return
    u = d / L; n = np.array([-u[1], u[0]])
    k = max(2, int(L / step))
    run = []
    for t in np.linspace(0, 1, k + 1):
        p = a + d * t + n * r.uniform(-jitter, jitter)
        if cls(*p) in keep: run.append(tuple(p))
        else:
            if len(run) > 1: m.ribbon(mat, run, width * r.uniform(.85, 1.1), lambda xs, ys: ground(xs, ys) + dz, color=color)
            run = []
    if len(run) > 1: m.ribbon(mat, run, width, lambda xs, ys: ground(xs, ys) + dz, color=color)


def _edge_normal(b):
    es = [e for e in b["edges"] if e.get("road") and e["party"] < .5 and e["len"] > 3]
    if not es: return None
    e = max(es, key=lambda e: e["len"]); i = e["i"]
    p, q = np.asarray(b["ring"][i]), np.asarray(b["ring"][(i + 1) % len(b["ring"])])
    dd = q - p; L = float(np.hypot(*dd))
    return (p + q) / 2, np.array([dd[1], -dd[0]]) / L


def build(cell, m, lod):
    if lod > 1: return
    sf = surfaces(cell); cls = _cls_fn(sf)
    r = rng(cell, "details")

    for b in D.in_cell("buildings", cell):
        en = _edge_normal(b)
        if not en: continue
        mid, n = en
        kind = b["kind"]
        if kind in ("garage", "garages"):
            # concrete apron in front of the doors, worn dark strips where the doors are
            _strip(m, cls, mid + n * .6, mid + n * 4.2, min(b["box"][0], 14), "concrete", .05,
                   ("yard", "grass", "bare", "parking"), r, jitter=.1, step=2.0, color="#a29d92")
            for k in range(3):
                t = (k + .5) / 3 * min(b["box"][0], 14) - min(b["box"][0], 14) / 2
                dd = np.array([n[1], -n[0]])
                ox, oy = mid[0] + n[0] * 1.6 + dd[0] * t, mid[1] + n[1] * 1.6 + dd[1] * t
                m.quad("asphalt_old", (ox - .5, oy - .5, ground(ox, oy) + .07), (ox + .5, oy - .4, ground(ox, oy) + .07),
                       (ox + .4, oy + .5, ground(ox, oy) + .07), (ox - .4, oy + .4, ground(ox, oy) + .07), "#4a4642")
        else:
            _strip(m, cls, mid + n * .8, mid + n * 10.0, 2.3, "gravel", .05, ("yard", "grass", "bare"), r, jitter=.35, step=1.8, color="#9c8f76")
            if r.random() < .5:
                side = np.array([n[1], -n[0]]) * (1 if r.random() < .5 else -1)
                _strip(m, cls, mid + n * 1.0 + side * 4.0, mid + n * 1.0 - side * 4.0, .9, "soil", .04,
                       ("yard", "grass"), r, jitter=.2, step=1.4, color="#8a7660")

    # clothes lines in the gaps between the Elsha garages
    for b in [x for x in D.in_cell("buildings", cell) if x["kind"] in ("garage", "garages")]:
        en = _edge_normal(b)
        if not en: continue
        mid, n = en
        side = np.array([n[1], -n[0]])
        pole = mid + n * 5.5 + side * (b["box"][1] / 2 + 1.5)
        wall = mid + n * 1.2
        if cls(*pole) not in ("yard", "grass", "bare") or R.in_lane(*pole, .8): continue
        za, zb = ground(*wall), ground(*pole)
        h = 2.0
        m.box("metal", (*pole, za + h / 2), (.09, .09, h), 0, "#8d9296")
        ang = math.degrees(math.atan2(pole[1] - wall[1], pole[0] - wall[0]))
        ln = float(math.dist(pole, wall))
        m.box("metal_dark", ((wall[0] + pole[0]) / 2, (wall[1] + pole[1]) / 2, (za + zb) / 2 + h - .06), (ln, .02, .02), ang, "#5d666c")
        for t in (.4, .7):
            cx, cy = wall[0] + (pole[0] - wall[0]) * t, wall[1] + (pole[1] - wall[1]) * t
            cz = (za + zb) / 2 + h - .55
            col = r.choice(["#c8ccd0", "#a86a5a", "#5e6970", "#d8d4c6"])
            wdt = r.uniform(.8, 1.2)
            ca, sa = math.cos(math.radians(ang + 90)), math.sin(math.radians(ang + 90))
            m.quad("fabric", (cx - ca * wdt / 2, cy - sa * wdt / 2, cz + .5), (cx + ca * wdt / 2, cy + sa * wdt / 2, cz + .5),
                   (cx + ca * wdt / 2, cy + sa * wdt / 2, cz - .5), (cx - ca * wdt / 2, cy - sa * wdt / 2, cz - .5), col)


def place(cell):
    sf = surfaces(cell); cls = _cls_fn(sf)
    r = rng(cell, "place")
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    mapped = [(p["x"], p["y"]) for p in D.points.get("bench", []) if p["cell"] == cell]
    taken = []
    for p in trees:
        x, y = p["x"], p["y"]
        if cls(x, y) not in ("grass", "yard"): continue
        if any(math.dist((x, y), t) < 16 for t in mapped + taken): continue
        if R.in_lane(x, y, 1.2): continue
        dx, dy = r.uniform(-1, 1), r.uniform(-1, 1); l = math.hypot(dx, dy) or 1
        bx, by = x + dx / l * 1.7, y + dy / l * 1.7
        if cls(bx, by) not in ("grass", "yard") or R.in_lane(bx, by, .8): continue
        taken.append((x, y))
        yield "furniture/bench_flat", bx, by, ground(bx, by) + .06, math.degrees(math.atan2(y - by, x - bx)) + 180, 1.0
        if len(taken) >= 4: break