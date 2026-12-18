"""c-15_16: the green belt east of the ring road — 90 trees between the service road
and a row of low houses to the north, the strip between the two roads to the west.
Details: worn dirt desire lines from the service road up through the trees to the
house row, benches where the paths bend past a tree, bins at the path heads and in
the west strip, a short track into the clearing."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ------------------------------------------------------------------ helpers (copied per cell)
def _free(cell, x, y, ok=("grass", "yard", "industrial", "bare", "path_unpaved", "pavement", "path_paved")):
    """Standing spot: not in a traffic lane, not inside a building, on open ground."""
    if R.in_lane(x, y, .3): return False
    for b in D.in_cell("buildings", cell):
        if shapely.Polygon(b["ring"]).buffer(-.25).contains(Point(x, y)): return False
    sf = surfaces(cell)
    for k in ok:
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return True
    return False

def _z(cell, x, y):
    sf = surfaces(cell)
    for k in ("pavement", "path_paved"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return ground(x, y) + .13
    return ground(x, y) + .02

def _near_tree(cell, x, y, rad=16.0):
    """The tree trunk nearest a point, if one is close enough to shade a bench."""
    best = None
    for p in D.points.get("tree", []):
        if p.get("cell") != cell: continue
        d = math.hypot(p["x"] - x, p["y"] - y)
        if d < rad and (best is None or d < best[0]): best = (d, p["x"], p["y"])
    return best

# ------------------------------------------------------------------ this cell
# worn desire lines from the service road (w751658389) up through the green belt
PATHS = [
    [(-4705.5, 1643.0), (-4704.0, 1666.0), (-4704.3, 1690.0), (-4704.0, 1716.0),
     (-4704.8, 1740.0), (-4707.8, 1784.0)],   # -> house row, bending round the trunks at -4705.5/-4706.8
    [(-4676.5, 1630.5), (-4677.5, 1680.0), (-4678.5, 1735.0), (-4678.4, 1779.0)],   # -> m1532221785
    [(-4744.5, 1662.0), (-4740.0, 1669.0), (-4735.5, 1676.0)],                      # -> the clearing
]

def build(cell, m, lod):
    if lod: return
    r = rng(cell, "detail")
    walls = shapely.union_all([shapely.Polygon(b["ring"]) for b in D.in_cell("buildings", cell)])
    for pts in PATHS:
        g = LineString(pts).buffer(.7, cap_style=1, join_style=1).difference(walls)
        # same drape step as the terrain grass/yard chords (dev<=.12 -> 8 else 4), so
        # the codes coincide and this sheet stays on top; .10 also clears the yard
        # and industrial patches (DZ <= .06) without reading as a carpet on them
        m.drape("soil", g, .10, 8, r.choice(("#b3a78f", "#ab9f87", "#b9ad95")))

def place(cell):
    # benches where a path passes a tree trunk
    for bx, by in ((-4704.3, 1690.0), (-4677.5, 1690.0)):
        t = _near_tree(cell, bx, by)
        if t is None: continue
        _, tx, ty = t
        # step 1.9 m from the trunk towards the path
        d = math.hypot(bx - tx, by - ty) or 1.0
        x, y = tx + (bx - tx) / d * 1.9, ty + (by - ty) / d * 1.9
        if not _free(cell, x, y): continue
        yield "furniture/bench_iron", x, y, _z(cell, x, y), math.degrees(math.atan2(by - y, bx - x)) + 180, .95
    # bins at the path heads and in the strip between the two roads
    for x, y in ((-4704.6, 1645.0), (-4675.6, 1632.0), (-4781.0, 1703.0)):
        if _free(cell, x, y): yield "furniture/bin_steel", x, y, _z(cell, x, y), 0.0, 1.0
    # a bench in the west strip, back to the ring road
    x, y = -4781.6, 1699.5
    if _free(cell, x, y): yield "furniture/bench_iron", x, y, _z(cell, x, y), 88.0, .95
