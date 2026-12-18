"""c41_-5 - the Въртопо valley edge of Mladost: the oak wood park, бл. 194 on its
north-east shoulder, the embassy at бул. Андрей Сахаров 48 and the two industrial
sheds by the boulevard. This file adds:
  - worn soil desire lines through the wood (from бл. 194 into the trees, from the
    forest road up to the embassy gate, a spur to the forest house and one down the
    grass strip to the sheds), clipped off the carriageway and the buildings,
  - a paved forecourt at the embassy door (its flags come from the public module),
  - four benches, three bins and a picnic table at the path nodes.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = cell_box("c41_-5")
_S = surfaces("c41_-5")
BLD = unary_union([Polygon(b["ring"]) for b in D.in_cell("buildings", "c41_-5")])
HARD = unary_union([_S[k] for k in ("carriageway", "pavement", "path_paved", "steps") if k in _S])
SOIL_C = "#bdb29a"
GRAVEL_C = "#c2bbaa"
SLAB_C = ("#d8d4cc", "#cfc9c0")
DZ = {"pavement": .13, "path_paved": .13, "yard": .06, "grass": .06, "wood": .06,
      "path_unpaved": .02, "bare": .03, "parking": .0, "carriageway": .0}

EMBASSY = next((b for b in D.in_cell("buildings", "c41_-5") if b["id"] == "w166109617"), None)
BLK194 = next((b for b in D.in_cell("buildings", "c41_-5") if b["id"] == "w671212396"), None)
SHEDS = [Polygon(b["ring"]) for b in D.in_cell("buildings", "c41_-5")
         if b["id"] in ("w436616002", "w436616004")]


def _cls(x, y):
    for n in ("building", "carriageway", "steps", "water", "cut", "pavement", "path_paved",
              "path_unpaved", "parking", "wood", "bare", "yard", "grass"):
        g = _S.get(n)
        if g is not None and g.contains(Point(x, y)):
            return n
    return None


def _ok(x, y, want=("pavement", "path_paved", "yard", "grass", "wood", "path_unpaved")):
    if R.in_lane(x, y, .35):
        return False
    if BLD.contains(Point(x, y)):
        return False
    return _cls(x, y) in want


def _z(x, y):
    return float(ground(x, y)) + DZ.get(_cls(x, y) or "grass", .06)


def _meander(pts, r, amp=2.2):
    """Jittered mid-points, so a worn line never reads as a ruler-straight ribbon."""
    out = [tuple(pts[0])]
    for a, b in zip(pts, pts[1:]):
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        w = min(amp, max(.8, .06 * L))
        out.append((mx - dy / L * r.uniform(-w, w), my + dx / L * r.uniform(-w, w)))
        out.append(tuple(b))
    return out


def _worn(m, pts, w, r, lod):
    """A worn soil footpath: meandered buffered line clipped off paved ground."""
    g = LineString(_meander(pts, r)).buffer(w / 2, cap_style=1, join_style=1).intersection(CELL).difference(HARD)
    if g.is_empty:
        return
    parts = [p for p in shapely.get_parts(g) if p.area >= 1.5]
    if not parts:
        return
    m.drape("soil", unary_union(parts), .08, 2.5 if lod == 0 else 6.0, r.choice((SOIL_C, "#b0a48c")))


def _apron(m, poly, buf, mat, dz, r, lod):
    g = poly.buffer(buf, join_style=2).difference(HARD).difference(BLD).intersection(CELL)
    if g.is_empty or g.area < .5:
        return
    m.drape(mat, g, dz, 3.0 if lod == 0 else 6.0, r.choice(SLAB_C) if mat == "paving_slab" else GRAVEL_C)


def build(cell, m, lod):
    r = rng(cell, "valley")
    # ---- desire lines through the wood -----------------------------------------
    _worn(m, [(6570, -2508), (6556, -2498), (6540, -2492), (6524, -2490), (6508, -2494)], 1.6, r, lod)   # бл.194 into the trees
    _worn(m, [(6566, -2512), (6552, -2522), (6542, -2534), (6536, -2546), (6533, -2552)], 1.3, r, lod)   # бл.194 to the embassy
    _worn(m, [(6534, -2594), (6530, -2578), (6528, -2560), (6529, -2548)], 1.7, r, lod)                   # forest road to the embassy gate
    _worn(m, [(6418, -2512), (6432, -2508), (6448, -2504), (6462, -2502)], 1.2, r, lod)                   # spur past the forest house
    _worn(m, [(6580, -2500), (6574, -2482), (6582, -2462), (6572, -2444), (6579, -2418)], 1.6, r, lod)   # down the grass strip to the sheds
    # ---- embassy: paved forecourt at the door side (the shared public module
    # already raises the Bulgarian and Libyan flags on poles here) ---------------
    if EMBASSY is not None:
        _apron(m, Polygon(EMBASSY["ring"]), 2.4, "paving_slab", .13, r, lod)
    # ---- gravel pads where the sheds stand -------------------------------------
    for s in SHEDS:
        _apron(m, s, 1.6, "gravel", .09, r, lod)


def place(cell):
    r = rng(cell, "place")
    out = []

    def add(n, x, y, rot, want=("pavement", "path_paved", "yard", "grass", "wood", "path_unpaved")):
        if not _ok(x, y, want):
            return
        out.append((n, x, y, _z(x, y), rot + r.uniform(-4, 4), 1.0))

    # benches at the path nodes, backs to the road they came from
    add("furniture/bench_iron", 6531.5, -2591.0, 95)        # forest road node, facing the wood
    add("furniture/bench_iron", 6529.0, -2542.0, 270)       # by the embassy gate
    add("furniture/bench_iron", 6566.0, -2507.0, 225)       # бл.194 corner, facing the desire line
    add("furniture/bench", 6468.0, -2558.0, 140)            # picnic lawn in the south-west glade
    # bins beside the same nodes
    add("furniture/bin_steel", 6533.5, -2590.0, 0)
    add("furniture/bin_steel", 6568.0, -2505.0, 0)
    add("furniture/bin_steel", 6472.0, -2561.0, 0)
    # one picnic table in the glade
    add("furniture/picnic_table", 6469.5, -2559.5, 30)
    return out