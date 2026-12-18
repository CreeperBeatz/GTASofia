"""c17_-7, Krastova vada centre: courtyards of the small block group, worn paths,
parking entrances off the service lanes, a few benches and bins. Lod 0 only."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng

KERB = "#8f8d86"          # dusty concrete curb
SOIL = None               # gravel / soil materials carry their own colour


def _strip(m, mat, pts, w, dz):
    """A worn path: a buffered line draped on the terrain."""
    g = LineString(pts).buffer(w / 2.0, cap_style=2, join_style=1)
    m.drape(mat, g, dz, 1.0)


def _bed(m, cx, cy, L, W, h=0.35):
    """Low brick-edged flower bed in a courtyard: ring wall + soil inside."""
    z = ground(cx, cy)
    a, b = L / 2.0, W / 2.0
    outer = [(cx - a, cy - b), (cx + a, cy - b), (cx + a, cy + b), (cx - a, cy + b)]
    inner = [(cx - a + .12, cy - b + .12), (cx + a - .12, cy - b + .12), (cx + a - .12, cy + b - .12), (cx - a + .12, cy + b - .12)]
    m.prism("brick", outer, z - .1, z + h, holes=[inner], top=True)
    m.drape("soil", Polygon(inner), h - .12, 2.0)


def _clothes(m, p, q, h=2.0):
    """Two wooden poles with two wires between: the yard's clothes line."""
    (x0, y0), (x1, y1) = p, q
    L = math.hypot(x1 - x0, y1 - y0); ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    for (px, py) in (p, q):
        m.box("wood", (px, py, ground(px, py) + h / 2.0 - .05), (.09, .09, h))
    for dz in (h - .08, h - .55):
        m.box("metal_dark", (mx, my, ground(mx, my) + dz), (L, .015, .015), rot=ang)


def _park_entrance(m, x, y, along_deg):
    """Underground parking entrance at the head of a service lane: asphalt apron,
    low kerbs (tops under 0.2 m so cars read them as ground), an open barrier
    and a blue plate on a post.  Standing parts are pushed sideways until they
    are clear of the traffic lane and of any building."""
    from ks import roads as RO
    a = math.radians(along_deg)
    ux, uy = math.cos(a), math.sin(a)          # along the lane
    vx, vy = -uy, ux                            # across it
    g = ground(x, y)
    # half-width of the lane here (the checker's buffer is width/2 - 0.1)
    lane_half = 1.9
    for r in RO.drivable():
        if RO.line(r).distance(Point(x, y)) < 8:
            lane_half = max(lane_half, r["width"] / 2 - .1)
    # apron: 3.4 m across, 5.5 m along, draped flat on the ground
    hw, hl = 1.7, 2.75
    ring = [(x - ux * hl - vx * hw, y - uy * hl - vy * hw), (x + ux * hl - vx * hw, y + uy * hl - vy * hw),
            (x + ux * hl + vx * hw, y + uy * hl + vy * hw), (x - ux * hl + vx * hw, y - uy * hl + vy * hw)]
    m.drape("asphalt", Polygon(ring), .12, 2.0)
    off = lane_half + .35                        # kerb inner face, just outside the lane
    for s in (-1, 1):
        cx, cy = x + vx * s * off, y + vy * s * off
        m.box("concrete", (cx, cy, g + .075), (2 * hl, .3, .15), rot=along_deg)
    def free(px, py):
        if RO.in_lane(px, py, .2):
            return False
        for b in D.buildings:
            if b.poly().buffer(-.3).contains(Point(px, py)):
                return False
        return True
    def stand(s, back):
        """A point across the lane (side s) and `back` m along it, first spot
        whose whole 0.7 m footprint is clear of lanes and buildings, else None."""
        for k in range(12):
            o = off + .4 + .3 * k
            for sh in (back, back - .9, back + .9, back - 1.8, back + 1.8):
                px, py = x + vx * s * o - ux * sh, y + vy * s * o - uy * sh
                if all(free(px + dx, py + dy) for dx, dy in ((.35, 0), (-.35, 0), (0, .35), (0, -.35),
                       (.25, .25), (-.25, -.25), (.25, -.25), (-.25, .25))):
                    return px, py
        return None
    bp = stand(-1, 1.6)                          # barrier post, arm open upwards
    if bp:
        bx, by = bp
        m.box("metal_dark", (bx, by, g + .5), (.16, .16, 1.0))
        m.box("flat", (bx, by, g + .62), (.5, .1, .12), rot=along_deg)  # the arm housing
    sp = stand(1, -1.2)                          # sign post
    if sp:
        sx, sy = sp
        m.box("metal", (sx, sy, g + 1.25), (.07, .07, 2.5))
        m.box("flat", (sx, sy, g + 2.25), (.55, .06, .55), rot=along_deg + 90, color="#26549a")


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "details")
    # ---- courtyard of the block group at Йосиф Брадати 6А / 6Б (north-west)
    _strip(m, "gravel", [(1686, -2977), (1662, -2975), (1652, -2976)], 1.6, .12)
    _strip(m, "gravel", [(1662, -2975), (1659, -2987)], 1.4, .12)
    _strip(m, "gravel", [(1652, -2976), (1628, -2981)], 1.4, .12)
    _strip(m, "gravel", [(1662, -2975), (1668, -2973)], 1.2, .12)
    _bed(m, 1646, -2979, 3.0, 1.2)
    _bed(m, 1666, -2977.5, 3.0, 1.2)
    # ---- courtyard between the blocks at Стефан Дичев / Димитър Еленов (south-west)
    _strip(m, "gravel", [(1655, -2903), (1648, -2885), (1645, -2868)], 1.4, .12)
    _strip(m, "gravel", [(1648, -2885), (1645, -2875)], 1.2, .12)
    _bed(m, 1652, -2872, 2.6, 1.1, .3)
    # ---- underground parking entrances off the service lanes (aimed along them)
    _park_entrance(m, 1664.4, -2853.5, 77.8)
    _park_entrance(m, 1653, -2881, -13.5)
    _park_entrance(m, 1662, -2883, -11.3)


def place(cell):
    g = ground
    yield "furniture/bench", 1655, -2973, g(1655, -2973), 250, 1.0
    yield "furniture/bench", 1636, -2978.5, g(1636, -2978.5), 20, 1.0
    yield "furniture/bin_steel", 1660, -2972, g(1660, -2972), 250, 1.0
    yield "furniture/bin_steel", 1660.9, -2972.3, g(1660.9, -2972.3), 250, 1.0
    yield "furniture/container", 1660, -2886, g(1660, -2886), 80, 1.0
    yield "furniture/bench", 1650, -2878, g(1650, -2878), 300, 1.0
    yield "trees/shrub", 1646, -2979, g(1646, -2979), 0, 1.0
    yield "trees/shrub_b", 1666, -2977.5, g(1666, -2977.5), 0, 1.0
    yield "trees/shrub", 1652, -2872, g(1652, -2872), 0, 0.9