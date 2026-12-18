"""c47_-8: the бл. 507-524 panel rows of Mladost 1A along Д-р София Аврамова.

Big open grass courtyards between the 9-storey zigzag and slab blocks, one mapped
playground at the east edge. What belongs there: worn dirt paths from the many
staircase doors of бл. 507/512/513/524 towards the footways, benches by the doors
and near the playground, steel bins beside the doors, waste containers at the
service corners. Kept out of the traffic lanes.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- shared helpers (this file stands alone) ----------------------------------
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "parking": .0, "bare": .0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_WALK = ("pavement", "path_paved", "path_unpaved", "cycleway", "steps")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return None
    for k in _DZ:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    return None


def _z(sf, x, y):
    c = _cls(sf, x, y)
    return None if c is None else float(ground(x, y)) + _DZ.get(c, 0.)


def _ents(b):
    ring = [tuple(p[:2]) for p in b["ring"]]
    out = []
    for e in b.get("entrances") or []:
        i = e.get("edge")
        if i is None or not (0 <= i < len(ring)): continue
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q)
        if L < .5: continue
        t = min(max((e.get("at") or L / 2) / L, 0.), 1.)
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, ang - 90.))
    return out


def build(cell, m, lod):
    """Worn dirt shortcuts across the courtyard lawns."""
    if lod > 1: return
    sf = surfaces(cell)
    cb = cell_box(cell)
    keep = unary_union([g for k in ("grass", "yard") if (g := sf.get(k)) is not None])
    drop = unary_union([g for k in ("building", "carriageway", "parking", "pavement",
                                    "path_paved", "path_unpaved", "water", "steps")
                        if (g := sf.get(k)) is not None])
    walks = unary_union([g for k in _WALK + ("parking", "carriageway")
                         if (g := sf.get(k)) is not None])
    segs = []
    for b in D.in_cell("buildings", cell):
        if (b.get("kind") or "") != "apartments": continue
        for (x, y, ang) in _ents(b):
            a = math.radians(ang)
            x1, y1 = x + math.cos(a) * 3.0, y + math.sin(a) * 3.0
            q = nearest_points(Point(x1, y1), walks)[1]
            if math.dist((x1, y1), (q.x, q.y)) < 38.: segs.append([(x, y), (x1, y1), (q.x, q.y)])
            else: segs.append([(x, y), (x1, y1)])
    # a couple of crossings towards the mapped playground at the east edge
    for (px, py) in ((7799., -3115.),):
        if _cls(sf, px, py) is not None:
            segs.append([(7786., -3108.), (px, py)])
    if not segs: return
    g = unary_union([LineString(s).buffer(.8, cap_style=1, join_style=1) for s in segs])
    g = g.intersection(keep).difference(drop).intersection(cb)
    if g.is_empty: return
    m.drape("soil", g, .085, 2.0, "#9c8f76")


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "a9yard")
    for b in D.in_cell("buildings", cell):
        if (b.get("kind") or "") != "apartments": continue
        for (x, y, ang) in _ents(b):
            a = math.radians(ang)
            ca, sa = math.cos(a), math.sin(a)
            d = 3.0 + r.uniform(-.4, .9)
            bx, by = x + ca * d - sa * r.uniform(-1.5, 1.5), y + sa * d + ca * r.uniform(-1.5, 1.5)
            if _cls(sf, bx, by) in ("grass", "yard", "path_paved", "pavement") \
                    and not R.in_lane(bx, by, .4) and not R.prop_blocks_lane("furniture/bench", bx, by, ang, 1):
                yield "furniture/bench_iron" if r.random() < .5 else "furniture/bench", \
                    bx, by, _z(sf, bx, by), ang + r.uniform(-6, 6), .95 + .12 * r.random()
            for s in (-1, 1):
                if r.random() < .35: continue
                px, py = x + ca * 1.5 - sa * s * 1.15, y + sa * 1.5 + ca * s * 1.15
                if _cls(sf, px, py) is not None and not R.in_lane(px, py, .35):
                    yield "furniture/bin_steel", px, py, _z(sf, px, py), r.uniform(0, 360), 1.0
        if r.random() < .75:
            es = _ents(b)
            if not es: continue
            x, y, ang = es[r.randrange(len(es))]
            a = math.radians(ang + 90.)
            cx, cy = x + math.cos(a) * 7.5 + math.cos(math.radians(ang)) * 2.0, \
                     y + math.sin(a) * 7.5 + math.sin(math.radians(ang)) * 2.0
            if _cls(sf, cx, cy) in ("yard", "grass") and not R.in_lane(cx, cy, .5):
                for i in range(2 if r.random() < .6 else 1):
                    yield "furniture/container", cx + math.cos(a) * 1.7 * i, cy + math.sin(a) * 1.7 * i, \
                        _z(sf, cx, cy), ang + r.uniform(-4, 4), 1.0
    # two benches facing the playground
    for (bx, by, ang) in ((7793., -3110., 200.), (7794., -3121., 160.)):
        if _cls(sf, bx, by) in ("grass", "yard", "playground") and not R.in_lane(bx, by, .4):
            yield "furniture/bench", bx, by, _z(sf, bx, by), ang, 1.0