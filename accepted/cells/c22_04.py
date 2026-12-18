"""c22_04 (Lozenets south-west, by James Bourchier): the Pure Shine car wash on its concrete
apron with wheel stops and a car in the bay, worn dirt paths across the yard behind the
Delta Stock row towards DKTs 13, a bench and a bin where the paths meet.  The church garden
and the metro square are already furnished by the mapped data; this module adds only what is
missing.  All heights from ground(x, y); nothing in a traffic lane, nothing inside a building."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ helpers (self-contained)
_SFC = {}
_BOX = {}
_GROUNDY = ("yard", "grass", "bare", "path_unpaved")


def _classes(cell):
    if cell not in _SFC:
        sf = surfaces(cell)
        _SFC[cell] = {k: v for k, v in sf.items() if v is not None and not v.is_empty}
        _BOX[cell] = shapely.box(*D.cells[cell]["bounds"])
    return _SFC[cell], _BOX[cell]


def _free(cell, g):
    """Clip a designed area to what may be covered: open ground only, inside the cell box."""
    sf, box = _classes(cell)
    g = g.intersection(box)
    if g.is_empty:
        return None
    bad = shapely.union_all([v for k, v in sf.items() if k not in _GROUNDY])
    out = g.difference(bad)
    return out if not out.is_empty else None


def _ok(cell, x, y, pad=0.5):
    """A free standing spot: outside buildings, lanes, kerbs and mapped paths."""
    if R.in_lane(x, y, 0.25):
        return None
    sf, box = _classes(cell)
    if not box.contains(Point(x, y)):
        return None
    for k in ("building", "carriageway", "tram_bed", "steps", "parking", "pavement", "water", "path_paved"):
        v = sf.get(k)
        if v is not None and not v.is_empty and v.buffer(pad).contains(Point(x, y)):
            return None
    return ground(x, y) + 0.05


def _first_ok(cell, x, y, offs):
    for dx, dy in offs:
        xx, yy = x + dx, y + dy
        z = _ok(cell, xx, yy)
        if z is not None:
            return xx, yy, z
    return None


def _path(m, cell, pts, w, dz=0.025, step=2.0):
    """A worn dirt path people actually take, laid a few cm over the ground."""
    g = _free(cell, LineString(pts).buffer(w / 2, cap_style=2, join_style=1))
    if g is not None:
        m.drape("soil", g, dz, step)


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "carwash")
    # --- concrete apron around the car wash (wash bay court, north strip, east side)
    b = next((b for b in D.buildings if b.id == "w449454363"), None)
    if b is not None:
        apron = shapely.Polygon(b.ring).buffer(2.4, join_style=1)
        g = _free(cell, apron)
        if g is not None:
            m.drape("concrete", g, 0.05, 3.0)
        # wheel stops at the head of the wash bay, parallel to the south arm of the building
        for x, y in ((2741.5, -650.7), (2745.5, -651.3)):
            z = ground(x, y)
            m.box("concrete", (x, y, z + 0.06), (1.7, 0.24, 0.12), -8.0, color="#b9b4ab")
    # --- worn paths across the yard behind the offices, towards DKTs 13
    _path(m, cell, [(2718, -702.6), (2726, -705.6), (2734, -707.4), (2741.5, -708.2)], 1.8)
    _path(m, cell, [(2718, -702.6), (2714.2, -706.5), (2711.5, -710.5)], 1.5)


# ------------------------------------------------------------------ place
def place(cell):
    # --- a car in the wash bay and one waiting along the north face
    for name, x, y, rot in (("vehicles/logan", 2743.2, -648.6, 270.0), ("vehicles/hatch", 2731.2, -645.4, -8.0)):
        p = _first_ok(cell, x, y, ((0, 0), (0, -1), (1, 0), (-1, 0)))
        if p:
            yield name, p[0], p[1], p[2], rot, 1.0
    # --- bench by the path junction under the trees, steel bin at the far end
    p = _first_ok(cell, 2715.2, -713.6, ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)))
    if p:
        yield "furniture/bench_iron", p[0], p[1], p[2], 177.0, 1.0
    p = _first_ok(cell, 2739.5, -706.8, ((0, 0), (1, 0), (0, -1)))
    if p:
        yield "furniture/bin_steel", p[0], p[1], p[2], 200.0, 1.0