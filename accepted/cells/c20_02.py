"""Hand-made details of cell c20_02 (Lozenets west: old house rows, block 48/66,
the Славейче kindergarten yard and the wooded slope in the east).

What lives here:
  - the kindergarten yard fence (metal panels + posts) around the southern half
    of the mapped amenity=kindergarten area that falls inside this cell, with a
    gate gap where the footway arrives; the building itself stands in the
    neighbouring cell,
  - two small playgrounds on the mapped playground POINTS (the shared modules
    only build equipment inside leisure=playground AREA records): sand bed plus
    the equipment placed through place(),
  - the wooded slope: two extra benches, two picnic tables and an info board at
    the forest edge (the map has none of these out here).

Everything is guarded: nothing stands in a traffic lane or inside a building,
and the geometry stays inside the cell box.
"""
import math
import numpy as np
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, cell_box
from ks import roads as R

CELL = "c20_02"

POST = "#6b6e70"
KG_PANEL = ["#77808a", "#7e868f", "#717a84"]            # dull steel-grey yard fence

KG_FENCE = ((2236.5, -1001.0), (2223, -1040), (2283, -1055), (2303.1, -1001.0))
PLAYGROUNDS = ((2340, -1175), (2357, -1035))


# ---- small self-contained helpers (cells stand alone) ----------------------
def _clear(polys, x, y, r=.35):
    p = Point(x, y)
    return all(poly.distance(p) >= r for poly in polys)


def _tube(m, pts, r, color, sides=5, caps=True):
    m.tube("metal", pts, r, sides=sides, color=color, caps=caps)


def _disc(x, y, r, n=12):
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n))
            for i in range(n)]


def _panel_fence(m, pts, h, panel_w, colors, skip=None, post_h=None):
    """Panel fence along an OPEN polyline: post every panel_w, one panel per
    span, skip() may veto a span (gate gap / footway crossing)."""
    post_h = post_h or h + .1
    n = len(pts)
    for i in range(n - 1):
        p, q = np.array(pts[i]), np.array(pts[i + 1])
        L = float(np.hypot(*(q - p)))
        if L < .5:
            continue
        d = (q - p) / L
        k = max(1, round(L / panel_w))
        for j in range(k):
            u0, u1 = j / k, (j + 1) / k
            a, b = p + d * u0 * L, p + d * u1 * L
            mid = (a + b) / 2
            if skip and skip(mid[0], mid[1]):
                continue
            za, zb = ground(*a) - .12, ground(*b) - .12     # each end follows its ground
            col = colors[(i * 3 + j) % len(colors)]
            nrm = (d[1], -d[0])                       # two planes 6 mm apart, each facing out
            for s, flip in ((.003, False), (-.003, True)):
                a2 = (a[0] + nrm[0] * s, a[1] + nrm[1] * s)
                b2 = (b[0] + nrm[0] * s, b[1] + nrm[1] * s)
                if flip:
                    m.quad("metal", (b2[0], b2[1], zb), (a2[0], a2[1], za),
                           (a2[0], a2[1], za + h), (b2[0], b2[1], zb + h), color=col)
                else:
                    m.quad("metal", (a2[0], a2[1], za), (b2[0], b2[1], zb),
                           (b2[0], b2[1], zb + h), (a2[0], a2[1], za + h), color=col)
    for i in range(n):
        a = np.array(pts[i])
        if skip and skip(a[0], a[1]):
            continue
        z = ground(*a)
        _tube(m, [(a[0], a[1], z), (a[0], a[1], z + post_h)], .04, POST)


# ---- the cell ---------------------------------------------------------------
def build(cell, m, lod):
    if lod:
        return                                        # nothing extra at lod1
    r = rng(cell)
    bx = cell_box(cell).bounds
    box = Polygon([(bx[0], bx[1]), (bx[2], bx[1]), (bx[2], bx[3]), (bx[0], bx[3])])
    polys = [b.poly() for b in D.buildings if b.cell == cell]
    road_lines = [LineString([(p[0], p[1]) for p in rd["pts"]])
                  for rd in D.in_cell("roads", cell) if not rd.get("tunnel") and not rd.get("bridge")]

    def near_road(x, y, dist):
        p = Point(x, y)
        return any(ln.distance(p) < dist for ln in road_lines)

    # -- kindergarten yard fence, southern half only (rest is neighbour cell) -
    _panel_fence(m, KG_FENCE, h=1.65, panel_w=2.4, colors=KG_PANEL,
                 skip=lambda x, y: near_road(x, y, 2.6) or not _clear(polys, x, y, .25)
                 or (abs(x - 2253) < 2.0 and abs(y + 1047.5) < 2.5))      # gate gap

    # -- playground sand beds on the mapped points ----------------------------
    for (px, py) in PLAYGROUNDS:
        if not _clear(polys, px, py, 3.0) or R.in_lane(px, py, 1.0):
            continue
        bed = Polygon(_disc(px, py, 6.0, 14)).intersection(box)
        if bed.is_empty:
            continue
        m.drape("sand", bed, dz=.06, step=3, color=r.choice(("#e4e7e6", "#dae0df", "#d1d8d7")))


def place(cell):
    """Forest-edge benches, picnic tables, info board and the playground sets."""
    polys = [b.poly() for b in D.buildings if b.cell == cell]
    ok = lambda x, y, r=.4: not R.in_lane(x, y, .4) and _clear(polys, x, y, r)
    for x, y, rot in ((2354, -1123, 20.0), (2364, -1149, 200.0)):
        if ok(x, y):
            yield "furniture/bench", x, y, ground(x, y) + .06, rot, 1.0
    for x, y, rot in ((2352, -1086, 0.0), (2344, -1148, 0.0)):
        if ok(x, y):
            yield "furniture/picnic_table", x, y, ground(x, y) + .06, rot, 1.0
    x, y, rot = 2334, -1086, 180.0
    if ok(x, y, .8):
        yield "furniture/info_board", x, y, ground(x, y) + .06, rot, 1.0
    for (px, py) in PLAYGROUNDS:
        for k, (nm, dx, dy) in enumerate((("swing", -2.4, 0.8), ("slide", 2.2, -1.4),
                                          ("climbing_frame", 0.4, 2.8), ("seesaw", -0.6, -2.8))):
            x, y = px + dx, py + dy
            if R.in_lane(x, y, .8) or not _clear(polys, x, y, 1.0):
                continue
            yield "furniture/" + nm, x, y, ground(x, y) + .06, (180 if k % 2 else 0), 1.0