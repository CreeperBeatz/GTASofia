"""Cell c14_17 — ж.к. Сердика: бл.21 (16-storey tower), бл.22/23 (ЕПЖС slabs), the old
village rows on Гюешево/Земляне/Паяк планина and the bare industrial yard to the south.
build(): worn gravel footpaths in the courtyard between the three blocks.
place(): street trees, courtyard benches and bins, bus-stop furniture, village fruit trees.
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

def _near_free(cell, bid, dist, tries=12, seed="spot"):
    """A free spot at ~dist metres around building bid."""
    b = D.by_id[bid]; c = b["centre"]; r = rng(bid, seed)
    for k in range(tries):
        a = r.uniform(0, 2 * math.pi); d = dist * r.uniform(.85, 1.25)
        x, y = c[0] + math.cos(a) * d, c[1] + math.sin(a) * d
        if _free(cell, x, y): return x, y
    return None

def build(cell, m, lod):
    sf = _sf(cell)
    dry = None
    for k in ("yard", "grass", "bare"):
        g = sf.get(k)
        if g is None or g.is_empty: continue
        dry = g if dry is None else dry.union(g)
    wet = None
    for k in ("carriageway", "building", "pavement", "path_paved", "tram_bed", "cut", "water", "parking"):
        g = sf.get(k)
        if g is None or g.is_empty: continue
        wet = g if wet is None else wet.union(g)
    if dry is None or wet is None: return
    dry = dry.difference(wet)
    # worn footpath through the courtyard between бл.21, бл.22 and бл.23 (above the grass drape)
    line = LineString([(1024, 1948), (1050, 1957), (1078, 1966), (1108, 1971)])
    p = line.buffer(1.3, cap_style=2).intersection(dry)
    m.drape("gravel", p, .09, 2)
    # small paved landing in front of the бл.22 entrance side
    line2 = LineString([(1062, 1968), (1070, 1972)])
    p2 = line2.buffer(1.8, cap_style=2).intersection(dry)
    m.drape("paving", p2, .13, 2)

def place(cell):
    r = rng(cell, "props")
    seen = []
    def far(x, y, d=9.0):
        return all(math.dist((x, y), q) > d for q in seen)
    # ---- street trees along the roads, never on top of an OSM tree
    osm = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]
    for x, y, rot, rr in _roadside(cell, step=14.0, off=2.8, topic="row"):
        if any(math.dist((x, y), q) < 7.0 for q in osm): continue
        if not far(x, y, 12.0): continue
        seen.append((x, y))
        n = rr.choice(("lime", "lime_b", "maple", "ash", "ash_b"))
        h = rr.uniform(11.5, 15.0)
        yield "trees/" + n, x, y, ground(x, y), rr.uniform(0, 360), h / NOM[n]
        if len(seen) > 16: break
    # ---- courtyard furniture between the blocks
    for x, y, rot in ((1044, 1954, 200), (1086, 1967, 215)):
        if _free(cell, x, y): yield "furniture/bench_iron", x, y, _z(cell, x, y), rot, 1.0
    for x, y in ((1032, 1950), (1112, 1973), (1058, 1962)):
        if _free(cell, x, y): yield "furniture/bin_steel", x, y, _z(cell, x, y), r.uniform(0, 360), 1.0
    # ---- bus stop on Камен Андреев (shelter comes from the furniture module)
    p = [q for q in D.points.get("bus_stop", []) if q["cell"] == cell]
    for q in p:
        a = math.radians(q.get("road_dir", 0.) + 90)
        for s in (1, -1):
            x, y = q["x"] + math.cos(a) * s * 7.2, q["y"] + math.sin(a) * s * 7.2
            if not _free(cell, x, y, .5): continue
            yield "furniture/bench", x, y, _z(cell, x, y), math.degrees(a) + (180 if s > 0 else 0), 1.0
            yield "furniture/bin_steel", x + 1.4, y + 1.0, _z(cell, x + 1.4, y + 1.0), 0, 1.0
            break
    # ---- old village rows: fruit trees, a bench, bins with bags
    for bid, kind in (("w427893419", "fruit"), ("w427894792", "fruit"), ("w626243110", "fruit"),
                      ("w624779661", "fruit"), ("w312215959", "fruit")):
        spot = _near_free(cell, bid, 7.0, seed="tree")
        if not spot or not far(spot[0], spot[1], 6.0): continue
        x, y = spot
        yield "trees/" + kind, x, y, ground(x, y), r.uniform(0, 360), r.uniform(.85, 1.1)
    for bid in ("w427893419", "w626243110"):
        spot = _near_free(cell, bid, 5.5, seed="bench")
        if not spot: continue
        x, y = spot
        a = math.atan2(D.by_id[bid]["centre"][1] - y, D.by_id[bid]["centre"][0] - x)
        yield "furniture/bench", x, y, _z(cell, x, y), math.degrees(a), 1.0
        if r.random() < .7:
            yield "furniture/bin_steel", x + 1.2, y - .6, _z(cell, x + 1.2, y - .6), 0, 1.0
            if r.random() < .6:
                yield "furniture/trashbag", x + 1.9, y - 1.0, ground(x + 1.9, y - 1.0), r.uniform(0, 360), r.uniform(.8, 1.1)
    # ---- bollards at the parking entrance
    pe = [q for q in D.points.get("parking_entrance", []) if q["cell"] == cell]
    for q in pe:
        for dx, dy in ((-1.6, 0), (1.6, 0)):
            x, y = q["x"] + dx, q["y"] + dy
            if _free(cell, x, y, .3): yield "furniture/bollard", x, y, ground(x, y), 0, 1.0