"""Cell c-4_12 - Ovcha Kupel 1, the 502/503/504 front row, the "Pule" school and the
old utility yard by the Popnikolov path.

Hand-made details on top of the data-driven ground and props modules:
  build()  worn entrance paths: a paving strip along each slab frontage joining the
           staircase doors, gravel spurs from every door out to the service road,
           and a path from the school corner to the road by the carports.
  place()  benches under the Popnikolov trees, waste-container groups at the ends of
           the slabs and by the substations, bins and bike racks at the doors,
           a bench + bin at the playground.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import nearest_points, unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

# ---- named sizes ------------------------------------------------------------------
WALK_DZ = 0.10          # worn paths ride 4 cm over the grass (0.06), never in a lane
FRONT_OFF = 4.2         # the frontage strip stands this far out from the wall
DOOR_OFF = 1.2          # spurs start this far out from the wall
SPUR_W = 1.5            # door-to-road path width
FRONT_W = 1.8           # frontage strip width
BENCH_TREES = 7         # benches under the Popnikolov tree row
CONT_GAP = 1.6          # spacing inside a container group

PAVE = "#b3afa7"        # worn slab tint
GRAVEL = "#c9c5bd"      # light tint over the natural gravel texture

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}
_BLOCK = ("building", "carriageway", "tram_bed", "water")
_NO_stand = _BLOCK + ("pitch", "playground")


# ---- small helpers ------------------------------------------------------------------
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


def _entrances(bid, off=DOOR_OFF):
    """(x, y, nx, ny) just outside every staircase door of a building"""
    b = D.by_id[bid]
    ring, out = b["ring"], []
    for e in b.get("entrances") or []:
        i = e["edge"]
        if i >= len(ring):
            continue
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q) or 1.0
        f = min(max(float(e.get("at") or L / 2) / L, 0.0), 1.0)
        x, y = p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f
        nx, ny = b["edges"][i]["normal"]
        out.append((x + nx * off, y + ny * off, nx, ny))
    return out


def _roadlines(cell):
    near = sbox(*cell_box(cell).bounds).buffer(80)
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in ("service", "residential", "unclassified", "pedestrian",
                         "living_street", "tertiary", "secondary", "footway", "path") \
                and len(r["pts"]) > 1:
            ln = LineString(r["pts"])
            if ln.intersects(near):
                out.append(ln)
    return out


def _lane_union(cell):
    """everything cars may drive on near this cell: paths must never touch it"""
    near = sbox(*cell_box(cell).bounds).buffer(60)
    gs = []
    for r in RO.drivable():
        if r.get("tunnel") or r.get("bridge"):
            continue
        ln = RO.line(r)
        if ln.intersects(near):
            gs.append(ln.buffer(r["width"] / 2 + 0.25, cap_style=2))
    return unary_union(gs) if gs else Point(1e9, 1e9)


# ---- build: worn paths ---------------------------------------------------------------
SLABS = ("w167325980", "w167325981", "w167325982")     # 502, 503, 504


def build(cell, m, lod):
    step = 8 if lod == 0 else 16
    bx = cell_box(cell).bounds
    keep = sbox(bx[0] - 1.5, bx[1] - 1.5, bx[2] + 1.5, bx[3] + 1.5)
    sf = surfaces(cell)
    clip = _lane_union(cell)
    for k in ("building", "water", "pitch", "playground", "parking"):
        g = sf.get(k)
        if g is not None:
            clip = unary_union([clip, g.buffer(0.2)])
    soft = [g for k in ("pavement", "path_paved", "cycleway", "steps") if (g := sf.get(k)) is not None]
    if soft:
        clip = unary_union([clip, unary_union(soft).buffer(0.15)])

    roads = _roadlines(cell)
    r = rng(cell, "cellpaths")

    for bid in SLABS:
        ents = _entrances(bid)
        if not ents:
            continue
        if len(ents) >= 2:                                # frontage strip through the doors
            pts = [(x + nx * (FRONT_OFF - DOOR_OFF), y + ny * (FRONT_OFF - DOOR_OFF)) for x, y, nx, ny in ents]
            strip = LineString(pts).buffer(FRONT_W / 2, cap_style=2, join_style=2)
            _drape(m, strip.intersection(keep).difference(clip), "paving", WALK_DZ, PAVE, step)
        for k, (x, y, nx, ny) in enumerate(ents):         # spur from each door to the road
            if not roads:
                break
            ln = min(roads, key=lambda l: l.distance(Point(x, y)))
            q = nearest_points(Point(x, y), ln)[1]
            d = math.dist((x, y), (q.x, q.y))
            if d < FRONT_OFF + 1 or d > 34:
                continue
            e = min(3.0, d * 0.35)
            mid = (x + nx * e, y + ny * e)
            spur = LineString([(x, y), mid, (q.x, q.y)]).buffer(SPUR_W / 2, cap_style=2, join_style=2)
            mat, col = ("paving", PAVE) if r.random() < 0.4 else ("gravel", GRAVEL)
            _drape(m, spur.intersection(keep).difference(clip), mat, WALK_DZ, col, step)

    # school corner -> the road by the carports (south-west of the school)
    school = LineString([(-2452, 806), (-2464, 804), (-2472, 804)]).buffer(0.8, cap_style=2)
    _drape(m, school.intersection(keep).difference(clip), "paving", WALK_DZ, PAVE, step)
    # along the school's north wall towards the pitches (the rest is cell c-3_12)
    north = LineString([(-2400, 874), (-2412, 872), (-2424, 876)]).buffer(0.9, cap_style=2)
    _drape(m, north.intersection(keep).difference(clip), "gravel", WALK_DZ, GRAVEL, step)


# ---- place: furniture ------------------------------------------------------------------
def _site(cell):
    return surfaces(cell)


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


def _ok(sf, x, y):
    c = _cls(sf, x, y)
    if c in _NO_stand or c is None:
        return False
    return not RO.in_lane(x, y, 0.35)


def _z(x, y, c):
    return float(ground(x, y)) + _DZ.get(c, 0.0)


def place(cell):
    sf = _site(cell)
    r = rng(cell, "furn")
    out = []

    def put(name, x, y, rot, scale=1.0, allow=None):
        c = _cls(sf, x, y)
        bad = _NO_stand if allow is None else allow
        if c in bad or c is None or RO.in_lane(x, y, 0.35):
            return
        out.append((name, x, y, _z(x, y, c), rot, scale))

    # ---- benches under the Popnikolov trees, facing the road
    trees = sorted([p for p in D.points.get("tree", []) if p["cell"] == cell and 790 < p["y"] < 890],
                   key=lambda p: p["x"])
    if trees:
        step = max(1, len(trees) // BENCH_TREES)
        roads = _roadlines(cell)
        for i in range(0, len(trees), step):
            p = trees[i]
            x, y = p["x"], p["y"]
            ln = min(roads, key=lambda l: l.distance(Point(x, y))) if roads else None
            if ln is None:
                continue
            q = nearest_points(Point(x, y), ln)[1]
            d = math.dist((x, y), (q.x, q.y))
            if d < 2.5 or d > 12:
                continue
            bx = x + (q.x - x) / d * 1.7
            by = y + (q.y - y) / d * 1.7
            rot = math.degrees(math.atan2(y - by, x - bx))    # back to the tree, face to the road
            put("furniture/bench" if r.random() < 0.6 else "furniture/bench_iron", bx, by, rot + r.uniform(-6, 6))

    # ---- container groups: at the slab ends and by the substations
    for (cx, cy), ang in (((-2552, 944.5), 197), ((-2504.5, 943), 160), ((-2494.5, 992), 90),
                          ((-2560, 990), 10), ((-2556, 812), 190)):
        n = 2 if r.random() < 0.7 else 3
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for i in range(n):
            x, y = cx + ca * CONT_GAP * i, cy + sa * CONT_GAP * i
            put("furniture/container_green" if r.random() < 0.25 else "furniture/container",
                x, y, ang + r.uniform(-5, 5), allow=("building", "carriageway", "water", "pitch", "playground"))
        if r.random() < 0.6:
            put("furniture/trashbag", cx + r.uniform(-1.5, 1.5), cy + r.uniform(-1, 1), r.uniform(0, 360),
                r.uniform(0.8, 1.15), allow=("building", "carriageway", "water"))

    # ---- bins and bike racks beside the doors of the three slabs
    for bid in SLABS:
        for k, (x, y, nx, ny) in enumerate(_entrances(bid, DOOR_OFF + 0.6)):
            tx, ty = -ny, nx                                   # along the facade
            put("furniture/bin_steel", x + tx * 1.6, y + ty * 1.6, r.uniform(0, 360),
                allow=("building", "carriageway", "water", "pitch", "playground"))
            if k == 0:
                put("furniture/bike_rack", x - tx * 3.2, y - ty * 3.2, math.degrees(math.atan2(ny, nx)) + 90,
                    allow=("building", "carriageway", "water", "pitch", "playground"))

    # ---- playground: one bench and a bin at the edge
    put("furniture/bench_iron", -2557.2, 847.5, 0.0)
    put("furniture/bin_steel", -2545.5, 852.0, 40.0, allow=("building", "carriageway", "water", "playground", "pitch"))

    # ---- a recycling bell by the 503 west end
    put("furniture/bell_green", -2594.5, 962.0, 200.0, allow=("building", "carriageway", "water"))

    return out