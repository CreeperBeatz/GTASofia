"""c58_12 - the west end of Maria Atanasova: leftover village houses and gardens,
the airport service buildings to the east (curved office band, carport yard, DHL depot),
a row of small shops on the south side of the road.
Details here: worn dirt footways through the village, gravel and concrete yards at the
sheds and carport. No light poles exist in the data, so the place() adds steel lamps
along the road."""
import math
import numpy as np
import shapely
from ks import Mesh, Wall, ground, rng, surfaces, cell_box, D
from ks import roads as RO


def _clip(g, clip):
    g = g.intersection(clip)
    return g if not g.is_empty else None


def _houses_near(clip):
    bx = clip.buffer(25)
    return shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(bx)])


def build(cell, m, lod):
    clip = cell_box(cell)
    hs = _houses_near(clip)
    roads = shapely.union_all([RO.line(r).buffer(r["width"] / 2 + .3, cap_style=2)
                               for r in RO.drivable() if RO.line(r).intersects(clip.buffer(30))])
    r = rng(cell, "wear")
    step = 4 if lod == 0 else 8

    # ---- worn dirt footways of the old village (west of the office band)
    for pts, wd in (
        ([(9817, 824), (9812, 840), (9812, 858), (9810, 868), (9816, 876), (9830, 884), (9848, 890), (9864, 894), (9876, 894)], 1.2),
        ([(9820, 824), (9836, 826), (9849, 830), (9858, 828)], 1.0),
        ([(9849, 836), (9852, 848), (9858, 860), (9866, 872)], 1.0),
        ([(9846, 966), (9852, 958), (9858, 950), (9860, 942)], 1.0),
    ):
        g = _clip(shapely.LineString(pts).buffer(wd + r.uniform(-.15, .25)), clip)
        if g is not None:
            m.drape("gravel", g.difference(hs), .09, step, color="#c8bfae")

    # ---- gravel yard in front of the small sheds by the service roads
    for box_, wd in ((shapely.box(9962, 826, 9984, 842), 8), (shapely.box(9968, 897, 9990, 912), 7)):
        g = _clip(box_, clip)
        if g is not None:
            m.drape("gravel", g.difference(hs).difference(roads), .05, step)

    # ---- concrete apron around the carport / loading yard (9871..9911, 790..853)
    g = _clip(shapely.box(9866, 786, 9916, 858), clip)
    if g is not None:
        m.drape("paving_slab", g.difference(hs).difference(roads), .06, step)

    # ---- a concrete strip along the shop row's back (south), where pallets stand
    g = _clip(shapely.box(9912, 850, 9962, 856), clip)
    if g is not None:
        m.drape("concrete", g.difference(hs).difference(roads), .06, step)


def _lamp_spots(cell, want=13, step=34.0):
    """Street lamps by the roadside - the data has no light poles here at all."""
    sf = surfaces(cell)
    okc = ("pavement", "path_paved", "cycleway", "grass", "yard", "path_unpaved", "parking", "bare")

    def clsat(x, y):
        p = shapely.Point(x, y)
        for k in okc:
            g = sf.get(k)
            if g is not None and shapely.contains(g, p):
                return k
        return None

    clip = cell_box(cell)
    hs = _houses_near(clip)
    out, seen = [], []
    # lit roads first (Maria Atanasova), then the wide ones
    rs = sorted(D.in_cell("roads", cell), key=lambda r: (not (r.get("tags") or {}).get("lit"), -(r["width"] or 0)))
    for r in rs:
        if r["kind"] not in ("unclassified", "primary", "residential", "service") or r.get("bridge") or r.get("tunnel"):
            continue
        if r["width"] < 4:
            continue
        ln = RO.line(r)
        L = ln.length
        per = 0
        for s in np.arange(step * .6, L - step * .35, step):
            if per >= 4: break
            p = ln.interpolate(float(s))
            a, b = ln.interpolate(max(0., s - .5)), ln.interpolate(min(L, s + .5))
            n = np.array([-(b.y - a.y), b.x - a.x])
            n = n / (np.linalg.norm(n) or 1)
            for side in (1, -1):
                q = shapely.Point(p.x + n[0] * side * (r["width"] / 2 + 1.7), p.y + n[1] * side * (r["width"] / 2 + 1.7))
                if RO.in_lane(q.x, q.y, .3) or shapely.contains(hs, q):
                    continue
                k = clsat(q.x, q.y)
                if k is None or any(q.distance(o) < 14 for o in seen):
                    continue
                seen.append(q)
                per += 1
                out.append((q.x, q.y, .13 if k in ("pavement", "path_paved", "cycleway") else .06,
                            math.degrees(math.atan2(p.y - q.y, p.x - q.x))))
                if len(out) >= want:
                    return out
    return out


def place(cell):
    for x, y, dz, rot in _lamp_spots(cell):
        yield "lights/lamp_steel", round(x, 2), round(y, 2), round(ground(x, y) + dz, 2), round(rot, 1), 1.0
    # waste containers by the DHL depot, along its west wall
    for x, y, rot in ((9914, 962, 8), (9913, 966, 8), (9916, 958, 200)):
        if not RO.in_lane(x, y, .3):
            yield "furniture/container", x, y, round(ground(x, y) + .06, 2), rot, 1.0
    # a bin and a bike rack where the shop row meets the footway
    yield "furniture/bin_steel", 9936, 920, round(ground(9936, 920) + .13, 2), 40, 1.0
    yield "furniture/bike_rack", 9950, 920, round(ground(9950, 920) + .13, 2), 92, 1.0