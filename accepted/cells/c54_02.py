"""c54_02 - the middle of the Druzhba: three 90 m panel rows (bl.34/35/36) with their
street-side stair entrances, four low brick blocks (145-148), three kindergartens.

Hand-made details:
  * concrete aprons at every mapped staircase entrance,
  * dirt tracks down the two courtyard corridors between the rows,
  * a playground (sand pad + gear) in the yard of DG "Ezhko Bezhko", benches and
    gravel pads at the other two kindergartens,
  * clothes lines and short links to the footways at the low brick blocks.
Standalone: no imports from other cell files."""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box

# ---------------------------------------------------------------- helpers (same in every cell file)
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "parking")
_PAVED = ("pavement", "path_paved", "path_unpaved", "cycleway")
ROADY = ("residential", "service", "footway", "path", "pedestrian", "living_street")

def _mask(cell):
    """everything a new path or pad must not cover"""
    sf = surfaces(cell)
    gs = [sf[k] for k in _BLOCK + _PAVED if sf.get(k) is not None]
    u = unary_union(gs) if gs else shapely.Polygon()
    shapely.prepare(u)
    return u

def _drape(m, cell, g, mat, dz, color=None, step=4.0):
    g = g.intersection(cell_box(cell))
    if g.is_empty:
        return
    for q in ([g] if g.geom_type == "Polygon" else getattr(g, "geoms", [])):
        if q.geom_type != "Polygon" or q.area < 0.4:
            continue
        m.drape(mat, q, dz, step, color)

def _track(m, cell, mask, pts, w, mat="gravel", dz=.10, color=None, step=4.0):
    _drape(m, cell, LineString(pts).buffer(w / 2, cap_style=1, join_style=1).difference(mask), mat, dz, color, step)

