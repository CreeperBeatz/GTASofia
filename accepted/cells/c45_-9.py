"""c45_-9 — Младост 1а: the Aleksandar Malinov x Andrei Lyapchev junction,
the "Гранд Каньон" park, the metro entrance pavilions and Papa John's terrace.

Hand-made details the shared modules do not cover:
  * the 6 mapped billboards (posts + frame + an atlas ad panel, facing the nearest road)
  * the 3 elevator towers of the pedestrian underpass (glass pavilions)
  * the fast-food terrace on the mapped outdoor_seating area (deck, tables, parasols, planters)
  * worn-grass patches along the park paths, an info board, bins + bike racks by the metro
Standalone file: helpers are copied in, nothing is imported from other cell files.
"""
import math
import numpy as np
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union

from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from signs import sign_uv

CELL = "c45_-9"

# ---- the fast-food terrace (mapped leisure=outdoor_seating, west of Papa John's)
# ---- 6 mapped billboard points
BILLBOARDS = [(7253.0, -3225.0), (7307.8, -3218.1), (7290.6, -3211.8),
              (7301.2, -3226.2), (7211.7, -3279.5), (7247.5, -3329.0)]
# ---- 3 elevator towers of the underpass
ELEVATORS = [(7273.4, -3252.0), (7240.2, -3245.2), (7227.9, -3275.1)]
# plausible ad fascias for the billboard panels (exact atlas keys)
ADS = ["МАГАЗИН 24/7", "ПОД НАЕМ", "ЛОТАРИЯ", "ИНТЕРНЕТ", "АВТОЧАСТИ", "СУПЕРМАРКЕТ"]

WORN = [  # worn-grass blobs along the park's main walking axis
    (7270, -3345, 3.2), (7285, -3334, 2.6), (7300, -3341, 3.0), (7311, -3350, 2.4),
    (7296, -3364, 3.4), (7281, -3374, 2.8), (7266, -3361, 2.5), (7247, -3350, 3.0),
    (7258, -3330, 2.2), (7290, -3310, 2.6), (7276, -3318, 2.2), (7305, -3325, 2.4),
]


def blob(cx, cy, r, rr, n=11, wob=.5, sq=1.0, ang=0.0):
    """Soft noisy ellipse polygon (same recipe as ground/areas)."""
    a0 = rr.uniform(0, 2 * math.pi); ca, sa = math.cos(ang), math.sin(ang); pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad = r * (1 + wob * (rr.random() * 2 - 1))
        x, y = rad * math.cos(a), rad * math.sin(a) * sq
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return Polygon(pts)


_BLD = None
def _bld():
    """Union of all building footprints in the cell: nothing may stand inside them."""
    global _BLD
    if _BLD is None:
        _BLD = unary_union([Polygon(b["ring"]) for b in D.in_cell("buildings", CELL)])
    return _BLD


def _free_spot(x, y, r, classes):
    """First spot on an allowed surface class, outside the traffic lanes and buildings, within r metres."""
    S = surfaces(CELL); B = _bld()
    for rad in (0.0, r * .5, r):
        for i in range(0 if rad == 0 else 8):
            a = math.radians(i * 45.0)
            xx, yy = x + rad * math.cos(a), y + rad * math.sin(a)
            if any((g := S.get(cl)) is not None and not g.is_empty and g.contains(Point(xx, yy)) for cl in classes) \
                    and not B.contains(Point(xx, yy)) and not R.in_lane(xx, yy, .4):
                return xx, yy
    return None


# ===============================================================================
#  geometry
# ===============================================================================

def _billboard(m, x, y, key, rr):
    """One roadside billboard: two steel legs, dark frame, atlas panel facing the road.
    Local frame: n = unit vector towards the road (panel front), u = along the panel, v up."""
    z = float(ground(x, y))
    # nearest road -> panel looks at it
    bn, bd = None, 1e9
    for rd in D.roads:
        pts = np.asarray(rd["pts"], float)
        if len(pts) < 2 or pts[:, 0].min() > x + 80 or pts[:, 0].max() < x - 80: continue
        if pts[:, 1].min() > y + 80 or pts[:, 1].max() < y - 80: continue
        ls = LineString(pts); d = ls.distance(Point(x, y))
        if d < bd:
            bd, bn = d, ls.interpolate(ls.project(Point(x, y)))
    if bn is None: return
    n = np.array([bn.x - x, bn.y - y]); n = n / (np.hypot(*n) or 1)
    u = np.array([-n[1], n[0]])                                # along the panel

    def P(a, v, s=0.0):                                        # a along u, v up, s towards the road
        return (x + a * u[0] + s * n[0], y + a * u[1] + s * n[1], z + v)
    W, H, LEG = 6.0, 2.5, 2.1                                  # panel width, height, leg height
    ang = math.degrees(math.atan2(u[1], u[0]))
    for s in (-W / 2 + .7, W / 2 - .7):                        # legs behind the panel
        m.tube("metal_dark", [P(s, 0, -.1), P(s, LEG + .35, -.1)], .09, 6, color="#4a4e52")
    m.box("metal_dark", P(0, LEG + H / 2, -.14), (W + .24, .16, H + .24), rot=ang, color="#3c4043")
    uv = sign_uv(key)
    m.quad("sign", P(-W / 2, LEG, .02), P(W / 2, LEG, .02), P(W / 2, LEG + H, .02), P(-W / 2, LEG + H, .02), uv=uv)
    m.quad("metal_dark", P(W / 2, LEG, -.04), P(-W / 2, LEG, -.04), P(-W / 2, LEG + H, -.04), P(W / 2, LEG + H, -.04), color="#4a4e52")


