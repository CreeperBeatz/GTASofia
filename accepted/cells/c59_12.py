"""c59_12 - the north-south airport road crosses the last village houses; east of it a
group of service sheds and warehouses behind a fence, gardens and a small pond in the
middle. Details: worn footways between house, gardens and pond, gravel aprons at the
sheds, steel lamps along Maria Atanasova and the service road."""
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

    # ---- worn footways: house to the road, house across the gardens to the pond
    for pts, wd in (
        ([(10019, 886), (10018, 893), (10018, 899)], 1.1),
        ([(10018, 899), (10030, 903), (10044, 900), (10052, 890), (10056, 878)], 1.1),
        ([(10030, 884), (10040, 878), (10050, 872)], .9),
        ([(10056, 878), (10060, 868), (10062, 858)], .9),
    ):
        g = _clip(shapely.LineString(pts).buffer(wd + r.uniform(-.1, .2)), clip)
        if g is not None:
            m.drape("gravel", g.difference(hs), .09, step, color="#c8bfae")

    # ---- gravel aprons at the three service sheds (10080..10117, 930..983)
    for box_ in (shapely.box(10074, 924, 10096, 936), shapely.box(10076, 938, 10116, 950),
                 shapely.box(10094, 962, 10120, 972)):
        g = _clip(box_, clip)
        if g is not None:
            m.drape("gravel", g.difference(hs).difference(roads), .05, step)

    # ---- concrete path from the sheds to the service road bend
    g = _clip(shapely.LineString([(10082, 930), (10078, 924), (10074, 919)]).buffer(1.2), clip)
    if g is not None:
        m.drape("paving_slab", g.difference(hs).difference(roads), .13, step)


def _lamp_spots(cell, want=12, step=36.0):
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
    # waste containers by the biggest shed, kept off the service road
    for x, y, rot in ((10077, 942, 95), (10076, 946, 95)):
        if not RO.in_lane(x, y, .3):
            yield "furniture/container", x, y, round(ground(x, y) + .06, 2), rot, 1.0