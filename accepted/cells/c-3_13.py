"""c-3_13 (бл. 511 / бл. 526 / restaurant / garage coops, Ovcha kupel north):
worn park paths from the slab doors into the grass, a gravel walk from the
restaurant side to the car park, paving-slab terrace in front of the restaurant
with picnic tables, gravel door aprons at the garage and shed rows, soil
flowerbeds and shrubs along the block facades."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

WALK = ("yard", "grass", "bare", "parking", "path_unpaved", "industrial")
DZ = {"pavement": .13, "path_paved": .13, "grass": .06, "yard": .06, "wood": .06,
      "bare": .04, "industrial": .04, "parking": .0, "pitch": .02, "carriageway": .0}
SOIL_TINT, GRAVEL_TINT = "#cbb997", "#d5cfc2"

# worn paths: (x, y, direction deg, max length, material, width, dz, tint)
TRACKS = [
    (-2360., 1053., 265., 20., "soil", 1.8, .06, SOIL_TINT),     # 511 south door -> park
    (-2330., 1054., 250., 14., "soil", 1.6, .06, SOIL_TINT),     # 511 second door -> park
    (-2256., 1122., 265., 16., "soil", 1.8, .06, SOIL_TINT),     # 526 south door -> park
    (-2276., 1131., 75., 55., "gravel", 2.2, .05, GRAVEL_TINT),  # restaurant side -> car park
]
# garage / shed doors: gravel or soil aprons walked out from the longest free wall
GARAGES = ["w442126468", "w442126469", "w442126471", "w442126472", "w442126465"]
SHEDS = ["m1763221179", "m1765121183", "m1760821186", "m1769621191", "m1760121191", "m1770521193"]
# restaurant terrace: rectangle x0,y0,x1,y1 (paving slabs, 3 cm above the pavement)
TERRACE = (-2310.6, 1104., -2305.6, 1121.)
# soil flowerbeds: (x, y, radius)
BEDS = [(-2360., 1051., 2.0), (-2332., 1052., 1.7), (-2256., 1120., 1.8), (-2299., 1128., 1.5)]

_C = {}
def _ctx(cell):
    c = _C.get(cell)
    if c is None:
        sf = surfaces(cell)
        preps = [(k, v) for k, v in sf.items() if v is not None and not v.is_empty]
        for _, g in preps: shapely.prepare(g)
        inner = shapely.box(*D.cells[cell]["bounds"]).buffer(-2.5)
        near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
        hs = [b.poly() for b in D.buildings if near.intersects(b.poly())]
        for g in hs: shapely.prepare(g)
        posts = [(p["x"], p["y"]) for k in ("tree", "light_pole") for p in D.points.get(k, []) if p.get("cell") == cell]
        c = _C[cell] = (preps, inner, hs, posts)
    return c

def _surf(preps, x, y):
    p = Point(x, y)
    for k, g in preps:
        if g.contains(p): return k
    return None

def _clear(preps, inner, hs, posts, x, y, margin, want, bmargin=1.0):
    if not inner.contains(Point(x, y)): return False
    if _surf(preps, x, y) not in want: return False
    if R.in_lane(x, y, margin): return False
    p = Point(x, y)
    if any(g.distance(p) < bmargin for g in hs): return False
    return all(math.dist((x, y), t) > 1.3 for t in posts)

def _walk(m, preps, inner, hs, x, y, ang, maxl, mat, width, dz, tint):
    dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    pts, d = [(x, y)], 0.
    while d < maxl:
        x, y = x + dx * .9, y + dy * .9
        if not inner.contains(Point(x, y)): break
        if _surf(preps, x, y) not in WALK: break
        if R.in_lane(x, y, .2): break
        if any(g.distance(Point(x, y)) < 1.1 for g in hs): break
        pts.append((x, y)); d += .9
    if len(pts) < 3: return
    line = LineString(pts)
    m.drape("gravel", line.buffer(width / 2 + .35, cap_style=1), dz - .025, 3., "#dad4c8")
    m.drape(mat, line.buffer(width / 2, cap_style=1), dz, 2., tint)

def _door_track(m, preps, inner, hs, bid, mat, width, maxl, dz):
    b = D.by_id.get(bid)
    if not b: return
    cands = sorted((e for e in b.edges if e["len"] > 4 and e["party"] < .5), key=lambda e: -e["len"])[:2]
    r = rng(bid, "track")
    for e in cands:
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        n = e["normal"]
        sx, sy = (p[0] + q[0]) / 2 + n[0] * 1.1, (p[1] + q[1]) / 2 + n[1] * 1.1
        if not inner.contains(Point(sx, sy)): continue
        if _surf(preps, sx, sy) not in WALK: continue
        _walk(m, preps, inner, hs, sx, sy, math.degrees(math.atan2(n[1], n[0])),
              maxl * r.uniform(.8, 1.1), mat, width, dz, SOIL_TINT if mat == "soil" else GRAVEL_TINT)
        return

def _bed(m, x, y, rad, r):
    n, a0, pts = 11, r.uniform(0, 2 * math.pi), []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad_i = rad * (1 + .3 * (r.random() * 2 - 1))
        pts.append((x + rad_i * math.cos(a), y + rad_i * math.sin(a) * .8))
    m.drape("soil", shapely.Polygon(pts), .05, 2., SOIL_TINT)

def build(cell, m, lod):
    if lod: return
    preps, inner, hs, posts = _ctx(cell)
    for i, (x, y, ang, maxl, mat, width, dz, tint) in enumerate(TRACKS):
        _walk(m, preps, inner, hs, x, y, ang, maxl, mat, width, dz, tint)
    for bid in GARAGES:
        _door_track(m, preps, inner, hs, bid, "gravel", 3., 7., .04)
    for bid in SHEDS:
        _door_track(m, preps, inner, hs, bid, "soil", 2., 5., .06)
    for i, (x, y, rad) in enumerate(BEDS):
        if _clear(preps, inner, hs, posts, x, y, .3, WALK):
            _bed(m, x, y, rad, rng(cell, i, "bed"))
    # restaurant terrace: paving slabs 3 cm above the surrounding pavement
    x0, y0, x1, y1 = TERRACE
    if all(_surf(preps, x, y) in ("pavement", "path_paved", "grass", "yard")
           for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1), ((x0 + x1) / 2, (y0 + y1) / 2))):
        m.drape("paving_slab", sbox(x0, y0, x1, y1), .16, 2., "#c9c2b4")

def place(cell):
    preps, inner, hs, posts = _ctx(cell)
    def put(name, x, y, want, margin=.4, dz=None, rot=None, scale=1.0):
        if not _clear(preps, inner, hs, posts, x, y, margin, want): return
        z = ground(x, y) + (dz if dz is not None else DZ.get(_surf(preps, x, y), .06))
        if rot is None: rot = rng(name, x, y, "rot").uniform(0, 360)
        yield name, x, y, z, rot, scale
    # picnic tables and a bench on the restaurant terrace
    x0, y0, x1, y1 = TERRACE
    tx = (x0 + x1) / 2 - .2
    for ty in (y0 + 4., y1 - 4.5):
        if not R.in_lane(tx, ty, .3) and all(g.distance(Point(tx, ty)) > .8 for g in hs):
            yield "furniture/picnic_table", tx, ty, ground(tx, ty) + .16, 90., 1.
    yield from put("furniture/bench", (x0 + x1) / 2, (y0 + y1) / 2 + .5, ("pavement", "path_paved"),
                   dz=.16, rot=180.)
    # park benches
    yield from put("furniture/bench", -2358., 1039., WALK)
    yield from put("furniture/bench", -2262., 1107., WALK)
    yield from put("furniture/bench_iron", -2320., 1035., WALK)
    # bins: terrace, crossing, park path
    yield from put("furniture/bin_steel", -2307., 1104.5, ("pavement", "path_paved"), dz=.16)
    yield from put("furniture/bin_steel", -2325., 1176., WALK)
    yield from put("furniture/bin_steel", -2356., 1049., WALK)
    # shrubs along 511 and 526 south facades
    for x in (-2395., -2382., -2348., -2334., -2322.):
        yield from put("trees/shrub", x, 1051., WALK, .5)
    for i, x in enumerate((-2288., -2272., -2252., -2236., -2222.)):
        yield from put("trees/shrub_b" if i % 2 else "trees/shrub", x, 1120., WALK, .5)