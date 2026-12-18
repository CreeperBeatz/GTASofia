"""c37_-7: the Свети Климент Охридски / 8-ми декември crossing cells.

What the map and the street pictures show here: a tower forecourt yard on the south
side of bl. 7 (the service road from the boulevard splits it), two bus stops on the
boulevard ("ж.к. Дървеница" 0800 and 1015), and the city forest starting right behind
the footway at y = -2910. Everything people leave traces of is worn ground, not new
paving: a desire line in the tower forecourt, a worn apron at the 0800 stop, and the
forest entrance where the footway meets the trees. build() lays those as thin soil /
gravel drapes clipped away from every hard surface - asphalt, paving, water, walls; place() puts the
furniture nobody mapped yet: benches and bins in the forecourt, a bin and a rack at
the stops, a wooden bench and a notice board at the forest edge.
"""
import math
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from ks import ground, rng, surfaces, cell_box
from ks import roads as RO

# ---- furniture: (prop, x, y, rot_deg, surface class for the z offset)
BENCHES = (("furniture/bench_iron", 5643.0, -2991.0, 180.0, "yard"),   # forecourt, looking at bl. 7
           ("furniture/bench_iron", 5650.0, -2993.0, 180.0, "yard"),
           ("furniture/bench", 5731.0, -2907.0, 270.0, "wood"),        # forest edge, looking back at the street
           ("furniture/bench_iron", 5769.0, -2946.0, 90.0, "yard"))    # stop 1015
BINS = ((5646.0, -2994.0, "yard"), (5654.0, -2991.0, "yard"),
        (5685.5, -2899.5, "yard"),               # stop 0800 (the tag says bin=yes)
        (5768.0, -2949.0, "pavement"))           # stop 1015
RACKS = ((5690.0, -2900.0, "pavement"),)         # stop 0800
BOARDS = ((5736.0, -2911.0, 270.0, "yard"),)     # forest notice board

# ---- worn ground, one entry per cluster: (material, paths (pts, half width), blobs)
# ---- everything of a cluster is unioned into ONE drape, so no two surfaces share a plane
CLUSTERS = (
    {"mat": "soil", "path": (((5640.0, -2995.0), (5646.0, -2990.5), (5652.0, -2990.0), (5656.0, -2988.0)), .7),
     "blobs": ((5646.5, -2992.0, 1.4),)},                                 # forecourt desire line
    {"mat": "soil", "path": (((5684.0, -2902.0), (5687.0, -2900.5), (5691.0, -2900.0), (5694.0, -2901.5)), .7),
     "blobs": ((5686.0, -2900.5, 1.3),)},                                 # 0800 apron
    {"mat": "gravel", "path": (((5729.0, -2909.0), (5733.0, -2913.0), (5737.0, -2917.0)), .8),
     "blobs": ((5732.0, -2911.0, 1.4),)},                                 # forest entrance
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
        yield "furniture/bike_rack", x, y, ground(x, y) + _DZ[cl], 90.0, 1.0