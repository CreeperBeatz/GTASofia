"""c57_02 - the rail siding and the small industrial shops of Iskara: gravel yards,
worn dirt tracks between the warehouses, a stack of old sleepers and rails by the switch."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, surfaces, rng

BLOCK = ("building", "carriageway", "tram_bed", "water", "cut")


def _sf(cell):
    return surfaces(cell)


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


_DZ = {"pavement": .13, "path_paved": .13, "grass": .06, "yard": .06, "wood": .06,
       "path_unpaved": .02, "bare": .0, "industrial": .0}


def _z(sf, x, y, extra=0.0):
    c = _cls(sf, x, y)
    return float(ground(x, y)) + _DZ.get(c, 0.0) + extra


def _strip(m, mat, a, b, w, dz, step=2.0):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1e-9
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    ring = [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]
    m.drape(mat, Polygon(ring), dz, step)


def _pallet_stack(m, x, y, z, ang, n, col):
    """A stack of worn wooden pallets: three slats per pallet over bearer boards."""
    a = math.radians(ang)
    px, py = -math.sin(a), math.cos(a)          # across the slats
    for k in range(n):
        zz = z + .05 + k * .135
        for s in (-.3, 0, .3):
            m.box("wood", (x + px * s, y + py * s, zz), (1.15, .12, .035), ang, col)
        if k in (0, n - 1):
            m.box("wood", (x, y, z + .022 + k * .135), (.15, .78, .045), ang, "#5f5040")


def _drum(m, x, y, z, col):
    ring = [(x + .29 * math.cos(a), y + .29 * math.sin(a)) for a in [i * math.tau / 9 for i in range(9)]]
    m.prism("metal", ring, z, z + .88, top=True, top_color="#54504a", color=col)
    for h in (.3, .58):  # rolling ribs
        m.prism("metal", [(x + .305 * math.cos(a), y + .305 * math.sin(a)) for a in [i * math.tau / 9 for i in range(9)]],
                z + h, z + h + .04, color=col)


def build(cell, m, lod):
    if lod > 1: return
    sf = _sf(cell)
    r = rng(cell, "yardclutter")
    # worn gravel-dirt tracks: from the two big sheds toward the siding and the switch
    _strip(m, "gravel", (9778, -1140), (9740, -1128), 3.2, .02)
    _strip(m, "gravel", (9740, -1128), (9706, -1122), 2.6, .02)
    _strip(m, "gravel", (9766, -1112), (9738, -1102), 2.4, .02)
    _strip(m, "gravel", (9758, -1044), (9742, -1058), 2.2, .02)
    _strip(m, "soil", (9706, -1122), (9690, -1108), 2.0, .02)
    # an apron of old ballast in front of the warehouse doors
    _strip(m, "ballast", (9796, -1146), (9786, -1130), 4.0, .03)

    if lod == 0:
        # a stack of used sleepers and two loose rails lying by the switch
        x0, y0 = 9703.5, -1123.5; z = float(ground(x0, y0))
        for i in range(6):
            m.box("wood", (x0 + (i % 2) * .12, y0 + i * .05, z + .08 + (i // 4) * .17), (2.4, .26, .16), 24, "#6e5a45")
        for k, (ax, ay, bx, by) in enumerate([(9700, -1119, 9707, -1114.5), (9700.6, -1120.2, 9707.6, -1115.7)]):
            za, zb = float(ground(ax, ay)) + .06, float(ground(bx, by)) + .06
            m.box("rail", ((ax + bx) / 2, (ay + by) / 2, (za + zb) / 2), (math.hypot(bx - ax, by - ay), .07, .09),
                  math.degrees(math.atan2(by - ay, bx - ax)), "#7a6a58")
        # concrete wheel stops in front of the big shed
        for t in (-.5, 0, .5):
            px, py = 9793 + t * 6, -1146 + t * 3.4
            m.box("concrete", (px, py, float(ground(px, py)) + .09), (1.6, .22, .18), -31, "#a5a199")

        # stored material along the blank wall of the long shed (w1084302815): pallets,
        # drums, crates - the way a working yard looks, 1.3 m clear of the wall
        A = (9762.5, -1123.0); B = (9771.4, -1107.9)
        ux, uy = (B[0] - A[0]) / 17.53, (B[1] - A[1]) / 17.53       # along the wall
        nx, ny = -uy, ux                                             # out to the yard
        def pos(t, off): return (A[0] + t * 17.53 * ux + off * nx, A[1] + t * 17.53 * uy + off * ny)
        wang = math.degrees(math.atan2(B[1] - A[1], B[0] - A[0]))
        for (t, off, npal, col) in [(.18, 1.5, 5, "#7c6a50"), (.29, 1.35, 3, "#6e5c44")]:
            px, py = pos(t, off)
            _pallet_stack(m, px, py, float(ground(px, py)) + .02, wang + r.uniform(-4, 4), npal, col)
        for (t, off, col) in [(.50, 1.25, "#5b6d78"), (.55, 1.3, "#7d5c49"), (.605, 1.2, "#6a6f66")]:
            px, py = pos(t, off)
            _drum(m, px, py, float(ground(px, py)), col)
        for (t, off, s, col) in [(.72, 1.5, (1.0, .8, .78), "#8a7355"), (.80, 1.3, (.85, .7, .6), "#96815f")]:
            px, py = pos(t, off)
            m.box("wood", (px, py, float(ground(px, py)) + s[2] / 2), s, wang + r.uniform(-6, 6), col)


def place(cell):
    sf = _sf(cell)
    ok = lambda x, y: _cls(sf, x, y) not in BLOCK and _cls(sf, x, y) is not None

    def put(name, x, y, rot=0.0, sc=1.0):
        if not ok(x, y): return
        yield name, x, y, _z(sf, x, y), rot, sc

    # a few workmen's cars by the sheds
    yield from put("vehicles/punto", 9770.5, -1113.5, rot=118)
    yield from put("vehicles/hatch", 9773.5, -1116.5, rot=118)
    yield from put("vehicles/wagon", 9755, -1046, rot=35)
    yield from put("vehicles/ducato", 9752.5, -1048.5, rot=35)
    # waste by the sheds
    yield from put("furniture/container", 9768, -1108, rot=28)
    yield from put("furniture/bin_steel", 9776, -1137)
    yield from put("furniture/bin_steel", 9757, -1043)