"""Cell c14_19 — ж.к. Зона Б-19: the 22-storey бл.11-12, the 1998-2001 rows on Три уши,
brick co-ops on Алдомировска/бул. Инж. Иван Иванов, the old village houses and the park by
the water with two playgrounds.
build(): gravel park paths from the gate to the playground and toward бл.11-12, soil flowerbeds.
place(): street trees, extra park trees, benches under the big trees, picnic tables,
bus-stop shelter at the "stop" point, bike racks.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

NOM = {"lime": 16.2, "lime_b": 14.4, "maple": 12.7, "ash": 15.8, "ash_b": 13.0, "chestnut": 15.4,
       "plane": 22.0, "willow": 11.4, "fruit": 5.5, "shrub": 2.0, "shrub_b": 3.0, "oak": 17.6, "poplar_b": 24.4}

_cache = {}

def _houses(cell):
    if cell not in _cache:
        bx = cell_box(cell).buffer(30)
        g = [Polygon(b["ring"]) for b in D.buildings]
        g = [p for p in g if p.intersects(bx)]
        _cache[cell] = shapely.union_all(g) if g else Point(1e9, 1e9)
        shapely.prepare(_cache[cell])
    return _cache[cell]

def _sf(cell):
    return surfaces(cell)

def _in(g, x, y):
    return g is not None and not g.is_empty and g.contains(Point(x, y))

def _free(cell, x, y, margin=.25):
    """Usable spot: no traffic lane, no building, no water, no carriageway."""
    if RO.in_lane(x, y, margin): return False
    if _houses(cell).contains(Point(x, y)): return False
    sf = _sf(cell)
    for k in ("water", "carriageway", "building", "tram_bed"):
        if _in(sf.get(k), x, y): return False
    return True

_DZ = (("pavement", .13), ("path_paved", .13), ("steps", .13), ("cycleway", .13),
       ("grass", .06), ("wood", .06), ("flowerbed", .06), ("playground", .06), ("pitch", .06),
       ("path_unpaved", .02))

def _z(cell, x, y):
    sf = _sf(cell); p = Point(x, y)
    for k, dz in _DZ:
        if _in(sf.get(k), x, y): return ground(x, y) + dz
    return ground(x, y)

def _roadside(cell, step=13.0, off=2.8, topic="row"):
    """Points on the pavement along drivable roads that cross this cell, ~step apart."""
    bx = cell_box(cell); r = rng(cell, topic); out = []
    for rd in RO.drivable():
        if rd.get("bridge") or rd.get("tunnel"): continue
        L = RO.line(rd)
        if not L.intersects(bx): continue
        n = max(1, round(L.length / step))
        for i in range(n):
            s = (i + .5) * L.length / n
            p = L.interpolate(s); a = L.interpolate(max(0., s - .6)); b = L.interpolate(min(L.length, s + .6))
            dx, dy = b.x - a.x, b.y - a.y; l = math.hypot(dx, dy) or 1.
            nx, ny = -dy / l, dx / l
            rot = math.degrees(math.atan2(dy, dx))
            for side in (1, -1):
                d = rd["width"] / 2. + off
                x, y = p.x + nx * side * d, p.y + ny * side * d
                if not bx.contains(Point(x, y)) or not _free(cell, x, y, .35): continue
                out.append((x, y, rot, r))
    return out

def build(cell, m, lod):
    sf = _sf(cell)
    dry = None
    for k in ("yard", "grass", "wood"):
        g = sf.get(k)
        if g is None or g.is_empty: continue
        dry = g if dry is None else dry.union(g)
    wet = None
    for k in ("carriageway", "building", "pavement", "path_paved", "tram_bed", "cut", "water", "parking", "playground"):
        g = sf.get(k)
        if g is None or g.is_empty: continue
        wet = g if wet is None else wet.union(g)
    if dry is None or wet is None: return
    dry = dry.difference(wet)
    # park path: gate -> between the blocks -> playground (above the grass drape)
    line = LineString([(1091, 2268), (1068, 2258), (1046, 2246), (1032, 2233)])
    p = line.buffer(1.3, cap_style=2).intersection(dry)
    m.drape("gravel", p, .09, 2)
    # second path toward бл.11-12 and the bus stop
    line2 = LineString([(1091, 2268), (1110, 2262), (1132, 2256), (1152, 2250)])
    p2 = line2.buffer(1.2, cap_style=2).intersection(dry)
    m.drape("gravel", p2, .09, 2)
    # flowerbeds by the two playgrounds and at the path junction
    for x, y, rr in ((1037, 2229, 2.0), (1186, 2311, 1.5), (1091, 2264, 1.6)):
        bed = Point(x, y).buffer(rr, resolution=8).intersection(dry)
        m.drape("soil", bed, .1, 2)

def place(cell):
    r = rng(cell, "props")
    seen = []
    def far(x, y, d=9.0):
        return all(math.dist((x, y), q) > d for q in seen)
    # ---- street trees along the roads, never on top of an OSM tree
    osm = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]
    for x, y, rot, rr in _roadside(cell, step=15.0, off=2.8, topic="row"):
        if any(math.dist((x, y), q) < 7.0 for q in osm): continue
        if not far(x, y, 12.0): continue
        seen.append((x, y))
        n = rr.choice(("lime", "lime_b", "maple", "ash", "ash_b", "chestnut"))
        h = rr.uniform(11.5, 15.0)
        yield "trees/" + n, x, y, ground(x, y), rr.uniform(0, 360), h / NOM[n]
        if len(seen) > 16: break
    # ---- extra park trees in the big grass areas, away from the detected ones
    sf = _sf(cell)
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    grass = sf.get("grass")
    if grass is not None and not grass.is_empty:
        made = 0
        for part in (grass.geoms if hasattr(grass, "geoms") else [grass]):
            if part.area < 150: continue
            bx = part.bounds
            for k in range(30):
                if made >= 7: break
                x = r.uniform(bx[0], bx[2]); y = r.uniform(bx[1], bx[3])
                if not part.contains(Point(x, y)) or not _free(cell, x, y, .5): continue
                if any(math.dist((x, y), (t["x"], t["y"])) < 9 for t in trees): continue
                if not far(x, y, 12.0): continue
                seen.append((x, y)); made += 1
                n = r.choice(("lime", "maple", "ash", "chestnut", "oak"))
                h = r.uniform(12.0, 16.0)
                yield "trees/" + n, x, y, ground(x, y), r.uniform(0, 360), h / NOM[n]
    # ---- benches under the big detected trees
    big = sorted(trees, key=lambda t: -(t.get("crown") or 0))[:5]
    for t in big:
        x0, y0 = t["x"], t["y"]
        for a in (30, 150, 260, 330):
            ar = math.radians(a + r.uniform(-15, 15))
            x, y = x0 + math.cos(ar) * 2.6, y0 + math.sin(ar) * 2.6
            if not _free(cell, x, y, .4): continue
            rot = math.degrees(math.atan2(y0 - y, x0 - x)) - 90
            yield "furniture/bench", x, y, _z(cell, x, y), rot, 1.0
            if _free(cell, x + 1.1, y + .7, .3):
                yield "furniture/bin_steel", x + 1.1, y + .7, _z(cell, x + 1.1, y + .7), 0, 1.0
            break
    # ---- picnic tables in the park grass
    made = 0
    for x, y in ((1150, 2300), (1157, 2332), (1082, 2278), (1128, 2288)):
        if made >= 3: break
        if not _free(cell, x, y, .6): continue
        made += 1
        yield "furniture/picnic_table", x, y, _z(cell, x, y), r.uniform(0, 180), 1.0
    # ---- bus stop at the "stop" point (no shelter is placed automatically for this kind)
    for q in [q for q in D.points.get("stop", []) if q["cell"] == cell]:
        x, y = RO.push_out(q["x"], q["y"], .9) or (q["x"], q["y"])
        if not _free(cell, x, y, .6): continue
        rot = q.get("road_dir", 0.)
        if not RO.prop_blocks_lane("furniture/shelter", x, y, rot, 1.0):
            yield "furniture/shelter", x, y, _z(cell, x, y), rot, 1.0
            yield "furniture/bus_sign", x + 1.8, y + 1.2, _z(cell, x + 1.8, y + 1.2), rot, 1.0
            if _free(cell, x - 2.5, y + 1.5, .4):
                yield "furniture/bench", x - 2.5, y + 1.5, _z(cell, x - 2.5, y + 1.5), rot + 90, 1.0
    # ---- bike racks and drinking fountain near the playground / blocks
    for x, y, name in ((1035, 2237, "furniture/bike_rack"), (1042, 2296, "furniture/bike_rack"),
                       (1031, 2226, "furniture/drinking_fountain"), (1094, 2266, "furniture/info_board")):
        if _free(cell, x, y, .4):
            yield name, x, y, _z(cell, x, y), r.uniform(0, 180), 1.0
    # ---- shrubs in the flowerbeds
    for x, y in ((1037, 2229), (1186, 2311), (1091, 2264)):
        for k in range(4):
            sx, sy = x + r.uniform(-1.4, 1.4), y + r.uniform(-1.2, 1.2)
            if _free(cell, sx, sy, .3):
                yield "trees/shrub", sx, sy, ground(sx, sy), r.uniform(0, 360), r.uniform(.75, 1.1)