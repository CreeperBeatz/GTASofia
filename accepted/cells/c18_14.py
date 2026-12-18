"""c18_14, Krasno Selo South: worn dirt patches where courtyards are walked across,
benches on the pavement islands looking into the yards, bike racks and a post box
by the ground-floor shops, picnic tables in the two largest courtyards.

build(): ground decals only (draped 5 cm above the terrain, nothing stands in a lane).
place(): furniture the map POIs do not carry (the cell has no bench/bus-stop POIs).
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, roads

BENCH_ROT_JITTER = 5.0        # degrees, nobody stands a bench perfectly square
PAVEMENT_BENCH_MIN = 70.0     # m2, smaller pavement islands stay empty
PATCH_MIN_YARD = 150.0        # m2, courtyards smaller than this keep their grass
PATCH_MAX = 12                # yards with worn patches at most
SHOP_RACK_RADIUS = 12.0       # m, a bike rack is never further than this from its shop


def _parts(g):
    return sorted(getattr(g, "geoms", [g]), key=lambda p: -p.area)


def build(c, m, lod):
    """Worn gravel and dry-grass patches where feet have cut across the courtyards."""
    S = surfaces(c)
    step = 2.0 if lod == 0 else 8.0
    for i, y in enumerate(_parts(S.get("yard", shapely.GeometryCollection()))[:PATCH_MAX]):
        r = rng(c, "patch", i)
        for k in range(1 + (i % 2)):
            cen = y.centroid
            pt = y.representative_point()
            x = pt.x + (cen.x - pt.x) * r.uniform(-.4, .5) + r.uniform(-2, 2)
            yy = pt.y + (cen.y - pt.y) * r.uniform(-.4, .5) + r.uniform(-2, 2)
            if not y.contains(Point(x, yy)): continue
            patch = Point(x, yy).buffer(r.uniform(1.6, 3.4), quad_segs=8)
            mat, tint = ("soil", "#cfc4b2") if r.random() < .5 else ("grass_dry", "#d8cfba")
            m.drape(mat, patch, .05, step, tint)
    return m


def place(c):
    S = surfaces(c)
    bx = D.cells[c]["bounds"]
    box = shapely.box(bx[0] + 2, bx[1] + 2, bx[2] - 2, bx[3] - 2)
    houses = shapely.union_all([b.poly() for b in D.in_cell("buildings", c)] or [Point(1e9, 1e9)])
    shapely.prepare(houses)
    pav = _parts(S.get("pavement", shapely.GeometryCollection()))
    yard = _parts(S.get("yard", shapely.GeometryCollection()))

    used = []

    def ok(x, y, gap=2.5):
        p = Point(x, y)
        return box.contains(p) and not houses.contains(p) and not roads.in_lane(x, y, .25) \
            and all(math.dist((x, y), q) > gap for q in used)

    # benches on the pavement islands, looking into the courtyard they back onto
    for i, p in enumerate(pav):
        if p.area < PAVEMENT_BENCH_MIN: continue
        pt = p.representative_point()
        if not ok(pt.x, pt.y): continue
        near = min(yard, key=lambda y: y.distance(pt), default=None)
        d = (near.centroid.x - pt.x, near.centroid.y - pt.y) if near else (1, 0)
        rot = math.degrees(math.atan2(d[1], d[0])) + rng(c, "bench", i).uniform(-BENCH_ROT_JITTER, BENCH_ROT_JITTER)
        name = "bench_iron" if rng(c, "benchm", i).random() < .35 else "bench"
        used.append((pt.x, pt.y))
        yield "furniture/" + name, pt.x, pt.y, ground(pt.x, pt.y) + .13, rot, 1.0

    # bike racks and one post box by the ground-floor shops
    shops = [b for b in D.in_cell("buildings", c) if any(str(p.get("kind", "")).startswith("shop") for p in b.get("pois", []))]
    for i, b in enumerate(shops):
        cx = sum(p[0] for p in b["ring"]) / len(b["ring"]); cy = sum(p[1] for p in b["ring"]) / len(b["ring"])
        cand = [p for p in pav if p.intersects(shapely.box(cx - SHOP_RACK_RADIUS, cy - SHOP_RACK_RADIUS, cx + SHOP_RACK_RADIUS, cy + SHOP_RACK_RADIUS))]
        if not cand: continue
        pt = max(cand, key=lambda p: p.intersection(shapely.box(cx - 8, cy - 8, cx + 8, cy + 8)).area).representative_point()
        if not ok(pt.x, pt.y): continue
        rot = math.degrees(math.atan2(cy - pt.y, cx - pt.x)) + 90
        used.append((pt.x, pt.y))
        yield "furniture/bike_rack", pt.x, pt.y, ground(pt.x, pt.y) + .13, rot, 1.0
        if i == 0 and ok(pt.x + 1.2, pt.y, gap=1.0):
            used.append((pt.x + 1.2, pt.y))
            yield "furniture/postbox", pt.x + 1.2, pt.y, ground(pt.x + 1.2, pt.y) + .13, rot + 180, 1.0

    # picnic tables in the two largest courtyards
    for i, y in enumerate(yard[:2]):
        pt = y.representative_point()
        if not ok(pt.x, pt.y): continue
        r = rng(c, "picnic", i)
        used.append((pt.x, pt.y))
        yield "furniture/picnic_table", pt.x, pt.y, ground(pt.x, pt.y), r.uniform(0, 360), 1.0