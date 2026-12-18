"""c21_16 - Centre/Triaditsa: streets and courtyards.

A dense interwar perimeter-block quarter. What the streets get from this file:

  * cafe terraces  - small round tables and chairs on the pavement in front of the
    named cafes (Teatopia, Vineria, Social Cafe, Franco di Roma, ...), placed on the
    street-facing edge only, never in a traffic lane
  * Vitosha promenade - cast-iron benches and steel bins along the pedestrian
    boulevard, with a couple of kerbed flowerbeds on the verge
  * greengrocer forecourt - a small paved plaza with a bench and a bin in front of
    the single-storey shop row on Uzundzhovska, where the frontage is bare grass
  * worn yard paths - gravel footpaths across the courtyard blocks, clipped to the
    yard so they never cross a building
  * clotheslines - poles with sagging lines and a few muted sheets, in the yards by
    the garage outbuildings on the east side

All geometry is deterministic (rng(cell, topic)); nothing stands in a traffic lane.
"""
import math
from shapely.geometry import Point, Polygon, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---------------------------------------------------------------- palettes
TABLE_TOP = ("#cfc9ba", "#c7cbd0", "#d7d3c5")           # sun-grey plastic / painted wood
CHAIR = ("#7a8894", "#8a6a52", "#5f7d6a", "#94685f", "#6a7480", "#847a5e")
CLOTH = ("#c8c4ba", "#b0584a", "#5a708c", "#c2b48e", "#7a8a72", "#d0ccc0")
SOIL_T = "#9a917e"
GRAVEL_T = "#c9c2b0"
PAVING_T = "#c6c2b8"
FLOWERS = ("#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b")
LEAF = ("#5c7a45", "#6a8a50", "#4f6b3c", "#7a9459")

PAVE = ("pavement", "path_paved", "cycleway")
PAVE_DZ = .13
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "grass": .06, "grass_dry": .06, "yard": .06, "wood": .06, "playground": .06,
      "flowerbed": .06, "path_unpaved": .02, "bare": .03, "industrial": .03}

CAFES = {"Teatopia", "Vineria", "Social Cafe", "Franco di Roma", "Leo Crepes",
         "Blue Taste Poke", "Cake Lab", "Pizza Lab", "my place"}


# ---------------------------------------------------------------- small helpers
def cls_at(S, x, y):
    """surface class covering (x, y), or None"""
    p = Point(x, y)
    for k, g in S.items():
        if g is not None and g.contains(p):
            return k
    return None


def zpad(x, y, cls):
    return float(ground(x, y)) + DZ.get(cls, .02)


def parts(g):
    if g is None or g.is_empty:
        return []
    return [p for p in (g.geoms if g.geom_type.startswith("Multi") else [g])
            if p.geom_type == "Polygon" and p.area > .5]


def blob(cx, cy, rx, ry, rr, n=13, wob=.35):
    a0 = rr.uniform(0, 2 * math.pi)
    pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        w = 1 + wob * (rr.random() * 2 - 1)
        pts.append((cx + rx * w * math.cos(a), cy + ry * w * math.sin(a)))
    return Polygon(pts)


def dbl(m, mat, A, B, C, D, color=None):
    """double-sided quad from 4 corners (x, y, z)"""
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


