"""c-4_40: the rail-yard edge of Obelya South - a sawtooth factory hall, a half-built
frame, low sheds and a depot switch where the siding leaves the cell to the south-east.
Everything here is yard clutter: shipping containers on sleepers, pallet stacks, oil
drums, cable drumspools and stone blocks closing the yard to traffic. Colours are the
faded steel of a working depot, never clean."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, cell_box
from ks import roads as R

CONT = ["#7a4a3a", "#5e6e62", "#6b7a84", "#8a8378", "#77685a"]      # faded shipping colours
DRUM = ["#7c5a40", "#5f6e62", "#6b675e", "#7a4a3a", "#6e7a72"]      # rusty / faded drums
WOOD = "#9a8a68"

_HSG = None
_RAILBUF = None


def _hsg():
    global _HSG
    if _HSG is None:
        _HSG = shapely.union_all([b.poly().buffer(.3) for b in D.buildings])
    return _HSG


def _railbuf():
    """Everything within 2.5 m of a rail centre line - tracks, ballast shoulders."""
    global _RAILBUF
    if _RAILBUF is None:
        _RAILBUF = shapely.union_all([R.line(r) for r in R.by_id().values()
                                      if "rail" in str(r.get("kind") or "")]).buffer(2.5)
    return _RAILBUF


def free(x, y, m=1.0):
    """Ground where clutter may stand: out of every traffic lane, out of buildings
    and out of the rail buffers."""
    p = Point(x, y)
    return (not R.in_lane(x, y, m)) and (not _hsg().contains(p)) and (not _railbuf().contains(p))


def box_ok(x, y, rot, L, W, m=0.5):
    """True when all four corners of an L x W box at (x, y, rot) stand on free ground."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for su in (-1, 1):
        for sv in (-1, 1):
            px = x + su * L / 2 * ca - sv * W / 2 * sa
            py = y + su * L / 2 * sa + sv * W / 2 * ca
            if not free(px, py, m):
                return False
    return True


def container(m, x, y, rot, color, lod, r):
    """20-ft container 6.06 x 2.44 x 2.59 on two sleepers: body, corner posts, door bars."""
    z = ground(x, y)
    L, W, H = 6.06, 2.44, 2.59
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def P(u, v, h):
        return (x + u * ca - v * sa, y + u * sa + v * ca, z + h)

    for s in (-1, 1):                                              # sleepers under the doors end
        m.box("wood", P(s * (L / 2 - .6), 0, .05), (.24, W + .2, .1), rot, "#6f5f4c")
    m.box("metal", (x, y, z + .1 + H / 2), (L, W, H), rot, color)   # body
    if lod: return
    dark = "#4a4640"
    for su in (-1, 1):                                             # corner posts
        for sv in (-1, 1):
            m.box("metal", P(su * (L / 2 - .07), sv * (W / 2 - .07), .1 + H / 2), (.14, .14, H + .02), rot, dark)
    for k in range(int((L - .6) / .36)):                           # vertical corrugation ribs
        u = -L / 2 + .3 + k * .36
        for sv in (-1, 1):
            m.box("metal", P(u, sv * (W / 2 + .015), .1 + H / 2), (.07, .03, H - .1), rot, color)
    for sv in (-1, 1):                                             # door locking bars, +u end
        m.tube("metal", [P(L / 2 + .05, sv * W / 4, .3), P(L / 2 + .05, sv * W / 4, .1 + H - .15)], .03, sides=5, color="#8e8a80")
    m.tube("metal", [P(L / 2 + .05, -W / 2 + .1, .1 + H - .3), P(L / 2 + .05, W / 2 - .1, .1 + H - .3)], .03, sides=5, color="#8e8a80")


def pallets(m, x, y, rot, n, lod, r, load=False):
    """A stack of wooden pallets, top one maybe carrying a dark wrapped load."""
    z = ground(x, y)
    for k in range(n):
        rr = rot + r.uniform(-7, 7)
        m.box("wood", (x + r.uniform(-.06, .06), y + r.uniform(-.06, .06), z + .065 + k * .15), (1.2, .8, .13), rr, WOOD if k % 2 else "#8a7a58")
    if load and lod == 0:
        m.box("plastic", (x, y, z + .13 + n * .15 + .26), (1.1, .7, .52), rot + r.uniform(-7, 7), r.choice(["#5a5f66", "#6e675c", "#4f5a52"]))


