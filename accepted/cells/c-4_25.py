"""Lyulin 7, cell c-4_25: the low end of the district — pool/sports ground, big
parkings and a few single-storey houses in the wood. What the generic modules
leave empty: a concrete apron and worn drive at the car-repair garage, a small
fenced garden with a clothes line beside one house, a pad at the north house
and benches/picnic tables by the pool and the trees.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

HOUSE764 = "w764337233"          # fenced-garden house
GARAGE = "w764337234"            # D&D Auto Service, poi edge 5 at 13.79
NORTH_HOUSE = "m1745123598"      # house by the pool
DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "yard": .06,
      "wood": .06, "parking": 0.0, "playground": .06, "pitch": .06, "flowerbed": .06}


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _free(sf, x, y, lane=0.8):
    if R.in_lane(x, y, lane):
        return False
    return _cls(sf, x, y) != "building"


def _dz(sf, x, y, extra=.04):
    """Drape height: the mapped surface meshes sit up to 13 cm over the terrain,
    so a pad has to stand just above its own surface class or it disappears."""
    return DZ.get(_cls(sf, x, y), .06) + extra


def _poi_door(b, edge_i, at):
    """(x, y, tx, ty, nx, ny) at a mapped poi on one edge of a building."""
    ring = b["ring"]
    e = b["edges"][edge_i]
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    L = math.dist(p, q)
    if L < 1.0:
        return None
    tx, ty = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    a = min(max(at, 0.8), L - 0.8)
    nx, ny = e["normal"]
    return (p[0] + tx * a, p[1] + ty * a, tx, ty, nx, ny)


def _fence(m, sf, pts, gate=(), h=1.05):
    """Wooden posts + two wire rails along a polyline; skip segments touching
    lanes or buildings. gate: list of (x, y) where a gap is left."""
    posts = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        L = math.dist((x1, y1), (x2, y2))
        n = max(1, int(L / 2.2))
        for i in range(n + 1):
            t = i / n
            x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
            if posts and math.dist(posts[-1], (x, y)) < .05:
                continue                      # shared corner between two runs
            if any(math.dist((x, y), g) < 1.3 for g in gate):
                continue
            if not _free(sf, x, y, 1.0):
                continue
            posts.append((x, y))
            z = float(ground(x, y))
            m.tube("wood", [(x, y, z - .1), (x, y, z + h)], .05, 5, "#8a6f4d")
    for dz in (.55, .92):
        # rails only between consecutive kept posts of the same run
        run = []
        for (x, y) in posts:
            if run and math.dist(run[-1], (x, y)) > 2.6:
                _rail(m, run, dz)
                run = []
            run.append((x, y))
        _rail(m, run, dz)


def _rail(m, run, dz):
    if len(run) < 2:
        return
    pts = [(x, y, float(ground(x, y)) + dz) for x, y in run]
    m.tube("metal_dark", pts, .012, 4, "#4a4c50")


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    # ---- garage apron + worn drive to the road (D&D Auto)
    b = D.by_id.get(GARAGE)
    if b:
        d = _poi_door(b, 5, 13.79)
        if d:
            dx, dy, tx, ty, nx, ny = d
            a = (dx - tx * 3.0 + nx * .05, dy - ty * 3.0 + ny * .05)
            bb = (dx + tx * 3.0 + nx * .05, dy + ty * 3.0 + ny * .05)
            cc = (dx + tx * 3.0 + nx * 3.6, dy + ty * 3.0 + ny * 3.6)
            dd = (dx - tx * 3.0 + nx * 3.6, dy - ty * 3.0 + ny * 3.6)
            m.drape("paving", Polygon([a, bb, cc, dd]), _dz(sf, dx + nx * 1.8, dy + ny * 1.8, .05), step=2)
            # worn stub from the apron out to the carriageway (~8 m away)
            for off in (3.4, 5.2, 7.0, 8.6):
                ex, ey = dx + nx * off, dy + ny * off
                if _cls(sf, ex, ey) in ("carriageway", "pavement", "path_paved", "water", None):
                    break
                if not _free(sf, ex, ey, .6):
                    continue
                g = Polygon([(dx - tx * 1.0 + nx * off, dy - ty * 1.0 + ny * off),
                             (dx + tx * 1.0 + nx * off, dy + ty * 1.0 + ny * off),
                             (dx + tx * 1.0 + nx * (off + 1.9), dy + ty * 1.0 + ny * (off + 1.9)),
                             (dx - tx * 1.0 + nx * (off + 1.9), dy - ty * 1.0 + ny * (off + 1.9))])
                m.drape("soil", g, _dz(sf, ex, ey), step=2)
    # ---- fenced garden + clothes line beside house 764
    b = D.by_id.get(HOUSE764)
    if b:
        x0, y0, x1, y1 = -2479.5, 3519.0, -2473.5, 3529.0
        corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        if all(_free(sf, x, y, 1.0) for x, y in corners):
            _fence(m, sf, corners, gate=[(x0, 3524.0)])
            # clothes line inside the garden
            p1, p2 = (x0 + 1.0, y0 + 2.0), (x1 - 1.0, y1 - 2.0)
            if _free(sf, *p1, 1.0) and _free(sf, *p2, 1.0):
                z1, z2 = ground(*p1), ground(*p2)
                m.tube("metal_dark", [(p1[0], p1[1], z1 - .1), (p1[0], p1[1], z1 + 2.0)], .045, 6, "#3c3e42")
                m.tube("metal_dark", [(p2[0], p2[1], z2 - .1), (p2[0], p2[1], z2 + 2.0)], .045, 6, "#3c3e42")
                m.tube("metal_dark", [(p1[0], p1[1], z1 + 1.85), (p2[0], p2[1], z2 + 1.73)], .012, 4, "#4a4c50")
    # ---- pad and short worn stub at the north house by the pool
    b = D.by_id.get(NORTH_HOUSE)
    if b:
        # south wall of the house: find the ring edge closest to -y
        ring = b["ring"]
        best = min(range(len(ring)), key=lambda i: (ring[i][1] + ring[(i + 1) % len(ring)][1]) / 2)
        p, q = ring[best], ring[(best + 1) % len(ring)]
        if abs(p[0] - q[0]) > abs(p[1] - q[1]):     # wall runs east-west, south side
            cx, cy = (p[0] + q[0]) / 2, min(p[1], q[1])
            nx, ny = 0.0, -1.0
            tx, ty = 1.0, 0.0
            a = (cx - 2.6, cy + .05)
            bb = (cx + 2.6, cy + .05)
            cc = (cx + 2.6, cy - 3.2)
            dd = (cx - 2.6, cy - 3.2)
            if all(_free(sf, x, y, .8) and _cls(sf, x, y) not in ("carriageway", "water", "building")
                   for x, y in (a, bb, cc, dd)):
                m.drape("paving", Polygon([a, bb, cc, dd]), _dz(sf, cx, cy - 1.6, .05), step=2)
                ex, ey = cx, cy - 8.0
                if _free(sf, ex, ey, .8) and _cls(sf, ex, ey) in ("yard", "grass", "bare", "path_unpaved", "parking"):
                    g = Polygon([(cx - .9, cy - 3.0), (cx + .9, cy - 3.0),
                                 (cx + .9, ey), (cx - .9, ey)])
                    m.drape("soil", g, _dz(sf, cx, cy - 5.5), step=2)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "c425")

    def ok(x, y, classes, lane=.6):
        return _free(sf, x, y, lane) and _cls(sf, x, y) in classes

    def put(name, x, y, rot, scale=1.0):
        cls = _cls(sf, x, y)
        z = float(ground(x, y)) + DZ.get(cls, .06)
        yield name, x, y, z, rot, scale

    # ---- benches and picnic tables on the pool shore (east edge of the water)
    for x, y, rot in ((-2556.0, 3578.0, 180.0), (-2555.2, 3573.5, 160.0)):
        if ok(x, y, ("yard", "grass", "wood", "path_paved", "pavement")):
            yield from put("furniture/bench", x, y, rot)
    if ok(-2556.8, 3583.0, ("yard", "grass", "wood")):
        yield from put("furniture/picnic_table", -2556.8, 3583.0, 20.0)
    # ---- benches in the wood / by the trees along the paths
    for x, y, rot in ((-2433.0, 3497.5, 90.0), (-2551.0, 3489.0, 0.0), (-2408.0, 3531.0, 270.0)):
        if ok(x, y, ("wood", "grass", "yard", "path_paved", "pavement")):
            yield from put(r.choice(["furniture/bench", "furniture/bench_flat"]), x, y, rot)
    # ---- bike rack by the garage door
    b = D.by_id.get(GARAGE)
    if b:
        d = _poi_door(b, 5, 13.79)
        if d:
            dx, dy, tx, ty, nx, ny = d
            x, y = dx + nx * 2.2 + tx * 2.4, dy + ny * 2.2 + ty * 2.4
            if ok(x, y, ("yard", "grass", "pavement", "path_paved"), .5):
                yield from put("furniture/bike_rack", x, y, math.degrees(math.atan2(ty, tx)))