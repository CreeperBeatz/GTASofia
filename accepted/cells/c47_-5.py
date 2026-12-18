"""c47_-5: the west edge of Mladost 1 — the НИМХ institute grounds, the four-storey
office, the two-storey brick shops and the footbridge over the carriageway.

Courtyard life the generic modules leave empty: worn dirt desire lines out of the
fence gate and down from the footbridge stairs, bins at both ХМС bus stops (the
sheltered stops get no bin from the furniture module), bike racks at the gates and
benches / a picnic table under the footbridge.
"""
import math
import shapely
from shapely.geometry import Point, box
from ks import D, ground, rng, surfaces
from ks import roads as RO

# classes a desire line never runs over (soil stays on dirt / grass)
STOP = ("carriageway", "pavement", "building", "parking", "steps",
        "path_paved", "path_unpaved", "water")
# classes a bench / bin / rack must stay off
BLOCK = ("carriageway", "building", "steps", "water", "parking")

# where people actually walk: (x, y, candidate headings deg, first that walks wins)
WALKS = ((7677.78, -2453.04, (5.0, 25.0, -15.0)),      # the gate in the НИМХ fence, out over the grass
         (7622.0, -2533.0, (255.0, 235.0, 215.0)))     # bottom of the footbridge stairs, over the yard


def _sf(cell):
    return surfaces(cell)


def _blocked(sf, x, y, pad=0.0, keys=BLOCK):
    p = Point(x, y)
    if pad > 0:
        p = p.buffer(pad, quad_segs=8)
        return any(sf.get(k) is not None and sf[k].intersects(p) for k in keys)
    return any(sf.get(k) is not None and sf[k].covers(p) for k in keys)


def _lanes(cell):
    """the traffic-lane polygons the checker measures against"""
    bx = box(*D.cells[cell]["bounds"]).buffer(30)
    gl = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
          for r in RO.drivable()
          if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(bx)]
    return shapely.union_all(gl) if gl else shapely.Point(1e7, 1e7)


def _in_lane(L, x, y, pad=0.0):
    p = Point(x, y)
    if pad > 0:
        p = p.buffer(pad, quad_segs=8)
        return L.intersects(p)
    return L.contains(p)


_DZ = (("pavement", .13), ("path_paved", .13), ("steps", .13), ("path_unpaved", .02),
       ("grass", .06), ("yard", .06), ("wood", .06), ("playground", .06))


def _dz(sf, x, y):
    for k, dz in _DZ:
        g = sf.get(k)
        if g is not None and g.covers(Point(x, y)):
            return dz
    return 0.06


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])

    # ---- worn desire lines: dirt ribbons out of the gates and down the stairs
    for i, (x0, y0, angs) in enumerate(WALKS):
        r = rng(x0, y0, "paths")
        for ang0 in angs:
            a = math.radians(ang0 + r.uniform(-12, 12))
            x, y = x0, y0
            pts = [(x + 0.6 * math.cos(a), y + 0.6 * math.sin(a))]
            ok = True
            for k in range(10):
                x += 1.3 * math.cos(a)
                y += 1.3 * math.sin(a)
                a += math.radians(r.uniform(-16, 16))
                if not (B.bounds[0] + 1 <= x <= B.bounds[2] - 1 and B.bounds[1] + 1 <= y <= B.bounds[3] - 1):
                    ok = False
                    break
                if _blocked(sf, x, y, 0.35, STOP):
                    break
                pts.append((x, y))
            if ok and len(pts) > 3:
                m.ribbon("soil", pts, 0.9 + r.uniform(-0.1, 0.25),
                         lambda xs, ys: ground(xs, ys) + 0.10, color="#a89877")
                break


def place(cell):
    sf = _sf(cell)
    L = _lanes(cell)

    def z(x, y):
        return float(ground(x, y)) + _dz(sf, x, y)

    def ok(x, y):
        return not _blocked(sf, x, y, 0.25) and not _in_lane(L, x, y, 0.2)

    # ---- bins at both ХМС stops (sheltered stops get no bin from the module)
    for (x, y) in ((7688.6, -2428.5),        # stop 2319, a step towards the road
                   (7622.0, -2465.4)):       # stop 2318
        if ok(x, y):
            yield "furniture/bin_steel", x, y, z(x, y), 0, 1.0
    # a bench by the second stop, facing the road
    x, y = 7621.5, -2461.8
    if ok(x, y):
        yield "furniture/bench", x, y, z(x, y), 56.0, 1.0

    # ---- bike racks at the two gates of the fence
    for (x, y, rot) in ((7678.0, -2514.5, 90.0),    # wicket gate, on the grass
                        (7679.5, -2453.0, 0.0)):    # main gate, on the grass
        if ok(x, y):
            yield "furniture/bike_rack", x, y, z(x, y), rot, 1.0

    # ---- seats under and beside the footbridge stairs
    for (x, y, name, rot) in ((7619.0, -2528.0, "bench", -59.0),      # facing the stairs
                              (7626.0, -2530.0, "bench", -143.0),
                              (7624.5, -2527.0, "picnic_table", 30.0),
                              (7623.5, -2529.5, "bin_steel", 0.0)):
        if ok(x, y):
            yield "furniture/" + name, x, y, z(x, y), rot, 1.0