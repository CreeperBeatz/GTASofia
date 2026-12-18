"""c28_19 — the school block: ОУ "Стоян Заимов" (its big building stands in c29_19) with the
three court and the old depot sheds along Врабча and Панайот Волов.

The shared ground modules lay the mottled yard, the courts with their lines and hoops. This file
adds what the school day wears into the ground and misses from the map:
  * a worn gravel walk around the three courts and a link to the pavement on Врабча -
    where hundreds of children cross the yard every break;
  * two benches and a bin by the courts, a drinking fountain by the school gate;
  * nothing in the traffic lanes, nothing inside the buildings.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = .08           # the walk sits above the mottled yard (≤.06): no flicker


# ------------------------------------------------------------------ small helpers (copied, cells stand alone)
def _free(x, y, cell, pad=.4):
    """True when a person can stand there: out of the traffic lanes and out of the buildings
    (any building of the region: the school next door belongs to the neighbouring cell)."""
    if R.in_lane(x, y, pad): return False
    pt = Point(x, y)
    for b in D.buildings:
        if b.poly().contains(pt): return False
    return True


def _z(x, y, sf):
    pt = Point(x, y)
    for k in ("path_paved", "pavement", "steps"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(pt): return ground(x, y) + .13
    return ground(x, y) + .06


def _yard(cell):
    """The big school yard around the courts (the flat area south-west of the school)."""
    sf = surfaces(cell)
    g = sf.get("yard")
    if g is None or g.is_empty: return None
    parts = [g] if g.geom_type == "Polygon" else list(g.geoms)
    big = [p for p in parts if p.bounds[0] > 3915 and p.bounds[2] < 4005 and p.bounds[1] > 2280]
    return unary_union(big) if big else None


def _walk(cell):
    """The gravel walk: a rounded ring around the three courts + a link west to the pavement."""
    courts = [(3948.9, 2306.9), (3964.1, 2333.1), (3965.1, 2308.5), (3980.2, 2334.7),
              (3980.2, 2310.7), (3995.4, 2336.9)]
    x0 = min(p[0] for p in courts) - 3.2; x1 = max(p[0] for p in courts) + 3.2
    y0 = min(p[1] for p in courts) - 3.2; y1 = max(p[1] for p in courts) + 3.2
    ring = Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]).buffer(1.1, join_style=1, resolution=6) \
        .difference(Polygon([(x0 + 1.6, y0 + 1.6), (x1 - 1.6, y0 + 1.6), (x1 - 1.6, y1 - 1.6), (x0 + 1.6, y1 - 1.6)]))
    # a bowed link from the ring's west side to the pavement by Врабча
    a = (x0 - .4, (y0 + y1) / 2 + 2.0); b = (3920.0, (y0 + y1) / 2 - 1.0)
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 2.5)
    link = LineString([a, m, b]).buffer(.9, resolution=4)
    return unary_union([ring, link])


# ------------------------------------------------------------------ the mesh
def build(cell, m, lod):
    y = _yard(cell)
    walk = _walk(cell)
    if y is not None: walk = walk.intersection(y.buffer(6.0))
    else: walk = walk.intersection(cell_box(cell))
    step = 2 if lod == 0 else 4
    if not walk.is_empty and walk.area > 10:
        m.drape("gravel", walk, PATH_DZ, step)
        if not lod:
            # a few darker worn patches where the gravel turns to dust
            rr = rng(cell, "wear")
            for i in range(5):
                c = walk.representative_point()
                b = walk.bounds
                cx = rr.uniform(b[0] + 2, b[2] - 2); cy = rr.uniform(b[1] + 2, b[3] - 2)
                p = Polygon([(cx + math.cos(t) * rr.uniform(.8, 1.8), cy + math.sin(t) * rr.uniform(.6, 1.2))
                             for t in np.linspace(0, 2 * math.pi, 9, endpoint=False)])
                p = p.intersection(walk)
                if p.area > 3: m.drape("soil", p, PATH_DZ + .006, step)
    return m


# ------------------------------------------------------------------ the props
def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "school")
    out = []
    # benches by the courts, facing them; the bin at the courts' north-east corner
    for (x, y, rot) in ((3943.5, 2314.0, 0.0), (3943.5, 2327.0, 0.0)):
        if _free(x, y, cell, .5): out.append(("furniture/bench", x, y, rot))
    if _free(3998.5, 2339.5, cell, .5): out.append(("furniture/bin_steel", 3998.5, 2339.5, r.uniform(0, 360)))
    # drinking fountain by the school gate on the north side
    x, y = 3990.0, 2372.0
    if _free(x, y, cell, .5): out.append(("furniture/drinking_fountain", x, y, 180.0))
    for nm, x, y, rot in out:
        yield nm, x, y, _z(x, y, sf), rot, 1.0
