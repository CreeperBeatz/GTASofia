"""The service yard north of Mladost 1a (c48_-6): low research offices and a
workshop hall in a grove. What the map leaves bare: worn paths and slab aprons
from the service road to the door zones, a line of bollards keeping cars off
the aprons, a bench and a bike rack at the research institute, a transformer
hut by the workshop."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W = 1.7
PATH_DZ = 0.085
SOIL_TINT = "#a0b8cc"  # cool grey: the soil texture is russet, a tint can only darken
APRON_DZ = 0.105
APRON = (4.4, 1.8)
HUT = (2.2, 1.6, 2.2)


def _sur(cell):
    c = _sur.__dict__.setdefault("c", {})
    if cell not in c:
        sf = surfaces(cell)
        for g in sf.values():
            if g is not None:
                shapely.prepare(g)
        c[cell] = sf
    return c[cell]


def _cuts(sf, bb):
    """Things a worn path must not cross (the cell box is not among them: paths are clipped to it)."""
    return unary_union([sf[k] for k in ("building", "carriageway", "water") if sf.get(k) is not None])


def _worn(a, b, w=PATH_W, jit=0.0):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = float(np.hypot(*d)) or 1.0
    n = np.array([-d[1], d[0]]) / L
    return LineString([a, (a + b) / 2 + n * jit, b]).buffer(w / 2, cap_style=2)


def _door_side(b, sf):
    """Facade midpoint + outward normal of the edge facing the nearest road."""
    ring = b.ring
    best = None
    for e in b.edges:
        if e["len"] < 6 or (e.get("party") or 0) > 0.5:
            continue
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        a = np.array([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2])
        n = np.array(e["normal"], float)
        n /= np.hypot(*n) or 1
        rd = e.get("road_dist") or 99
        if best is None or rd < best[0]:
            best = (rd, a, n)
    return best


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sur(cell)
    cuts = _cuts(sf, cell_box(cell))
    bb = cell_box(cell)
    pave = unary_union([sf[k] for k in ("pavement", "path_paved") if sf.get(k) is not None]) if \
        (sf.get("pavement") is not None or sf.get("path_paved") is not None) else None
    for b in D.in_cell("buildings", cell):
        got = _door_side(b, sf)
        if got is None:
            continue
        rd, a, n = got
        r = rng(b.id, "yard")
        end = None
        if pave is not None:
            for dist in (5, 8, 12, 18, 24):
                q2 = Point(*(a + n * dist))
                if pave.distance(q2) < 1.0 and not cuts.buffer(-0.3).contains(q2):
                    end = np.array([nearest_points(pave, q2)[0].x, nearest_points(pave, q2)[0].y])
                    break
        if end is None:
            end = a + n * min(12.0, max(6.0, rd - 2.0))
        if float(np.hypot(*(end - a))) < 2.5:
            continue
        m.drape("soil", _worn(a + n * 0.3, end, jit=r.uniform(-1.0, 1.0)).difference(cuts).intersection(bb), PATH_DZ, step=1.0, color=SOIL_TINT)
        t = np.array([n[1], -n[0]])
        c = a + n * 1.1
        ring4 = [c - n * APRON[1] / 2 - t * APRON[0] / 2, c + n * APRON[1] / 2 - t * APRON[0] / 2,
                 c + n * APRON[1] / 2 + t * APRON[0] / 2, c - n * APRON[1] / 2 + t * APRON[0] / 2]
        m.drape("paving_slab", Polygon(ring4).difference(cuts).intersection(bb), APRON_DZ)
    # transformer hut by the workshop hall, on open ground
    g = sf.get("grass")
    bld = sf.get("building")
    spot = None
    for x in np.arange(bb.bounds[0] + 8, bb.bounds[2] - 8, 3.0):
        for y in np.arange(bb.bounds[1] + 8, bb.bounds[3] - 8, 3.0):
            pt = Point(x, y)
            if g is not None and shapely.contains(g, pt) and bld is not None and 6 < shapely.distance(pt, bld) < 20 \
                    and not R.in_lane(x, y, 1.2):
                spot = (x, y)
                break
        if spot:
            break
    if spot:
        x, y = spot
        w, d, h = HUT
        z = ground(x, y)
        m.box("concrete", (x, y, z + h / 2), (w, d, h))
        m.box("concrete", (x, y, z + h + 0.06), (w + 0.2, d + 0.2, 0.12))
        m.box("metal_dark", (x + w / 2 - 0.45, y - d / 2 - 0.01, z + h - 0.5), (0.6, 0.04, 0.45))
        m.box("door", (x - w / 2 + 0.55, y - d / 2 - 0.02, z + 0.95), (0.65, 0.04, 1.8))


def place(cell):
    """Bollards along the service road where cars would mount the apron, a bench and a bike rack."""
    sf = _sur(cell)
    g = sf.get("grass")
    bld = sf.get("building")
    r = rng(cell, "yard")
    yield_list = []
    for rd in D.in_cell("roads", cell):
        if rd["kind"] not in ("service", "tertiary", "residential"):
            continue
        line = LineString(rd["pts"])
        step = max(1.0, line.length / 40)
        for s in np.arange(4, line.length - 4, 6.0):
            p = line.interpolate(s)
            q = line.interpolate(min(s + 1, line.length))
            n = np.array([-(q.y - p.y), q.x - p.x])
            n /= np.hypot(*n) or 1
            for side in (1, -1):
                x, y = p.x + n[0] * side * (rd["width"] / 2 + 1.6), p.y + n[1] * side * (rd["width"] / 2 + 1.6)
                pt = Point(x, y)
                if bld is not None and shapely.distance(pt, bld) < 3.0:
                    continue
                if shapely.distance(pt, line) < rd["width"] / 2 + 0.8:
                    continue
                if R.in_lane(x, y, 0.4):
                    continue
                ok = g is not None and shapely.contains(g, pt)
                for k in ("pavement", "yard", "path_paved"):
                    if sf.get(k) is not None and shapely.contains(sf[k], pt):
                        ok = True
                if ok and r.random() < 0.5 and len(yield_list) < 10:
                    yield_list.append(("furniture/bollard", x, y, ground(x, y) + 0.06, 0.0, 1.0))
    for it in yield_list:
        yield it
    # bench and bike rack at the research institute
    for b in D.in_cell("buildings", cell):
        if b.id != "w166110714":
            continue
        got = _door_side(b, sf)
        if got is None:
            continue
        rd, a, n = got
        bx, by = a[0] + n[0] * 4.0, a[1] + n[1] * 4.0
        if g is not None and shapely.contains(g, Point(bx, by)):
            yield "furniture/bench", bx, by, ground(bx, by) + 0.06, math.degrees(math.atan2(-n[1], -n[0])), 1.0
            yield "furniture/bike_rack", bx + 2.0, by, ground(bx + 2, by) + 0.06, math.degrees(math.atan2(n[1], n[0])) + 90, 1.0