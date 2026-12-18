"""c12_36 - the Надежда panel estate (блокове 150/153/154/155, 1987-88).

The generic modules paint the lawns, paths and the playground already; what is
missing is the everyday furniture of a Bulgarian panel yard: benches around the
playground, bins, the paired waste containers by the stairwell doors of блокове
153 and 155, and a bench at the stops. Only place(); no geometry (lod 1 reads
fine, and everything worth building here comes from props)."""
import math
from shapely.geometry import Point
from ks import D, ground, surfaces
from ks import roads as RO

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "parking": .0, "yard": .06, "bare": .02}


def _cls(cell):
    sf = surfaces(cell)

    def f(x, y):
        pt = Point(x, y)
        for k, g in sf.items():
            if g is not None and g.covers(pt):
                return k
        return None
    return f


def build(cell, m, lod):
    """Nothing to build here: paths, playground and lawns come from the ground
    modules and everything else is props (see place())."""


def place(cell):
    cls = _cls(cell)

    def put(name, x, y, rot, scale=1.0):
        c = cls(x, y)
        if c in ("building", "carriageway", "cut", "water", "tram_bed") or RO.in_lane(x, y):
            return
        yield name, x, y, ground(x, y) + _DZ.get(c, .02), rot, scale

    # ---- playground in the middle of the yard (the sand circle by бл. 153)
    pcx, pcy = 675.5, 5771.5
    for ang in (35, 145, 215, 325):
        x = pcx + 13.5 * math.cos(math.radians(ang))
        y = pcy + 13.5 * math.sin(math.radians(ang))
        rot = math.degrees(math.atan2(pcy - y, pcx - x))     # face the middle
        yield from put("furniture/bench_iron", x, y, rot)
    yield from put("furniture/bin_steel", pcx + 10, pcy + 8, 0)

    # ---- waste containers by the stairwell doors
    # бл. 153 (w146611320): entrances on the south-west face, 40 m along it
    def facade_point(rid, edge_i, at, off):
        b = D.by_id[rid]
        e = b.edges[edge_i]
        R = b.ring
        p, q = R[e["i"]], R[(e["i"] + 1) % len(R)]
        L = math.dist(p, q)
        t = at / L
        x = p[0] + (q[0] - p[0]) * t
        y = p[1] + (q[1] - p[1]) * t
        n = e["normal"]
        return x + n[0] * off, y + n[1] * off

    x, y = facade_point("w146611320", 3, 40.0, 6.5)
    yield from put("furniture/container", x, y, math.degrees(math.atan2(-.789, .615)))
    yield from put("furniture/container_green", x + 1.6, y - 2.0, math.degrees(math.atan2(-.789, .615)))
    x, y = facade_point("w146611326", 3, 55.0, 6.5)
    yield from put("furniture/container", x, y, math.degrees(math.atan2(-.776, .631)))
    yield from put("furniture/container_green", x + 1.6, y - 2.0, math.degrees(math.atan2(-.776, .631)))

    # ---- benches and a bin at the stops. The stops sit on different kerbs of
    # the one-way system, so probe both sides for the first spot that is really
    # pavement outside the lanes; the bench faces the road.
    for p in D.points.get("stop", []):
        if p.get("cell") != cell:
            continue
        rd = p.get("road_dir", 0.0)
        nx, ny = -math.sin(math.radians(rd)), math.cos(math.radians(rd))
        ax, ay = math.cos(math.radians(rd)), math.sin(math.radians(rd))
        spot = None
        for sgn in (1, -1):
            for off in (3.5, 4.5, 5.5):
                for along in (-2.5, 0.0, 2.5):
                    x = p["x"] + sgn * nx * off + ax * along
                    y = p["y"] + sgn * ny * off + ay * along
                    if cls(x, y) in ("pavement", "path_paved") and not RO.in_lane(x, y):
                        spot = (sgn, x, y)
                        break
                if spot: break
            if spot: break
        if not spot:
            continue
        sgn, x, y = spot
        yield from put("furniture/bench", x, y, rd - 90 if sgn > 0 else rd + 90)
        bx, by = x - sgn * nx * 1.4, y - sgn * ny * 1.4        # bin nearer the kerb
        yield from put("furniture/bin_steel", bx, by, 0)

    # ---- bike rack by the entrance of бл. 154 (pavement on the yard side)
    x, y = facade_point("w166923775", 5, 14.0, 7.0)
    yield from put("furniture/bike_rack", x, y, 30)