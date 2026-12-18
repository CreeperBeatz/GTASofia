"""c54_03 - the south-east end: bl.37 (127 m, seven staircases to the quiet side
street), the three EPK towers 29 / 29A / 29B with the low office wing, the shop by
Iskarsko shose and the big car park.

Hand-made details:
  * a gravel footpath along the bl.37 facade with concrete aprons at the doors,
    two benches and bins on the pavement side,
  * dirt paths through the tower courtyard (west court and the pocket between
    29 and the office wing), benches, a bin, a clothes line,
  * a paved frontage with bench, bin and bike rack at the shop.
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

def _link(m, cell, mask, x, y, w=1.8, reach=60.0):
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
# bl.37 staircases (mapped) and the outward normal of their wall, towards the side street
B37 = [(9206.8, -998.9), (9192.1, -989.1), (9176.8, -978.9), (9161.5, -968.7),
       (9146.3, -958.6), (9131.0, -948.4), (9115.8, -938.2)]
NA = math.radians(56.3)
NNX, NNY = math.cos(NA), math.sin(NA)         # wall -> street

def build(cell, m, lod):
    step = 4.0 if lod == 0 else 8.0
    mask = _mask(cell)

    # --- bl.37: gravel path along the facade + apron at every door
    _track(m, cell, mask, [(B37[0][0] + 1.7 * NNX, B37[0][1] + 1.7 * NNY),
                           (B37[-1][0] + 1.7 * NNX, B37[-1][1] + 1.7 * NNY)], 2.0, step=step)
    for (ex, ey) in B37:
        _slab(m, cell, mask, ex + 1.7 * NNX, ey + 1.7 * NNY, 3.2, 2.4, -33.6, step=step)

    # --- tower courtyard: west court north-south, the pocket east of bl.29,
    #     and a footpath hugging the south wall of bl.29
    _track(m, cell, mask, [(9022, -902), (9020, -914), (9017, -928)], 2.0, step=step)
    _track(m, cell, mask, [(9068, -921), (9052, -922), (9046, -926)], 2.0, step=step)
    _track(m, cell, mask, [(9028, -934), (9046, -930)], 1.8, step=step)
    _link(m, cell, mask, 9060, -937, w=1.8)                  # office wing -> service road

    # --- shop frontage on the car-park side
    if _free(mask, 9177.4, -862.7):
        _slab(m, cell, mask, 9177.4, -862.7, 10, 5, 58, step=step)


def place(cell):
    mask = _mask(cell)
    zc = lambda x, y, dz: ground(x, y) + dz
    # bl.37: two benches and bins on the pavement side between the staircases
    for (x, y) in ((9186.0, -981.6), (9140.2, -951.1)):
        if _free(mask, x, y):
            yield "furniture/bench_iron", x, y, zc(x, y, .13), 56, 1.0
    for (x, y) in ((9184.2, -982.6), (9138.4, -952.1)):
        if _free(mask, x, y):
            yield "furniture/bin_steel", x, y, zc(x, y, .13), 0, 1.0
    # tower courtyard: benches facing each other across the west court
    for (x, y, rot) in ((9019.5, -917.0, -15), (9049.0, -924.0, 190)):
        if _free(mask, x, y):
            yield "furniture/bench_iron", x, y, zc(x, y, .06), rot, 1.0
    for (x, y) in ((9020.5, -919.5), (9047.5, -925.5)):
        if _free(mask, x, y):
            yield "furniture/bin_steel", x, y, zc(x, y, .06), 0, 1.0
    # shop: bench, bin, bike rack on the frontage
    if _free(mask, 9175.6, -861.4):
        yield "furniture/bench", 9175.6, -861.4, zc(9175.6, -861.4, .15), 150, 1.0
    if _free(mask, 9179.2, -864.6):
        yield "furniture/bin_steel", 9179.2, -864.6, zc(9179.2, -864.6, .15), 0, 1.0
    if _free(mask, 9174.2, -859.6):
        yield "furniture/bike_rack", 9174.2, -859.6, zc(9174.2, -859.6, .06), 58, 1.0