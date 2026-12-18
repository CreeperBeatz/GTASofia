"""c37_-6: the LTU (ТЗХ / Technical University) blocks, the house by the forest edge
and the two sheds deep in the wood north of the campus.

The campus yard between the three-storey blocks is mapped as plain grass and yard;
students sit on the footway edge and cross to the sheds through the trees, so build()
wears a gravel forest path from the yard edge to the sheds and soil patches where the
benches and the door stand. place() adds what the campus never got mapped: benches and
a bin in the court between w169382967 and w169382974, a bench, board and bin at the
east footway of w169383001, and a worn patch at the house door by the forest.
"""
import math
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from ks import ground, rng, surfaces, cell_box
from ks import roads as RO

# ---- furniture: (prop, x, y, rot_deg, surface class for the z offset)
BENCHES = (("furniture/bench_iron", 5632.0, -2654.0, 90.0, "yard"),       # campus court
           ("furniture/bench_iron", 5640.0, -2652.0, 90.0, "path_paved"),
           ("furniture/bench_iron", 5786.0, -2651.0, 0.0, "yard"))        # east footway of w169383001
BINS = ((5636.0, -2651.0, "yard"), (5790.0, -2650.0, "grass"))
RACKS = ((5798.0, -2648.0, "path_paved"),)
BOARDS = ((5645.0, -2656.0, 270.0, "yard"),        # campus notice board
          (5792.0, -2649.0, 0.0, "grass"))         # at the east footway

# ---- worn ground, one entry per cluster: (material, paths (pts, half width), blobs)
# ---- everything of a cluster is unioned into ONE drape, so no two surfaces share a plane
CLUSTERS = (
    {"mat": "gravel",
     "path": (((5620.0, -2722.0), (5632.0, -2728.0), (5644.0, -2734.0), (5654.0, -2740.0), (5657.0, -2742.0)), .7),
     "blobs": ()},                                              # yard edge -> sheds
    {"mat": "soil", "path": (((5603.0, -2683.0), (5603.0, -2688.0)), .7),
     "blobs": ((5603.0, -2685.0, 1.0),)},                       # house door
    {"mat": "soil", "path": None,
     "blobs": ((5636.0, -2653.0, 1.4), (5788.0, -2651.0, 1.2))},  # court + east footway spots
)
MAT_DZ = {"soil": .09, "gravel": .09}
MAT_COLOR = {"gravel": "#a89a83"}

_SF = {}


def _surfs(cell):
    if cell not in _SF:
        _SF[cell] = surfaces(cell)
    return _SF[cell]


_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "wood": .06, "bare": .02}

# ---- what the wear must never land on: the surfaces that render as asphalt,
# ---- concrete, water or roof, plus the lanes and the building walls
HARD = ("carriageway", "pavement", "path_paved", "path_unpaved", "parking",
        "water", "steps", "building")


def _keepoff(cell):
    """Hard surfaces near the cell, a little wider than themselves, plus the lanes."""
    sf = _surfs(cell)
    G = [sf[k].buffer(.15) for k in HARD if sf.get(k) is not None]
    near = cell_box(cell).buffer(60)
    G += [RO.line(r).buffer(r["width"] / 2 + .4, cap_style=2)
          for r in RO.drivable() if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    return unary_union(G) if G else Polygon()


def _blob(cx, cy, rad, r, n=9, wob=.35):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = rad * (1 + r.uniform(-wob, wob))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return Polygon(pts)


def build(cell, m, lod):
    r = rng(cell, "wear")
    off = _keepoff(cell)
    step = 2 if lod == 0 else 4
    for cl in CLUSTERS:
        parts = []
        if cl["path"] is not None:
            pts, w = cl["path"]
            g = LineString(pts).buffer(w, cap_style=1, join_style=2).difference(off)
            if not g.is_empty:
                parts.append(g)
        if lod == 0:
            for cx, cy, rad in cl["blobs"]:
                g = _blob(cx, cy, rad, r).difference(off)
                if not g.is_empty:
                    parts.append(g)
        g = unary_union(parts) if parts else None
        if g is None or g.is_empty or g.area < 1.0:
            continue
        m.drape(cl["mat"], g, MAT_DZ[cl["mat"]], step, MAT_COLOR.get(cl["mat"]))


def place(cell):
    for name, x, y, rot, cl in BENCHES:
        yield name, x, y, ground(x, y) + _DZ[cl], rot, 1.0
    for x, y, rot, cl in BOARDS:
        yield "furniture/info_board", x, y, ground(x, y) + _DZ[cl], rot, 1.0
    for x, y, cl in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + _DZ[cl], 35.0, 1.0
    for x, y, cl in RACKS:
        yield "furniture/bike_rack", x, y, ground(x, y) + _DZ[cl], 0.0, 1.0