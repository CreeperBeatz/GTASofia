"""Cell c45_03 — where the village gives way to the southern business edge:
the 63 m government block along Посланик Джеймс Пардю with its paved forecourt,
a big warehouse hall, a long brick bar, scattered houses and two shops on the
service roads, all joined by worn dirt footpaths and a gravel collar.

build(): forecourt + paths + collars, clipped against buildings and lanes.
place(): benches and bins at the government forecourt and the shops.
"""
import math
import shapely
from shapely.geometry import LineString, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, cell_box

UNPAVE_Z = 0.10      # dirt: above the 0.06 grass, below the pavement
PAVE_Z = 0.13
GRIT_Z = 0.12

DIRT = "#b6aa90"
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")

# government forecourt: paved strip along the SW facade of w383165071
_GOVP_APRON = [(7248, -924), (7294.3, -967.2), (7290.4, -971.1), (7244.1, -927.9)]
# paved approach from the forecourt to the Пардю kerb
_GOVP_PATH = [(7260, -932), (7255, -947), (7252, -960)]

# hall w383165070: gravel collar all round + path to the service road
_HALL = "w383165070"
_HALL_PATH = [(7363.7, -921.8), (7372, -930), (7379, -937)]

# worn footpaths: house door -> road / track
_PATHS = [
    ((7273, -959.2), (7268, -966), (7265, -971), 2.0),    # h2 w438468245 -> Пардю
    ((7229, -915.4), (7224, -921), (7220, -925), 2.0),    # h3 w166110244 -> Пардю
    ((7253.5, -842.7), (7262, -851), (7270, -858), 2.5),  # track -> brick bar
    ((7311.7, -943.5), (7315, -952), (7317, -962), 1.8),  # h1 w383165062 -> service
    ((7360.3, -986.3), (7356, -983), (7350, -979), 2.2),  # shop w166110036 -> junction
]

# shop w166110036 forecourt: strip along its SW end wall, ~5 m deep
_SHOP_APRON = [(7358.2, -980.2), (7366.5, -988.1), (7362.6, -992.1), (7354.3, -984.2)]

_CLOTHESLINES = [((7307, -955), (7310.4, -955.6))]        # h1, open ground S beside its path


# ---------------------------------------------------------------- pieces
def _clipper(cell):
    """(keep-out, lanes, box): what the cell details may not cover."""
    x0, y0, x1, y1 = cell_box(cell).bounds
    clip = sbox(x0 - 2, y0 - 2, x1 + 2, y1 + 2)
    try:
        keep = unary_union([Polygon(b["ring"], b.get("holes") or ())
                            for b in D.buildings
                            if b.get("ring") and Polygon(b["ring"]).intersects(clip)])
    except Exception:
        keep = None
    try:
        from ks import roads
        lanes = roads._lane_area(0.3)
    except Exception:
        lanes = None
    return keep, lanes, clip


def _fit(g, keep, lanes, clip):
    if keep is not None:
        g = g.difference(keep)
    if lanes is not None:
        g = g.difference(lanes)
    g = g.intersection(clip)
    return None if g.is_empty or g.area < 0.5 else g


def _ribbon(m, pts, w, keep, lanes, clip, mat, tint, dz, step, r, patches):
    line = LineString(pts)
    g = _fit(line.buffer(w / 2, cap_style=1, join_style=1), keep, lanes, clip)
    if g is None:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 9))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.8, 2.0)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = _fit(shapely.Polygon(q).intersection(line.buffer(w / 2, cap_style=1)),
                    keep, lanes, clip)
        if poly is None:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(DIRT_DARK + DIRT_LIGHT))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0"))
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "paths")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    keep, lanes, clip = _clipper(cell)

    # government forecourt and its approach
    g = _fit(Polygon(_GOVP_APRON), keep, lanes, clip)
    if g is not None:
        m.drape("paving_slab", g, PAVE_Z, 4, "#c6c2b8")
    _ribbon(m, _GOVP_PATH, 2.2, keep, lanes, clip, "paving_slab", "#c9c5bb", PAVE_Z, step, r, False)

    # worn footpaths
    for pts, w in [((a, b, c), w) for a, b, c, w in _PATHS]:
        _ribbon(m, list(pts), w, keep, lanes, clip, "gravel", DIRT, UNPAVE_Z, step, r, fine)

    # hall path
    _ribbon(m, _HALL_PATH, 2.5, keep, lanes, clip, "gravel", DIRT, UNPAVE_Z, step, r, fine)

    # shop forecourt
    g = _fit(Polygon(_SHOP_APRON), keep, lanes, clip)
    if g is not None:
        m.drape("gravel", g, GRIT_Z, 4, "#b3a88f")

    if not fine:
        return

    # the hall: worn gravel collar
    b = D.by_id.get(_HALL)
    if b and b.get("ring"):
        poly = Polygon(b["ring"], b.get("holes") or ())
        g = _fit(poly.buffer(3.5, join_style=1).difference(poly), keep, lanes, clip)
        if g is not None:
            m.drape("gravel", g, GRIT_Z, 4, "#a99d84")
            for _ in range(8):
                minx, miny, maxx, maxy = g.bounds
                cx, cy = r.uniform(minx, maxx), r.uniform(miny, maxy)
                s = r.uniform(0.8, 2.4)
                stain = shapely.Polygon([(cx - s, cy - s * 0.5), (cx + s * 0.7, cy - s * 0.8),
                                         (cx + s, cy + s * 0.6), (cx - s * 0.6, cy + s * 0.8)])
                poly2 = _fit(stain.intersection(g), keep, lanes, clip)
                if poly2 is not None:
                    m.drape("gravel", poly2, GRIT_Z + 0.02, 2,
                            r.choice(("#9c9077", "#c2b79e", "#a39478")))

    for p0, p1 in _CLOTHESLINES:
        _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 7255.3, -934.8, -43),   # government forecourt
        ("furniture/bench_iron", 7262.2, -941.3, -43),   # government forecourt
        ("furniture/bin_steel", 7264.2, -940.0, 0),      # government forecourt
        ("furniture/bin_steel", 7359.5, -985.0, 20),     # shop w166110036
        ("furniture/bin_steel", 7361.5, -986.5, 0),      # shop w166110036
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()