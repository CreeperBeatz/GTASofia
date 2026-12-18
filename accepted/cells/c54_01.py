"""c54_01 - the north-west end of buil. Krasty Pastukhov: Dom na kultura Iskar, the
police station, the sports hall, two 1950s brick blocks and the park belt.

Hand-made details on top of the mapped ground:
  * a small playground (mapped point) with a sand pad,
  * paved forecourts at the DK entrance and the kiosk,
  * dirt links from the brick blocks to the service road and into the wood,
  * a couple of benches on the park footways, a clothes line in bl.142's yard.
Standalone: no imports from other cell files."""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import unary_union, nearest_points
from ks import ground, rng, surfaces, cell_box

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

def _link(m, cell, mask, x, y, w=1.8, reach=60.0):
    """a dirt track from (x, y) to the nearest mapped footway / road, clipped by the mask"""
    from ks import D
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
    _track(m, cell, mask, [(x, y), best], w)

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
def build(cell, m, lod):
    step = 4.0 if lod == 0 else 8.0
    mask = _mask(cell)
    r = rng(cell, "court")

    # --- playground at the mapped point (9026, -1378), in the yard south of bl.140
    px, py = 9026.0, -1378.0
    if _free(mask, px, py):
        _slab(m, cell, mask, px, py, 17, 12, 25, mat="sand", dz=.12, step=step)

    # --- DK Iskar forecourt: the entrance (9159.3, -1311.2) opens WNW to the boulevard
    ex, ey = 9159.3, -1311.2
    a = math.radians(145.5)
    _slab(m, cell, mask, ex + 6.5 * math.cos(a), ey + 6.5 * math.sin(a), 13, 9, 55.5, step=step)

    # --- kiosk forecourt, opening WSW
    kx, ky = 9126.2, -1355.0
    if _free(mask, kx, ky - 4):
        _slab(m, cell, mask, kx + 1.2, ky - 4.3, 9, 5.5, 15, step=step)

    # --- bl.142 (brick, 4 storeys): yard opens east into the wood
    if _free(mask, 9094, -1365):
        _track(m, cell, mask, [(9092, -1362), (9104, -1357)], 1.8, step=step)
    _link(m, cell, mask, 9019.1 + 14, -1325.7 + 9, w=1.8)      # bl.140 -> service road

    # --- a bench or two where the park footways bend
    for (bx, by, rot) in ((9053.0, -1259.5, 305), (9031.5, -1284.0, 320)):
        if _free(mask, bx, by):
            pass                                              # bench itself comes from place()

    # --- clothes line in bl.142's yard
    if _free(mask, 9095.5, -1366) and _free(mask, 9100.5, -1369):
        _line(m, 9095.5, -1366, 9100.5, -1369, rng(9095, -1366, "line"), step)


def place(cell):
    mask = _mask(cell)
    zc = lambda x, y, dz: ground(x, y) + dz
    # playground gear on the sand pad
    for name, x, y, rot in (("swing", 9023.5, -1376.5, 115), ("slide", 9029.0, -1379.5, 240),
                            ("spring_rider", 9026.5, -1381.5, 30)):
        if _free(mask, x, y):
            yield "furniture/" + name, x, y, zc(x, y, .08), rot, 1.0
    if _free(mask, 9030.5, -1374.0):
        yield "furniture/bench", 9030.5, -1374.0, zc(9030.5, -1374.0, .06), 135, 1.0
    # DK forecourt: two benches facing the park, a bin by the door
    for (x, y, rot) in ((9151.0, -1304.8, 235), (9154.6, -1308.6, 235)):
        if _free(mask, x, y):
            yield "furniture/bench_iron", x, y, zc(x, y, .15), rot, 1.0
    if _free(mask, 9157.2, -1309.6):
        yield "furniture/bin_steel", 9157.2, -1309.6, zc(9157.2, -1309.6, .15), 0, 1.0
    # kiosk
    if _free(mask, 9128.6, -1360.2):
        yield "furniture/bench", 9128.6, -1360.2, zc(9128.6, -1360.2, .15), 105, 1.0
    if _free(mask, 9125.4, -1357.6):
        yield "furniture/bin_steel", 9125.4, -1357.6, zc(9125.4, -1357.6, .15), 0, 1.0
    # bl.142 yard
    if _free(mask, 9092.5, -1369.5):
        yield "furniture/bench_iron", 9092.5, -1369.5, zc(9092.5, -1369.5, .06), 55, 1.0
    # park benches on the grass beside the footways
    for (x, y, rot) in ((9053.0, -1259.5, 305), (9031.5, -1284.0, 320)):
        if _free(mask, x, y):
            yield "furniture/bench_iron", x, y, zc(x, y, .06), rot, 1.0