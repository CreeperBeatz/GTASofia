"""c22_14 — streets and courtyards.

Sredets West: four big back-yards behind the blvd row, a small park wedge on the
south side, and a line of ground-floor cafes/bars along the streets. What this
cell adds:

* worn gravel desire-lines across the four big yards and through the park —
  draped 9 cm above the ground so they read as foot-worn dirt, not paving;
* two clotheslines in the big yards (poles, sagging wire, hung laundry);
* terrace tables + bistro umbrellas at the seven mapped amenity=cafe/restaurant
  pois that have no auto-terrace (the retail "eat" buildings draw their own);
* a few benches and a picnic table in the yards, away from the mapped points.

Every position was verified against the lane buffers and the building buffers.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks import Mesh, D, ground, rng, surfaces
from ks import roads

CELL = "c22_14"

# ------------------------------------------------------------------ desire lines
# (polyline, width) — clipped to the cell's green/yard surfaces at build time,
# so nothing ever lands on a road or inside a building.
YARD_LINES = [
    # east block (between the blvd and Han Asparuh)
    ([(2721, 1266), (2760, 1272), (2797, 1266)], 1.8),
    ([(2742, 1253), (2746, 1288), (2740, 1317)], 1.8),
    ([(2772, 1253), (2778, 1285), (2792, 1317)], 1.8),
    # west-middle block
    ([(2622, 1292), (2660, 1298), (2714, 1293)], 1.8),
    ([(2652, 1264), (2657, 1300), (2650, 1331)], 1.8),
    ([(2697, 1264), (2702, 1300), (2698, 1331)], 1.8),
    # north block
    ([(2630, 1362), (2668, 1368), (2725, 1363)], 1.8),
    ([(2682, 1333), (2687, 1366), (2681, 1397)], 1.8),
    ([(2712, 1333), (2707, 1366), (2711, 1397)], 1.8),
    # far-east yard
    ([(2750, 1346), (2775, 1349), (2797, 1344)], 1.8),
    ([(2776, 1326), (2779, 1346), (2775, 1366)], 1.8),
]
PARK_LINES = [  # the wood wedge south of the blvd
    ([(2652, 1247), (2662, 1235), (2674, 1222), (2684, 1209)], 1.4),
    ([(2674, 1222), (2690, 1218), (2702, 1219)], 1.4),
    ([(2662, 1235), (2636, 1228), (2612, 1226)], 1.4),
]

# ------------------------------------------------------------- cafe terraces
# building id + a marker for the amenity poi; the frame (facade direction and
# outward normal) is recomputed from the map data at build time.
TERRACES = [
    # building, poi marker, umbrella radius, shift along facade, number of tables
    ("w69106470", "cafe", 1.25, 0.0, 2),        # Teos bar
    ("w69106468", "restaurant", 0.60, 0.0, 2),  # Нееко (narrow pavement: small umbrella)
    ("w69106471", "restaurant", 1.25, 0.0, 2),  # Kuzina
    ("w289515786", "restaurant", 0.90, -1.0, 1),# Dark Sister (poi at the end of a 3.6 m edge)
    ("w289704377", "fast_food", 1.00, 0.0, 2),  # Glory hole
    ("w289515656", "fast_food", 0.60, 0.0, 2),  # Бетих
    ("w69106460", "cafe", 1.10, 0.0, 2),        # Dabov
]
_UMBRELLA = [(0.42, 0.52, 0.40), (0.60, 0.34, 0.28), (0.72, 0.66, 0.50),
             (0.34, 0.44, 0.54), (0.55, 0.48, 0.36), (0.40, 0.46, 0.36),
             (0.66, 0.58, 0.44)]
_CHAIR = [(0.42, 0.46, 0.40), (0.55, 0.52, 0.45), (0.35, 0.40, 0.33),
          (0.60, 0.55, 0.48)]
_PATHCOL = [(0.52, 0.47, 0.38), (0.56, 0.50, 0.40), (0.48, 0.44, 0.36)]

# --------------------------------------------------------------- clotheslines
# (pole a, pole b, laundry colours) — both poles and the wire verified in clear
# yard space, well off the lanes.
LINES = [
    ([(2760, 1288), (2778, 1292)], ["#c9cdd1", "#5a6a78", "#a8524a"]),
    ([(2662, 1362), (2680, 1366)], ["#d9cfae", "#7d8a6a", "#8a8f96"]),
]

# ------------------------------------------------------------------- helpers

def _circle(cx, cy, r, n=10):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n))
            for i in range(n)]


def _green(cell):
    sf = surfaces(cell)
    parts = [sf[k] for k in ("yard", "grass", "bare", "dirt", "path_unpaved")
             if k in sf and not sf[k].is_empty]
    return unary_union(parts) if parts else shapely.GeometryCollection()


def _path(m, green, pts, width, col, dz=0.10):
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=2) & green
    if g.is_empty:
        return
    m.drape("soil", g, dz=dz, step=2, color=col)


def _terrace_frame(bid, marker):
    """centre point 1.6 m out from the facade, facade angle and outward normal."""
    b = D.by_id[bid]
    p = next(q for q in b["pois"] if marker in q["kind"] and q.get("level") is None)
    e = b["edges"][p["edge"]]
    ring, i = b["ring"], p["edge"]
    a, c = ring[i], ring[(i + 1) % len(ring)]
    L = math.dist(a, c)
    u = ((c[0] - a[0]) / L, (c[1] - a[1]) / L)
    x = a[0] + u[0] * p["at"] + e["normal"][0] * 1.6
    y = a[1] + u[1] * p["at"] + e["normal"][1] * 1.6
    return x, y, math.degrees(math.atan2(u[1], u[0])), e["normal"]


def _table(m, x, y, z):
    m.prism("wood", _circle(x, y, .38), z + .72, z + .755, color=(.56, .45, .31))
    m.tube("metal_dark", [(x, y, z), (x, y, z + .72)], .035, 6, color=(.30, .30, .32))
    m.prism("metal_dark", _circle(x, y, .20, 8), z, z + .03, color=(.30, .30, .32))


def _chair(m, x, y, z, rot, color):
    m.box("plastic", (x, y, z + .44), (.44, .42, .05), rot, color)
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    bx, by = x - .19 * ca, y - .19 * sa          # back on the -u side
    m.box("plastic", (bx, by, z + .66), (.05, .42, .40), rot, color)


def _umbrella(m, x, y, z, r, color):
    m.tube("wood", [(x, y, z), (x, y, z + 2.3)], .025, 6, color=(.45, .38, .30))
    m.revolve("fabric", [(r, 2.02), (r * .55, 2.24), (.02, 2.32)],
              (x, y, z), sides=12, color=color)


def _terrace(m, bid, marker, r_umb, shift, ntab, seed):
    x, y, ang, nrm = _terrace_frame(bid, marker)
    z = ground(x, y)
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    x, y = x + shift * ca, y + shift * sa
    rr = rng(seed, "terrace")
    col = _UMBRELLA[rr.randrange(len(_UMBRELLA))]
    _umbrella(m, x, y, z, r_umb, col)
    for t in ((-1.05, 1.05) if ntab == 2 else (0.0,)):   # tables along the facade
        tx, ty = x + t * ca, y + t * sa
        _table(m, tx, ty, z)
        for dt in (-.65, .65):                      # chairs face the table
            rot = ang if dt < 0 else ang + 180
            _chair(m, tx + dt * ca, ty + dt * sa, z, rot,
                   _CHAIR[rr.randrange(len(_CHAIR))])


def _clothesline(m, pa, pb, colours, seed):
    rr = rng(seed, "clothes")
    za, zb = ground(*pa), ground(*pb)
    for p, z0 in ((pa, za), (pb, zb)):
        m.tube("concrete", [(p[0], p[1], z0), (p[0], p[1], z0 + 2.2)], .05, 6,
               color=(.64, .62, .58))
    top = 2.15
    n = 8
    pts = []
    for i in range(n + 1):
        t = i / n
        x = pa[0] + (pb[0] - pa[0]) * t
        y = pa[1] + (pb[1] - pa[1]) * t
        z = ground(x, y) + top - .25 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, .014, 4, color=(.28, .28, .30))
    ca = (pb[0] - pa[0]) / math.dist(pa, pb), (pb[1] - pa[1]) / math.dist(pa, pb)
    for k, hexcol in enumerate(colours):
        t = .18 + .30 * k + .05 * rr.random()
        i = int(t * n)
        p, q = pts[i], pts[min(i + 1, n)]
        w, l = .7 + .3 * rr.random(), 1.0 + .4 * rr.random()
        px, py = p[0], p[1]
        a = (px - ca[0] * w / 2, py - ca[1] * w / 2, p[2] - .02)
        b = (px + ca[0] * w / 2, py + ca[1] * w / 2, q[2] - .02)
        c = (b[0], b[1], b[2] - l)
        d = (a[0], a[1], a[2] - l)
        v = np.array([int(hexcol[i2:i2 + 2], 16) / 255 for i2 in (1, 3, 5)]) * .85 + .06
        m.quad("fabric", a, b, c, d, color=tuple(v))


# -------------------------------------------------------------------- build

def build(cell, m, lod):
    green = _green(cell)
    step_paths = YARD_LINES + PARK_LINES
    for k, (pts, w) in enumerate(step_paths):
        _path(m, green, pts, w, _PATHCOL[k % 3])
    if lod >= 1:                                   # distant view: paths only
        return
    for poles, colours in LINES:
        _clothesline(m, poles[0], poles[1], colours, cell)
    for bid, marker, r_umb, shift, ntab in TERRACES:
        _terrace(m, bid, marker, r_umb, shift, ntab, bid)


# -------------------------------------------------------------------- place

def place(cell):
    z = ground
    yield "furniture/bench", 2771.3, 1286.1, z(2771.3, 1286.1), 0, 1.0
    yield "furniture/bench", 2662.7, 1296.2, z(2662.7, 1296.2), 90, 1.0
    yield "furniture/bench", 2680.2, 1365.3, z(2680.2, 1365.3), 180, 1.0
    yield "furniture/bench", 2699.9, 1217.8, z(2699.9, 1217.8), 45, 1.0
    yield "furniture/picnic_table", 2688.0, 1360.0, z(2688.0, 1360.0), 20, 1.0
    yield "furniture/picnic_table", 2694.0, 1223.0, z(2694.0, 1223.0), 110, 1.0