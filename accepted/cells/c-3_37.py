"""Cell c-3_37 (the fenced industrial estate "Lyulin" north of Obelsko shose): gravel
collars and truck ruts around the warehouses and sheds, worn gravel tracks between
them, concrete forecourts in front of the small shop / workshop row along the
service road, and a dirt footpath along the tree line at the south edge where the
village used to be.  Nothing tall goes near a carriageway or into a building."""
import math
import shapely
from shapely.geometry import LineString, Polygon as SPoly
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CONC_Z = 0.13        # concrete forecourt, same as a pavement
GRAVEL_Z = 0.10      # worn gravel: above the 0.06 yard, below the pavement
RUT_Z = 0.12         # 2 cm over the gravel it presses into

CONC = "#a9a59d"
OIL = ("#6f6b63", "#7c7870", "#87837b")
GRAVEL = "#b3a892"
RUT = ("#a89e88", "#9d937d", "#b3a98f")
DIRT = ("#b0a48e", "#a2957d", "#cfc4ac")

# concrete forecourts: (edge p, edge q, outward normal, depth) - from the map data
PADS = [
    ((-2386.3, 5817.5), (-2379.7, 5812.7), (-0.58, -0.81), 3.0),   # w26669637, shop at the south end
    ((-2397.9, 5825.6), (-2386.3, 5817.5), (-0.57, -0.82), 3.0),   # w1000363078, next to it
    ((-2326.9, 5907.6), (-2323.0, 5903.0), (-0.76, -0.65), 3.5),   # w26672578, shop on Obelsko shose
    ((-2304.3, 5926.2), (-2309.2, 5922.2), (-0.63, 0.78), 3.0),    # w26672485, shop next to it
    ((-2391.7, 5908.6), (-2379.9, 5923.8), (0.79, -0.61), 3.5),    # w26665966, brick corner building
    ((-2383.2, 5944.8), (-2376.0, 5939.1), (-0.62, -0.79), 3.0),   # w26665790, workshop
    ((-2393.3, 5952.4), (-2383.4, 5944.4), (-0.63, -0.78), 3.0),   # w26666007, workshop
]
# gravel collars around the warehouses / big sheds of the estate
SKIRTS = ["w310766580", "w26650249", "w26666483", "w26666565", "w1289220183", "w1289220185",
          "w310766646", "w1289220184", "m1774325850", "m1771825903", "w26649896", "w26665901",
          "w26672602", "w26666260", "w310766270", "w26649788", "m1765225801", "m1767025845"]
# worn gravel tracks between the sheds (polyline, width)
TRACKS = [
    ([(-2385.0, 5830.0), (-2370.0, 5855.0), (-2350.0, 5880.0), (-2338.0, 5905.0),
      (-2335.0, 5930.0), (-2345.0, 5955.0), (-2360.0, 5975.0)], 3.0),
    ([(-2360.0, 5870.0), (-2320.0, 5875.0), (-2280.0, 5880.0), (-2252.0, 5885.0)], 2.5),
    ([(-2385.0, 5960.0), (-2360.0, 5970.0), (-2340.0, 5980.0), (-2322.0, 5985.0)], 2.2),
]
# dirt footpath along the south tree line (the old village edge)
FOOTPATH = [(-2392.0, 5806.0), (-2360.0, 5808.0), (-2330.0, 5806.0), (-2300.0, 5808.0), (-2272.0, 5806.0)]
# truck ruts pressed into the gravel collars (polyline, width)
RUTS = [
    ([(-2227.0, 5838.0), (-2229.0, 5844.0)], 1.2),   # w26650249
    ([(-2243.0, 5888.0), (-2238.0, 5884.0)], 1.2),   # w26666483
    ([(-2222.0, 5921.0), (-2226.0, 5916.0)], 1.2),   # w26666565
    ([(-2203.0, 5824.0), (-2207.0, 5828.0)], 1.2),   # w310766580
    ([(-2296.0, 5897.0), (-2290.0, 5893.0)], 1.0),   # w1289220185
    ([(-2258.0, 5806.0), (-2254.0, 5810.0)], 1.0),   # w310766646
]


