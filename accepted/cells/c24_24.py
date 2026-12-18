"""c24_24 — Centre / Vazrazhdane East, Sofia: the Козлодуй tram boulevard, the Будапеща
crossing, the old 1-3 floor houses south of the tram and the shop rows.

Hand-made details the shared ground modules do not produce:
  build()  worn dirt paths worn across the courtyard blocks between Козлодуй and Родопи,
           small front gardens (raised beds) in front of the old houses, a gravel apron
           in the garage yard at the west edge.
  place()  the street furniture this cell has no mapped points for: café tables in front
           of the two restaurants at Козлодуй 63, benches and bins on the Козлодуй
           pavements, a post box by the Еконт office, bike racks, one hydrant.
Standalone file: only ks + shapely, no imports from other cell files."""
import shapely
from shapely.geometry import Point, LineString, box
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces

# ---------------------------------------------------------------- worn paths
# polylines across the open courtyards; only the parts that stay on open ground
# (yard / grass, clear of buildings and of the traffic lanes) are drawn
_PATHS = [
    [(3062, 3300), (3061, 3268), (3063, 3240), (3060, 3212)],          # middle courtyard N-S
    [(3020, 3296), (3018, 3262), (3021, 3232)],                        # west courtyard
    [(3098, 3304), (3094, 3272), (3096, 3244)],                        # east courtyard
    [(3040, 3228), (3075, 3226), (3110, 3229)],                        # along Родопи houses
    [(3160, 3318), (3158, 3288), (3162, 3252)],                        # block east of Будапеща
]
_PATH_W = 1.5

# ---------------------------------------------------------------- front gardens
# raised beds in front of small old houses along the south strip and Родопи street
_BED_N = 7

def _open_ground(cell):
    """yard + grass + bare ground, minus buildings and traffic lanes"""
    sf = surfaces(cell)
    bld = unary_union([b.poly() for b in D.in_cell("buildings", cell)])
    parts = [sf[k] for k in ("yard", "grass", "bare") if sf.get(k) is not None]
    g = unary_union(parts).difference(bld.buffer(0.5)) if parts else None
    return g

def _worn(m, cell, lod):
    """dirt paths worn across the courtyards, 2 cm above the highest yard patch"""
    from ks import roads
    g = _open_ground(cell)
    if g is None: return
    lane = unary_union([roads.line(r).buffer(r["width"] / 2 + 0.4, cap_style=2)
                        for r in roads.drivable() if not r["bridge"] and not r["tunnel"]])
    shapely.prepare(lane)
    for pts in _PATHS:
        line = LineString(pts).buffer(_PATH_W / 2, cap_style=1)
        piece = line.intersection(g).difference(lane)
        if piece.is_empty: continue
        for q in getattr(piece, "geoms", [piece]):
            if q.geom_type != "Polygon" or q.area < 3: continue
            m.drape("paving", q, 0.10, 2 if lod == 0 else 4, "#a39684")

