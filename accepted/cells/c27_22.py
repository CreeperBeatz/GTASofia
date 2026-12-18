"""Cell c27_22 — Oborishte NW, between bul. Васил Левски and Кешан.

Adds the worn everyday layer the map data does not carry: dirt paths through
the four courtyards (the big 70s block court to the south, the court behind
Кешан 3, the west court by the substation and the villa gardens), clothes
lines in the villa gardens, café tables in front of Emily / Adams /
Schroedinger Bar, and benches + bins where people actually sit.
Nothing here touches traffic lanes or the inside of buildings.
"""
import math

import shapely
from shapely.geometry import LineString, Point, box as SBox

from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ constants
PATH_DZ = 0.09          # worn dirt over yard (yard sits at 0.06): 3 cm clear
PATH_W = 1.0            # half-width of the worn ribbon
POST_H = 1.9            # clothes-line posts
WIRE_R = 0.012
WIRE_Z = 1.72
SAG = 0.07

# worn paths: the courtyards here are thin open strips carved between blocks,
# so the routes are edges between the trees / fountain people actually walk
# past; each ribbon is trimmed to the yard, stubs at walls read as door paths.
NODES = [
    (3720.7, 2833.0), (3724.8, 2833.7), (3719.5, 2842.7), (3719.6, 2821.9),   # court A
    (3764.4, 2849.7), (3773.5, 2841.5), (3778.0, 2835.2), (3687.2, 2845.3),
    (3721.8, 2904.0), (3740.2, 2917.7), (3762.6, 2932.7), (3706.9, 2868.3),   # court B + fountain
    (3617.7, 2900.6), (3642.2, 2927.3), (3644.7, 2942.1), (3633.7, 2867.9),   # court C
    (3601.6, 2838.4), (3630.1, 2806.4), (3600.3, 2815.9), (3618.0, 2830.0),   # villa gardens D
    (3610.0, 2822.0), (3622.0, 2846.0),
]
EDGES = [
    (0, 1), (1, 2), (1, 3), (1, 4), (4, 5), (5, 6), (7, 2),          # A
    (8, 9), (9, 10), (8, 11),                                        # B
    (12, 13), (13, 14), (12, 15),                                    # C
    (16, 19), (19, 21), (18, 20), (20, 19), (16, 17),                # D
]

# clothes lines in the villa gardens: (post_a, post_b, n_posts, n_cloths)
LINES = [
    ((3604, 2820), (3612, 2824), 3, 3),
    ((3638, 2840), (3646, 2841), 2, 2),
    ((3636, 2848), (3648, 2844), 2, 2),
]

CLOTH_COLS = ("#d8d4c8", "#aebcc4", "#c9b8a0", "#8f9aa8", "#c4c0b0")

# café terraces: (x, y, n_tables, n_chairs_per_table, parasol)
TERRACES = [
    (3668.3, 2832.0, 1, 2, True),     # Emily, west front on ВЛ
    (3668.3, 2835.4, 1, 2, False),
    (3636.5, 2863.5, 2, 2, True),     # Schroedinger Bar, court front
    (3718.5, 2913.5, 2, 2, False),    # Adams
]

# extra furniture for place(): (name, x, y, rot, scale)
PROPS = [
    # benches under the courtyard trees
    ("furniture/bench_iron", 3726.4, 2833.7, 172, 0.95),
    ("furniture/bench_iron", 3762.2, 2849.7, 8, 0.92),
    ("furniture/bench_iron", 3723.4, 2904.0, 186, 0.95),
    ("furniture/bench_iron", 3619.3, 2900.6, 175, 0.90),
    ("furniture/bench_iron", 3643.8, 2927.3, 183, 0.95),
    ("furniture/bench", 3603.2, 2838.4, 12, 0.92),
    # bins by the paths
    ("furniture/bin_steel", 3728.0, 2835.8, 30, 1.0),
    ("furniture/bin_steel", 3724.0, 2901.5, 120, 1.0),
    ("furniture/bin_steel", 3645.0, 2929.5, 200, 1.0),
    # waste containers at the south end of court A, by the path
    ("furniture/container", 3721.5, 2805.5, 100, 1.0),
    ("furniture/container", 3723.3, 2805.5, 96, 1.0),
]


