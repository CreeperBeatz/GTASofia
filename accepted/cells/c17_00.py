"""Cell c17_00 (Южен парк: the low hospital building on Елиезер Папо, the lake at the
south-west corner): the mapped entrance sits 1.4 m above the footpath with only a step
or two, so it gets a proper ramp with kerbs and a handrail; the worn dirt strip from
the bricked service road to the door becomes a paved walk; two planted beds frame the
entrance. At the lake the paved loop gets a bench and a bin for the view. Trees, wood,
water and the paths themselves are the shared modules'."""
import math
import shapely
from shapely.ops import nearest_points
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces
import ks.roads as R

CONC = "#a5a199"
BUSH = ["#5c6b47", "#556443", "#64704d", "#5a694a"]
FLOWERS = ["#9a5a52", "#a8894f", "#c4bcae", "#6f5f7d", "#a06a50", "#8f5060", "#9a8f5c"]


def _dbl(m, mat, A, B, C, Dp, color=None):
    m.tri(mat, [A, B, C, A, C, Dp, C, B, A, Dp, C, A], None, color)


def _clump(m, x, y, z, w, h, color):
    """Rounded bush mound with a few small flower tips on top."""
    m.revolve("plastic", [(0.0, 0.0), (w * 0.5, h * 0.45), (w * 0.34, h * 0.85), (0.0, h)], (x, y, z), 6, color)
    for k in range(3):
        a = k * 2.1 + x * 0.7 + y * 0.3
        fx, fy = x + w * 0.24 * math.cos(a), y + w * 0.24 * math.sin(a)
        fz = z + h * (0.62 + 0.18 * ((k * 37) % 3) / 2)
        _dbl(m, "plastic", (fx - .045, fy - .045, fz), (fx + .045, fy + .045, fz),
             (fx + .045, fy + .045, fz + .07), (fx - .045, fy - .045, fz + .07), FLOWERS[(k + int(x)) % len(FLOWERS)])


def build(cell, m, lod):
    r = rng(cell, "forecourt")
    b = D.by_id["w166213812"]
    e = (1668.89, -1445.28)                                   # main entrance, edge 2 at 4.72 m
    n = (-0.954, -0.299)                                      # outwards from that wall
    u = (0.299, -0.954)                                       # along the wall
    zg = b.zg
    # ---- ramp from the footpath up to the entrance platform
    top = (e[0] + n[0] * 1.3, e[1] + n[1] * 1.3)
    bot = (e[0] + n[0] * 10.2, e[1] + n[1] * 10.2)
    zb = ground(*bot) - 0.25
    pts = [(top[0] + (bot[0] - top[0]) * k / 10, top[1] + (bot[1] - top[1]) * k / 10) for k in range(11)]
    zs = [zg - 0.03 + (zb - (zg - 0.03)) * k / 10 for k in range(11)]
    prof = [(-0.9, -0.35), (-0.9, 0.16), (-0.62, 0.16), (-0.62, 0.0), (0.62, 0.0), (0.62, 0.16), (0.9, 0.16), (0.9, -0.35)]
    m.sweep("concrete", prof, pts, zs, closed=True, color=CONC)
    if lod == 0:
        for side in (-0.72, 0.72):
            rp = [(p[0] - n[1] * side, p[1] + n[0] * side, z + 0.95) for p, z in zip(pts, zs)]
            m.tube("metal", rp, 0.03, 5, "#7d8388")
            for k in range(0, 11, 3):
                p, z = pts[k], zs[k]
                m.tube("metal", [(p[0] - n[1] * side, p[1] + n[0] * side, z), (p[0] - n[1] * side, p[1] + n[0] * side, z + 0.95)], 0.022, 5, "#7d8388")
    # ---- paved walk from the bricked service road to the door (not over the mapped pad)
    cw = surfaces(cell).get("carriageway")
    pad = surfaces(cell).get("path_paved")
    if cw is not None and not cw.is_empty:
        road = nearest_points(Point(e), cw)[1].coords[0]
        walk = LineString([road, (e[0] + n[0] * 1.0, e[1] + n[1] * 1.0)]).buffer(1.1, cap_style=2)
        if pad is not None and not pad.is_empty:
            walk = walk.difference(pad)
        m.drape("paving_slab", walk, 0.13, 2.0, "#b3afa5")
    # ---- two planted beds framing the entrance
    for s in (-1, 1):
        cx, cy = e[0] + u[0] * 3.4 * s + n[0] * 2.6, e[1] + u[1] * 3.4 * s + n[1] * 2.6
        ring = [(cx + 1.2 * math.cos(2 * math.pi * i / 20), cy + 1.2 * math.sin(2 * math.pi * i / 20)) for i in range(20)]
        m.drape("soil", Polygon(ring), 0.06, 2.0)
        if lod == 0:
            m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .18), (-.06, .18)], ring, closed=True,
                    z=lambda xs, ys: ground(xs, ys), caps=False)
            for k in range(22):
                a, rr = r.uniform(0, 6.28), r.uniform(0, 0.75)
                _clump(m, cx + rr * math.cos(a), cy + rr * math.sin(a), ground(cx, cy) + 0.06,
                       r.uniform(.45, .8), r.uniform(.3, .55), r.choice(BUSH))


def place(cell):
    r = rng(cell, "seat")
    pad = surfaces(cell).get("path_paved")
    spots = [("furniture/bench_iron", 1665.0, -1449.0, 44.0),
             ("furniture/bench_iron", 1663.2, -1451.6, 44.0),
             ("furniture/bin_steel", 1666.6, -1448.9, 0.0),
             ("furniture/bin_steel", 1664.5, -1451.3, 0.0),
             ("furniture/bike_rack", 1662.5, -1447.5, -72.6),
             ("furniture/bike_rack", 1663.6, -1446.2, -72.6),
             ("furniture/bench_iron", 1616.0, -1558.0, -105.0),      # lake shore
             ("furniture/bin_steel", 1617.6, -1556.6, 0.0)]
    for name, x, y, rot in spots:
        q = R.push_out(x, y, 0.4)
        if q:
            x, y = q
        dz = 0.13 if (pad is not None and not pad.is_empty and pad.distance(Point(x, y)) < 0.9) else 0.02
        yield name, x, y, ground(x, y) + dz, rot + r.uniform(-3, 3), 1.0