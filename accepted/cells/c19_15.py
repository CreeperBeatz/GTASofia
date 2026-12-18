"""c19_15 - streets and courtyards of the Krasno Selo centre.

What the generic modules leave empty here:
- the square by the Успение Богородично church: big plane trees, iron benches, low flower beds,
  a worn path from the service road to the church gate;
- the playground (w686195961): swings, slide, climbing frame, seesaw, spring rider, a bench for the grannies;
- courtyard gardens behind the rows on Ботев / Хан Аспарух: clothes lines, small plots fenced with
  low wire on wooden posts, worn dirt spurs;
- the private car park on 20-ти април: a booth and a barrier arm at the entrance;
- street trees the map has no points for: limes and maples in the yards, chestnuts on the square.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, Wall, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ sizes (metres)
POLE_H, POLE_R = 2.3, .035          # clothes-line posts
WIRE_R = .012
FENCE_H, FENCE_POST_R = .95, .04    # garden fence: posts + two wires
BED_H, BED_W = .3, .14              # church-square flower-bed kerb
BOOTH = (1.7, 1.5, 2.55)            # car-park booth w, d, h
ARM_L = 3.6                         # barrier arm
PATH_W, PATH_DZ = 1.5, .035         # worn dirt paths
PAV_W, PAV_DZ = 1.9, .12            # paved path slabs
TREE_MIX = [("trees/lime", 16.2), ("trees/maple", 12.7), ("trees/chestnut", 15.4)]

# fixed spots, checked against yard / lanes / buildings at run time
TREES = [(2055, 1512), (2062, 1506), (2058, 1520), (2068, 1516), (2052, 1504), (2048, 1516), (2070, 1508),
         (2183, 1450), (2190, 1458), (2180, 1462), (2188, 1445), (2176, 1455),
         (2062, 1432), (2068, 1428), (2070, 1436),
         (2172, 1534), (2178, 1540), (2170, 1543), (2180, 1532)]
SQUARE_TREES = [(2006, 1508), (2012, 1499)]                             # big planes on the church square
BENCHES = [("furniture/bench_iron", 2013, 1504.5, 250),
           ("furniture/bench_iron", 2077.5, 1561.5, 95), ("furniture/bench_iron", 2084.5, 1562.5, 95),
           ("furniture/bench_iron", 2129.5, 1487.5, 0)]
BINS = [("furniture/bin_steel", 2126, 1548), ("furniture/bin_steel", 2074.5, 1568.5), ("furniture/bin_steel", 2060, 1566.5)]
PLAY = [("furniture/swing", 2076.5, 1558.5, 9), ("furniture/slide", 2081.5, 1559.5, 190),
        ("furniture/climbing_frame", 2086.5, 1561, 9), ("furniture/seesaw", 2079.5, 1563.5, 9),
        ("furniture/spring_rider", 2084.5, 1557, 100)]
GARDENS = [(2129.0, 1490.5, 90), (2037.5, 1550.5, 30)]                  # x, y, rotation (plots verified free of buildings)
CLOTHES = [(2128, 1486, 15), (2098, 1447.5, 100), (2028.5, 1558, 60)]
CLOTH_COLORS = ["#b8b0a2", "#9d6a5a", "#7f8ea0", "#c9c2b0", "#8a9482"]
BEDS = [(2009.6, 1503.6, 12), (2008.0, 1515.5, 0), (2013.5, 1501.5, 0), (2018.5, 1503.0, 0)]
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a"]
PATHS = [  # worn footpaths people actually take (clipped to the yards)
    ("gravel", [(2011, 1500), (2017, 1496.5), (2021, 1496)]),         # service road -> church gate
    ("gravel", [(2010, 1506), (2013, 1512), (2016, 1517)]),           # square -> Люлин планина pavement
    ("gravel", [(2124.5, 1487.5), (2130, 1488), (2134, 1490)]),       # Ботев pavement -> courtyard
    ("gravel", [(2098, 1443.5), (2098, 1449), (2096.5, 1452)]),       # Хан Аспарух -> courtyard garden
    ("gravel", [(2084.5, 1565.5), (2081, 1569), (2078.5, 1571.5)]),   # playground -> car-park gate
    ("gravel", [(2129.5, 1488.5), (2131, 1490.5)]),                   # spur to the fenced plot
]


def _sf(cell):
    s = surfaces(cell)
    yard = s.get("yard")
    pave = s.get("pavement")
    return yard, (pave if pave is not None else Point(1e9, 1e9)), s.get("building")


def _z(x, y, pave=None):
    return ground(x, y) + (.13 if pave is not None and pave.contains(Point(x, y)) else 0)


def _free(yard, bld, x, y, margin=.15):
    """A geometry point may stand here: on a yard, not in a lane, not in a building."""
    p = Point(x, y)
    return yard.contains(p) and not R.in_lane(x, y, margin) and (bld is None or not bld.intersects(p.buffer(margin)))


def place(cell):
    """Street trees, square benches, playground equipment - nothing in a lane or inside a building."""
    yard, pave, bld = _sf(cell)
    r = rng(cell, "place")
    for x, y in TREES:
        if not yard.contains(Point(x, y)) or R.in_lane(x, y, 1.0): continue
        n, nom = TREE_MIX[0] if r.random() < .55 else TREE_MIX[1] if r.random() < .6 else TREE_MIX[2]
        yield n, x, y, ground(x, y), r.uniform(0, 360), r.uniform(.62, .92) * 16.2 / nom
    for i, (x, y) in enumerate(SQUARE_TREES):                                # big planes shade the square
        if yard.contains(Point(x, y)) and not R.in_lane(x, y, 1.5):
            yield "trees/plane", x, y, ground(x, y), 40 * i, 1.05
    for n, x, y, rot in BENCHES:
        if R.in_lane(x, y, .5): continue
        yield n, x, y, _z(x, y, pave), rot + r.uniform(-3, 3), .95 + .1 * r.random()
    for n, x, y in BINS:
        if not R.in_lane(x, y, .4): yield n, x, y, ground(x, y), r.uniform(0, 90), 1.0
    for n, x, y, rot in PLAY:
        if not R.in_lane(x, y, .3): yield n, x, y, ground(x, y), rot, 1.0
    yield "furniture/fitness", 2172, 1540, ground(2172, 1540), 20, 1.0
    for x, y in [(2127.5, 1547), (2131, 1562.5)]:                            # bike racks by the shops
        if not R.in_lane(x, y, .4): yield "furniture/bike_rack", x, y, _z(x, y, pave), 90, 1.0
    for gx, gy, gr in GARDENS:                                               # shrubs in the fenced plots
        a = math.radians(gr)
        for du, dv in [(-1.6, -.8), (0, .9), (1.7, -.6), (.6, -1.0)]:
            x, y = gx + du * math.cos(a) - dv * math.sin(a), gy + du * math.sin(a) + dv * math.cos(a)
            if _free(yard, bld, x, y, .4):
                yield "trees/shrub_b" if r.random() < .5 else "trees/shrub", x, y, ground(x, y), r.uniform(0, 360), r.uniform(.8, 1.2)


# ------------------------------------------------------------------ geometry of this cell
def build(cell, m, lod):
    if lod > 0: return                                                 # only near views get the details
    yard, pave, bld = _sf(cell)
    bnds = sbox(*D.cells[cell]["bounds"])
    r = rng(cell, "geo")

    def clip(g):                                                        # stay on the yards, out of the cell edge
        g = g.intersection(yard).intersection(bnds)
        return g if not g.is_empty else None

    # --- worn paths and one paved strip
    for mat, pts in PATHS:
        g = clip(LineString(pts).buffer(PATH_W / 2, cap_style=2, join_style=2))
        if g is not None: m.drape("gravel", g, PATH_DZ, 3.0, color="#cbb9a0" if mat == "gravel" else None)
    g = clip(LineString([(2013, 1512), (2016, 1517)]).buffer(PAV_W / 2, cap_style=2))
    if g is not None: m.drape("paving_slab", g, PAV_DZ, 3.0)

    # --- clothes lines: two steel posts, three wires, a few cloths
    for cx, cy, cr in CLOTHES:
        if not yard.contains(Point(cx, cy)) or R.in_lane(cx, cy, 1.0): continue
        a = math.radians(cr); z = ground(cx, cy)
        ca, sa = math.cos(a), math.sin(a)
        P0 = (cx - 2.6 * ca, cy - 2.6 * sa); P1 = (cx + 2.6 * ca, cy + 2.6 * sa)
        if not all(not (bld is not None and bld.intersects(Point(p).buffer(.1))) and not R.in_lane(*p) for p in (P0, P1)):
            continue                                                     # a post would stand in a wall or the road
        for (px, py) in (P0, P1):
            m.tube("metal", [(px, py, ground(px, py) - .1), (px, py, ground(px, py) + POLE_H)], POLE_R, 6, color="#6f7478")
        for k, h in enumerate((1.75, 2.0, 2.2)):
            m.tube("metal", [(P0[0], P0[1], z + h), (P1[0], P1[1], z + h)], WIRE_R, 4, color="#8b9094")
        if r.random() < .85:
            for j in range(3):
                t = .2 + .3 * j + r.uniform(-.05, .05)
                px, py = P0[0] + (P1[0] - P0[0]) * t, P0[1] + (P1[1] - P0[1]) * t
                w, h = r.uniform(.7, 1.1), r.uniform(.8, 1.2)
                col = r.choice(CLOTH_COLORS)
                for s in (0, .03):                                       # two sides, 3 cm apart
                    m.quad("fabric", (px - w / 2 * ca + s * sa, py - w / 2 * sa - s * ca, z + 2.0),
                           (px + w / 2 * ca + s * sa, py + w / 2 * sa - s * ca, z + 2.0),
                           (px + w / 2 * ca + s * sa, py + w / 2 * sa - s * ca, z + 2.0 - h),
                           (px - w / 2 * ca + s * sa, py - w / 2 * sa - s * ca, z + 2.0 - h), color=col)

    # --- small garden plots fenced with low wire on wooden posts
    for gx, gy, gr in GARDENS:
        if not yard.contains(Point(gx, gy)) or R.in_lane(gx, gy, 1.0): continue
        a = math.radians(gr); ca, sa = math.cos(a), math.sin(a)
        W, Dp = 4.0, 2.6
        def pt(u, v): return (gx + u * ca - v * sa, gy + u * sa + v * ca)
        corners = [pt(-W / 2, -Dp / 2), pt(W / 2, -Dp / 2), pt(W / 2, Dp / 2), pt(-W / 2, Dp / 2)]
        posts = corners + [pt(0, -Dp / 2), pt(0, Dp / 2), pt(-W / 2, 0), pt(W / 2, 0)]
        if not all(_free(yard, bld, px, py) for (px, py) in posts): continue   # plot would touch a building
        soil = clip(shapely.geometry.Polygon(corners))
        if soil is not None: m.drape("soil", soil, .05, 2.0, color="#8a7357")
        for (px, py) in posts:
            m.tube("wood", [(px, py, ground(px, py) - .05), (px, py, ground(px, py) + FENCE_H)], FENCE_POST_R, 5, color="#7d6a52")
        ring = corners + [corners[0]]
        for h in (.45, .85):
            m.tube("metal", [(p[0], p[1], ground(*p) + h) for p in ring], WIRE_R, 4, color="#8b9094")
        for u in (-1.5, -.5, .5, 1.5):                                   # rows of vegetables
            p0, p1 = pt(u, -Dp / 2 + .5), pt(u, Dp / 2 - .5)
            m.drape("grass", LineString([p0, p1]).buffer(.22), .12, 1.5, color="#5e7a44")

    # --- church square: low stone flower beds with flowers
    for bx, by, br in BEDS:
        a = math.radians(br); ca, sa = math.cos(a), math.sin(a)
        def bp(u, v): return (bx + u * ca - v * sa, by + u * sa + v * ca)
        c = [bp(-1.3, -.6), bp(1.3, -.6), bp(1.3, .6), bp(-1.3, .6)]
        if not all(_free(yard, bld, p[0], p[1]) for p in c): continue     # bed would touch a building
        zb = ground(bx, by)
        for i in range(4):
            p, q = c[i], c[(i + 1) % 4]
            m.wall("stone", Wall(p, q, zb - .05, zb + BED_H), color="#b3a78f")
        m.polygon("soil", c, zb + .02, color="#6f6152")
        for j in range(9):
            u, v = r.uniform(-1.1, 1.1), r.uniform(-.45, .45)
            fx, fy = bp(u, v)
            col = r.choice(FLOWERS); s = r.uniform(.07, .13)
            m.tri("flat", [(fx - s, fy, zb + .12), (fx + s, fy, zb + .12), (fx, fy, zb + .12 + s * 2.2)], color=col)
            m.tri("flat", [(fx, fy - s, zb + .12), (fx, fy + s, zb + .12), (fx, fy, zb + .12 + s * 2.2)], color=col)

    # --- car-park booth and barrier arm on 20-ти април
    bx, by = 2079.5, 1572.5
    if yard.contains(Point(bx, by)) and not R.in_lane(bx, by, .8):
        w, d, h = BOOTH; zb = ground(bx, by); a = math.radians(20); ca, sa = math.cos(a), math.sin(a)
        m.box("concrete", (bx, by, zb + h / 2), (w, d, h), 20, "#c9c2b2")
        m.box("flat", (bx, by, zb + h + .06), (w + .3, d + .3, .12), 20, "#8f8a80")       # roof slab
        # window on the street side
        wx, wy = bx + sa * (d / 2 + .02), by - ca * (d / 2 + .02)
        m.quad("glass", (wx - w / 2 * ca * .6, wy + w / 2 * sa * .6, zb + 1.0), (wx + w / 2 * ca * .6, wy - w / 2 * sa * .6, zb + 1.0),
               (wx + w / 2 * ca * .6, wy - w / 2 * sa * .6, zb + 1.9), (wx - w / 2 * ca * .6, wy + w / 2 * sa * .6, zb + 1.9), color="#5f6f7c")
        # barrier: post + striped arm across the entrance
        px, py = bx - 2.6 * ca, by - 2.6 * sa
        pz = ground(px, py)
        m.box("metal_dark", (px, py, pz + .5), (.22, .22, 1.0), 20, "#5a5e62")
        tip = (px + 3.4 * ca, py + 3.4 * sa, pz + 1.02)
        m.tube("flat", [(px, py, pz + 1.02), tip], .05, 6, color="#c8c2b4")
        m.tube("light_red", [(px + 3.0 * ca, py + 3.0 * sa, pz + 1.02), tip], .055, 6, color="#b03a3a")