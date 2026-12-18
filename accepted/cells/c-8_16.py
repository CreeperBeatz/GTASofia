"""c-8_16: NW edge of the Krasno Selo slope - the Lyuben Karavelov building college
school on a terrace, a yard of warehouses and a garage co-op behind it.

What the shared modules leave empty: the school sits 3-4 m above the ground on the
downhill (west/south) side, so its ground floor reads as a blank band - a concrete
terrace wall with a maintenance path along the base fixes that; worn dirt paths
between the garage rows and the warehouse yard; gravel aprons in front of the hall
doors; the entrance plaza under the campus trees with boards, bikes and lights.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as SBox
from ks import D, ground, rng
from ks import roads as R

SCHOOL = "w167324844"

# worn dirt paths people actually take: road -> school terrace, garage rows,
# warehouse yard shortcuts.  short strips, 1.2-1.8 m wide.
PATHS = [
    ([(-3331, 1731), (-3330, 1745), (-3331, 1757)], 1.6),      # road up to the school
    ([(-3348, 1743), (-3352, 1752), (-3356, 1762), (-3360, 1772)], 1.4),  # road -> west terrace
    ([(-3296, 1668), (-3290, 1672), (-3284, 1676), (-3279, 1678)], 1.5),  # garage row lane
    ([(-3300, 1666), (-3308, 1664), (-3316, 1662), (-3324, 1660)], 1.5),
    ([(-3325, 1672), (-3322, 1680), (-3318, 1690), (-3315, 1698)], 1.3),  # yard north
    ([(-3262, 1726), (-3258, 1736), (-3255, 1746), (-3253, 1756)], 1.4),  # hall doors -> road
]
GRAVEL = [                                     # aprons in front of hall / garage doors
    SBox(-3344, 1632, -3292, 1640),            # w167323665 south face
    SBox(-3242, 1652, -3192, 1659),            # w167324684 south face
    SBox(-3302, 1656, -3288, 1662),            # garage rows west
    SBox(-3372, 1648, -3360, 1656),            # w167324520 east face
]
PLAZA = SBox(-3263, 1761, -3252, 1774)         # school entrance plaza, east facade across the road loop


def _hs(cell):
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(40)
    return [b.poly() for b in D.buildings if b.poly().intersects(near)]


def _free(x, y, hs, pad=.5):
    if R.in_lane(x, y, pad):
        return False
    p = Point(x, y)
    return not any(g.buffer(-.3).contains(p) for g in hs)


def build(cell, m, lod):
    if lod > 0:
        return
    bx = shapely.box(*D.cells[cell]["bounds"]); bxs = bx.bounds
    # ---- school terrace: concrete retaining wall + maintenance path on the
    # downhill faces (ground more than 2.2 m below the floor level, and not
    # with the service road right at the facade)
    b = D.by_id[SCHOOL]
    for e in b["edges"]:
        i = e["i"]
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        nx, ny = e["normal"]
        if (e.get("road_dist") or 99) < 6:
            continue
        d0 = b.zg - ground(*p)
        d1 = b.zg - ground(*q)
        if min(d0, d1) < 2.2:
            continue
        if max(p[1], q[1]) > bxs[3] - 1 or min(p[0], q[0]) < bxs[0] + 1:
            continue                            # terrace ends belong to the neighbour cell
        a = (p[0] + nx * .35, p[1] + ny * .35)
        c = (q[0] + nx * .35, q[1] + ny * .35)
        L = math.hypot(c[0] - a[0], c[1] - a[1])
        if L < 1.2:
            continue
        mx, my = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
        gtop = b.zg - .6
        gbot = min(ground(*a), ground(*c)) - .3
        if gtop - gbot < .5:
            continue
        m.box("concrete", (mx, my, (gtop + gbot) / 2), (L, .3, gtop - gbot),
              rot=math.degrees(math.atan2(c[1] - a[1], c[0] - a[0])), color="#b0aca0")
        # maintenance path hugging the wall
        g = LineString([(p[0] + nx * .1, p[1] + ny * .1), (q[0] + nx * .1, q[1] + ny * .1)]).buffer(1.1, cap_style=2).intersection(bx)
        m.drape("paving", g, .10, 2, "#c8c4ba")
    # ---- entrance plaza and worn paths
    m.drape("paving", PLAZA.intersection(bx), .13, 2, "#c8c4ba")
    for pts, w in PATHS:
        m.drape("soil", LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(bx), .07, 3, "#b6c8d8")
    for g in GRAVEL:
        m.drape("gravel", g.intersection(bx), .07, 2, "#a89a83")


def place(cell):
    out = []
    hs = _hs(cell)
    r = rng(cell, "place")
    # campus trees: boards, benches, bins, bikes under the plane trees
    for name, x, y, rot in [
        ("furniture/info_board", -3256, 1770, 270),
        ("furniture/bench", -3259, 1772, 0),
        ("furniture/bench", -3255, 1764, 90),
        ("furniture/bike_rack", -3260, 1763, 60),
        ("furniture/bike_rack", -3257, 1762, 65),
        ("furniture/bin_steel", -3254, 1768, 0),
    ]:
        if _free(x, y, hs, .4):
            out.append((name, x, y, ground(x, y) + .13, rot, 1.0))
    # terrace benches where the path meets the wall
    for x, y, rot in [(-3358, 1764, 200), (-3334, 1756, 180)]:
        if _free(x, y, hs, .4):
            out.append(("furniture/bench", x, y, ground(x, y) + .10, rot, 1.0))
    # yard lighting along the service roads
    for x, y in [(-3326, 1727), (-3334, 1747), (-3352, 1752), (-3290, 1666), (-3272, 1758), (-3260, 1762), (-3320, 1690)]:
        if _free(x, y, hs, .6):
            out.append(("lights/lamp_park", x, y, ground(x, y), r.uniform(0, 360), 1.0))
    # waste containers and bags by the hall doors
    for name, x, y, rot in [
        ("furniture/container", -3336, 1636, 12),
        ("furniture/container_green", -3330, 1636, 8),
        ("furniture/trashbag", -3327, 1637, 0),
        ("furniture/container", -3238, 1655, -12),
    ]:
        if _free(x, y, hs, .5):
            out.append((name, x, y, ground(x, y) + .07, rot, 1.0))
    # parked work vans and a car, noses to the walls, out of the lanes
    for name, x, y, rot in [
        ("vehicles/ducato", -3300, 1638, 190),
        ("vehicles/hatch", -3296, 1639, 185),
        ("vehicles/ducato", -3236, 1656, 350),
        ("vehicles/minivan", -3364, 1652, 80),
    ]:
        if _free(x, y, hs, .5):
            out.append((name, x, y, ground(x, y) + .02, rot, 1.0))
    return out