def _free(sf, x, y, rad=0.5):
    """True if a disc at (x, y) stays on ground (yard/grass/pavement), out of
    buildings, roads, parking and traffic lanes."""
    p = Point(x, y).buffer(rad)
    g = sf.get("yard")
    ok = g is not None and not g.is_empty and g.covers(p)
    if not ok:
        for k in ("grass", "pavement"):
            g = sf.get(k)
            if g is not None and not g.is_empty and g.covers(p):
                ok = True
                break
    if not ok:
        return False
    for k in ("building", "carriageway", "parking", "water"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.intersects(p):
            return False
    return not R.in_lane(x, y, .3)


def _table(m, x, y, z, r=.35, h=.72, col="#cfc8b8"):
    """Café table: round top on a pole and a flat base."""
    m.tube("metal_dark", [(x, y, z), (x, y, z + .03)], .22, 10, "#4a4d50")
    m.tube("metal_dark", [(x, y, z), (x, y, z + h - .02)], .03, 6, "#4a4d50")
    m.tube("plastic", [(x, y, z + h - .04), (x, y, z + h)], r, 10, col)


def _chair(m, x, y, z, ang, col="#b8b0a0"):
    """Simple plastic chair facing +u at angle ang."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    m.box("plastic", (x, y, z + .44), (.42, .42, .04), rot=ang, color=col, bottom=False)
    m.box("plastic", (x - .19 * ca, y - .19 * sa, z + .66), (.42, .05, .40), rot=ang, color=col, bottom=False)
    for dx, dy in ((.17, .17), (-.17, .17), (.17, -.17), (-.17, -.17)):
        lx, ly = x + dx * ca - dy * sa, y + dx * sa + dy * ca
        m.tube("metal_dark", [(lx, ly, z), (lx, ly, z + .43)], .015, 4, "#4a4d50")


def _parasol(m, x, y, z, col="#b0563e"):
    m.tube("wood", [(x, y, z), (x, y, z + 2.3)], .025, 6, "#6b5844")
    m.revolve("fabric", [(0, 2.32), (.55, 2.22), (1.15, 1.96)], (x, y, z), 10, col)


def build(cell, m, lod):
    sf = surfaces(cell)
    yard = sf.get("yard")
    if yard is None or yard.is_empty:
        return
    r = rng(cell, "courtyards")

    # ---- worn dirt paths, draped 3 cm over the yard
    for i, j in EDGES:
        line = LineString([NODES[i], NODES[j]]).buffer(PATH_W, cap_style=2, join_style=2)
        worn = line.intersection(yard)
        if worn.is_empty:
            continue
        for piece in (worn.geoms if worn.geom_type == "MultiPolygon" else [worn]):
            if piece.area < 6:
                continue
            mat = "gravel" if r.random() < .5 else "soil"
            tint = None if r.random() < .5 else ("#c9c2b4" if mat == "gravel" else "#b7a894")
            m.drape(mat, piece, PATH_DZ, 4 if lod == 0 else 10, tint)

    if lod:                       # lod 1: paths only, nothing else
        return

    # ---- clothes lines: wooden posts + sagging wire + a bit of laundry
    for (xa, ya), (xb, yb), n, nc in LINES:
        posts = [(xa + (xb - xa) * i / (n - 1), ya + (yb - ya) * i / (n - 1)) for i in range(n)]
        if not all(_free(sf, x, y, .3) for x, y in posts):
            continue
        for x, y in posts:
            z = ground(x, y)
            m.tube("wood", [(x, y, z), (x, y, z + POST_H)], .045, 6, "#8a7458")
        for i in range(n - 1):
            x0, y0 = posts[i]; x1, y1 = posts[i + 1]
            z0 = ground(x0, y0) + WIRE_Z; z1 = ground(x1, y1) + WIRE_Z
            zm = (z0 + z1) / 2 - SAG
            m.tube("metal_dark", [(x0, y0, z0), ((x0 + x1) / 2, (y0 + y1) / 2, zm), (x1, y1, z1)],
                   WIRE_R, 4, "#5c5f63", caps=False)
        # laundry: cloth quads hanging from the wires
        L = math.hypot(xb - xa, yb - ya)
        for k in range(nc):
            t0 = (k + .5) / nc + r.uniform(-.1, .1)
            t0 = min(max(t0, .12), .88)
            cw = min(.85, L * .22) * r.uniform(.75, 1.1)
            ch = r.uniform(.6, .95)
            cx, cy = xa + (xb - xa) * t0, ya + (yb - ya) * t0
            cz = ground(cx, cy) + WIRE_Z - SAG * (1 - (2 * t0 - 1) ** 2) - .02
            dx, dy = (xb - xa) / L * cw / 2, (yb - ya) / L * cw / 2
            tilt = r.uniform(-.06, .06)
            col = CLOTH_COLS[r.randrange(len(CLOTH_COLS))]
            m.quad("fabric", (cx - dx, cy - dy, cz), (cx + dx, cy + dy, cz),
                   (cx + dx + tilt, cy + dy + tilt, cz - ch), (cx - dx + tilt, cy - dy + tilt, cz - ch),
                   color=col)

    # ---- café terraces on the pavement / yard in front of the bars
    for x, y, nt, nch, umb in TERRACES:
        if R.in_lane(x, y, .1):
            continue
        g = sf.get("building")
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            continue
        z = ground(x, y)
        for k, dz in (("pavement", .13), ("yard", .06), ("grass", .06)):
            g = sf.get(k)
            if g is not None and not g.is_empty and g.contains(Point(x, y)):
                z += dz
                break
        for i in range(nt):
            tx, ty = x, y + (i - (nt - 1) / 2) * 2.2
            _table(m, tx, ty, z)
            for s in (-1, 1):
                _chair(m, tx, ty + s * .78, z, 90 if s > 0 else -90)
            if umb and i == 0:
                _parasol(m, tx + .55, ty, z, "#a8503c" if r.random() < .5 else "#3e6a5a")


def place(cell):
    sf = surfaces(cell)
    for name, x, y, rot, sc in PROPS:
        if not _free(sf, x, y, .5):
            continue
        z = ground(x, y)
        for k, dz in (("pavement", .13), ("yard", .06), ("grass", .06)):
            g = sf.get(k)
            if g is not None and not g.is_empty and g.contains(Point(x, y)):
                z += dz
                break
        yield name, x, y, z, rot, sc