"""c12_21 - the Konstantin Velchkov metro corner: Park Evropa, the 1962 Ilinden tower
trio, the 1939 low blocks (5-9), the police station and the fuel station.

This file fills what the map does not name: worn gravel paths through the tower
courtyards and between the low blocks, flower beds with a low stone curb in the park,
a few benches under the park trees, a drinking fountain by the playground, clothes
lines in the 1939 block yards.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m)
PATH_W = 1.3
PATH_DZ = 0.09
BED_R = 2.6            # flower bed radius
BED_DZ = 0.14
CURB_H = 0.22
LINE_H = 1.9
LINE_L = 5.5

FLOWER = ("#b5493a", "#d9a92c", "#c76a8a", "#e0dccb", "#8a5ea8")


def _free(cell, kinds=("yard", "grass")):
    sf = surfaces(cell)
    gs = [g for k, g in sf.items() if k in kinds]
    if not gs:
        return None
    free = unary_union(gs)
    if "building" in sf:
        free = free.difference(sf["building"])
    return free


def _path(m, free, pts, w=PATH_W, dz=PATH_DZ, mat="gravel"):
    if free is None:
        return
    poly = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(free)
    if poly.is_empty or poly.area < 2:
        return
    m.drape(mat, poly, dz, step=2.0)


def flowerbed(m, free, x, y, r, rseed):
    """Round bed: soil draped over the grass, low stone curb ring, bushes with flowers."""
    poly = Point(x, y).buffer(r).intersection(free)
    if poly.is_empty:
        return
    m.drape("soil", poly, BED_DZ, step=2.0)
    ring = [pt for pt in Point(x, y).buffer(r).exterior.coords][:-1]
    z = ground(x, y) + 0.06
    m.sweep("kerb", [(-0.06, 0), (0.06, 0), (0.06, CURB_H), (-0.06, CURB_H)],
            ring, z=lambda xs, ys: ground(xs, ys) + 0.06, closed=True, color="#b3ac9c")
    rr = rng(rseed)
    for i in range(rr.randint(14, 18)):
        a = rr.uniform(0, 2 * math.pi); d = rr.uniform(0, r - 0.55) * 0.85
        fx, fy = x + d * math.cos(a), y + d * math.sin(a)
        s = rr.uniform(0.34, 0.52); h = rr.uniform(0.26, 0.44)
        m.box("plastic", (fx, fy, z + h / 2 + 0.03), (s, s, h), rot=rr.uniform(0, 90),
              color=rr.choice(("#5c7a45", "#66804d", "#54724a")))          # bush
        if rr.random() < 0.75:                                               # flowers on top
            m.box("plastic", (fx, fy, z + h + 0.06), (s * 0.7, s * 0.7, 0.14),
                  rot=rr.uniform(0, 90), color=rr.choice(FLOWER))


def clothesline(m, x, y, rot_deg, r, free=None):
    z = ground(x, y) + 0.06
    a = math.radians(rot_deg)
    ca, sa = math.cos(a), math.sin(a)
    if free is not None:                       # whole span must be on free ground
        line = LineString([(x - 0.5 * LINE_L * ca, y - 0.5 * LINE_L * sa),
                           (x + 0.5 * LINE_L * ca, y + 0.5 * LINE_L * sa)])
        if not free.contains(line.buffer(0.35, cap_style=2)):
            return False
    for s in (-0.5, 0.5):
        px, py = x + s * LINE_L * ca, y + s * LINE_L * sa
        m.tube("wood", [(px, py, z), (px + 0.03, py, z + LINE_H)], 0.045, 5)
    for h, sag in ((LINE_H - 0.12, 0.10), (LINE_H - 0.42, 0.13)):
        m.tube("metal_dark", [(x - 0.5 * LINE_L * ca, y - 0.5 * LINE_L * sa, z + h),
                              (x, y, z + h - sag),
                              (x + 0.5 * LINE_L * ca, y + 0.5 * LINE_L * sa, z + h)], 0.008, 4)
    if r.random() < 0.5:
        for t in r.sample([i / 8.0 for i in range(1, 8)], r.randint(1, 2)):
            u = (t - 0.5) * LINE_L
            fx, fy = x + u * ca, y + u * sa
            h = LINE_H - 0.12 - 0.10 * (1 - (2 * t - 1) ** 2)
            wdt = r.uniform(0.5, 0.8); lng = r.uniform(0.6, 1.0)
            col = r.choice(("#c8c2b2", "#9db2c0", "#c9a08a", "#e0dccb"))
            m.quad("fabric", (fx - wdt / 2 * ca, fy - wdt / 2 * sa, z + h),
                   (fx + wdt / 2 * ca, fy + wdt / 2 * sa, z + h),
                   (fx + wdt / 2 * ca - 0.05 * sa, fy + wdt / 2 * sa + 0.05 * ca, z + h - lng),
                   (fx - wdt / 2 * ca - 0.05 * sa, fy - wdt / 2 * sa + 0.05 * ca, z + h - lng), color=col)
    return True


def build(cell, m, lod):
    if lod > 0:
        return
    free = _free(cell)
    if free is None:
        return

    # ---------------- tower courts (blk 1/2/3, 1962): paths towards the park and the stops
    P = lambda pts: _path(m, free, pts)
    P([(655, 2632), (660, 2650), (662, 2666)])            # blk 1 -> between blocks
    P([(650, 2690), (656, 2706), (662, 2720)])            # blk 2 west
    P([(682, 2752), (676, 2740), (672, 2726)])            # blk 3 north
    P([(686, 2756), (690, 2740), (692, 2726)])

    # ---------------- 1939 low blocks (5-9) yards: worn paths + clothes lines
    P([(615, 2656), (618, 2676), (621, 2696)])
    P([(628, 2650), (626, 2672), (628, 2694)])
    for i, (x, y, rot) in enumerate([(606, 2664, 90), (606, 2692, 90), (606, 2718, 90), (633, 2652, 0)]):
        r = rng(cell, "line", i)
        clothesline(m, x, y, rot, r, free)

    # ---------------- Park Evropa: flower beds near the entrances and the playground
    beds = [(694, 2626, 2.2), (716, 2638, 2.6), (682, 2612, 2.2), (730, 2690, 2.0)]
    for i, (x, y, r_) in enumerate(beds):
        flowerbed(m, free, x, y, r_, (cell, "bed", i))


def place(cell):
    sf = surfaces(cell)
    free = _free(cell)
    r = rng(cell, "place")

    # benches under trees in the park, away from the mapped ones
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == cell and 674 < p["x"] < 739 and 2571 < p["y"] < 2718]
    park = sbox(674, 2571, 739, 2718)
    taken = [(702.8, 2600.1), (702.3, 2607.3), (701.4, 2604.3)]
    n = 0
    for p in trees:
        x, y = p["x"], p["y"]
        if not park.contains(Point(x, y)) or any(math.dist((x, y), t) < 8 for t in taken):
            continue
        bx, by = x + r.uniform(-2.5, 2.5), y + r.uniform(-2.5, 2.5)
        if not free.contains(Point(bx, by)) or R.in_lane(bx, by, 0.8):
            continue
        if any(math.dist((bx, by), t) < 3 for t in taken):
            continue
        taken.append((bx, by))
        rot = math.degrees(math.atan2(y - by, x - bx))     # bench faces its tree
        yield "furniture/bench", bx, by, ground(bx, by) + 0.06, rot, 1.0
        n += 1
        if n >= 5:
            break

    # drinking fountain by the playground
    pg = [a for a in D.in_cell("areas", cell) if a.get("kind") == "leisure=playground"]
    if pg:
        c = shapely.geometry.shape(Polygon(pg[0]["ring"])).centroid
        for dx, dy in ((-6, -4), (7, 3)):
            x, y = c.x + dx, c.y + dy
            if free.contains(Point(x, y)) and not R.in_lane(x, y, 0.8):
                yield "furniture/drinking_fountain", x, y, ground(x, y) + 0.06, r.uniform(0, 360), 1.0
                break