def drums(m, x, y, n, lod, r):
    """Standing oil drums in a loose cluster."""
    for k in range(n):
        px, py = x + r.uniform(-.9, .9), y + r.uniform(-.9, .9)
        if not free(px, py, .6): continue
        zz = ground(px, py)
        m.tube("metal", [(px, py, zz), (px, py, zz + .95)], .3, sides=10, color=r.choice(DRUM))
        if lod == 0:
            m.tube("metal", [(px, py, zz + .62), (px, py, zz + .68)], .315, sides=10, color="#57534b")


def spool(m, x, y, rot, lod, r):
    """Cable drum lying on its rim: two flanges, wooden barrel, a few turns of cable."""
    z = ground(x, y)
    R0 = .85
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def P(u, h):
        return (x + u * ca, y + u * sa, z + h)

    cz = R0 + .1
    m.tube("wood", [P(-.42, cz), P(.42, cz)], R0 * .52, sides=8, color="#8a7a5e")
    for s in (-.46, .46):
        m.tube("wood", [P(s - .04, cz), P(s + .04, cz)], R0 + .1, sides=12, color="#7a6a4e")
    if lod == 0:
        m.tube("metal_dark", [P(-.4, cz), P(.4, cz)], R0 * .56, sides=8, color="#3a3733")


def blocks(m, pts, lod):
    """Granite setts closing a yard entrance to cars."""
    for x, y in pts:
        if not free(x, y, .8): continue
        z = ground(x, y)
        m.box("stone", (x, y, z + .42), (.28, .28, .84), 0, "#a9a49a")
        if lod == 0:
            m.box("stone", (x, y, z + .86), (.32, .32, .06), 0, "#b5b0a6")


def build(cell, m, lod):
    r = rng(cell, "yard40")
    x0, y0, x1, y1 = cell_box(cell).bounds

    def put(x, y):                       # keep everything a couple of metres inside the cell
        return x0 + 2.5 < x < x1 - 2.5 and y0 + 2.5 < y < y1 - 2.5

    # containers along the west side of the hall, off the service road
    for x, y, rot, col in ((-2545, 6517, 24, 0), (-2536, 6523, 18, 1), (-2551, 6526, 30, 3)):
        if put(x, y) and box_ok(x, y, rot, 6.06, 2.44, .6):
            container(m, x, y, rot, CONT[col], lod, r)
    # pallets and drums by the same track of activity
    if box_ok(-2552, 6508, 12, 1.4, 1.0, .5): pallets(m, -2552, 6508, 12, r.randint(2, 4), lod, r, load=r.random() < .6)
    if box_ok(-2549, 6501, -30, 1.4, 1.0, .5): pallets(m, -2549, 6501, -30, r.randint(1, 3), lod, r)
    if free(-2556, 6494, 1.0): drums(m, -2556, 6494, r.randint(3, 5), lod, r)
    # material by the depot switch where the siding turns north-west out of the cell
    if box_ok(-2420, 6490, 35, 1.9, 1.9, .5): spool(m, -2420, 6490, 35, lod, r)
    if box_ok(-2429, 6496, -55, 1.9, 1.9, .5): spool(m, -2429, 6496, -55, lod, r)
    if box_ok(-2424, 6500, 80, 1.4, 1.0, .5): pallets(m, -2424, 6500, 80, r.randint(2, 3), lod, r)
    # drums and a pallet left by the hall's west wall, clear of the depot track
    if box_ok(-2480, 6532, 0, 1.8, 1.8, .6): drums(m, -2480, 6532, 3, lod, r)
    if box_ok(-2479, 6548, 95, 1.4, 1.0, .5): pallets(m, -2479, 6548, 95, 2, lod, r)
    # yard entrance closed to cars, where the service road meets the hall track
    blocks(m, ((-2470, 6487), (-2474, 6491), (-2478, 6495)), lod)