def _gardens(m, cell, lod):
    """small raised beds with a few shrub clumps in front of the old houses,
    on the side that faces the street (Родопи runs diagonally through them)"""
    if lod > 0: return
    g = _open_ground(cell)
    if g is None: return
    from ks import roads
    lane = unary_union([roads.line(r).buffer(r["width"] / 2 + 0.6, cap_style=2)
                        for r in roads.drivable() if not r["bridge"] and not r["tunnel"]])
    shapely.prepare(lane)
    rica = LineString([(3260.7, 3265.1), (2986.7, 3201.9)])
    r = rng(cell, "gardens")
    cands = [b for b in D.in_cell("buildings", cell)
             if b["levels"] <= 2 and b.poly().centroid.y < 3252]
    r.shuffle(cands)
    made = 0
    for b in cands:
        if made >= _BED_N: break
        p = b.poly()
        x0, y0, x1, y1 = p.bounds
        w, d = r.uniform(3.6, 5.2), r.uniform(1.6, 2.2)
        # bed on the street side of the house: north of Родопи -> south edge, else north edge
        c = p.centroid
        north = (c.x - rica.coords[0][0]) * (rica.coords[1][1] - rica.coords[0][1]) - \
                (c.y - rica.coords[0][1]) * (rica.coords[1][0] - rica.coords[0][0]) > 0
        cy = y0 - 0.9 - d / 2 if north else y1 + 0.9 + d / 2
        if w > x1 - x0 - 1: continue
        bed = box(cx0 := (x0 + x1) / 2 + r.uniform(-1.5, 1.5) - w / 2, cy - d / 2,
                  cx0 + w, cy + d / 2)
        if not g.contains(bed) or lane.intersects(bed): continue
        if any(o.poly().buffer(0.4).intersects(bed) for o in cands
               if o is not b and o.poly().bounds[0] < bed.bounds[2] + 2 and o.poly().bounds[2] > bed.bounds[0] - 2): continue
        cx = (bed.bounds[0] + bed.bounds[2]) / 2
        z = ground(cx, cy)
        t = 0.09                                    # timber edge, 25 cm high
        m.box("wood", (cx, cy - d / 2 + t / 2, z + 0.125), (w, t, 0.25), color="#7a6244")
        m.box("wood", (cx, cy + d / 2 - t / 2, z + 0.125), (w, t, 0.25), color="#7a6244")
        m.box("wood", (cx - w / 2 + t / 2, cy, z + 0.125), (t, d - 2 * t, 0.25), color="#7a6244")
        m.box("wood", (cx + w / 2 - t / 2, cy, z + 0.125), (t, d - 2 * t, 0.25), color="#7a6244")
        m.polygon("soil", [(cx - w / 2 + t, cy - d / 2 + t), (cx + w / 2 - t, cy - d / 2 + t),
                           (cx + w / 2 - t, cy + d / 2 - t), (cx - w / 2 + t, cy + d / 2 - t)], z + 0.20, color="#6b5a42")
        for k in range(3):                          # shrub clumps
            sx, sy = cx - w / 2 + r.uniform(0.6, w - 0.6), cy - d / 2 + r.uniform(0.5, d - 0.5)
            m.box("grass", (sx, sy, z + 0.30), (r.uniform(0.5, 0.8), r.uniform(0.4, 0.6), r.uniform(0.25, 0.4)), color="#5f7a44")
        made += 1

def build(cell, m, lod):
    _worn(m, cell, lod)
    _gardens(m, cell, lod)

# ---------------------------------------------------------------- props
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
       "flowerbed": 0.06, "playground": 0.06}

def _z(cell, x, y):
    sf = _cell_sf(cell)
    pt = Point(x, y)
    for k, v in _DZ.items():
        g = sf.get(k)
        if g is not None and g.covers(pt): return ground(x, y) + v
    return ground(x, y) + 0.06

_cache = {}
def _cell_sf(cell):
    if cell not in _cache: _cache[cell] = surfaces(cell)
    return _cache[cell]

def place(cell):
    # café terrace in front of the shops at Козлодуй 63 (east of the parked van),
    # on the verge between the service lane and the house front
    for x, y in ((3017.6, 3265.3), (3021.6, 3265.6), (3025.4, 3265.2)):
        yield "furniture/picnic_table", x, y, _z(cell, x, y), 0, 1.0
    yield "furniture/bench", 3019.6, 3264.5, _z(cell, 3019.6, 3264.5), 180, 1.0
    yield "furniture/bin_steel", 3027.5, 3266.0, _z(cell, 3027.5, 3266.0), 0, 1.0
    # benches on the Козлодуй pavements, by the street trees, facing the tram
    for x, y, rot in ((3058.9, 3312.6, 270), (3147.6, 3332.9, 270), (3120.5, 3270.2, 0)):
        yield "furniture/bench", x, y, _z(cell, x, y), rot, 1.0
    yield "furniture/bin_steel", 3052.2, 3311.4, _z(cell, 3052.2, 3311.4), 0, 1.0
    yield "furniture/bin_steel", 3150.2, 3334.1, _z(cell, 3150.2, 3334.1), 0, 1.0
    # post box by the Еконт office (Козлодуй 8), bike racks by the shops
    yield "furniture/postbox", 3047.9, 3310.1, _z(cell, 3047.9, 3310.1), 90, 1.0
    yield "furniture/bike_rack", 3115.7, 3293.8, _z(cell, 3115.7, 3293.8), 0, 1.0
    yield "furniture/bike_rack", 3045.6, 3308.6, _z(cell, 3045.6, 3308.6), 90, 1.0
    # one telephone cabinet and a hydrant on the north pavement
    yield "furniture/cabinet", 3062.5, 3312.9, _z(cell, 3062.5, 3312.9), 270, 1.0
    yield "furniture/hydrant", 3144.6, 3331.6, _z(cell, 3144.6, 3331.6), 0, 1.0