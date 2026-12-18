"""c36_-7: the pond park west of Акад. Боян Петканчин, the courtyard of the 9-и блок
(Faculty of Transport) and the foot of tower 7А.

The U-shaped faculty block leaves a yard to the north that reads as empty mown grass
on the renders; people cross it diagonally from the service road to the entrance, so
build() wears a soil desire line and two sitting spots into it. Tower 7А gets a bench
and a bin at its footway-side corner, the mapped shelter stop 0801 a bin and a rack,
and the pond bank a bench looking at the water. The two mapped houses on Боян
Петканчин get a worn patch at their doors, nothing more - they are houses, not
institutions.
"""
import math
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from ks import ground, rng, surfaces, cell_box
from ks import roads as RO

# ---- furniture: (prop, x, y, rot_deg, surface class for the z offset)
BENCHES = (("furniture/bench_iron", 5512.0, -2822.0, 90.0, "yard"),    # 9-и блок court
           ("furniture/bench_iron", 5522.0, -2826.0, 90.0, "yard"),
           ("furniture/bench", 5505.0, -2825.0, 0.0, "grass"),
           ("furniture/bench_iron", 5560.0, -2945.0, 180.0, "yard"),   # tower 7А foot
           ("furniture/bench_iron", 5545.0, -2905.0, 90.0, "yard"),    # stop 0801
           ("furniture/bench", 5460.0, -2908.0, 180.0, "bare"))        # pond bank, water at west
BINS = ((5508.0, -2828.0, "grass"), (5508.0, -2816.0, "yard"),
        (5563.0, -2943.0, "yard"), (5549.0, -2903.0, "pavement"))
RACKS = ((5543.0, -2902.0, "yard"),)
BOARDS = ((5516.0, -2830.0, 90.0, "yard"),)     # faculty notice board at the court

# ---- worn ground, one entry per cluster: (material, paths (pts, half width), blobs)
# ---- everything of a cluster is unioned into ONE drape, so no two surfaces share a plane
CLUSTERS = (
    {"mat": "soil", "path": (((5520.0, -2845.0), (5516.0, -2832.0), (5512.0, -2822.0), (5508.0, -2816.0)), .7),
     "blobs": ((5512.0, -2823.0, 1.4),)},                                 # service road -> court
    {"mat": "soil", "path": None, "blobs": ((5560.0, -2946.0, 1.3),)},    # tower 7А sitting spot
    {"mat": "soil", "path": None,
     "blobs": ((5460.0, -2907.5, 1.1), (5457.5, -2911.0, 1.0), (5461.5, -2950.0, 1.0))},  # pond bank
)
MAT_DZ = {"soil": .09}
MAT_COLOR = {}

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
        yield "furniture/bike_rack", x, y, ground(x, y) + _DZ[cl], 90.0, 1.0