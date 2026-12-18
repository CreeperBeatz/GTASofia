"""Cell c45_04 — the southern edge of Krasno Selo: old village houses along a
dirt track (west), huge blank military warehouse halls with worn gravel
collars (east), a chapel with a small paved forecourt, a shop with a dirt
forecourt.

build(): the worn-path network, the shed collars, a wire garden fence, two
clotheslines. Everything is clipped against the real building footprints and
the traffic lanes, so nothing ends up inside a wall or on the carriageway.
place(): a bench under the big tree, bins at the shop, a bollard at the chapel.
"""
import math
import shapely
from shapely.geometry import LineString, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, cell_box

UNPAVE_Z = 0.10      # dirt: above the 0.06 grass / 0.08 apron, below pavement
PAVE_Z = 0.13
GRIT_Z = 0.12        # gravel hardstand

DIRT = "#b6aa90"
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0")

# the old village track: chapel lane -> past the houses -> service road B
_TRACK = [(7352, -774), (7330, -760), (7296, -752), (7262, -748), (7238, -742),
          (7226, -730), (7224, -714), (7228, -698), (7236, -686), (7244, -672),
          (7252, -660), (7262, -652), (7276, -650), (7284, -646)]

# door paths: facade door -> track  (from, to, width)
_DOORS = [
    ((7226.3, -740.4), (7231.0, -735.8), 1.4),   # H1 w438467625, NE facade
    ((7225.6, -716.5), (7224.3, -714.6), 1.4),   # H3 w438467636, W facade
    ((7249.7, -677.2), (7243.4, -673.7), 1.4),   # H4 w438467627, NE facade
    ((7237.9, -677.1), (7240.1, -678.2), 1.3),   # H5 w438467622, SW facade
    ((7285.6, -624.5), (7288.8, -632.5), 1.4),   # H6 w166110292 -> road B
]

# H2 -> chapel lane -> shop / chapel forecourt
_LANE = [(7333.4, -743.4), (7340, -748), (7348, -753), (7356, -758),
         (7366, -763), (7376, -768), (7385, -776)]

# spur from the lane up to the shop frontage
_SHOP_SPUR = [(7354.5, -757), (7355.5, -744), (7356.2, -733)]

# the four big sheds: a worn gravel collar all round (their doors face the roads)
_SHEDS = ("w166110629", "w166110769", "w166110410", "w166110219")

# shop forecourt: a strip along the SSW facade, w166110780
_SHOP_APRON = [(7342.5, -725), (7369.9, -735.6), (7367.0, -741.5), (7339.6, -730.9)]

# chapel forecourt: paved plot south of the church, w438467657
_CHAPEL_YARD = [(7383, -775), (7392, -779), (7396, -774), (7392, -769), (7384, -770)]

# H1 garden: wire fence on wooden posts, 6 m out from the SW wall, gate gap
_FENCE = [((7205.3, -742.4), (7212, -749.4)), ((7216.5, -754.2), (7224.7, -762.6))]

_CLOTHESLINES = [
    ((7231, -667), (7234.4, -667.6)),     # H5, open ground west of the house
    ((7226, -710), (7229, -710.6)),       # H3, strip between track and house
]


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
    """A worn path: the ribbon itself, then a few darker / lighter pours."""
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
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):              # two faces 3 cm apart, no flicker
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def _wire_fence(m, a, b):
    """Post-and-wire garden fence: wooden posts every 2.5 m, two wires."""
    line = LineString([a, b])
    n = max(1, int(line.length / 2.5))
    prev = None
    for k in range(n + 1):
        p = line.interpolate(k / n)
        gz = ground(p.x, p.y)
        m.box("wood", (p.x, p.y, gz + 0.55), (0.09, 0.09, 1.1), 0, "#8d7d64")
        if prev is not None:
            for h in (0.5, 1.0):
                m.tube("metal_dark", [(prev[0], prev[1], prev[2] - (1.0 - h)),
                                      (p.x, p.y, gz + h)], 0.010, 4, "#71695f")
        prev = (p.x, p.y, gz + 1.0)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "tracks")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    keep, lanes, clip = _clipper(cell)

    # the main village track, worn to dirt
    _ribbon(m, _TRACK, 3.6, keep, lanes, clip, "gravel", DIRT, UNPAVE_Z, step, r, fine)
    # door paths
    for a, b, w in _DOORS:
        _ribbon(m, [a, b], w, keep, lanes, clip, "gravel", DIRT, UNPAVE_Z, step, r, False)
    # H2 -> chapel lane, the shop spur
    _ribbon(m, _LANE, 2.6, keep, lanes, clip, "gravel", DIRT, UNPAVE_Z, step, r, fine)
    _ribbon(m, _SHOP_SPUR, 3.0, keep, lanes, clip, "gravel", DIRT, UNPAVE_Z, step, r, False)

    # shop forecourt strip
    g = _fit(Polygon(_SHOP_APRON), keep, lanes, clip)
    if g is not None:
        m.drape("gravel", g, GRIT_Z, 4, "#b3a88f")

    # chapel forecourt
    g = _fit(Polygon(_CHAPEL_YARD), keep, lanes, clip)
    if g is not None:
        m.drape("paving_slab", g, PAVE_Z, 4, "#c6c2b8")

    if not fine:
        return

    # the big sheds: worn gravel collars, a few mud / oil stains on them
    by_id = D.by_id
    for sid in _SHEDS:
        b = by_id.get(sid)
        if not b or not b.get("ring"):
            continue
        poly = Polygon(b["ring"], b.get("holes") or ())
        g = _fit(poly.buffer(3.0, join_style=1).difference(poly), keep, lanes, clip)
        if g is None:
            continue
        m.drape("gravel", g, GRIT_Z, 4, "#a99d84")
        for _ in range(6):
            minx, miny, maxx, maxy = g.bounds
            cx, cy = r.uniform(minx, maxx), r.uniform(miny, maxy)
            s = r.uniform(0.8, 2.4)
            stain = shapely.Polygon([(cx - s, cy - s * 0.5), (cx + s * 0.7, cy - s * 0.8),
                                     (cx + s, cy + s * 0.6), (cx - s * 0.6, cy + s * 0.8)])
            poly2 = _fit(stain.intersection(g), keep, lanes, clip)
            if poly2 is not None:
                m.drape("gravel", poly2, GRIT_Z + 0.02, 2,
                        r.choice(("#9c9077", "#c2b79e", "#a39478")))

    # gardens and laundry
    for a, b in _FENCE:
        _wire_fence(m, a, b)
    for p0, p1 in _CLOTHESLINES:
        _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 7225.0, -756.0, 30),    # under the big tree (7223.6,-757.7)
        ("furniture/bin_steel", 7353.6, -733.0, 20),     # shop forecourt
        ("furniture/bin_steel", 7355.4, -733.8, 0),      # shop forecourt
        ("furniture/bollard", 7384.6, -770.6, 90),       # chapel forecourt edge
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()