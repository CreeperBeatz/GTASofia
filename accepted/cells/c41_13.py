"""c41_13: sports centre in the woods (Иван Щерев quarter). What the generic modules leave empty:
a paved walk from the big parking to the sports-hall door, worn desire lines through the wood
towards the houses and the gates, benches and bins where people actually stand."""
import math
import shapely
from shapely.geometry import Polygon, Point, LineString, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

BOX = None
S = {}
BIDS = None
LANE = None

OPEN = ("grass", "yard", "bare", "wood")          # walkable open ground here


def _setup(cell):
    global BOX, S, BIDS
    if BIDS != cell:
        BOX = cell_box(cell)
        S = surfaces(cell)
        BIDS = [b for b in D.in_cell("buildings", cell) if b.area < 8000]
    return S


def _cls(x, y):
    for k, g in S.items():
        if g.contains(Point(x, y)):
            return k
    return None


def _lane():
    """Union of the drivable carriageways (plus a hand-width), so paths stop at the kerb."""
    global LANE
    if LANE is None:
        near = BOX.buffer(30)
        LANE = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .1, cap_style=2)
                                  for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
                                 or [shapely.Point(1e9, 1e9)])
    return LANE


def _door(b):
    """World x, y of the front door (mapped entrance, else main edge midpoint)."""
    ring = b.ring
    ed = b.entrances or []
    if ed:
        e = ed[0]
        i = e["edge"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q) or 1.0
        a = max(0.0, min(L, e.get("at") or L / 2))
        return (p[0] + (q[0] - p[0]) * a / L, p[1] + (q[1] - p[1]) * a / L)
    me = b.main_edge()
    if me:
        i = me["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    cx, cy = b.centre
    return cx, cy


def _path(m, pts, w, mat, dz, step=2.0, clip=True):
    """Worn / paved strip through pts, kept inside the cell; clipped where it meets a lane."""
    g = LineString(pts).buffer(w, cap_style=2, join_style=2).intersection(BOX)
    if g.is_empty or g.area < 1:
        return
    a = pts[0]
    if R.in_lane(a[0], a[1], .2):
        return                      # do not start a trail in the carriageway
    if clip:
        g = g.difference(_lane())   # where a lane crosses, the trail simply stops at the kerb
    if g.is_empty or g.area < 1:
        return
    m.drape(mat, g, dz, step)


def _open(pts, margin=.4):
    """True if every point is open ground (no building, no lane) with margin."""
    for x, y in pts:
        if _cls(x, y) not in OPEN:
            return False
        if R.in_lane(x, y, margin):
            return False
    return True


def _dz(x, y):
    """Surface height under a placed object: pavement .13, grass/wood .06, bare .02."""
    c = _cls(x, y)
    if c in ("pavement", "path_paved", "steps"):
        return .13
    if c in ("grass", "yard", "wood"):
        return .06
    return .02


def _build(cell, m, lod):
    _setup(cell)
    if lod >= 2:
        return
    if lod != 0:
        return
    byid = {b.id: b for b in BIDS}

    # ---- paved walk: parking -> round the south-east corner -> sports-hall door
    # door = midpoint of the main (east) edge of w166203405, canopy + steps there
    sc = byid.get("w166203405")
    if sc is not None:
        dx, dy = _door(sc)
        # stand 2 m clear of the slanted east wall, come from the parking to the south
        route = [(6524, 1030), (6508, 1029), (6494, 1032), (6486, 1040),
                 (6486.5, 1052), (6489, 1064), (dx + 1.8, dy - 4), (dx + 1.6, dy - .6)]
        _path(m, route, .9, "paving_slab", .13, 2.0)
        # a short paved apron right up to the door itself
        _path(m, [(dx + 1.8, dy - .6), (dx + .4, dy)], .8, "paving_slab", .13, 2.0)

    # ---- worn desire lines through the wood (dirt, 9 cm above the grass)
    # from the walk into the wood towards the north-east houses
    _path(m, [(6510, 1044), (6524, 1062), (6536, 1082), (6542, 1100)], .5, "soil", .09, 2.0)
    # from the walk west along the sports-hall south wall (kids run this way)
    _path(m, [(6497, 1030), (6478, 1027), (6460, 1026)], .45, "soil", .09, 2.0)

    # ---- worn path from the north-east house down into the wood to the gate
    h = byid.get("w251612237")
    if h is not None:
        hx, hy = _door(h)
        _path(m, [(hx, hy), (hx - 2, hy - 8), (hx - 4, hy - 16), (6529, 1180)], .5, "soil", .09, 2.0)

    # ---- worn door-to-pavement cuts at the north-west apartments
    pav = S.get("pavement")
    if pav is not None:
        bpolys = [Polygon(b.ring) for b in BIDS]
        crosser = unary_union(bpolys)
        for b in BIDS:
            if (b.kind or "") not in ("apartments", "house", "yes"):
                continue
            r = rng(b.id, "path")
            if r.random() > .7:
                continue
            dx, dy = _door(b)
            near = nearest_points(Point(dx, dy), pav.boundary)[1]
            px, py = near.x, near.y
            if math.dist((dx, dy), (px, py)) > 26:
                continue
            mid = LineString([(dx, dy), (px, py)]).interpolate(.5)
            if crosser.contains(mid):
                continue
            _path(m, [(dx, dy), (px, py)], .5, "soil", .09, 2.0)


def place(cell):
    """Benches, bins, a bike rack and bollards around the sports-hall door and the walk."""
    S = _setup(cell)
    out = []
    r = rng("c41_13", "place")

    def add(name, x, y, rot=None):
        if not _open([(x, y)], .3):
            return
        z = float(ground(x, y)) + _dz(x, y)
        out.append((name, x, y, z, r.uniform(0, 360) if rot is None else rot, 1.0))

    # benches + bins + bike rack flanking the sports-hall door (door ~ (6489, 1078.5))
    add("furniture/bench_iron", 6492.0, 1071.0, 90)
    add("furniture/bench_iron", 6492.6, 1086.0, 90)
    add("furniture/bin_steel", 6491.4, 1081.5)
    add("furniture/bike_rack", 6491.8, 1074.5, 0)
    # bin where the walk leaves the parking
    add("furniture/bin_steel", 6517.0, 1029.5)
    # stone bollards: cars must not drive onto the walk / into the wood
    for k in range(4):
        add("furniture/bollard_stone", 6516 - k * 3.2, 1028.5 + k * 2.6)
    # a picnic table in a wood clearing reached by the desire line
    add("furniture/picnic_table", 6543.0, 1102.0, 30)
    # bins by the north-west pavement where the apartments meet it
    add("furniture/bin_steel", 6410.0, 1176.0)
    add("furniture/bin_steel", 6420.5, 1180.0)
    return iter(out)


def build(cell, m, lod):
    _build(cell, m, lod)