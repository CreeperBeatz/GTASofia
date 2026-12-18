"""c18_38 — school and kindergarten quarter: worn paths through the school yard and between the
blocks, a sandbox with a slide and a swing by the kindergarten, benches under the trees and by the
stops, bike racks at the school, a transformer hut south of бл. 205."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c18_38"
_CACHE = {}


def _site(cell):
    if cell in _CACHE: return _CACHE[cell]
    S = surfaces(cell)
    bx = cell_box(cell)
    def u(keys):
        gs = [S[k] for k in keys if k in S and not S[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Point(1e9, 1e9)
    keep = u(("yard", "grass", "path_paved", "path_unpaved"))
    solid = u(("yard", "grass", "path_paved", "path_unpaved", "pavement", "parking", "playground"))
    blocked = shapely.union_all(
        [b.poly().buffer(.3) for b in D.buildings if b.cell == cell]
        + [R.line(r).buffer(r["width"] / 2 + .25, cap_style=2) for r in R.drivable() if not r["bridge"] and R.line(r).intersects(bx.buffer(15))]
        + [S[k] for k in ("tram_bed", "parking", "playground", "water") if k in S and not S[k].is_empty])
    houses = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.cell == cell])
    for g in (keep, solid, blocked, houses): shapely.prepare(g)
    _CACHE[cell] = (S, bx, keep, solid, blocked, houses)
    return _CACHE[cell]


def _cls(cell, x, y):
    S = _site(cell)[0]
    for k in ("pavement", "path_paved", "yard", "grass", "parking", "playground", "path_unpaved", "pitch"):
        g = S.get(k)
        if g is not None and not g.is_empty and shapely.contains(g, Point(x, y)): return k
    return None


def _ok(cell, x, y, margin=.35, kinds=("yard", "grass", "path_paved", "path_unpaved", "pavement")):
    bx = _site(cell)[1]
    if not (bx.bounds[0] + 1 < x < bx.bounds[2] - 1 and bx.bounds[1] + 1 < y < bx.bounds[3] - 1): return False
    if R.in_lane(x, y, margin): return False
    if shapely.contains(_site(cell)[5], Point(x, y)): return False
    return _cls(cell, x, y) in kinds


def _dz(cell, x, y):
    return {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06,
            "yard": .05, "parking": .0, "playground": .06}.get(_cls(cell, x, y), .05)


def _paths(cell, m, lod, segs, width=3.4, mat="soil", color="#b3a48d"):
    if not segs: return
    bx, keep, blocked = _site(cell)[1], _site(cell)[2], _site(cell)[4]
    g = shapely.union_all([LineString(s).buffer(width / 2, cap_style=2, join_style=2) for s in segs])
    g = g.intersection(keep).difference(blocked).intersection(bx)
    if g.is_empty or g.area < 4: return
    m.drape(mat, g, .09, 4 if lod == 0 else 8, color)


def _aprons(cell, m, lod, kinds):
    bx, keep, blocked = _site(cell)[1], _site(cell)[2], _site(cell)[4]
    parts = []
    for b in D.buildings:
        if b.cell != cell or b["kind"] not in kinds: continue
        ring = b["ring"]
        for i, e in enumerate(b["edges"]):
            if e.get("party", 0) > .5 or (e.get("road_dist") or 99) > 7: continue
            p, q = ring[i], ring[(i + 1) % len(ring)]
            nx, ny = e["normal"]
            parts.append(LineString([p, (p[0] + nx * 2.4, p[1] + ny * 2.4),
                                     (q[0] + nx * 2.4, q[1] + ny * 2.4), q]).buffer(1.3, cap_style=2, join_style=2))
    if not parts: return
    g = shapely.union_all(parts).intersection(keep).difference(blocked).intersection(bx)
    if g.is_empty or g.area < 4: return
    m.drape("gravel", g, .085, 4 if lod == 0 else 8, "#b2ada2")


def _spot(cell, x0, y0, x1, y1, cls, min_area=8):
    S, blocked = _site(cell)[0], _site(cell)[4]
    g = S.get(cls)
    if g is None or g.is_empty: return None
    g = g.intersection(shapely.box(x0, y0, x1, y1)).difference(blocked)
    if g.is_empty: return None
    ps = [p for p in (g.geoms if g.geom_type.startswith("Multi") else [g]) if p.area > min_area]
    return max(ps, key=lambda p: p.area) if ps else None


def _hut(m, x, y, rot=0.0):
    z = ground(x, y)
    m.box("concrete", (x, y, z + 1.25), (2.3, 1.6, 2.5), rot=rot, color="#b0aca0")
    m.box("concrete", (x, y, z + 2.58), (2.6, 1.9, .16), rot=rot, color="#9d9a92")
    r = math.radians(rot)
    m.box("metal_dark", (x + 1.18 * math.cos(r), y + 1.18 * math.sin(r), z + 1.0), (.06, 1.1, 2.0), rot=rot, color="#6a675f")
    m.tube("metal_dark", [(x, y, z + 2.66), (x, y, z + 3.5)], .03, sides=4, color="#7c797f")


def _sandbox(m, cx, cy, w=6.0, d=4.0):
    """Kindergarten sandbox: low wooden boards, sand inside, a bucket and two planks."""
    x0, y0, x1, y1 = cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2
    z = ground(cx, cy)
    t = .12
    for centre, size in (((( x0 + x1) / 2, y0 + t / 2), (w, t)), (((x0 + x1) / 2, y1 - t / 2), (w, t)),
                         ((x0 + t / 2, (y0 + y1) / 2), (t, d - 2 * t)), ((x1 - t / 2, (y0 + y1) / 2), (t, d - 2 * t))):
        m.box("wood", (centre[0], centre[1], z + .17), (size[0], size[1], .34), color="#8a6a45")
    m.drape("sand", shapely.box(x0 + t, y0 + t, x1 - t, y1 - t), .12, 4, "#cbb894")
    m.box("plastic", (cx - 1.2, cy + .4, z + .28), (.3, .3, .22), color="#b0563f")
    m.box("wood", (cx + .8, cy - .5, z + .2), (1.6, .28, .08), rot=20, color="#9a7a52")


def _corridor_segs(cell, maxd=85):
    bs = [b for b in D.buildings if b.cell == cell and b["kind"] in ("apartments", "house", "yes")]
    segs = []
    for i, a in enumerate(bs):
        ca = shapely.Polygon(a["ring"]).centroid
        for b in bs[i + 1:]:
            cb = shapely.Polygon(b["ring"]).centroid
            if 18 < ca.distance(cb) < maxd: segs.append(((ca.x, ca.y), (cb.x, cb.y)))
    return segs


MANUAL = [((1955, 6125), (1940, 6110)), ((1940, 6110), (1936, 6107)),      # school yard -> bus stop
          ((1900, 6100), (1862, 6098)), ((1862, 6098), (1838, 6096)),      # between бл. 2 and бл. 9
          ((1822, 6132), (1824, 6112)),                                    # бл. 205 -> бл. 9
          ((1824, 6026), (1824, 6012)),                                    # kindergarten yard
          ((1962, 6160), (1950, 6170)), ((1930, 6128), (1918, 6140))]      # school -> gym, school wing


def build(cell, m, lod):
    _paths(cell, m, lod, MANUAL + _corridor_segs(cell))
    _aprons(cell, m, lod, ("apartments", "school", "kindergarten", "retail", "restaurant", "commercial", "yes"))
    if lod: return                                     # near only: the small structures
    if _ok(cell, 1824, 6018, .6): _sandbox(m, 1824, 6018)
    g = _spot(cell, 1806, 6120, 1822, 6136, "yard") or _spot(cell, 1806, 6120, 1822, 6136, "grass")
    if g is not None:
        x, y = g.centroid.x, g.centroid.y
        if _ok(cell, x, y, .8): _hut(m, x, y, 90)


def place(cell):
    n = 0
    for p in D.points.get("tree", []):                 # benches under the trees
        if p.get("cell") != cell or n >= 12: continue
        rr = rng(p["x"], p["y"], "bench")
        if rr.random() > .09: continue
        x, y = p["x"], p["y"]
        a, d = rr.uniform(0, 2 * math.pi), rr.uniform(1.8, 2.8)
        x2, y2 = x + d * math.cos(a), y + d * math.sin(a)
        if not _ok(cell, x2, y2): continue
        n += 1
        yield ("furniture/bench" if rr.random() < .55 else "furniture/bench_iron"), x2, y2, \
            ground(x2, y2) + _dz(cell, x2, y2), math.degrees(math.atan2(y - y2, x - x2)), .95 + .1 * rr.random()
    # playground gear by the kindergarten sandbox
    for name, x, y in (("furniture/slide", 1816.5, 6018.5), ("furniture/swing", 1831.0, 6013.5)):
        if _ok(cell, x, y, .6): yield name, x, y, ground(x, y) + .06, 0.0, 1.0
    if _ok(cell, 1820.0, 6012.0, .6): yield "furniture/bench", 1820.0, 6012.0, ground(1820.0, 6012.0) + .06, 90.0, 1.0
    for bid in ("w509755359", "w525427346", "w70218704"):   # bike racks at the school, the garden, the block
        b = D.by_id.get(bid)
        if b is None or b.cell != cell: continue
        e = b.main_edge()
        if not e: continue
        i = e["i"]; ring = b["ring"]
        mx = (ring[i][0] + ring[(i + 1) % len(ring)][0]) / 2 + e["normal"][0] * 2.6
        my = (ring[i][1] + ring[(i + 1) % len(ring)][1]) / 2 + e["normal"][1] * 2.6
        if _ok(cell, mx, my, .5): yield "furniture/bike_rack", mx, my, ground(mx, my) + _dz(cell, mx, my), math.degrees(math.atan2(-e["normal"][1], -e["normal"][0])), 1.0
    r = rng(cell, "bins")
    for b in D.buildings:                              # bins by the school and the shops
        if b.cell != cell or b["kind"] not in ("school", "retail", "restaurant", "commercial", "yes") or r.random() > .5: continue
        e = b.main_edge()
        if not e: continue
        i = e["i"]; ring = b["ring"]
        mx = (ring[i][0] + ring[(i + 1) % len(ring)][0]) / 2 + e["normal"][0] * 1.8
        my = (ring[i][1] + ring[(i + 1) % len(ring)][1]) / 2 + e["normal"][1] * 1.8
        if _ok(cell, mx, my, .5): yield "furniture/bin_steel", mx, my, ground(mx, my) + _dz(cell, mx, my), r.uniform(0, 360), 1.0