"""c52_13 — the three-floor brick depot by the rail corridor: a loading court in
the U of the building, worn dirt where the trucks turn, the gate off Mimi
Balkanska with its bins. No new buildings, only ground wear and yard clutter.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c52_13"

WORN_DZ = .09            # worn dirt stands above the grass sheet (.06)
SLAB_DZ = .10            # the loading slab, a little above everything around
GATE = (8687.25, 1142.95)          # the mapped gate off Mimi Balkanska
DEPOT = (8704, 1051)               # centre of the U, towards the loading court


def _box(cell):
    return SBox(*D.cells[cell]["bounds"])


def _blob(cx, cy, rx, ry, ang, rr, n=9):
    a0 = rr.uniform(0, 2 * math.pi)
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad = 1 + rr.random() * .5 - .25
        x, y = rx * rad * math.cos(a), ry * rad * math.sin(a)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return Polygon(pts)


def _wear(cell, m, polys, lod):
    """Worn dirt only on unsealed ground: never on parking, pavement or road."""
    S = surfaces(cell)
    ok = None
    for k in ("grass", "grass_dry", "wood", "bare", "yard", "soil", "gravel"):
        g = S.get(k)
        if g is None or g.is_empty: continue
        ok = g if ok is None else ok.union(g)
    if ok is None: return
    step = 4. if lod == 0 else 8.
    for p in polys:
        if p.is_empty: continue
        q = p.intersection(_box(cell)).intersection(ok)
        if q.is_empty or q.area < .5: continue
        m.drape("soil", q, WORN_DZ, step)


def build(cell, m, lod):
    rr = rng(cell, "wear")
    polys = []
    # truck ruts: from the gate path into the U, around the east yard
    polys.append(LineString([(8690, 1120), (8688, 1096), (8684, 1072), (8688, 1056), (8700, 1046),
                             (8722, 1040), (8744, 1041), (8760, 1046)]).buffer(1.3, cap_style=2))
    polys.append(LineString([(8694, 1118), (8692, 1096), (8688, 1072), (8692, 1056), (8704, 1048),
                             (8724, 1043), (8746, 1044), (8762, 1049)]).buffer(.7, cap_style=2))
    # turning yard east of the depot, the apron along the north facade and
    # the worn strip by the west wing
    polys.append(_blob(8750, 1048, 20, 14, .3, rr))
    polys.append(_blob(8718, 1094, 16, 5, .1, rr))
    polys.append(_blob(8689, 1140, 3.2, 2.2, .6, rr))       # worn at the gate itself
    # the loading slab down the service slit on the north-west wall; the worn
    # dirt must never lie under it (two sheets 1 cm apart would flicker)
    wall = LineString([(8698.1, 1080.8), (8691.6, 1061.2), (8686.7, 1054.2), (8684.4, 1055.0)])
    depot = [b for b in D.in_cell("buildings", cell) if b["id"] == "w1116088625"][0].poly()
    slab = wall.buffer(1.7, cap_style=2).difference(depot).intersection(_box(cell))
    blocked = depot.union(slab)
    polys = [p.difference(blocked) for p in polys]
    _wear(cell, m, polys, lod)
    m.drape("concrete", slab, SLAB_DZ, 8., color="#a9a49b")


def place(cell):
    g = ground
    # bins at the gate, either side of the drive
    yield "furniture/bin_steel", 8689.8, 1145.6, g(8689.8, 1145.6), 0, 1.0
    yield "furniture/bin_steel", 8683.0, 1147.5, g(8683.0, 1147.5), 0, 1.0
    # a container and bags in the truck yard
    yield "furniture/container", 8750, 1038, g(8750, 1038), 16, 1.0
    yield "furniture/trashbag", 8740, 1041, g(8740, 1041), 0, 1.0
    yield "furniture/trashbag", 8748, 1047, g(8748, 1047), 0, 1.0
    # kerb protection at the mouth of the loading slit and at the yard edge
    for (x, y) in ((8696.5, 1082.6), (8700.2, 1082.2), (8762, 1052)):
        yield "furniture/bollard", x, y, g(x, y), 0, 1.0
    # two work vehicles: one in the slit, one in the yard
    yield "vehicles/ducato", 8690, 1064, g(8690, 1064), 62, 1.0
    yield "vehicles/minivan", 8742, 1046, g(8742, 1046), 90, 1.0