def _elevator(m, x, y, door_ang, lod):
    """Glass lift tower of the pedestrian underpass: concrete base, glazed shaft, flat roof.
    door_ang: degrees, direction the entrance door faces."""
    z = float(ground(x, y))
    S_, W_, H = 2.5, 2.5, 3.3                                  # shaft width, depth, glass height
    ca, sa = math.cos(math.radians(door_ang)), math.sin(math.radians(door_ang))

    def Q(lx0, ly0, lx1, ly1, z0, z1, mat, color=None):        # one vertical wall in local frame
        m.quad(mat, (x + lx0 * ca - ly0 * sa, y + lx0 * sa + ly0 * ca, z + z0),
               (x + lx1 * ca - ly1 * sa, y + lx1 * sa + ly1 * ca, z + z0),
               (x + lx1 * ca - ly1 * sa, y + lx1 * sa + ly1 * ca, z + z1),
               (x + lx0 * ca - ly0 * sa, y + lx0 * sa + ly0 * ca, z + z1), color)
    m.box("concrete", (x, y, z + .14), (S_ + .5, W_ + .5, .28), rot=door_ang)
    h0, h1 = .28, .28 + H
    Q(S_ / 2, -W_ / 2, S_ / 2, W_ / 2, h0, h1, "glass")        # +x wall
    Q(-S_ / 2, W_ / 2, -S_ / 2, -W_ / 2, h0, h1, "glass")      # -x wall
    Q(S_ / 2, W_ / 2, -S_ / 2, W_ / 2, h0, h1, "glass")        # +y wall
    Q(-S_ / 2, -W_ / 2, S_ / 2, -W_ / 2, h0, h1, "glass")      # -y wall
    if lod: return
    for (sx, sy) in ((1, 1), (1, -1), (-1, 1), (-1, -1)):      # corner mullions
        m.box("metal_dark", (x + sx * S_ / 2 * ca - sy * W_ / 2 * sa, y + sx * S_ / 2 * sa + sy * W_ / 2 * ca, z + .28 + H / 2),
              (.12, .12, H), rot=door_ang, color="#3c4043")
    m.box("concrete", (x, y, z + .28 + H + .09), (S_ + .4, W_ + .4, .18), rot=door_ang)   # roof slab
    # entrance door on the +x wall (local), pushed 3 cm out of the glass
    m.box("metal", (x + (S_ / 2 + .05) * ca, y + (S_ / 2 + .05) * sa, z + .28 + 1.1), (.1, 1.15, 2.2), rot=door_ang, color="#3a3d40")
    m.box("metal_dark", (x + (S_ / 2 + .3) * ca, y + (S_ / 2 + .3) * sa, z + .28 + 2.35), (.6, 1.5, .08), rot=door_ang, color="#3c4043")  # little canopy


