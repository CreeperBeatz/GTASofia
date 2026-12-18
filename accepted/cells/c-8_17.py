"""c-8_17: the campus yard on Suhodolska street (Ovcha kupel NW).
A 4-floor institute block (w167324660) behind a service road, a big warehouse hall north of the
street, two low office pavilions at the west gate, a monument of Lyuben Karavelov in the middle
of the yard. What the generic modules leave empty: the paved entrance plaza with its flower beds,
the worn paths people cut across the yard, benches and bins at the entrance, parked cars along
the street edge, the relief panel on the north facade."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import ground, rng, surfaces, cell_box
from ks import roads as R

# --------------------------------------------------------------- helpers (copied, not imported)
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13, "path_unpaved": .02,
      "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06, "pitch": .06, "playground": .06}

def _site(cell):
    sf = surfaces(cell)
    bx = cell_box(cell)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if R.line(r).intersects(bx.buffer(30))]) or Point(1e7, 1e7)
    shapely.prepare(lane)
    return sf, lane

def _cls(sf, x, y):
    for k, g in sf.items():
        if g is not None and shapely.contains(g, Point(x, y)):
            return k
    return "yard"

def zof(sf, x, y):
    return float(ground(x, y)) + DZ.get(_cls(sf, x, y), 0.0)

def _lay(m, mat, g, sf, lod, dz_land, dz_road=.03, color=None):
    """same as _drape but splitting by the ground class of this cell"""
    if g is None or g.is_empty:
        return
    step = 2 if lod == 0 else 6
    for k in ("yard", "grass", "industrial", "bare", "wood"):
        p = g.intersection(sf[k]) if k in sf else None
        if p is not None and not p.is_empty:
            m.drape(mat, p, dz=dz_land, step=step, color=color)
    for k in ("pavement", "path_paved", "cycleway", "steps"):
        p = g.intersection(sf[k]) if k in sf else None
        if p is not None and not p.is_empty:
            m.drape(mat, p, dz=dz_land + .03, step=step, color=color)
    for k in ("carriageway", "parking", "tram_bed"):
        p = g.intersection(sf[k]) if k in sf else None
        if p is not None and not p.is_empty:
            m.drape(mat, p, dz=dz_road, step=step, color=color)
    p = sf.get("path_unpaved")
    if p is not None:
        q = g.intersection(p)
        if q is not None and not q.is_empty:
            m.drape(mat, q, dz=dz_land - .04, step=step, color=color)

def _box(m, mat, x, y, z0, sx, sy, sz, rot=0.0, color=None):
    m.box(mat, (x, y, z0 + sz / 2), (sx, sy, sz), rot=rot, color=color)

def _fence(m, pts, lod, h=1.1, color="#8d8f8c"):
    """post-and-rail wire fence along a polyline: steel posts, two thin rails"""
    r = math.radians
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        if L < .3:
            continue
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        z = float(ground(mx, my))
        for hz in (.55, 1.02):
            _box(m, "metal_dark", mx, my, z + hz, L, .04, .04, ang, color)
        if lod == 0:
            n = max(2, int(L / 2.5) + 1)
            for k in range(n):
                t = k / (n - 1)
                px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                _box(m, "metal_dark", px, py, float(ground(px, py)), .06, .06, h, 0.0, color)

def _clothesline(m, x, y, along=8.0, rot=0.0, lod=0):
    """two steel poles, a wire between them and a few hanging cloths"""
    a = math.radians(rot)
    dx, dy = math.cos(a), math.sin(a)
    z = float(ground(x, y))
    for s in (-.5, .5):
        px, py = x + dx * along * s, y + dy * along * s
        _box(m, "metal_dark", px, py, float(ground(px, py)) - .1, .07, .07, 2.0)
    m.tube("metal_dark", [(x - dx * along / 2, y - dy * along / 2, z + 1.85), (x + dx * along / 2, y + dy * along / 2, z + 1.85)], .012, 4)
    if lod == 0:
        cloth = ("#b9b4a8", "#7d8894", "#a88f6c", "#c4c0b4", "#6e7a82")
        for k in range(5):
            t = -0.36 + k * .18
            cx, cy = x + dx * along * t, y + dy * along * t
            _box(m, "fabric", cx, cy, z + 0.95, .02, .62, .85, rot, cloth[k % len(cloth)])

# ===============================================================================
def build(cell, m, lod):
    sf, lane = _site(cell)
    r = rng(cell, "det")
    # ---- entrance plaza in front of the north facade of the institute block, round the monument
    plaza = Point(-3285, 1931).buffer(7.0, 16).union(sbox(-3306, 1924, -3250, 1939))
    _lay(m, "paving_slab", plaza, sf, lod, .13)
    # ---- path from the zebra crossing on Suhodolska down to the plaza
    path = LineString([(-3281, 1957), (-3282, 1948), (-3284, 1941), (-3285, 1935)]).buffer(1.7, 8)
    _lay(m, "paving_slab", path, sf, lod, .13)
    # ---- worn paths cut across the yard: to the warehouse side and round to the west gate
    for line, w in (([(-3292, 1930), (-3310, 1926), (-3330, 1918), (-3352, 1908)], 1.1),
                    ([(-3278, 1932), (-3262, 1928), (-3246, 1922), (-3232, 1912)], 1.1),
                    ([(-3285, 1938), (-3286, 1946), (-3284, 1954)], 1.3)):
        _lay(m, "soil", LineString(line).buffer(w, 6), sf, lod, .09)
    # ---- flower beds flanking the entrance path, with a low brick edge (in the plaza,
    #      south of the campus service road, clear of its lane)
    for fx in (-3278.5, -3290.5):
        g = sbox(fx - 1.6, 1934.5, fx + 1.6, 1937.5)
        _lay(m, "soil", g, sf, lod, .17, color="#6b5a44")
        if lod == 0:
            for (ex, ey, sx, sy) in ((fx, 1934.4, 3.4, .12), (fx, 1937.6, 3.4, .12), (fx - 1.66, 1936.0, .12, 3.3), (fx + 1.66, 1936.0, .12, 3.3)):
                _box(m, "brick", ex, ey, float(ground(ex, ey)) + .06, sx, sy, .22, 0.0, "#9a8f7c")
    # ---- plantings: low hedge mounds in every bed, flower heads at lod 0
    rb = rng(cell, "bed")
    for fx in (-3278.5, -3290.5):
        for k in range(7):
            px = fx - 1.1 + (k % 4) * .73 + rb.uniform(-.12, .12)
            py = 1935.0 + (k // 4) * 1.1 + rb.uniform(-.15, .15)
            s = .5 + rb.uniform(-.08, .12)
            _box(m, "hedge", px, py, float(ground(px, py)) + .15, s, s, .4 + rb.uniform(0, .2), 0.0,
                 rb.choice(("#5d6b4a", "#66714f", "#576247")))
        if lod == 0:
            for k in range(9):
                px = fx - 1.3 + rb.uniform(0, 2.6)
                py = 1934.9 + rb.uniform(0, 2.2)
                _box(m, "hedge", px, py, float(ground(px, py)) + .38, .22, .22, .3, 0.0,
                     rb.choice(("#8a4a3a", "#a8823f", "#77627e", "#96566b")))
    # ---- relief panel on the north facade (the mapped artwork, edge 12 at 55 m)
    nx, ny = 0.111, 0.994
    tx, ty = ny, -nx
    ang = math.degrees(math.atan2(ty, tx))
    px, py = -3302.5 + nx * .07, 1923.0 + ny * .07
    z = float(ground(px, py))
    _box(m, "stone", px, py, z + 1.5, 1.5, .12, 1.05, ang, "#a89b86")
    if lod == 0:
        _box(m, "stone", px + nx * .05, py + ny * .05, z + 1.62, 1.2, .06, .8, ang, "#8f8471")
    # (no fence along the plaza's north edge: the service road runs right there and
    #  cars park along its edge; the shrub row below marks the plaza border instead)

def place(cell):
    sf, lane = _site(cell)
    # benches and bins around the monument, bike rack and notice board at the entrance
    yield "furniture/bench", -3279.5, 1934.0, zof(sf, -3279.5, 1934.0), -35, 1.0
    yield "furniture/bench", -3290.5, 1933.0, zof(sf, -3290.5, 1933.0), -150, 1.0
    yield "furniture/bench_iron", -3285.5, 1925.5, zof(sf, -3285.5, 1925.5), 90, 1.0
    yield "furniture/bin_steel", -3277.0, 1931.5, zof(sf, -3277.0, 1931.5), 0, 1.0
    yield "furniture/bin_steel", -3293.0, 1930.5, zof(sf, -3293.0, 1930.5), 0, 1.0
    yield "furniture/bike_rack", -3272.5, 1936.5, zof(sf, -3272.5, 1936.5), 90, 1.0
    yield "furniture/info_board", -3287.5, 1932.5, zof(sf, -3287.5, 1932.5), -90, 1.0
    # shrubs in a row along the plaza's north edge, open where the path comes in
    for i, sx in enumerate((-3302, -3296, -3290, -3278, -3272, -3266, -3260, -3254)):
        n = "trees/shrub" if i % 2 else "trees/shrub_b"
        yield n, sx, 1938.5, zof(sf, sx, 1938.5), 0, 1.0
    # cars parked along the street edge in front of the campus, a van by the warehouse
    for n, x, y, rot in (("vehicles/hatch", -3296, 1968, 92), ("vehicles/wagon", -3290, 1968, 92),
                         ("vehicles/saloon", -3284, 1968.5, 92), ("vehicles/punto", -3260, 1966.5, 90),
                         ("vehicles/ducato", -3246, 1968, 88), ("vehicles/compact", -3254, 1966.5, 90)):
        yield n, x, y, float(ground(x, y)) + .0, rot, 1.0
    # waste containers at the warehouse end of the yard
    yield "furniture/container_green", -3236, 1972, zof(sf, -3236, 1972), 20, 1.0
    yield "furniture/bin_steel", -3230, 1968, zof(sf, -3230, 1968), 0, 1.0
