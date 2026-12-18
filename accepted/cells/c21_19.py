"""Cell c21_19 (Centre / Triaditsa): the old-town fabric around бул. Тодор Александров.

Hand-made details the ground and archetype modules cannot know about:
  - stone planters with soil on the paved plaza in front of the "Свети Йосиф"
    church (the mapped footway area w500634070), kept clear of the traffic lane;
  - extra street furniture the map has no records for: iron benches around the
    plaza, a bin, a bike rack, an electric cabinet by the metro vending cluster
    at Княз Борис I / Лавеле, and low shrubs edging the plaza.

Nothing here moves a mapped thing; every prop is checked against the traffic
lane before it is placed.
"""
import math
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, roads, surfaces

# ---------------------------------------------------------------- planters
_PLANTER_R_OUT = 1.10
_PLANTER_R_IN = 0.85
_PLANTER_H = 0.55          # above the pavement
_STONE = "#b7b2a4"
_STONE_D = "#a29d90"
_SOIL = "#5d4a38"


def _ring(cx, cy, r, n=14):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _plaza():
    """The church plaza polygon (paved footway), or None."""
    for a in D.areas:
        if a["cell"] == "c21_19" and a["kind"] == "area:highway=footway":
            return Polygon(a["ring"])
    return None


def _planter_spots():
    """Up to 4 spread-out points inside the plaza, off the lane, deterministic."""
    plaza = _plaza()
    if plaza is None:
        return []
    inner = plaza.buffer(-2.4)
    if inner.is_empty:
        return []
    x0, y0, x1, y1 = inner.bounds
    step = 1.7
    cand = []
    yy = y0 + step / 2
    while yy <= y1:
        xx = x0 + step / 2
        while xx <= x1:
            p = Point(xx, yy)
            if inner.contains(p) and not roads.in_lane(xx, yy, _PLANTER_R_OUT + 0.4):
                cand.append((xx, yy))
            xx += step
        yy += step
    r = rng("c21_19", "plaza-planters")
    r.shuffle(cand)
    out = []
    for p in cand:                                     # keep them apart
        if all(math.dist(p, q) > 6.5 for q in out):
            out.append(p)
        if len(out) == 4:
            break
    return out


def build(cell, m, lod):
    if lod > 1:
        return
    for i, (cx, cy) in enumerate(_planter_spots()):
        z = float(ground(cx, cy))
        z0 = z - 0.15                                   # sink into the pavement
        m.prism("stone", _ring(cx, cy, _PLANTER_R_OUT), z0, z + _PLANTER_H,
                holes=[_ring(cx, cy, _PLANTER_R_IN)], color=_STONE, top_color=_STONE_D)
        m.polygon("soil", _ring(cx, cy, _PLANTER_R_IN + 0.02), z=z + _PLANTER_H - 0.12, color=_SOIL)


# ---------------------------------------------------------------- props
_PAVE = ("pavement", "path_paved", "cycleway", "steps")


def _free(sf, x, y, rad=0.4):
    b = sf.get("building")
    if b is not None and b.buffer(0.25).contains(Point(x, y)):
        return False
    if roads.in_lane(x, y, rad):
        return False
    return True


def _z(sf, x, y):
    g = float(ground(x, y))
    p = Point(x, y)
    for k in _PAVE:
        s = sf.get(k)
        if s is not None and s.contains(p):
            return g + 0.13
    return g


def place(cell):
    sf = surfaces(cell)
    r = rng("c21_19", "cell-furniture")

    # iron benches on the church plaza, turned to face the church
    plaza = _plaza()
    if plaza is not None:
        for (bx, by, rot) in ((2553.5, 2341.0, 20.0), (2560.0, 2338.0, 65.0),
                              (2577.0, 2341.0, 110.0), (2585.0, 2352.0, 160.0)):
            if _free(sf, bx, by, 0.6):
                yield "furniture/bench_iron", bx, by, _z(sf, bx, by), rot + r.uniform(-6, 6), 1.0
        # a bin and a drinking fountain where people linger
        for (nx, ny, name, rot) in ((2556.0, 2339.5, "furniture/bin_steel", 0.0),
                                    (2581.0, 2344.0, "furniture/drinking_fountain", 90.0)):
            if _free(sf, nx, ny, 0.4):
                yield name, nx, ny, _z(sf, nx, ny), rot, 1.0
        # bike rack along the plaza edge near Княз Борис I
        for (kx, ky, rot) in ((2552.0, 2348.0, 90.0), (2553.6, 2348.0, 90.0)):
            if _free(sf, kx, ky, 0.8):
                yield "furniture/bike_rack", kx, ky, _z(sf, kx, ky), rot, 1.0
        # low shrubs edging the plaza on the north and east sides
        for i in range(7):
            sx = 2554.0 + i * 4.2
            sy = 2383.0
            if _free(sf, sx, sy, 0.8):
                yield "trees/shrub", sx, sy, _z(sf, sx, sy), r.uniform(0, 360), r.uniform(0.85, 1.1)
        for i in range(5):
            sx = 2588.5
            sy = 2344.0 + i * 4.5
            if _free(sf, sx, sy, 0.8):
                yield "trees/shrub", sx, sy, _z(sf, sx, sy), r.uniform(0, 360), r.uniform(0.85, 1.1)

    # electric cabinet beside the metro vending / ATM cluster (Княз Борис I 111)
    cx, cy = 2541.2, 2296.0
    if _free(sf, cx, cy, 0.5):
        yield "furniture/cabinet_s", cx, cy, _z(sf, cx, cy), 180.0 + r.uniform(-4, 4), 1.0

    # benches under the trees by the Лавеле parking, facing the parking
    for (bx, by, rot) in ((2452.0, 2332.0, 180.0), (2466.0, 2332.0, 180.0)):
        if _free(sf, bx, by, 0.6):
            yield "furniture/bench", bx, by, _z(sf, bx, by), rot + r.uniform(-5, 5), 1.0