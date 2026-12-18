"""c04_-3: dense small-quarter of Buxton South - 1960s-2000s houses, 4-5 floor
blocks of flats along Никола Мавродиев / Майстор Павел от Кримин / Майстор Миленко
Радомирец, a garage row and two small car parks; the mapped playground sits by
Маринчо Бенли in the north-east.

What the generic modules leave empty:
- the dry yards between the flats blocks and the pavement have no paths: worn
  dirt strips from the pavement to the blocks where people actually walk.
- the playground has no way in from the pavement.
- no bench except one: benches for the playground and the blocks, a couple of
  young trees in the biggest dry yard, bins by the blocks.
"""
import math
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

W = 1.2            # worn path width
DZ = 0.09          # worn dirt on top of the grass drape (grass = 0.06)

# blocks whose yards get a path from the pavement to the door side
YARD_TARGETS = ["w226679762", "w166214645", "w174752072", "w174752021", "w226679756"]
PLAYGROUND = (-815.1, -2192.5)          # centre of the mapped leisure=playground


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and g.contains(p): return k
    return None


def _strip(m, x0, y0, x1, y1, width=W, skip=("carriageway", "building")):
    """one worn dirt strip, draped, skipping segments over carriageway or buildings"""
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(1, int(L / 1.2))
    nx, ny = -(y1 - y0) / L * width / 2, (x1 - x0) / L * width / 2
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        ax, ay = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0
        bx, by = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1
        c = _cls(SF, (ax + bx) / 2, (ay + by) / 2)
        if c in skip: continue
        za, zb = ground(ax, ay) + DZ, ground(bx, by) + DZ
        m.quad("soil", (ax - nx, ay - ny, za), (bx - nx, by - ny, zb),
               (bx + nx, by + ny, zb), (ax + nx, ay + ny, za))


SF = None


def _rings(g):
    """all exterior rings of a Polygon / MultiPolygon"""
    if g.geom_type == "Polygon": return [g.exterior]
    return [q.exterior for q in g.geoms]


def build(cell, m, lod):
    global SF
    if lod > 0: return
    SF = surfaces(cell)
    pv = SF.get("pavement")
    rings = _rings(pv) if pv is not None else []
    # worn paths from the pavement to the flats blocks
    for bid in YARD_TARGETS:
        b = D.by_id.get(bid)
        if not b or not rings: continue
        bp = b.poly()
        tgt = bp.representative_point()
        # nearest pavement point to the building
        q = min(rings, key=lambda rr: rr.distance(tgt))
        q = q.interpolate(q.project(tgt))
        # nearest point of the building to that pavement point
        p = bp.exterior.interpolate(bp.exterior.project(Point(q.x, q.y)))
        # stop the strip 1 m short of the wall
        d = math.hypot(p.x - q.x, p.y - q.y)
        if d < 2.5 or d > 22: continue
        k = (d - 1.0) / d
        _strip(m, q.x, q.y, q.x + (p.x - q.x) * k, q.y + (p.y - q.y) * k)
    # the way into the playground
    if rings:
        c = Point(*PLAYGROUND)
        q = min(rings, key=lambda rr: rr.distance(c))
        q = q.interpolate(q.project(c))
        d = math.hypot(q.x - c.x, q.y - c.y)
        if 3 < d < 20:
            k = (d - 2.0) / d
            _strip(m, q.x, q.y, q.x + (c.x - q.x) * k, q.y + (c.y - q.y) * k, width=1.4)


def _trees_far(x, y, min_d=7.0):
    for p in D.points.get("tree", ()):
        if p["cell"] in ("c04_-3", "c04_-2", "c-04_-3") and math.hypot(p["x"] - x, p["y"] - y) < min_d:
            return False
    return True


def place(cell):
    r = rng(cell, "detail")
    sf = surfaces(cell)
    # benches: two by the playground (parents watch from here), two by the blocks
    for (x, y, rot) in [(-819.5, -2189.0, 35.0), (-810.5, -2195.5, 215.0)]:
        c = _cls(sf, x, y)
        if c in ("grass", "playground", "pavement", "yard") and not R.in_lane(x, y, .3):
            yield "furniture/bench", x, y, ground(x, y) + (.13 if c == "pavement" else .06), rot, 1.0
    # bench and bin where the blocks meet the dry yard
    for (x, y, rot, nm) in [(-824.0, -2163.0, 180.0, "furniture/bench_iron"),
                            (-822.5, -2162.0, 0.0, "furniture/bin_steel")]:
        if not R.in_lane(x, y, .3) and _cls(sf, x, y) not in ("building", "carriageway", None):
            yield nm, x, y, ground(x, y) + .13, rot, 1.0
    # a few young trees in the big dry yard between the blocks and Маринчо Бенли
    nom = {"maple": 12.7, "poplar": 24.3, "lime": 16.2}   # nominal heights, trees.py
    for (x, y, sp, h) in [(-830.0, -2158.0, "maple", 7.0), (-812.0, -2168.0, "poplar", 9.0),
                          (-822.0, -2174.0, "lime", 6.5)]:
        if _trees_far(x, y) and not R.in_lane(x, y, 1.0) and _cls(sf, x, y) in ("grass", "yard", "bare"):
            yield "trees/" + sp, x, y, ground(x, y) + .06, r.uniform(0, 360), h / nom[sp]