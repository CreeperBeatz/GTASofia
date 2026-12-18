"""Cell c45_02 — the last cell before the open southern fields: a 4-storey
brick apartment block on the Венедиков / Пардю corner, a low utility hall with
a worn gravel collar, a plaster house with a wire garden fence, and a gravel
pad where the footway bends and a dirt spur runs down to the hall.

build(): worn footpaths from the doorways to the roads, the hall collar, the
gate pad, the garden fence and a clothesline. Everything is clipped against
the real building footprints and the traffic lanes.
place(): a bench on the pad, bins at the two doorways, a bollard at the spur.
"""
import math
import shapely
from shapely.geometry import LineString, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, cell_box

UNPAVE_Z = 0.10      # dirt: above the 0.06 grass, below the pavement
PAVE_Z = 0.13
GRIT_Z = 0.12        # gravel hardstand

DIRT = "#b6aa90"
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0")

# apartment w1235287460: worn paths from the two doorways to the roads
_APTS_PATH_W = [(7357.5, -1108), (7348, -1112), (7338, -1117), (7330, -1119.5)]   # -> Венедиков
_APTS_PATH_N = [(7373.5, -1093), (7376, -1085), (7377, -1079)]                    # -> Пардю
# concrete landing at the north entrance, under the balcony stack
_APTS_LANDING = [(7371.5, -1093.5), (7375.5, -1097), (7377.5, -1094.5), (7373.5, -1091)]

# hall w166110112: gravel collar + path from its SE facade to Венедиков
_HALL = "w166110112"
_HALL_PATH = [(7344, -1081.5), (7349, -1086.5), (7353, -1090.5)]

# house w438468244: path from the NE corner to the footway, garden fence and
# clothesline in the SW yard (fence 5 m out from the SW wall, gate gap in the middle)
_HOUSE_PATH = [(7352.3, -1014.4), (7356, -1019), (7360, -1023)]
_FENCE = [((7330.9, -1010.1), (7335.4, -1014.6)), ((7338.6, -1017.8), (7344.1, -1022.9))]
_CLOTHESLINES = [((7336.5, -1012), (7341.5, -1017))]

# gravel pad at the footway bend; dirt spur from it down to the hall corner
_GATE_PAD = [(7349, -1030), (7356, -1036), (7359, -1033), (7352, -1027)]
_PAD_PATH = [(7353, -1036), (7347, -1048), (7342.5, -1056)]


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
    r = rng(cell, "paths")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    keep, lanes, clip = _clipper(cell)

    # apartment doorways -> the two roads
    _ribbon(m, _APTS_PATH_W, 2.2, keep, lanes, clip, "gravel", DIRT, UNPAVE_Z, step, r, fine)
    _ribbon(m, _APTS_PATH_N, 2.2, keep, lanes, clip, "gravel", DIRT, UNPAVE_Z, step, r, fine)

    # hall path from its SE facade to Венедиков
    _ribbon(m, _HALL_PATH, 2.2, keep, lanes, clip, "gravel", DIRT, UNPAVE_Z, step, r, fine)

    # house -> footway, pad -> hall
    _ribbon(m, _HOUSE_PATH, 1.6, keep, lanes, clip, "gravel", DIRT, UNPAVE_Z, step, r, False)
    _ribbon(m, _PAD_PATH, 2.0, keep, lanes, clip, "gravel", DIRT, UNPAVE_Z, step, r, fine)

    # concrete landing at the apartment's north entrance
    g = _fit(Polygon(_APTS_LANDING), keep, lanes, clip)
    if g is not None:
        m.drape("paving_slab", g, PAVE_Z, 4, "#c6c2b8")

    # gravel pad at the footway bend
    g = _fit(Polygon(_GATE_PAD), keep, lanes, clip)
    if g is not None:
        m.drape("gravel", g, GRIT_Z, 4, "#b3a88f")

    if not fine:
        return

    # the hall: worn gravel collar, a few mud stains on it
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

    # house garden: fence with a gate gap, clothesline in the yard
    for a, bb in _FENCE:
        _wire_fence(m, a, bb)
    for p0, p1 in _CLOTHESLINES:
        _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 7350.8, -1030.2, -45),   # gate pad, facing the footway
        ("furniture/bollard", 7355.8, -1035.2, 45),       # pad, where the spur leaves
        ("furniture/bin_steel", 7355.8, -1106.5, 0),      # apartment, west doorway
        ("furniture/bin_steel", 7357.0, -1108.0, 20),     # apartment, west doorway
        ("furniture/bin_steel", 7347.5, -1080.5, 0),      # hall doorway
        ("furniture/bin_steel", 7348.8, -1081.8, 20),     # hall doorway
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()