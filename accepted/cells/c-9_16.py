"""c-9_16: workshop and yard patch between the shop row and the grove edge.
Low halls, a ribbon office, retail boxes and four village houses. The shared
modules leave the yards empty: a worn path across them, container groups at
the halls, a transformer hut, fenced gardens and a clothes line at two houses,
parked cars, bins, yard lighting.
"""
import math
from shapely.geometry import Point, LineString, box as SBox
from ks import D, ground, rng
from ks import roads as R

PATH = [(-3592, 1786), (-3560, 1782), (-3530, 1778), (-3505, 1772), (-3480, 1762), (-3458, 1748), (-3435, 1740), (-3412, 1740)]
BRANCH = [(-3505, 1772), (-3500, 1767), (-3496, 1762)]
# soil texture is russet and a tint can only multiply it: a cool grey-blue tint
# keeps the worn path a quiet grey earth instead of a saturated brown ribbon
SOIL = "#b6c8d8"


def _free(x, y, pad=.4):
    if R.in_lane(x, y, pad): return False
    for b in D.buildings:
        if b.cell == "c-9_16" and b.poly().buffer(-.3).contains(Point(x, y)): return False
    return True


def _fence(m, pts, h=1.1):
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L // 2.5))
        for k in range(n + 1):
            x = x0 + (x1 - x0) * k / n; y = y0 + (y1 - y0) * k / n
            z = ground(x, y)
            m.tube("metal_dark", [(x, y, z), (x, y, z + h)], .04, 6)
        for hh in (.72, h - .08):
            m.tube("metal", [(x0, y0, ground(x0, y0) + hh), (x1, y1, ground(x1, y1) + hh)], .035, 6)


def _hut(m, x, y, rot=0.0):
    """small concrete transformer cabin MKTP: box, plinth, two steel doors, vents, sign"""
    z = ground(x, y)
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def P(u, v):  # local -> world
        return (x + u * ca - v * sa, y + u * sa + v * ca)
    m.box("concrete", (x, y, z + 1.25), (2.6, 1.7, 2.5), rot=rot, color="#b3aea4")
    m.box("concrete", (x, y, z + .06), (2.8, 1.9, .12), rot=rot, color="#a5a199")
    for su in (-1, 1):  # doors on the front (-v) side
        a, b = P(su * .62 - .55, -.87), P(su * .62 + .55, -.87)
        m.quad("metal_dark", (*a, z + .15), (*b, z + .15), (*b, z + 2.1), (*a, z + 2.1), color="#7c8286")
    for sv in (-1, 1):  # vent grilles on the sides
        a, b = P(.9 * sv * 0 + (sv * 1.31), -.6), P(sv * 1.31, .6)
        m.quad("metal_dark", (a[0], a[1], z + 1.5), (b[0], b[1], z + 1.5), (b[0], b[1], z + 2.1), (a[0], a[1], z + 2.1), color="#5a5f63")
    a, b = P(-.25, -.88), P(.25, -.88)   # yellow warning sign over the doors
    m.quad("flat", (*a, z + 2.15), (*b, z + 2.15), (*b, z + 2.45), (*a, z + 2.45), color="#d8b02c")


def build(cell, m, lod):
    if lod > 0: return
    r = rng(cell, "yard")
    m.drape("soil", LineString(PATH).buffer(.65, cap_style=2, join_style=2), .08, 3, SOIL)
    m.drape("soil", LineString(BRANCH).buffer(.6, cap_style=2, join_style=2), .08, 3, SOIL)
    # gravel pad for the containers at the long hall
    m.drape("gravel", SBox(-3518, 1747, -3506, 1756), .07, 2, "#a89a83")
    # transformer hut at the east yard corner
    _hut(m, -3420, 1735, rot=180)
    # fenced garden + clothes line of the long house at the south edge (m1652521672)
    _fence(m, [(-3488, 1667), (-3488, 1661), (-3462, 1661), (-3462, 1667)], 1.1)
    z0 = ground(-3475, 1663.5)
    for x in (-3478.5, -3471.5):
        m.tube("metal", [(x, 1663.5, ground(x, 1663.5)), (x, 1663.5, ground(x, 1663.5) + 2.1)], .03, 6)
    m.tube("metal_dark", [(-3478.5, 1663.5, z0 + 2.05), (-3471.5, 1663.5, z0 + 2.05)], .012, 4)
    m.quad("fabric", (-3477.4, 1663.5, z0 + 2.0), (-3475.6, 1663.5, z0 + 2.0), (-3475.6, 1663.5, z0 + 1.2), (-3477.4, 1663.5, z0 + 1.2), color="#c8c2b4")
    m.quad("fabric", (-3474.6, 1663.5, z0 + 2.0), (-3473.2, 1663.5, z0 + 2.0), (-3473.2, 1663.5, z0 + 1.35), (-3474.6, 1663.5, z0 + 1.35), color="#94897b")


def place(cell):
    out = []
    r = rng(cell, "place")
    # containers on the gravel pad
    ang = math.radians(95)
    for i in range(3):
        x, y = -3516 + 1.6 * i * math.cos(ang), 1750 + 1.6 * i * math.sin(ang)
        if _free(x, y, .4):
            out.append(("furniture/container" if i != 1 else "furniture/container_green", x, y, ground(x, y) + .07, 95 + r.uniform(-4, 4), 1.0))
    for i in range(2):
        x, y = -3512 + r.uniform(-1.2, 1.2), 1754 + r.uniform(-.8, .8)
        if _free(x, y, .4): out.append(("furniture/trashbag", x, y, ground(x, y) + .07, r.uniform(0, 360), r.uniform(.8, 1.1)))
    # bins and a bench at the path
    for x, y in [(-3548, 1777), (-3476, 1758), (-3424, 1742)]:
        if _free(x, y, .4): out.append(("furniture/bin_steel", x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0))
    if _free(-3480, 1750, .4): out.append(("furniture/bench_iron", -3480, 1750, ground(-3480, 1750) + .06, 8, 1.0))
    # cars parked along the two service roads
    for name, x, y, rot in [
        ("vehicles/hatch", -3544, 1786, 8),
        ("vehicles/saloon", -3526, 1784, 8),
        ("vehicles/wagon", -3596, 1730, 6),
        ("vehicles/compact", -3452, 1742, 12),
    ]:
        if _free(x, y, .5): out.append((name, x, y, ground(x, y) + .02, rot, 1.0))
    # yard lighting
    for x, y in [(-3455, 1740), (-3585, 1735), (-3430, 1760)]:
        if _free(x, y, .6): out.append(("lights/lamp_park", x, y, ground(x, y), r.uniform(0, 360), 1.0))
    return out