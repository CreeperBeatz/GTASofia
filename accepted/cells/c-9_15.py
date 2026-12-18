"""c-9_15: warehouse base north of bul. Президент Линкълн.
Three sheet-metal halls on a paved yard, one old house at the SE corner.
What the shared modules leave empty: worn dirt paths people take between the
house and the road and towards the tree row, a gravel pad for the waste
containers west of the road bend, yard lighting, parked work vans.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as SBox
from ks import Mesh, D, ground, rng
from ks import roads as R

# ---- worn paths: short strips people actually take ----
PATHS = [
    # house gate -> service road
    [(-3408, 1408), (-3409, 1413)],
    # house gate -> towards the tree row at the south edge
    [(-3408, 1408), (-3416, 1406), (-3428, 1405), (-3440, 1404), (-3448, 1404)],
]


def _path_poly(pts, w):
    return LineString(pts).buffer(w / 2, cap_style=2, join_style=2)


def _free(x, y, pad=.4):
    """not in a traffic lane, not inside a building"""
    if R.in_lane(x, y, pad): return False
    for b in D.buildings:
        if b.cell == "c-9_15" and b.poly().buffer(-.3).contains(Point(x, y)): return False
    return True


def build(cell, m, lod):
    if lod > 0: return
    r = rng(cell, "yard")
    # worn dirt paths, a couple of cm above the yard paving; cool tint keeps the
    # russet soil texture a quiet grey earth instead of a saturated brown ribbon
    for pts in PATHS:
        m.drape("soil", _path_poly(pts, 1.5), .08, 3, "#b6c8d8")
    # gravel pad for the waste containers, west of the road bend
    m.drape("gravel", SBox(-3488, 1488, -3476, 1497), .07, 2, "#a89a83")
    # concrete step at the house gate
    m.box("concrete", (-3409, 1410, ground(-3409, 1410) + .08), (1.8, 1.4, .16))


def place(cell):
    out = []
    r = rng(cell, "place")
    # work vans and a car in the yard, noses to the walls
    for name, x, y, rot in [
        ("vehicles/ducato", -3492, 1476, 49),
        ("vehicles/minivan", -3464, 1493, 55),
        ("vehicles/hatch", -3403, 1416, 161),
        ("vehicles/ducato", -3452, 1408, 178),
    ]:
        if _free(x, y, .5): out.append((name, x, y, ground(x, y) + .02, rot, 1.0))
    # waste containers on the gravel pad + bags that did not fit
    ang = math.radians(70)
    for i in range(3):
        x, y = -3486 + 1.6 * i * math.cos(ang), 1490 + 1.6 * i * math.sin(ang)
        if _free(x, y, .4):
            out.append(("furniture/container" if i != 2 else "furniture/container_green", x, y, ground(x, y) + .07, 70 + r.uniform(-4, 4), 1.0))
    for i in range(2):
        x, y = -3482 + r.uniform(-1.2, 1.2), 1496 + r.uniform(-.8, .8)
        if _free(x, y, .4): out.append(("furniture/trashbag", x, y, ground(x, y) + .07, r.uniform(0, 360), r.uniform(.8, 1.1)))
    # yard lighting at the free corners
    for x, y in [(-3405, 1450), (-3462, 1502), (-3430, 1440), (-3420, 1418), (-3444, 1442)]:
        if _free(x, y, .6): out.append(("lights/lamp_park", x, y, ground(x, y), r.uniform(0, 360), 1.0))
    return out