def clump(m, x, y, z, w, h, color):
    """two crossed double-sided quads: a flower / shrub clump"""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot)
        dx, dy = ca * w / 2, sa * w / 2
        dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z),
            (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


# ---------------------------------------------------------------- cafe terraces
def terrace(m, S, mx, my, nx, ny, ex, ey, L, rr):
    """round table + two chairs, table line along edge dir (ex, ey), normal (nx, ny)"""
    n = min(3, max(1, int((L - 3.0) // 2.3) + 1))
    span = (n - 1) * 2.3
    top_col = rr.choice(TABLE_TOP)
    for k in range(n):
        t = -span / 2 + k * 2.3 + rr.uniform(-.12, .12)
        cx, cy = mx + ex * t + nx * 1.8, my + ey * t + ny * 1.8
        cls = cls_at(S, cx, cy)
        # the surface class is authoritative: narrow Sofian pavements sit inside
        # the lane polygon, so only a true non-paved surface kills the table
        if cls not in PAVE:
            continue
        z = zpad(cx, cy, cls)
        # table: foot disc + pedestal + round top
        m.revolve("flat", [(.02, .0), (.20, .0), (.20, .03), (.02, .03)],
                  (cx, cy, z), 10, "#3e4245")
        m.tube("metal_dark", [(cx, cy, z), (cx, cy, z + .71)], .038, 6, "#3e4245")
        m.revolve("flat", [(.02, .71), (.44, .71), (.44, .75), (.02, .75)],
                  (cx, cy, z), 12, top_col)
        for side in (1, -1):                        # chairs facing the table,
            ax, ay = cx + ex * side * .85, cy + ey * side * .85   # along the edge
            ca2 = cls_at(S, ax, ay)
            if ca2 not in PAVE:
                continue
            za = zpad(ax, ay, ca2)
            rot = math.degrees(math.atan2(-side * ey, -side * ex))   # back away from table
            col = rr.choice(CHAIR)
            m.box("plastic", (ax, ay, za + .435), (.38, .38, .035), rot=rot, color=col)
            bx, by = ax - ex * side * .185, ay - ey * side * .185
            m.box("plastic", (bx, by, za + .66), (.04, .38, .42), rot=rot, color=col)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
                    lx = ax + ca * sx * .15 - sa * sy * .15
                    ly = ay + sa * sx * .15 + ca * sy * .15
                    m.box("metal_dark", (lx, ly, za + .21), (.028, .028, .42), color="#3a3d40")


def terraces(cell, m, S, rr):
    for b in D.in_cell("buildings", cell):
        names = {p.get("name") for p in (b.get("pois") or ()) if isinstance(p, dict)} - {None}
        if not (names & CAFES):
            continue
        ring = b["ring"]
        for e in b["edges"]:
            if e.get("party", 0) > .5 or not e.get("road_dist") or e["road_dist"] > 16:
                continue
            i = e["i"]
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            if L < 4:
                continue
            ex, ey = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            nx, ny = e["normal"]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            terrace(m, S, mx, my, nx, ny, ex, ey, L, rr)


# ---------------------------------------------------------------- flowerbeds
def flowerbed(m, cx, cy, rx, ry, rr):
    poly = blob(cx, cy, rx, ry, rr)
    m.sweep("kerb", [(-.07, 0), (.07, 0), (.07, .16), (-.07, .16)],
            list(poly.exterior.coords), closed=True,
            z=lambda xs, ys: ground(xs, ys) + .0, caps=False, color="#b3aea6")
    m.drape("soil", poly, .09, 4, SOIL_T)
    inner = poly.buffer(-.25)
    x0, y0, x1, y1 = inner.bounds
    for _ in range(9):
        x, y = rr.uniform(x0, x1), rr.uniform(y0, y1)
        if not inner.contains(Point(x, y)):
            continue
        z = float(ground(x, y)) + .09
        if rr.random() < .55:
            clump(m, x, y, z, rr.uniform(.4, .7), rr.uniform(.25, .45), rr.choice(LEAF))
        else:
            clump(m, x, y, z, rr.uniform(.35, .6), rr.uniform(.2, .35), rr.choice(FLOWERS))


def beds(cell, m, S, rr):
    # two beds on the Vitosha promenade verge + one at the greengrocer forecourt
    spots = [(2585.5, 1633.0), (2588.0, 1662.0), (2483.5, 1673.0)]
    for cx, cy in spots:
        cls = cls_at(S, cx, cy)
        if cls in ("grass", "yard", "grass_dry", None) and not R.in_lane(cx, cy, 1.2):
            flowerbed(m, cx, cy, rr.uniform(1.3, 1.9), rr.uniform(.9, 1.3), rr)


# ---------------------------------------------------------------- greengrocer forecourt
def plaza(m, S, rr):
    """small paved apron on the grass south of the single-storey shop row"""
    target = None
    for p in parts(S.get("grass")):
        c = p.representative_point()
        if 2470 < c.x < 2492 and 1668 < c.y < 1682:
            target = p
            break
    if target is None or target.area < 20:
        return
    poly = blob(2479.5, 1675.5, 6.0, 4.0, rr, wob=.25).intersection(target)
    if poly.is_empty or poly.area < 25:
        return
    m.drape("paving", poly, .09, 6, PAVING_T)
    if poly.area > 60:                                # a worn sweep towards the door
        worn = blob(2481.0, 1680.0, 2.6, 1.6, rr, wob=.4).intersection(poly)
        if worn.area > 8:
            m.drape("paving_slab", worn, .105, 6, "#b8b4ac")


# ---------------------------------------------------------------- worn yard paths
YARD_PATHS = [
    ([(2437.5, 1611), (2434, 1621), (2431, 1632)], 1.5),
    ([(2472, 1680), (2468, 1688), (2465, 1696)], 1.6),
    ([(2578, 1727), (2572, 1734), (2567, 1741)], 1.7),
    ([(2593, 1625), (2590, 1632)], 1.3),
    ([(2409, 1747), (2405, 1755)], 1.4),
    ([(2529, 1777), (2524, 1782)], 1.3),
]


def yard_paths(cell, m, S, rr):
    yards = unary_union(parts(S.get("yard"))) if S.get("yard") is not None else None
    if yards is None:
        return
    for pts, w in YARD_PATHS:
        ln = LineString(pts)
        piece = ln.intersection(yards.buffer(.4))
        if piece.is_empty or piece.length < 3:
            continue
        for q in (piece.geoms if piece.geom_type.startswith("Multi") else [piece]):
            if q.geom_type == "LineString" and q.length > 2.5:
                m.ribbon("gravel", list(q.coords), w * rr.uniform(.9, 1.1),
                         lambda xs, ys: ground(xs, ys) + .075, GRAVEL_T)


# ---------------------------------------------------------------- clotheslines
def clothesline(m, A, B, rr, n=3):
    ax, ay = A
    bx, by = B
    az, bz = float(ground(ax, ay)), float(ground(bx, by))
    H = 2.15
    for (x, y, z) in ((ax, ay, az), (bx, by, bz)):
        m.tube("metal_dark", [(x, y, z), (x, y, z + H)], .035, 5, "#4a4e52")
    L = math.hypot(bx - ax, by - ay)
    pts = []
    for i in range(5):
        t = i / 4
        sag = .18 * math.sin(math.pi * t)
        pts.append((ax + (bx - ax) * t, ay + (by - ay) * t,
                    az + (bz - az) * t + H - sag))
    m.tube("metal", pts, .006, 4, "#55585c")
    ca, sa = (bx - ax) / L, (by - ay) / L
    for k in range(n):
        t = rr.uniform(.15, .85)
        x = ax + (bx - ax) * t
        y = ay + (by - ay) * t
        i = min(3, int(t * 4))
        z = pts[i][2] - .01
        w = rr.uniform(.28, .38) * 2                  # sheet width across the line
        h = rr.uniform(.55, .95)
        x0, y0 = x - ca * w / 2, y - sa * w / 2
        x1, y1 = x + ca * w / 2, y + sa * w / 2
        dbl(m, "fabric", (x0, y0, z), (x1, y1, z), (x1, y1, z - h), (x0, y0, z - h),
            rr.choice(CLOTH))


def lines(cell, m, S, rr):
    # yards by the garage outbuildings on the east side
    spots = [((2586.5, 1663.0), (2593.0, 1660.5)), ((2591.0, 1726.0), (2596.5, 1728.5))]
    for A, B in spots:
        ca, cb = cls_at(S, *A), cls_at(S, *B)
        if ca in ("yard", "grass", "bare", None) and cb in ("yard", "grass", "bare", None):
            if not R.in_lane(*A, .5) and not R.in_lane(*B, .5):
                clothesline(m, A, B, rr, n=rr.choice((2, 3, 3)))


# ---------------------------------------------------------------- entry points
def build(cell, m, lod):
    S = surfaces(cell)
    rr = rng(cell, "streets")
    if lod:
        # far view: only the flat ground stories (paths, plaza, beds), no furniture
        yard_paths(cell, m, S, rr)
        plaza(m, S, rr)
        return
    terraces(cell, m, S, rng(cell, "cafes"))
    plaza(m, S, rr)
    yard_paths(cell, m, S, rr)
    beds(cell, m, S, rng(cell, "beds"))
    lines(cell, m, S, rng(cell, "lines"))


def place(cell):
    """benches / bins / bike racks that the OSM data does not carry"""
    S = surfaces(cell)
    rr = rng(cell, "walk")
    # ---- benches + bins along the Vitosha pedestrian boulevard
    prom = None
    for rec in D.in_cell("roads", cell):
        if rec["kind"] == "pedestrian" and len(rec["pts"]) > 1:
            ln = LineString([(p[0], p[1]) for p in rec["pts"]])
            if prom is None or ln.length > prom.length:
                prom = ln
    if prom is not None:
        seg = prom.intersection(sbox(2400, 1600, 2600, 1800))   # walk the in-cell stretch
        if not seg.is_empty:
            for q in (seg.geoms if seg.geom_type.startswith("Multi") else [seg]):
                if q.geom_type != "LineString" or q.length < 20:
                    continue
                n = int(q.length // 24)
                for k in range(n + 1):
                    s = 4 + k * 24 + rr.uniform(-3, 3)
                    if s > q.length - 4:
                        break
                    p = q.interpolate(s)
                    p2 = q.interpolate(min(s + 1.0, q.length))
                    tx, ty = p2.x - p.x, p2.y - p.y
                    tl = math.hypot(tx, ty) or 1
                    tx, ty = tx / tl, ty / tl
                    nx, ny = -ty, tx
                    for side in (1, -1):             # try both verges, take the first that fits
                        bx, by = p.x + nx * side * 2.3, p.y + ny * side * 2.3
                        cls = cls_at(S, bx, by)
                        if cls not in PAVE and cls not in ("grass", "yard"):
                            continue
                        if R.in_lane(bx, by, .6):
                            continue
                        z = zpad(bx, by, cls)
                        rot = math.degrees(math.atan2(p.y - by, p.x - bx)) + rr.uniform(-6, 6)
                        yield "furniture/bench_iron", bx, by, z, rot, rr.uniform(.95, 1.05)
                        # bin one step further along the street
                        gx, gy = bx + tx * 1.6, by + ty * 1.6
                        if not R.in_lane(gx, gy, .5):
                            yield "furniture/bin_steel", gx, gy, zpad(gx, gy, cls), 0.0, 1.0
                        break

    # ---- bench + bin beside the Casita playground
    for bx, by, fx, fy in ((2483.0, 1608.5, 2486, 1602), (2489.5, 1607.0, 2486, 1602)):
        cls = cls_at(S, bx, by)
        if cls in PAVE + ("grass", "yard", "playground") and not R.in_lane(bx, by, .6):
            yield "furniture/bench_iron", bx, by, zpad(bx, by, cls), \
                math.degrees(math.atan2(fy - by, fx - bx)) + rr.uniform(-5, 5), 1.0
    gx, gy = 2485.2, 1608.8
    cls = cls_at(S, gx, gy)
    if cls in PAVE + ("grass", "yard") and not R.in_lane(gx, gy, .5):
        yield "furniture/bin_steel", gx, gy, zpad(gx, gy, cls), 0.0, 1.0

    # ---- greengrocer forecourt furniture
    bx, by = 2478.0, 1674.0
    cls = cls_at(S, bx, by)
    if cls and not R.in_lane(bx, by, .6):
        yield "furniture/bench_iron", bx, by, zpad(bx, by, cls), math.degrees(math.atan2(1670 - by, 2481 - bx)), 1.0
    gx, gy = 2481.5, 1674.5
    cls = cls_at(S, gx, gy)
    if cls and not R.in_lane(gx, gy, .5):
        yield "furniture/bin_steel", gx, gy, zpad(gx, gy, cls), 0.0, 1.0

    # ---- bike racks on the pavements by the two big terraces
    for bx, by, rot in ((2508.5, 1769.5, 112.0), (2529.5, 1776.5, 22.0)):
        cls = cls_at(S, bx, by)
        if cls in PAVE and not R.in_lane(bx, by, 1.3):
            yield "furniture/bike_rack", bx, by, zpad(bx, by, cls), rot + rr.uniform(-4, 4), 1.0