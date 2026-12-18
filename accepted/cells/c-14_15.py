"""c-14_15: the warehouse yard at the foot of the wood — five halls and sheds along
the Производствена and the L-shaped service road, no lamps and no furniture mapped.
Details: concrete-pole lamps along both roads, a waste container and parked work
vans by the halls, a worn track from the pavement down to the service building."""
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

# ------------------------------------------------------------------ this cell
# lamps on the south-east side of Производствена (w541302222), arm towards the road
LAMPS_PROD = [(-4407.6, 1462.3, 154.0), (-4418.4, 1440.2, 154.0), (-4429.2, 1418.1, 154.0)]
# two on the warehouse service road (w243158410)
LAMPS_YARD = [(-4508.7, 1423.4, 63.0), (-4556.6, 1410.0, 0.0)]
TRACK = [(-4418.0, 1442.0), (-4419.0, 1425.0), (-4419.6, 1409.5)]   # pavement -> w243156419 door

def build(cell, m, lod):
    if lod: return
    r = rng(cell, "detail")
    sf = surfaces(cell)
    cut = [shapely.Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    cut += [sf[k] for k in ("pavement", "path_paved", "carriageway") if sf.get(k) is not None and not sf[k].is_empty]
    walls = shapely.union_all(cut)
    g = LineString(TRACK).buffer(.6, cap_style=1, join_style=1).difference(walls)
    if not R.in_lane(TRACK[0][0], TRACK[0][1], .3):
        # same drape step as the terrain grass/yard chords (dev<=.12 -> 8 else 4), so
        # the codes coincide and this sheet stays on top; .10 also clears the yard
        # and industrial patches (DZ <= .06) without reading as a carpet on them
        m.drape("soil", g, .10, 8, r.choice(("#b3a78f", "#ab9f87")))

def place(cell):
    for x, y, rot in LAMPS_PROD + LAMPS_YARD:
        q = R.push_out(x, y, .8)
        if q is None: continue
        x, y = q
        if R.in_lane(x, y, .3): continue
        yield "lights/lamp_conc", x, y, ground(x, y), rot, 1.0
    # waste container by the big hall, then a spot for it if the first is taken
    for x, y, rot in ((-4497.5, 1437.0, 8.0), (-4501.0, 1441.0, 8.0), (-4488.0, 1436.0, 8.0)):
        if _free(cell, x, y):
            yield "furniture/container_green", x, y, _z(cell, x, y), rot, 1.0
            break
    # work vans parked along the service road, out of the lanes
    for name, x, y, rot in (("vehicles/ducato", -4529.0, 1434.4, 333.5),
                            ("vehicles/wagon", -4502.0, 1421.1, 333.5),
                            ("vehicles/minivan", -4490.0, 1424.0, 60.0)):
        if _free(cell, x, y): yield name, x, y, ground(x, y) + .02, rot, 1.0
