"""c07_07: the old village core of Krasno Selo - narrow streets, low houses with gardens,
rows of one-storey shop pavilions, the marketplace by the service centre, garages and the
courtyards behind block 193. Hand-made details the generic modules leave empty."""
import math
import shapely
from shapely.geometry import Polygon, Point
from ks import D, ground, rng, surfaces
from props.furniture import _Site

# ---- sizes (m) ----------------------------------------------------------------
STALL_W, STALL_D, STALL_H = 3.6, 2.6, 2.3     # market stall footprint and post height
AWNING = 1.1                                   # awning projection
POLE_H = 2.4                                   # clothes-line poles
AWNING_COL = ["#7a4a3a", "#4a5a6a", "#6a6a4a", "#8a4a4a", "#5d6f63"]
CRATE = ["#8a6a4a", "#7a7a72", "#9a8a6a"]


def _stall(m, x, y, rot, r):
    """One market stall: counter box, four posts, flat roof with an awning out front."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    P = lambda u, v, z: (x + u * ca - v * sa, y + u * sa + v * ca, z)
    z0 = ground(x, y)
    wall = r.choice(["#c8c2b4", "#b8b2a4", "#cdc7b8"])
    m.box("plaster", (x, y, z0 + .45), (STALL_W - .6, STALL_D - .6, .9), rot, color=wall)          # counter
    for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        m.tube("wood", [P(u * (STALL_W / 2 - .1), v * (STALL_D / 2 - .1), z0),
                        P(u * (STALL_W / 2 - .1), v * (STALL_D / 2 - .1), z0 + STALL_H)], .045, 5)
    m.box("roof_metal", (x, y, z0 + STALL_H + .06), (STALL_W + .2, STALL_D + .2, .12), rot)
    col = r.choice(AWNING_COL)
    m.quad("fabric", P(-(STALL_W / 2 + .1), -(STALL_D / 2 + .1), z0 + STALL_H),
           P(STALL_W / 2 + .1, -(STALL_D / 2 + .1), z0 + STALL_H),
           P(STALL_W / 2 + .1, -(STALL_D / 2 + .1) - AWNING, z0 + STALL_H - .55),
           P(-(STALL_W / 2 + .1), -(STALL_D / 2 + .1) - AWNING, z0 + STALL_H - .55), color=col)
    for _ in range(r.randrange(3)):                                                          # crates of goods
        u, v = r.uniform(-1, 1), r.uniform(-.6, .2)
        m.box("wood", P(u, v, z0 + 1.05), (.5, .4, .3), rot + r.uniform(-20, 20), color=r.choice(CRATE))


def _market(m, g, r, blocked):
    """Stalls in two rows inside the mapped marketplace, plus a worn path round it."""
    x0, y0, x1, y1 = g.bounds
    for row, yy in enumerate((y0 + .30 * (y1 - y0), y0 + .70 * (y1 - y0))):
        xx = x0 + .12 * (x1 - x0)
        while xx < x1 - .10 * (x1 - x0):
            c = Point(xx, yy)
            free = g.buffer(-.8).contains(c)
            if free:                                                  # no stall on top of a building
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    q = Point(xx + u * STALL_W / 2, yy + v * STALL_D / 2)
                    if any(b.covers(q) for b in blocked):
                        free = False
                        break
            if free:
                _stall(m, xx, yy, 0.0 if row else math.pi, r)
            xx += STALL_W + 1.4 + r.uniform(-.4, .8)
    m.ribbon("gravel", [(x0 - 1, y0 + .5 * (y1 - y0)), (x0 + .3 * (x1 - x0), y0 - 1.5),
                        (x1 - .3 * (x1 - x0), y0 - 1.5), (x1 + 1, y0 + .5 * (y1 - y0))],
             2.2, lambda xs, ys: ground(xs, ys) + .07)


def _clothesline(m, pts):
    """Two poles and a wire across a courtyard, a couple of things hanging."""
    tops = []
    for i, (x, y) in enumerate(pts):
        z = ground(x, y)
        m.tube("metal_dark", [(x, y, z), (x, y, z + POLE_H)], .04, 6)
        tops.append((x, y, z + POLE_H - .12))
    for a, b in zip(tops, tops[1:]):
        m.tube("metal", [a, b], .012, 4)
    r = rng(pts[0][0], pts[0][1], "cloth")
    for a, b in zip(tops, tops[1:]):
        for t in (.3, .55):
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            z = a[2] - .05
            m.quad("fabric", (x - .5, y, z), (x + .5, y, z), (x + .5, y, z - .8), (x - .5, y, z - .8),
                   color=r.choice(["#d8d4c8", "#8fa2b0", "#b06a5a", "#d8d4c8"]))


def build(cell, m, lod):
    if lod:
        return
    r = rng(cell, "details")
    for a in D.in_cell("areas", cell):
        if a["kind"] != "amenity=marketplace":
            continue
        g = Polygon(a["ring"])
        if g.is_empty or g.area < 100:
            continue
        _market(m, g, r, [Polygon(b["ring"], b["holes"] or ()) for b in D.in_cell("buildings", cell)])
    # worn dirt paths people actually take: market -> block 193, block 193 -> playground,
    # and down from the shop row to the playground
    for pts, w in (
        ([(-364, -110), (-350, -106), (-336, -102), (-322, -99)], 2.0),
        ([(-317, -104), (-302, -96), (-286, -88), (-272, -80)], 1.8),
        ([(-266, -56), (-268, -64), (-270, -72), (-272, -78)], 1.6),
    ):
        m.ribbon("gravel", pts, w, lambda xs, ys: ground(xs, ys) + .07)
    # clothes line in the first open patch of ground between the blocks (never on a lane)
    S = _Site(cell)
    free = ("yard", "grass", "parking", "bare", "industrial", "construction", "playground")
    for line in ([(-260, -86), (-256, -86), (-252, -86)],
                 [(-268, -103), (-264, -103), (-260, -103)],
                 [(-300, -86), (-296, -84), (-292, -82)]):
        if all(S.ok(x, y) and S.cls(x, y) in free for x, y in line):
            _clothesline(m, line)
            break


def place(cell):
    S = _Site(cell)
    r = rng(cell, "placed")

    def z(x, y):
        return S.z(x, y, S.cls(x, y))

    # benches: on the worn path by block 193, by the playground, one at the market
    for x, y, rot in [(-302, -96, 27), (-286, -88, 29), (-272, -81, 90), (-370, -100, 225),
                      (-262, -46, 180), (-250, -60, 200)]:
        if not S.ok(x, y):
            continue
        yield "furniture/bench", x, y, z(x, y), rot + r.uniform(-5, 5), .92 + .16 * r.random()
    # picnic tables in the grass by the playground
    for x, y, rot in [(-258, -84, 40), (-251, -79, 120)]:
        if S.ok(x, y):
            yield "furniture/picnic_table", x, y, z(x, y), rot, 1.0
    # shrubs in front of the low houses and along block 193
    for x, y in [(-271, -35), (-265, -18), (-243, -25), (-280, -42), (-330, -88), (-300, -88)]:
        if S.ok(x, y):
            yield "trees/shrub", x, y, z(x, y), r.uniform(0, 360), .8 + .5 * r.random()
    # one steel bin by the playground and by the shop row
    for x, y in [(-268, -76), (-258, -50)]:
        if S.ok(x, y):
            yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0