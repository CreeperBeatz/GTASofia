"""c28_14: the Ariana hall by its pond. The map already carries the water, the
pavement and the benches; this adds the things that make the edge livable: a
steel railing where the promenade runs within a couple of metres of the water,
a gravel apron in front of the hall doors, and a bollard row where the customer
parking meets the pavement.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import Mesh, ground, rng, surfaces, D, cell_box
from ks import roads as RO

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "parking": 0.0}
_OPEN = ("pavement", "path_paved", "cycleway", "grass", "yard", "path_unpaved")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt): return k
    return None


def _rail(m, pts, h=.95, col="#454b4f"):
    for a, b in zip(pts, pts[1:]):
        if math.dist(a, b) < .1: continue
        ln = LineString([a, b])
        za, zb = float(ground(*a)), float(ground(*b))
        m.tube("metal_dark", [(a[0], a[1], za + h), (b[0], b[1], zb + h)], .028, 4, color=col)
        m.tube("metal_dark", [(a[0], a[1], za + h * .55), (b[0], b[1], zb + h * .55)], .022, 4, color=col)
        n = max(1, int(ln.length / 1.9))
        for i in range(n + 1):
            t = i / n
            x, y = ln.interpolate(ln.length * t).coords[0]
            zz = za + (zb - za) * t
            m.tube("metal_dark", [(x, y, zz), (x, y, zz + h)], .035, 5, color=col)


def _flush(m, run, h=.95):
    pts = [run[0]]
    last = run[0]
    for q in run[1:]:
        if math.dist(q, last) > 5:
            if len(pts) > 1: _rail(m, pts, h)
            pts = [q]
        else: pts.append(q)
        last = q
    if len(pts) > 1: _rail(m, pts, h)


def build(cell, m, lod):
    """pond-edge railing + hall-door apron; farther views: nothing"""
    if lod > 0: return
    sf = surfaces(cell)
    wat, pav = sf.get("water"), sf.get("pavement")

    # ---- railing where the promenade nearly touches the water
    if wat is not None and pav is not None:
        for g in (wat.geoms if hasattr(wat, "geoms") else [wat]):
            bnd = g.boundary
            n = max(1, int(bnd.length * 1.2))
            run = []
            for i in range(n + 1):
                q = bnd.interpolate(bnd.length * i / n)
                if shapely.distance(q, pav) > 2.2:
                    if len(run) > 2: _flush(m, run)
                    run = []
                    continue
                q2 = nearest_points(pav, q)[1]
                dx, dy = q2.x - q.x, q2.y - q.y
                nl = math.hypot(dx, dy) or 1
                x, y = q.x + dx / nl * .45, q.y + dy / nl * .45
                if RO.in_lane(x, y, .3):
                    if len(run) > 2: _flush(m, run)
                    run = []
                    continue
                if run and math.dist((x, y), run[-1]) < .15: continue
                run.append((x, y))
            if len(run) > 2: _flush(m, run)

    # ---- gravel apron in front of the Ariana hall doors (it stands on path/pavement)
    b = D.by_id["w219696376"]
    R = b["ring"]
    for e in b.get("entrances", []):
        i = e.get("edge")
        if i is None or i + 1 >= len(R): continue
        ed = next((x for x in b["edges"] if x["i"] == i), None)
        if ed is None: continue
        ln = LineString([R[i], R[i + 1]])
        if ln.length < 1: continue
        p = ln.interpolate(min(max(e.get("at", 1.5), .8), ln.length - .8))
        nx, ny = ed["normal"]
        x, y = p.x + nx * 2.0, p.y + ny * 2.0
        k = _cls(sf, x, y)
        if k not in _OPEN or RO.in_lane(x, y, 1.6): continue
        z = float(ground(x, y)) + _DZ[k]
        ang = math.degrees(math.atan2(ny, nx))
        m.box("gravel", (x, y, z + .015), (4.5, 2.6, .09), rot=ang, color="#b3a68c")


def place(cell):
    """benches and a bin by the hall, bollards where the parking meets the pavement"""
    sf = surfaces(cell)
    g = rng(cell, "place")

    # benches on the path west of the hall, looking at the water
    for x, y in ((3954, 1330), (3957, 1344)):
        if _cls(sf, x, y) in ("path_paved", "pavement", "yard"):
            yield "furniture/bench_iron", x, y, float(ground(x, y)) + .13, 90 + g.uniform(-6, 6), 1.0
    yield "furniture/bin_steel", 3951.5, 1322.5, float(ground(3951.5, 1322.5)) + .13, 0, 1.0

    # a row of bollards along the south edge of the customer parking (on the pavement side)
    pk = sf.get("parking")
    if pk is not None:
        g2 = max((pk.geoms if hasattr(pk, "geoms") else [pk]), key=lambda p: p.area)
        x0, y0, x1, y1 = g2.bounds
        for k in range(9):
            x = x0 + 2 + (x1 - x0 - 4) * k / 8
            y = y0 - 1.2
            if _cls(sf, x, y) in ("pavement", "path_paved", "yard", "grass") and not RO.in_lane(x, y, .3):
                yield "furniture/bollard", x, y, float(ground(x, y)) + .13, 0, 1.0