def _slab(m, cell, mask, cx, cy, L, W, ang, mat="paving", dz=.15, color=None, step=4.0):
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    ring = [(cx + ca * u - sa * v, cy + sa * u + ca * v)
            for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
    _drape(m, cell, shapely.Polygon(ring).difference(mask), mat, dz, color, step)

def _free(mask, x, y):
    return not mask.contains(Point(x, y))

def _link(m, cell, mask, x, y, w=1.6, reach=60.0):
    """a dirt track from (x, y) to the nearest mapped footway / road, clipped by the mask"""
    best, bd = None, 1e18
    for r in D.in_cell("roads", cell):
        if r["kind"] not in ROADY or len(r["pts"]) < 2:
            continue
        g = LineString([(p[0], p[1]) for p in r["pts"]])
        q = nearest_points(Point(x, y), g)[1]
        d = math.dist((x, y), (q.x, q.y))
        if d < bd and d < reach:
            bd, best = d, (q.x, q.y)
    if best is None:
        return
    _track(m, cell, mask, [(x, y), best], w, step=4.0)

def _line(m, x0, y0, x1, y1, r, step=4.0):
    """a clothes line: two steel poles, a sagging wire and a few faded sheets"""
    if step > 4.0:
        return                                              # far away: not worth the triangles
    z0, z1 = ground(x0, y0), ground(x1, y1)
    H, sag = 2.15, .22
    for (x, y, z) in ((x0, y0, z0), (x1, y1, z1)):
        m.tube("metal_dark", [(x, y, z), (x, y, z + H)], .035, 5, "#4a4d4f")
    at = lambda t: (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                    z0 + (z1 - z0) * t + H - sag * math.sin(math.pi * t))
    m.tube("metal_dark", [at(t / 4) for t in range(5)], .012, 4, "#3b3d3e")
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    COLS = ("#c9c5ba", "#8b99a6", "#a6685f", "#7d8a70", "#b9ad92", "#d6d2c6")
    for t in (.18, .38, .62, .82):
        if r.random() < .3:
            continue
        px, py, pz = at(t)
        wd = r.uniform(.5, .75); drop = r.uniform(.65, .95); wind = r.uniform(-.18, .18)
        nx, ny = -uy, ux
        a = (px - ux * wd, py - uy * wd, pz - .03)
        b = (px + ux * wd, py + uy * wd, pz - .03)
        c = (b[0] + nx * wind, b[1] + ny * wind, pz - drop)
        d = (a[0] + nx * wind, a[1] + ny * wind, pz - drop)
        m.quad("fabric", a, b, c, d, color=COLS[r.randrange(len(COLS))])

# ---------------------------------------------------------------- the cell
# mapped staircase entrances of the three rows, on their street (WNW) long walls
ROWS = {
    "34": [(8993.0, -1121.9), (9003.3, -1107.1), (9013.5, -1092.5), (9024.0, -1077.4), (9034.4, -1062.5)],
    "35": [(9030.3, -1147.7), (9040.6, -1132.9), (9050.8, -1118.3), (9061.3, -1103.2), (9071.7, -1088.3)],
    "36": [(9068.3, -1173.9), (9078.6, -1159.1), (9088.8, -1144.5), (9099.3, -1129.4), (9109.6, -1114.5)],
}
WA = math.radians(145.5)                      # outward normal of the street walls
WNX, WNY = math.cos(WA), math.sin(WA)

def build(cell, m, lod):
    step = 4.0 if lod == 0 else 8.0
    mask = _mask(cell)

    # --- entrance aprons: a little concrete pad in front of every staircase door
    for es in ROWS.values():
        for (ex, ey) in es:
            _slab(m, cell, mask, ex + 1.5 * WNX, ey + 1.5 * WNY, 3.4, 2.6, 55.2, step=step)

    # --- the two courtyard corridors between the rows, street end to inner end
    _track(m, cell, mask, [(9010.9, -1146.4), (9063.5, -1070.8)], 2.2, step=step)
    _track(m, cell, mask, [(9048.2, -1172.2), (9100.9, -1096.6)], 2.2, step=step)

    # --- DG "Ezhko Bezhko": sand playground in the big yard north-east of the zigzag
    if _free(mask, 9139, -1035.3):
        _slab(m, cell, mask, 9139, -1035.3, 20, 14, 60, mat="sand", dz=.12, step=step)
    # --- the two smaller kindergartens: gravel pad + a bench each
    if _free(mask, 9082.7, -1006.6):
        _slab(m, cell, mask, 9082.7, -1006.6, 7, 4.5, 128, mat="gravel", dz=.12, step=step)
    if _free(mask, 9130.5, -1013.5):
        _slab(m, cell, mask, 9130.5, -1013.5, 6, 4, 60, mat="gravel", dz=.12, step=step)

    # --- low brick blocks: short links to the nearest footway
    for (x, y) in ((9151.2, -1161.0), (9188.0, -1185.9), (9173.8, -1127.9), (9186.3, -1084.9), (9142.6, -1094.8)):
        if _free(mask, x, y):
            _link(m, cell, mask, x + 6 * math.cos(math.radians(135)), y + 6 * math.sin(math.radians(135)))

    # --- clothes lines in the yards of the low blocks
    for (x0, y0, x1, y1) in ((9145.0, -1158.8, 9149.0, -1154.8),      # bl.145
                             (9168.0, -1122.0, 9172.0, -1126.0),      # bl.147
                             (9187.9, -1091.6, 9192.4, -1088.6)):     # bl.148
        if _free(mask, x0, y0) and _free(mask, x1, y1):
            _line(m, x0, y0, x1, y1, rng(x0, y0, "line"), step)


def place(cell):
    mask = _mask(cell)
    zc = lambda x, y, dz: ground(x, y) + dz
    # benches in the courtyard corridors, facing the rows
    for (x, y, rot) in ((9038.6, -1107.4, 325), (9076.3, -1133.2, 325)):
        if _free(mask, x, y):
            yield "furniture/bench_iron", x, y, zc(x, y, .06), rot, 1.0
    # Ezhko Bezhko playground: gear on the sand, benches at its sides, a bin
    for name, x, y, rot in (("swing", 9136.0, -1032.5, 60), ("slide", 9141.5, -1037.5, 240),
                            ("climbing_frame", 9137.5, -1039.5, 150), ("spring_rider", 9143.0, -1033.5, 0)):
        if _free(mask, x, y):
            yield "furniture/" + name, x, y, zc(x, y, .08), rot, 1.0
    for (x, y, rot) in ((9131.8, -1037.6, 25), (9146.0, -1031.5, 205)):
        if _free(mask, x, y):
            yield "furniture/bench_iron", x, y, zc(x, y, .06), rot, 1.0
    if _free(mask, 9141.0, -1042.0):
        yield "furniture/bin_steel", 9141.0, -1042.0, zc(9141.0, -1042.0, .06), 0, 1.0
    # small kindergartens
    if _free(mask, 9080.8, -1006.1):
        yield "furniture/bench", 9080.8, -1006.1, zc(9080.8, -1006.1, .06), -30, 1.0
    if _free(mask, 9129.1, -1016.1):
        yield "furniture/bench", 9129.1, -1016.1, zc(9129.1, -1016.1, .06), 60, 1.0
    # low blocks: a bin where the clothes lines are
    for (x, y) in ((9147.6, -1156.2), (9170.6, -1123.4)):
        if _free(mask, x, y):
            yield "furniture/bin_steel", x, y, zc(x, y, .06), 0, 1.0