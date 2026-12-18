"""Cell c22_08 — the Черни връх × Арсеналски junction: Park Center Sofia mall,
the 20-floor office tower, the metro "Европейски съюз" entrances and the small
paved square (плод "Христо Ясенов") squeezed between the boulevard and the
older blocks to the north.

What the shared modules do not draw, this file draws: the four mapped
billboards (blank weathered panels — no invented brands), a small parking
booth beside the Park Center garage entrance, and low concrete planters with
shrubs along the square pavement. place() adds the benches and bins the square
is missing. lod1 keeps the billboards and planters (they are the silhouette
of the square) and drops the booth detail.

Metres, z-up, everything on ground(x, y). Nothing in a traffic lane, nothing
inside a building footprint.
"""
import math
from shapely.geometry import Point, box as sbox
from shapely import union_all
from ks import D, ground, rng, surfaces
from ks import roads as RO

CELL = "c22_08"

PANEL = "#d3d0c6"       # blank, sun-bleached panel
PANEL2 = "#c9c6bc"
FRAME = "#5d6165"       # galvanised frame
POST = "#6a6d70"
CONC = "#a29d92"        # planter / booth concrete, weathered
ROOF_M = "#7d8288"
BOOTH_GLASS = "#5d6d76"


# ------------------------------------------------------------------ helpers
def _site():
    cb = sbox(*D.cells[CELL]["bounds"])
    near = cb.buffer(30)
    hs = union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
                   or [Point(1e7, 1e7)])
    lane = union_all([RO.line(r).buffer(r["width"] / 2 + .2, cap_style=2)
                      for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                      and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
    return cb, hs, lane


def _billboards():
    out = []
    for p in D.points.get("billboard", []):
        if not (D.cells[CELL]["bounds"][0] <= p["x"] <= D.cells[CELL]["bounds"][2]
                and D.cells[CELL]["bounds"][1] <= p["y"] <= D.cells[CELL]["bounds"][3]):
            continue
        out.append((p["x"], p["y"]))
    return out


# facing of each panel: (long-axis bearing deg, CCW from east) — set so the
# panel reads from the pavement/road it belongs to, not edge-on to it
_FACING = {(2697.7, 155.7): 118, (2750.9, 49.7): 18, (2740.3, 131.6): 100, (2733.5, 191.5): 172}


def _billboard(m, x, y, lod, rot, r):
    z = ground(x, y)
    w, h = r.uniform(3.6, 4.4), r.uniform(2.2, 2.6)
    base = r.uniform(1.1, 1.5)
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    # two posts under the panel
    for s in (-1, 1):
        px, py = x + ca * s * w * .3, y + sa * s * w * .3
        m.tube("metal_dark", [(px, py, z - .3), (px, py, z + base + .2)], .07, 6, POST)
    # frame behind, panel a touch thicker so its face stands proud of the frame
    m.box("metal_dark", (x, y, z + base + h / 2), (w + .12, .14, h + .12), rot, FRAME)
    m.box("plastic", (x, y, z + base + h / 2), (w, .2, h), rot,
          PANEL if r.random() < .6 else PANEL2)
    if lod == 0:                                   # thin drip rail and a couple of stains
        m.box("metal", (x, y, z + base + h + .06), (w + .16, .22, .06), rot, FRAME)
        for s in (-.3, .25):
            m.box("plastic", (x + ca * w * s, y + sa * w * s, z + base + .3), (.5, .11, .5), rot, "#b9b6ac")


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if cell != CELL: return
    r = rng(cell, "square")
    cb, hs, lane = _site()

    # ---- billboards (mapped points; blank panels)
    for i, (x, y) in enumerate(_billboards()):
        rot = _FACING.get((round(x, 1), round(y, 1)))
        if rot is None:
            rot = 90 + 40 * i
        _billboard(m, x, y, lod, rot, rng(x, y, "bb"))

    # ---- parking booth beside the Park Center garage entrance (2656.4, 185.7)
    bx, by = 2663.2, 185.5
    if not lane.contains(Point(bx, by)) and not hs.contains(Point(bx, by)):
        z = ground(bx, by)
        w, d, h = 2.2, 1.9, 2.6
        rot = 12.0                                     # square to the entrance lane
        m.box("concrete_panel", (bx, by, z + h / 2 - .1), (w, d, h + .2), rot, "#c4bfb2")
        m.box("flat", (bx, by, z + h + .08), (w + .5, d + .5, .16), rot, ROOF_M)      # roof slab
        # glazed bands on opposite sides (a cross of two boxes reads as a wrap-around band)
        m.box("glass", (bx, by, z + 1.55), (w - .6, d + .04, .9), rot, BOOTH_GLASS)
        m.box("glass", (bx, by, z + 1.55), (w + .04, d - .6, .9), rot, BOOTH_GLASS)

    # ---- low concrete planters with shrubs on the square pavement
    PLANTERS = [(2753, 121), (2761, 126), (2771, 121.5), (2780, 126), (2790, 111), (2795, 123.5)]
    for (px, py) in PLANTERS:
        s = 1.15                                      # half size
        if any(lane.contains(Point(px + u * s, py + v * s)) or hs.contains(Point(px + u * s, py + v * s))
               or not cb.contains(Point(px + u * s, py + v * s)) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))):
            continue
        p = Point(px, py)
        z = ground(px, py)
        outer = sbox(px - s, py - s, px + s, py + s)
        inner = sbox(px - s + .16, py - s + .16, px + s - .16, py + s - .16)
        m.prism("concrete", list(outer.exterior.coords)[:-1], z - .1, z + .38,
                holes=[list(inner.exterior.coords)[:-1]], top=False, walls=True, color=CONC)
        if lod == 0:
            m.drape("soil", inner, dz=.30, step=2)
            m.drape("leaves_ground", inner.intersection(
                sbox(px - .8, py - .8, px + .8, py + .8)), dz=.34, step=2)


# ------------------------------------------------------------------ place
def place(cell):
    if cell != CELL: return
    r = rng(cell, "square_life")
    cb, hs, lane = _site()

    def ok(x, y, gap=.4):
        return (cb.contains(Point(x, y)) and not hs.contains(Point(x, y))
                and not lane.contains(Point(x, y).buffer(gap)))

    # benches on the square pavement, facing the boulevard or the mall front
    for (x, y, rot) in ((2750, 127, 190), (2758, 121, 10), (2768, 128, 190),
                        (2777, 122, 10), (2787, 128.5, 190), (2793, 109.5, 100)):
        if not ok(x, y, .6): continue
        yield "furniture/bench_iron", x, y, ground(x, y) + .13, rot + r.uniform(-4, 4), .95 + .1 * r.random()
    # bins at the two busiest corners of the square
    for (x, y) in ((2748.5, 119), (2782, 129)):
        if not ok(x, y, .4): continue
        yield "furniture/bin_steel", x, y, ground(x, y) + .13, r.uniform(0, 360), 1.0
    # shrubs in the planters (they are 2 m models, planters are 1.15 half-size: fits)
    for (px, py) in ((2753, 121), (2771, 121.5), (2790, 111)):
        if not ok(px, py, .2): continue
        yield "trees/shrub", px + r.uniform(-.2, .2), py + r.uniform(-.2, .2), ground(px, py) + .3, r.uniform(0, 360), .55 + .15 * r.random()