"""Cell c-3_12 - the schoolyard of the 88th school ("Pule"): four pitches in a row,
the fenced car park, two single-storey houses at the east end.

Hand-made details:
  build()  the worn footpath along the south edges of the pitches (the gap between
           two pitches leads north into the car park), a short path from the loop
           road to the door of the small house, and a doorstep path at the long house.
  place()  benches facing the pitches along that footpath, bins at the corners of
           the car park and by the doors, a drinking fountain by the school wall,
           a picnic table and a bike rack by the houses, one recycling bell.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

WALK_DZ = 0.10          # paths ride 4 cm over the grass (0.06)
PITCH_WALK_W = 1.8
LINK_W = 1.6
DOOR_W = 1.4

PAVE = "#b3afa7"
GRAVEL = "#c9c5bd"

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}
_BLOCK = ("building", "carriageway", "tram_bed", "water")
_NO_stand = _BLOCK + ("pitch",)


def _parts(g):
    if g is None or g.is_empty:
        return
    if g.geom_type == "Polygon":
        yield g
    else:
        for q in getattr(g, "geoms", []):
            yield from _parts(q)


def _drape(m, g, mat, dz, color, step):
    for q in _parts(g):
        if q.area < 0.8:
            continue
        m.drape(mat, q, dz, step, color)


def _lane_union(cell):
    near = sbox(*cell_box(cell).bounds).buffer(60)
    gs = []
    for r in RO.drivable():
        if r.get("tunnel") or r.get("bridge"):
            continue
        ln = RO.line(r)
        if ln.intersects(near):
            gs.append(ln.buffer(r["width"] / 2 + 0.25, cap_style=2))
    return unary_union(gs) if gs else Point(1e9, 1e9)


def build(cell, m, lod):
    step = 8 if lod == 0 else 16
    bx = cell_box(cell).bounds
    keep = sbox(bx[0] - 1.5, bx[1] - 1.5, bx[2] + 1.5, bx[3] + 1.5)
    sf = surfaces(cell)
    clip = _lane_union(cell)
    for k in ("building", "water", "pitch", "playground"):
        g = sf.get(k)
        if g is not None:
            clip = unary_union([clip, g.buffer(0.25)])
    soft = [g for k in ("pavement", "path_paved", "cycleway", "steps") if (g := sf.get(k)) is not None]
    if soft:
        clip = unary_union([clip, unary_union(soft).buffer(0.15)])

    # the footpath along the south edges of the four pitches (west end meets c-4_12)
    pitch_walk = LineString([(-2400, 874), (-2378, 879), (-2352, 883), (-2305, 885), (-2272, 892)])
    # the gap between pitches 3 and 4 leads north into the car park
    link = LineString([(-2310, 886), (-2311, 918), (-2313, 929)])
    # loop road -> door of the small house at the north edge of the car park
    door = LineString([(-2280, 957), (-2284, 960), (-2288, 962)])
    # doorstep path at the long house on the east edge
    step_path = LineString([(-2236, 943), (-2243, 943), (-2250, 942)])

    r = rng(cell, "cellpaths")
    for pts, w, mat, col in ((pitch_walk, PITCH_WALK_W, "paving", PAVE),
                             (link, LINK_W, "gravel", GRAVEL),
                             (door, DOOR_W, "paving", PAVE),
                             (step_path, 1.2, "gravel", GRAVEL)):
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
        _drape(m, g.intersection(keep).difference(clip), mat, WALK_DZ, col, step)
    # a few worn darker slabs along the pitch path, like every real schoolyard
    if lod == 0:
        line = LineString([(-2390, 876), (-2352, 883), (-2305, 885)])
        for s in range(4, int(line.length) - 2, 6):
            p = line.interpolate(s)
            q = sbox(p.x - 0.9, p.y - 0.5, p.x + 0.9, p.y + 0.5)
            patch = q.intersection(keep).difference(unary_union(
                [g for k in ("building", "carriageway", "water", "pitch") if (g := sf.get(k)) is not None]))
            if not patch.is_empty and patch.area > 0.5:
                m.polygon("paving_slab", list(patch.exterior.coords)[:-1],
                          lambda xs, ys: ground(xs, ys) + WALK_DZ + 0.02,
                          color=r.choice(("#9b978f", "#918d85", "#a29e96")))


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt):
            return k
    return None


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "furn")
    out = []

    def put(name, x, y, rot, scale=1.0, allow=None):
        c = _cls(sf, x, y)
        bad = _NO_stand if allow is None else allow
        if c in bad or c is None or RO.in_lane(x, y, 0.35):
            return
        out.append((name, x, y, float(ground(x, y)) + _DZ.get(c, 0.0), rot, scale))

    # ---- benches facing the pitches, 1.7 m south of the pitch footpath
    for x, y in ((-2388, 876.4), (-2362, 880.4), (-2336, 882.4), (-2310, 883.4), (-2284, 887.4)):
        put("furniture/bench" if r.random() < 0.6 else "furniture/bench_iron",
            x, y - 1.7, 90.0 + r.uniform(-8, 8))

    # ---- bins: car-park corners, the pitch-path link, the two doors
    for x, y in ((-2360, 925), (-2276, 938), (-2314, 917), (-2286, 957), (-2244, 944)):
        put("furniture/bin_steel" if r.random() < 0.6 else "furniture/bin_stone", x, y, r.uniform(0, 360))

    # ---- drinking fountain by the school wall, facing the path
    put("furniture/drinking_fountain", -2354.5, 881.0, 90.0)

    # ---- picnic table west of the small house, bike rack at the long house
    put("furniture/picnic_table", -2298.5, 966.5, r.uniform(0, 180))
    put("furniture/bike_rack", -2238.5, 947.0, 90.0)

    # ---- recycling bell at the north-west fence corner of the car park
    put("furniture/bell_blue", -2359.0, 957.0, 45.0, allow=("building", "carriageway", "water"))

    return out