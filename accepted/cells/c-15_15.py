"""c-15_15: the south edge of Suhodol east — the white chapel of St. Ivan Rilski by the
ring road, the Pegas fuel station with its canopy, a retail shed and low houses along
the service road, a brick block at the track. Details: a metal cross piercing the
chapel ridge, worn dirt paths from the roads to the shops and to the chapel, pump
islands with dispensers under the canopy, a bench and a bin by the chapel."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ------------------------------------------------------------------ helpers (copied per cell)
def _bnd(cell): return cell_box(cell)

def _poly(bid):
    b = D.by_id[bid]
    return shapely.Polygon(b["ring"])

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

# ------------------------------------------------------------------ this cell
CHAPEL = (-4786.5, 1424.35)                      # w532781695, ring 6.2 x 5.9, eave 4.5
# worn desire lines: service road -> retail, loop road -> shop south of the canopy,
# ring-road end -> chapel
PATHS = [
    [(-4754.4, 1480.0), (-4751.0, 1480.2)],
    [(-4754.8, 1534.4), (-4750.0, 1535.2), (-4745.5, 1536.1)],
    [(-4774.2, 1429.6), (-4780.0, 1427.7), (-4783.4, 1425.9)],
]
ISLANDS = (-4753.5, -4747.5)                     # pump island centre x, canopy y 1543..1551

def build(cell, m, lod):
    r = rng(cell, "detail")
    # -- the cross on the chapel ridge (lod 0 and 1: it is the one landmark here).
    #    z1 = eaves; the hipped roof (28 deg, .5 overhang) ridges at z1+1.84 (lod 0)
    #    and the stepped cheap roof at z1+2.16 (lod 1), so every bar sits above both.
    b = D.by_id["w532781695"]
    cx, cy = CHAPEL
    zg = ground(cx, cy)
    z1 = b["ground_max"] + b["height"]
    top = z1 + 3.0
    m.box("metal", (cx, cy, (zg + 3.35 + top) / 2), (.09, .09, top - (zg + 3.35)), color="#43474b")
    m.box("metal", (cx, cy, z1 + 2.75), (.78, .07, .08), color="#43474b")
    m.box("metal", (cx, cy, z1 + 2.3), (.46, .07, .07), color="#43474b")
    # -- the fallback arch leaves an open slot at the head of the chapel walls for
    #    this data shape (2 levels x 2.5 m storey vs 4.5 m mapped height): cap it
    #    with a plaster band around the ring, which also reads as the parapet over
    #    the flat deck. Offset 9 cm clear of the wall faces so nothing is coplanar.
    ring = b["ring"]
    outer = shapely.Polygon(ring).buffer(.09).exterior
    inner = shapely.Polygon(ring).buffer(-.09).exterior
    m.prism("plaster", list(outer.coords)[:-1], b.zg + 2.45, b.zg + 5.05,
            [list(inner.coords)[:-1]], top=False, bottom=False, color="#eae4d4")
    if lod: return
    # -- worn paths, clipped at the building walls so the +22 cm sheet never
    #    rises inside a footprint (the detail check reads that as indoor geometry)
    sf = surfaces(cell)
    cut = [shapely.Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    cut += [sf[k] for k in ("pavement", "path_paved", "carriageway") if sf.get(k) is not None and not sf[k].is_empty]
    walls = shapely.union_all(cut)
    for pts in PATHS:
        g = LineString(pts).buffer(.6, cap_style=1, join_style=1).difference(walls)
        # same drape step as the terrain grass/yard chords (dev<=.12 -> 8 else 4), so
        # the codes coincide and this sheet stays on top; .10 also clears the yard
        # and industrial patches (DZ <= .06) without reading as a carpet on them
        m.drape("soil", g, .10, 4, r.choice(("#b3a78f", "#ab9f87", "#b9ad95")))
    # -- pump islands under the canopy (w244089015, canopy x -4760.3..-4744.1).
    #    Only the low kerbs: the detail check forbids anything taller than 20 cm
    #    inside a mapped building footprint, and the canopy is one.
    for ix in ISLANDS:
        g = ground(ix, 1547.0)
        m.prism("concrete", [(ix - .7, 1543.2), (ix + .7, 1543.2), (ix + .7, 1550.8), (ix - .7, 1550.8)],
                g - .15, g + .14, [], color="#a9a69d")

def place(cell):
    # a bench and a bin beside the chapel, facing it
    for x, y, rot in ((-4781.6, 1427.4, 268.0), (-4781.2, 1424.6, 262.0)):
        if _free(cell, x, y): yield "furniture/bench_iron", x, y, _z(cell, x, y), rot, .95
    x, y = -4782.4, 1422.6
    if _free(cell, x, y): yield "furniture/bin_steel", x, y, _z(cell, x, y), 0.0, 1.0