def _terrace(m, lod):
    """Papa John's summer terrace on the mapped outdoor_seating area."""
    poly = None
    for a in D.areas:
        if a["cell"] == CELL and a["kind"] == "leisure=outdoor_seating":
            poly = Polygon(a["ring"]).intersection(cell_box(CELL)); break
    if poly is None or poly.is_empty: return
    rr = rng(CELL, "terrace")
    m.drape("paving_slab", poly, .155, 2, "#b7ae9e")           # deck, 2.5 cm over the pavement
    if lod: return
    x0, y0, x1, y1 = poly.bounds
    spots = []                                                 # tables inside the polygon, spaced
    for _ in range(300):
        if len(spots) >= 6: break
        p = Point(rr.uniform(x0 + 1.6, x1 - 1.6), rr.uniform(y0 + 1.6, y1 - 1.6))
        if poly.contains(p) and all(p.distance(q) > 2.3 for q in spots): spots.append(p)
    for p in spots:
        z = float(ground(p.x, p.y)) + .155
        m.revolve("plastic", [(0, 0), (.05, 0), (.05, .72), (.42, .72), (.42, .76), (0, .76)], (p.x, p.y, z), 8, "#d8d4ca")
        for k in range(3):                                     # three stools around each table
            a = math.radians(k * 120 + rr.uniform(-20, 20)); r = .78
            m.box("plastic", (p.x + r * math.cos(a), p.y + r * math.sin(a), z + .23), (.36, .36, .46),
                  rot=math.degrees(a), color="#8a8f94")
    for (ux, uy) in ((.3, .38), (.55, .62)):                    # two parasols, mid-deck
        px, py = x0 + (x1 - x0) * ux, y0 + (y1 - y0) * uy
        if not poly.contains(Point(px, py)): continue
        z = float(ground(px, py)) + .155
        m.tube("wood", [(px, py, z), (px, py, z + 2.45)], .035, 6)
        m.revolve("fabric", [(0, 2.05), (1.45, 2.38), (1.42, 2.44), (0, 2.5)], (px, py, z), 10, "#b8503c")
    for k in range(3):                                         # planters along the south edge
        px, py = x0 + 1.5 + (x1 - x0 - 3) * k / 2, y0 + .8
        z = float(ground(px, py)) + .155
        m.box("concrete", (px, py, z + .26), (1.3, .55, .52), color="#a8a294")
        m.box("soil", (px, py, z + .5), (1.16, .42, .06), color="#5a4a38")
        for j in range(5):                                     # a few flowers in each box
            fx, fy = px + rr.uniform(-.5, .5), py + rr.uniform(-.16, .16)
            col = rr.choice(["#b04a4a", "#c9a13b", "#d8d3c8"])
            for (ax, ay) in ((-.12, 0), (.12, 0)):             # two crossed double-sided clumps
                m.tri("plastic", [(fx + ax, fy, z + .53), (fx - ax, fy, z + .53), (fx - ax, fy, z + .78),
                                  (fx + ax, fy, z + .53), (fx - ax, fy, z + .78), (fx + ax, fy, z + .78),
                                  (fx - ax, fy, z + .53), (fx + ax, fy, z + .53), (fx + ax, fy, z + .78),
                                  (fx + ax, fy, z + .78), (fx - ax, fy, z + .78), (fx - ax, fy, z + .53)], None, col)
                m.tri("plastic", [(fx, fy + ay, z + .53), (fx, fy - ay, z + .53), (fx, fy - ay, z + .78),
                                  (fx, fy + ay, z + .53), (fx, fy - ay, z + .78), (fx, fy + ay, z + .78),
                                  (fx, fy - ay, z + .53), (fx, fy + ay, z + .53), (fx, fy + ay, z + .78),
                                  (fx, fy + ay, z + .78), (fx, fy - ay, z + .78), (fx, fy - ay, z + .53)], None, col)


def build(cell, m, lod):
    if cell != CELL: return
    rr = rng(CELL, "detail")
    cb = cell_box(CELL)

    for (x, y, r) in WORN:                                     # worn grass along the park paths
        b = blob(x, y, r, rr, sq=rr.uniform(.6, 1.0), ang=rr.uniform(0, 3.14)).intersection(cb).difference(_bld())
        if b.area > 2: m.drape("grass_dry", b, .085, 4, rr.choice(["#cfd6cd", "#c8d0c6", "#d2d8ce"]))

    for (x, y) in BILLBOARDS:
        _billboard(m, x, y, ADS[rr.randrange(len(ADS))], rr)

    S = surfaces(CELL)
    for (x, y) in ELEVATORS:                                   # door towards the nearest footway
        ang = 0.0
        for cl in ("pavement", "path_paved"):
            g = S.get(cl)
            if g is not None and not g.is_empty:
                c = g.centroid; ang = math.degrees(math.atan2(c.y - y, c.x - x)); break
        _elevator(m, x, y, ang, lod)
    _terrace(m, lod)


# ===============================================================================
#  props
# ===============================================================================

def place(cell):
    if cell != CELL: return
    S = surfaces(CELL); B = _bld()

    def ok(x, y, classes):
        return any((g := S.get(cl)) is not None and not g.is_empty and g.contains(Point(x, y)) for cl in classes) \
            and not B.contains(Point(x, y)) and not R.in_lane(x, y, .35)

    # park info board on the main path, near the mapped benches
    for (x, y, rot) in ((7303.5, -3336.0, 250.0),):
        if ok(x, y, ("path_paved", "pavement", "grass", "yard")):
            yield "furniture/info_board", x, y, float(ground(x, y)) + .02, rot, 1.0
    # bins and bike racks beside the two busiest metro entrances
    for (ex, ey), spots in (
        ((7252.3, -3293.9), (("furniture/bin_steel", (2.6, 1.4)), ("furniture/bike_rack", (-3.0, 1.0)))),
        ((7225.2, -3287.8), (("furniture/bin_steel", (-2.4, 1.6)),)),
        ((7276.0, -3240.4), (("furniture/bike_rack", (2.2, 1.2)),)),
    ):
        for name, (dx, dy) in spots:
            x, y = ex + dx, ey + dy
            if ok(x, y, ("pavement", "path_paved", "grass")):
                yield name, x, y, float(ground(x, y)) + .13, rng(x, y, "metroprop").uniform(0, 20), 1.0