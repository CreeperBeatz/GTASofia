"""Cell c14_18 — the north end of ж.к. Сердика: бл.19/20 towers, the Billa/UniCredit office,
kindergartens on Гюешево, the village corner at Батолова воденица and the small pitch + pond.
build(): gravel ring around the pitch, paved paths to the kindergarten and the office.
place(): street trees, pond willows, benches and bins by the pitch, bus-corner furniture.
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

def _edge_out(b, out=8.0):
    """Midpoint of the building's main edge pushed `out` metres away from the building."""
    e = b.main_edge(); r = b["ring"]
    p, q = r[e["i"]], r[(e["i"] + 1) % len(r)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = e["normal"]
    if Polygon(r).contains(Point(mx + nx, my + ny)): nx, ny = -nx, -ny       # make sure it points outwards
    c = b["centre"]
    if (mx + nx * out - c[0]) ** 2 + (my + ny * out - c[1]) ** 2 < (mx - c[0]) ** 2 + (my - c[1]) ** 2:
        nx, ny = -nx, -ny
    return mx, my, nx, ny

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
    # gravel ring around the little pitch
    pitch = sf.get("pitch")
    if pitch is not None and not pitch.is_empty:
        ring = pitch.buffer(1.2, cap_style=2).difference(pitch).intersection(dry)
        m.drape("gravel", ring, .09, 2)
    # paved path from the pavement to the kindergarten on Гюешево 21
    kb = D.by_id.get("w23056538")
    if kb is not None:
        mx, my, nx, ny = _edge_out(kb, 9.0)
        p = LineString([(mx, my), (mx + nx * 9, my + ny * 9)]).buffer(1.4, cap_style=2).intersection(dry)
        m.drape("paving", p, .13, 2)
    # paved apron along the office's Батолова воденица side
    ob = D.by_id.get("w312217025")
    if ob is not None:
        mx, my, nx, ny = _edge_out(ob, 6.0)
        p = LineString([(mx - ny * 12, my + nx * 12), (mx, my), (mx + ny * 12, my - nx * 12)]).buffer(1.6, cap_style=2).intersection(dry)
        m.drape("paving", p, .13, 2)

def place(cell):
    r = rng(cell, "props")
    seen = []
    def far(x, y, d=9.0):
        return all(math.dist((x, y), q) > d for q in seen)
    # ---- street trees: only along the real streets, never on top of an OSM tree
    osm = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]
    for x, y, rot, rr in _roadside(cell, step=15.0, off=2.8, topic="row"):
        if any(math.dist((x, y), q) < 7.0 for q in osm): continue
        if not far(x, y, 12.0): continue
        seen.append((x, y))
        n = rr.choice(("lime", "lime_b", "maple", "ash", "ash_b", "chestnut"))
        h = rr.uniform(11.5, 15.0)
        yield "trees/" + n, x, y, ground(x, y), rr.uniform(0, 360), h / NOM[n]
        if len(seen) > 14: break
    # ---- benches and bins around the pitch
    sf = _sf(cell); pitch = sf.get("pitch")
    if pitch is not None and not pitch.is_empty:
        c = pitch.centroid
        for k, (bx, by) in enumerate(((pitch.bounds[0] - 1, pitch.bounds[1] + 3), (pitch.bounds[2] + 1, pitch.bounds[3] - 3),
                                      (pitch.bounds[0] + 4, pitch.bounds[1] - 1.2))):
            if not _free(cell, bx, by, .4): continue
            a = math.degrees(math.atan2(c.y - by, c.x - bx))
            yield "furniture/bench", bx, by, _z(cell, bx, by), a - 90, 1.0
        for bx, by in ((pitch.bounds[0] + 1.5, pitch.bounds[3] + 1.2), (pitch.bounds[2] - 1, pitch.bounds[1] - 1.5)):
            if _free(cell, bx, by, .4): yield "furniture/bin_steel", bx, by, _z(cell, bx, by), 0, 1.0
    # ---- willows at the edge of the pond
    water = sf.get("water")
    if water is not None and not water.is_empty:
        c = water.centroid
        for t in (.28, .5, .72):
            p = water.exterior.interpolate(t, normalized=True)
            dx, dy = c.x - p.x, c.y - p.y; l = math.hypot(dx, dy) or 1.
            x, y = p.x + dx / l * 2.5, p.y + dy / l * 2.5
            if not _free(cell, x, y, .5): continue
            h = r.uniform(9.5, 11.5)
            yield "trees/willow", x, y, ground(x, y), r.uniform(0, 360), h / NOM["willow"]
    # ---- kindergarten: bench + bin by the path, low shrubs along the yard edge
    kb = D.by_id.get("w23056538")
    if kb is not None:
        mx, my, nx, ny = _edge_out(kb, 6.5)
        if _free(cell, mx, my, .4):
            a = math.degrees(math.atan2(-ny, -nx))
            yield "furniture/bench", mx, my, _z(cell, mx, my), a, 1.0
            if _free(cell, mx + 1.5, my - 1.2, .4):
                yield "furniture/bin_steel", mx + 1.5, my - 1.2, _z(cell, mx + 1.5, my - 1.2), 0, 1.0
        for k in range(5):
            x = mx + (k - 2) * 2.6 * -ny + r.uniform(-.4, .4)
            y = my + (k - 2) * 2.6 * nx + r.uniform(-.4, .4)
            if _free(cell, x, y, .3):
                yield "trees/shrub", x, y, ground(x, y), r.uniform(0, 360), r.uniform(.8, 1.15)
        # small playground in the kindergarten yard: slide + swing
        c = kb["centre"]; r2 = rng("w23056538", "play")
        for name, d in (("slide", 12.0), ("swing", 15.0)):
            for k in range(16):
                a = r2.uniform(0, 2 * math.pi); dd = d * r2.uniform(.8, 1.2)
                x, y = c[0] + math.cos(a) * dd, c[1] + math.sin(a) * dd
                if not _free(cell, x, y, 1.4): continue
                yield "furniture/" + name, x, y, ground(x, y) + .06, r2.uniform(0, 360), .82
                break
    # ---- vending cabinet + bin near the office corner
    vm = [q for q in D.points.get("vending_machine", []) if q["cell"] == cell]
    for q in vm:
        if _free(cell, q["x"], q["y"], .4):
            yield "furniture/cabinet_s", q["x"], q["y"], _z(cell, q["x"], q["y"]), r.uniform(0, 360), 1.0
            yield "furniture/bin_steel", q["x"] - 1.6, q["y"] - 1.0, _z(cell, q["x"] - 1.6, q["y"] - 1.0), 0, 1.0
    # ---- bollards at the parking entrance
    for q in [q for q in D.points.get("parking_entrance", []) if q["cell"] == cell]:
        for dx, dy in ((-1.6, 0), (1.6, 0)):
            x, y = q["x"] + dx, q["y"] + dy
            if _free(cell, x, y, .3): yield "furniture/bollard", x, y, ground(x, y), 0, 1.0