# ---------------------------------------------------------------- pieces
def _blockers(cell):
    """Lane polygons and hard surfaces: fresh pours must not land on those."""
    near = cell_box(cell).buffer(30)
    lanes = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in R.drivable()
             if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    sf = surfaces(cell)
    hard = [sf[k] for k in ("building", "carriageway", "pavement", "path_paved", "parking",
                            "cycleway", "water", "steps", "cut", "tram_bed") if k in sf]
    g = shapely.union_all((lanes or [shapely.Point(1e9, 1e9)]) + (hard or [shapely.Point(1e9, 1e9)]))
    shapely.prepare(g)
    return g


def _quad(p, q, n, d0, d1):
    """Strip from d0 to d1 metres outwards along n from the edge p->q."""
    return SPoly([(p[0] + n[0] * d0, p[1] + n[1] * d0), (q[0] + n[0] * d0, q[1] + n[1] * d0),
                  (q[0] + n[0] * d1, q[1] + n[1] * d1), (p[0] + n[0] * d1, p[1] + n[1] * d1)])


def _stains(m, r, poly, dz, n, cols):
    for _ in range(n):
        x0, y0, x1, y1 = poly.bounds
        cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
        s = r.uniform(0.4, 1.3)
        q = shapely.Point(cx, cy).buffer(s, resolution=1).intersection(poly)
        if q.is_empty or q.area < 0.3:
            continue
        m.drape("concrete", q, dz, 1.5, r.choice(cols))


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, cols, block=None):
    """A worn path: the ribbon itself, then a few darker / lighter patches on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    if block is not None:
        g = g.difference(block)
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 14))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(cols))


def _skirt(m, b, depth, block, box, mat, dz, step, tint, r, nstain, cols):
    """Gravel collar around one building (its own footprint, parts included)."""
    u = SPoly(b.ring, b.get("holes") or [])
    for p in (b.get("parts") or []):
        u = shapely.union_all([u, SPoly(p["ring"], p.get("holes") or [])])
    g = u.buffer(depth, join_style=1).difference(u).difference(block).intersection(box)
    if g.is_empty or g.area < 2:
        return
    m.drape(mat, g, dz, step, tint)
    if nstain:
        for q in shapely.get_parts(g):
            if q.area > 12:
                _stains(m, r, q, dz + 0.02, 1, cols)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "estate")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    block = _blockers(cell)
    box = cell_box(cell)

    for (p, q, n, depth) in PADS:
        g = _quad(p, q, n, 0.3, depth).difference(block).intersection(box)
        if not g.is_empty and g.area > 2:
            m.drape("concrete", g, CONC_Z, step, CONC)
            if fine:
                _stains(m, r, g, CONC_Z + 0.02, 2, OIL)

    for bid in SKIRTS:
        b = D.by_id.get(bid)
        if b is not None and b.cell == cell:
            _skirt(m, b, 3.5, block, box, "gravel", GRAVEL_Z, step, GRAVEL, r, 2 if fine else 0, DIRT)

    for pts, w in TRACKS:
        _ribbon(m, pts, w, "gravel", "#b0a690", GRAVEL_Z, step, r, fine, DIRT, block)

    _ribbon(m, FOOTPATH, 1.8, "gravel", "#bdb39d", 0.08, step, r, fine, DIRT, block)

    if fine:
        for pts, w in RUTS:
            _ribbon(m, pts, w, "gravel", r.choice(RUT), RUT_Z, 2, r, False, RUT)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bin_steel", -2384.0, 5812.8, 0),      # shop w26669637 forecourt
        ("furniture/bin_steel", -2380.5, 5941.0, 0),      # workshop w26665790 forecourt
        ("furniture/bike_rack", -2333.5, 5869.0, 80),     # shop w26666391 entrance
        ("furniture/container", -2238.0, 5856.0, 20),     # yard between the east warehouses
        ("furniture/container_green", -2260.0, 5915.0, 65),  # yard by w1289220185
        ("furniture/bollard", -2322.4, 5901.6, 0),        # shop row w26672578, outer corner
        ("furniture/bollard", -2320.2, 5899.8, 0),        # shop row w26672578, outer corner
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()