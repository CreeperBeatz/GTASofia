"""c24_28 - the courtyard between бл. 32 (8 storeys) and the low бл. 31 block,
with the four mapped playground points along the west side, the paved path,
the parking by бл. 32 and the little wood in the south-east corner.
Hand-made details: concrete slabs at the seven mapped stair doors, worn dirt
spurs from the doors to the path, sand pads under the playground equipment.

Standalone: no imports from other gen/cells or gen/landmarks files.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces

# ---- colours (muted, sun-faded) --------------------------------------------------
CONC = "#a5a094"          # entrance slabs
PATH = "#ece5d4"          # worn dirt over grass (light tint)
SAND = "#efe6cf"          # playground sand (light tint)

_S = {}


def _site(cell):
    """lane buffers (as the checker builds them) and building footprints, once per cell"""
    s = _S.get(cell)
    if s is None:
        from ks import roads as RO
        from shapely.geometry import box as sbox
        bx = D.cells[cell]["bounds"]
        near = sbox(*bx).buffer(30)
        ls = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
              for r in RO.drivable() if not r.get("tunnel") and not r.get("bridge") and RO.line(r).intersects(near)]
        lane = shapely.union_all(ls) if ls else shapely.Point(1e9, 1e9)
        bs = [b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
        blds = shapely.union_all(bs) if bs else shapely.Point(1e9, 1e9)
        s = _S[cell] = (lane, blds)
    return s


def _clear(cell, x, y, pad=1.2):
    """True when (x, y) stands pad metres clear of traffic lanes and buildings."""
    lane, blds = _site(cell)
    p = Point(x, y)
    if blds.contains(p):
        return False
    return shapely.distance(lane, p) >= pad


def _doors(bid):
    """[(x, y, nx, ny, rot_deg)] of every mapped door, with the outward normal."""
    b = D.by_id[bid]
    ring = b["ring"]
    ed = {e["i"]: e for e in b.get("edges", [])}
    out = []
    for e in b.get("entrances") or []:
        i = e["edge"] % len(ring)
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q)
        if L < .1:
            continue
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        t = min(max(e.get("at", L / 2), .3), L - .3)
        n = ed.get(i, {}).get("normal") or (dy, -dx)
        out.append((p[0] + dx * t, p[1] + dy * t, n[0], n[1], math.degrees(math.atan2(dy, dx))))
    return out


def _slab(m, x, y, rot, w=2.4, d=1.5):
    m.box("concrete", (x, y, ground(x, y) + .03), (w, d, .14), rot, CONC)


def _path(m, pts, w=1.5, dz=.12, color=PATH):
    m.ribbon("soil", pts, w, lambda xs, ys: ground(xs, ys) + dz, color)


def _pad(m, x, y, r=2.2, dz=.08):
    """oval sand pad draped on the terrain"""
    ring = [(x + r * math.cos(a), y + r * .85 * math.sin(a)) for a in
            [i * math.pi / 6 for i in range(12)]]
    m.drape("sand", shapely.geometry.Polygon(ring), dz, step=1.0, color=SAND)


# ===============================================================================
def build(cell, m, lod):
    if lod >= 2:
        return

    # ---- concrete slabs at the stair doors of the two apartment blocks
    for bid in ("w1254905654", "w1176297541"):
        for (dx, dy, nx, ny, rot) in _doors(bid):
            fx, fy = dx + nx * .95, dy + ny * .95
            if _clear(cell, fx, fy, .2):
                _slab(m, fx, fy, rot)

    # ---- worn dirt spurs: block-32 doors to the path and the playground chain,
    #      the stair by the path up to бл. 31's yard
    for pts in ((( 3020.0, 4029.0), (3010.0, 4031.0), (3004.5, 4034.0)),
                ((3027.5, 4049.0), (3021.0, 4052.0), (3014.5, 4051.0)),
                ((3018.0, 4082.0), (3023.0, 4089.0), (3028.0, 4094.0))):
        _path(m, pts)

    # ---- sand pads under the four mapped playground points (west of бл. 32)
    for (x, y, rr) in ((3002.0, 4025.5, 1.8), (3005.4, 4034.8, 2.2),
                       (3013.0, 4049.9, 2.2), (3018.1, 4060.1, 2.4)):
        if _clear(cell, x, y, .5):
            _pad(m, x, y, r=rr)


# ===============================================================================
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}


def _z(cell, sf, x, y):
    p = Point(x, y)
    for k in ("pavement", "path_paved", "path_unpaved", "steps", "playground", "wood", "grass"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, p):
            return float(ground(x, y)) + _DZ[k]
    return float(ground(x, y)) + .06


def place(cell):
    """playground set at the four mapped points, benches and bins in the courtyard,
    containers by the industrial shed, a picnic table in the wood"""
    sf = surfaces(cell)
    lane, blds = _site(cell)

    def ok(x, y):
        p = Point(x, y)
        return not blds.contains(p) and shapely.distance(lane, p) >= .35

    def put(name, x, y, rot, sc=1.0):
        if ok(x, y):
            yield name, x, y, _z(cell, sf, x, y), rot, sc

    r = rng(cell, "place")

    # ---- the mapped playground chain along бл. 32's west wall
    yield from put("furniture/spring_rider", 3002.0, 4025.5, 90)
    yield from put("furniture/swing", 3005.4, 4034.8, 92 + r.uniform(-6, 6))
    yield from put("furniture/slide", 3013.0, 4049.9, 208 + r.uniform(-6, 6))
    yield from put("furniture/climbing_frame", 3018.1, 4060.1, 152 + r.uniform(-6, 6))

    # ---- benches: two on the paved path facing бл. 32, one under the tree
    yield from put("furniture/bench", 3030.5, 4058.5, 198 + r.uniform(-5, 5))
    yield from put("furniture/bench", 3019.5, 4084.5, 158 + r.uniform(-5, 5))
    yield from put("furniture/bench", 3046.5, 4068.5, 252 + r.uniform(-6, 6))

    # ---- bins by the path and the playground, bike racks at the stair doors
    yield from put("furniture/bin_steel", 3024.5, 4031.5, r.uniform(0, 360))
    yield from put("furniture/bin_steel", 3028.0, 4056.0, r.uniform(0, 360))
    yield from put("furniture/bike_rack", 3021.5, 4030.0, 4)
    yield from put("furniture/bike_rack", 3027.5, 4054.0, 94)

    # ---- waste containers by the industrial shed in the south
    yield from put("furniture/container", 3093.0, 4019.0, 24 + r.uniform(-5, 5))
    yield from put("furniture/container_green", 3095.4, 4020.9, 24 + r.uniform(-5, 5))
    yield from put("furniture/trashbag", 3091.6, 4017.6, r.uniform(0, 360), r.uniform(.85, 1.1))

    # ---- picnic table in the little wood (south-east corner)
    yield from put("furniture/picnic_table", 3160.0, 4009.5, 28 + r.uniform(-8, 8))