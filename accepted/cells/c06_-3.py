"""Cell c06_-3 (Ралевица 73Б, Българска легия, the village houses by Бяло поле):
the Ливадите restaurant terrace on the Българска легия side of w174758662,
the Waterland garden terrace in its back yard, the worn gravel path through
the bench-and-playground court west of Ралевица 73Б, the fenced kindergarten
yard with a slide and a swing at Pateta, concrete aprons by the garages,
clothes lines between the village houses, bins at the two court gates."""
import math
from shapely.geometry import LineString
from ks import ground, rng, D
from ks import roads as R

PAV = 0.13          # pavement level, as ground/paths
YARD = 0.09         # a deck/path over the yard patches (terrain drapes them at <= 0.06)

FABRIC = ("#b3543f", "#8a9a6b", "#c2b280", "#7d8a8f", "#a89f8d", "#6d7a8a", "#c9c2b2")

# Ливадите: edge 2 of w174758662 (36.7 m, Българска легия); doors at 16/27 m,
# restaurant POI at 31 m. Deck t=20..35 along the wall, 1.9 m out from it.
LIV = {"p0": (-575.6, -2074.5), "p1": (-543.5, -2092.3), "n": (-0.48, -0.87), "t0": 20.0, "t1": 35.0, "off": 1.9}
# Waterland garden: edge 0 of w1196913752 (15.1 m, back yard side; the street
# side is the carriageway itself). Deck t=2.5..13.5, 2.0 m out.
WAT = {"p0": (-411.6, -2156.6), "p1": (-419.7, -2169.3), "n": (-0.84, 0.536), "t0": 2.5, "t1": 13.5, "off": 2.0}
# Ралевица court: the worn path from the benches to the playground
PATH = [(-563.0, -2141.0), (-566.5, -2146.0), (-570.0, -2151.0), (-574.5, -2157.5)]
# Pateta kindergarten yard: wall edge 0 of w174758671, fence 2.5 m out
PAT = {"p0": (-426.5, -2001.4), "p1": (-432.7, -2011.7), "n": (-0.8541, 0.5141), "off": 2.5}
# garage w430426099: concrete apron along edge 0 (Българска легия side)
GAR = {"p0": (-494.3, -2104.8), "p1": (-488.5, -2108.4), "n": (-0.53, -0.85), "off": 1.4, "wid": 2.6}
# clothes lines between the village houses
LINES = [((-452.0, -2110.0), (-447.0, -2108.0)), ((-478.0, -2092.0), (-474.0, -2090.0))]


def _deck_pts(w):
    """Deck centre line from the wall parameters."""
    L = math.dist(w["p0"], w["p1"])
    dx, dy = (w["p1"][0] - w["p0"][0]) / L, (w["p1"][1] - w["p0"][1]) / L
    a = (w["p0"][0] + dx * w["t0"] + w["n"][0] * w["off"], w["p0"][1] + dy * w["t0"] + w["n"][1] * w["off"])
    b = (w["p0"][0] + dx * w["t1"] + w["n"][0] * w["off"], w["p0"][1] + dy * w["t1"] + w["n"][1] * w["off"])
    return a, b


def _terrace(m, w, wid, r, lod):
    a, b = _deck_pts(w)
    g = LineString([a, b]).buffer(wid / 2, cap_style=2, join_style=2)
    m.drape("wood", g, YARD, 2, "#8a6f52")
    if lod > 0:
        return
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    for t in (0.30, 0.55, 0.80):
        tx, ty = a[0] + (b[0] - a[0]) * t + w["n"][0] * 0.5, a[1] + (b[1] - a[1]) * t + w["n"][1] * 0.5
        _table(m, tx, ty, float(ground(tx, ty)) + YARD, r)
    for t in (0.42, 0.68):
        px, py = a[0] + (b[0] - a[0]) * t - w["n"][0] * 0.3, a[1] + (b[1] - a[1]) * t - w["n"][1] * 0.3
        _parasol(m, px, py, float(ground(px, py)) + YARD, r)
    # two planters close the deck at its ends
    for (px, py) in ((a[0] - (b[0] - a[0]) * 0.04, a[1] - (b[1] - a[1]) * 0.04),
                    (b[0] + (b[0] - a[0]) * 0.04, b[1] + (b[1] - a[1]) * 0.04)):
        _planter(m, px, py, ang + 90, r)


def _table(m, x, y, z, r):
    """Round cafe table + 2 chairs."""
    m.revolve("metal", [(0.03, 0), (0.03, 0.72), (0.38, 0.73), (0.38, 0.77), (0.0, 0.77)], (x, y, z), 10, "#8f9294")
    for a in (r.uniform(0, 360), r.uniform(0, 360)):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        cx, cy = x + ca * 0.75, y + sa * 0.75
        rot = math.degrees(math.atan2(-sa, -ca))
        m.box("plastic", (cx, cy, z + 0.44), (0.42, 0.40, 0.05), rot, "#7d8a8f")
        m.box("plastic", (cx + ca * 0.19, cy + sa * 0.19, z + 0.66), (0.05, 0.40, 0.44), rot, "#7d8a8f")
        for du, dv in ((-0.16, -0.15), (-0.16, 0.15), (0.16, -0.15), (0.16, 0.15)):
            m.tube("metal_dark", [(cx + du * math.cos(math.radians(rot)) - dv * math.sin(math.radians(rot)),
                                   cy + du * math.sin(math.radians(rot)) + dv * math.cos(math.radians(rot)), z),
                                  (cx + du * math.cos(math.radians(rot)) - dv * math.sin(math.radians(rot)),
                                   cy + du * math.sin(math.radians(rot)) + dv * math.cos(math.radians(rot)), z + 0.42)], 0.015, 4, "#6f7274")


def _parasol(m, x, y, z, r):
    m.tube("wood", [(x, y, z), (x, y, z + 2.35)], 0.03, 5, "#8a6a4a")
    m.revolve("fabric", [(1.35, 0), (1.15, 0.16), (0.55, 0.34), (0.06, 0.42)], (x, y, z + 2.0), 10,
              r.choice(("#b3543f", "#8a9a6b", "#c2b280")), smooth=False)


def _planter(m, x, y, rot, r):
    """Concrete planter 1.4 x 0.6, shrubs inside (leaf cards)."""
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + 0.28), (1.4, 0.6, 0.56), rot, "#a9a59c")
    m.box("soil", (x, y, z + 0.57), (1.24, 0.46, 0.04), rot, "#6b5a44")
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for u in (-0.38, 0.0, 0.38):
        px, py = x + u * c, y + u * s
        h = r.uniform(0.5, 0.75)
        m.quad("hedge", (px - 0.3 * s, py + 0.3 * c, z + 0.55), (px + 0.3 * s, py - 0.3 * c, z + 0.55),
               (px + 0.3 * s, py - 0.3 * c, z + 0.55 + h), (px - 0.3 * s, py + 0.3 * c, z + 0.55 + h), "#5f7a4a")
        m.quad("hedge", (px + 0.3 * s, py - 0.3 * c, z + 0.55), (px - 0.3 * s, py + 0.3 * c, z + 0.55),
               (px - 0.3 * s, py + 0.3 * c, z + 0.55 + h), (px + 0.3 * s, py - 0.3 * c, z + 0.55 + h), "#55704a")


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
        for off in (0.015, -0.015):                  # two faces 3 cm apart, no flicker
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def _fence_run(m, p0, p1, h, r, color="#cbc4b4", gate=False):
    """Low pale yard fence: posts, close-spaced pickets and 2 rails (a bare
    3-rail fence reads as a highway guardrail); gate=True leaves a 1.8 m gap."""
    L = math.dist(p0, p1)
    n = max(2, round(L / 1.6))
    gap = 0.9 / L if gate else -1               # parameter of the gate centre

    def at(t):
        return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)
    for i in range(n + 1):
        t = i / n
        if gate and abs(t - gap) < 0.9 / L:
            continue
        x, y = at(t)
        z = float(ground(x, y))
        m.tube("metal_dark", [(x, y, z - 0.05), (x, y, z + h)], 0.04, 5, color)
    k = max(2, round(L / 0.35))                 # pickets: no gap a child fits in
    for i in range(k + 1):
        t = i / k
        if gate and abs(t - gap) < 0.9 / L:
            continue
        x, y = at(t)
        z = float(ground(x, y))
        m.tube("metal_dark", [(x, y, z + 0.02), (x, y, z + h - 0.02)], 0.016, 4, color)
    for zz in (0.3, 0.95):
        segs = [(0.0, gap - 0.9 / L), (gap + 0.9 / L, 1.0)] if gate else [(0.0, 1.0)]
        for (t0, t1) in segs:
            if t1 <= t0:
                continue
            a = (p0[0] + (p1[0] - p0[0]) * t0, p0[1] + (p1[1] - p0[1]) * t0)
            b = (p0[0] + (p1[0] - p0[0]) * t1, p0[1] + (p1[1] - p0[1]) * t1)
            za, zb = float(ground(*a)) + h * zz, float(ground(*b)) + h * zz
            m.tube("metal_dark", [(a[0], a[1], za), (b[0], b[1], zb)], 0.025, 4, color)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "c06_-3")
    # --- restaurant terraces
    _terrace(m, LIV, 3.2, r, lod)
    _terrace(m, WAT, 3.0, r, lod)
    # --- worn gravel path through the court (benches -> playground)
    g = LineString(PATH).buffer(0.65, cap_style=1, join_style=1)
    m.drape("gravel", g, YARD, 2)
    # --- Pateta kindergarten yard: pale fence 2.5 m out from the wall, gate in the middle
    p0, p1, n, off = PAT["p0"], PAT["p1"], PAT["n"], PAT["off"]
    a = (p0[0] + n[0] * off, p0[1] + n[1] * off)
    b = (p1[0] + n[0] * off, p1[1] + n[1] * off)
    if lod == 0:
        _fence_run(m, a, b, 1.3, r, gate=True)
        _fence_run(m, p0, a, 1.3, r)
        _fence_run(m, p1, b, 1.3, r)
        # clothes lines between the village houses
        for (q0, q1) in LINES:
            _clothesline(m, q0, q1, r)
    # --- garage apron
    ga, gb = GAR["p0"], GAR["p1"]
    ag = (ga[0] + GAR["n"][0] * GAR["off"], ga[1] + GAR["n"][1] * GAR["off"])
    bg = (gb[0] + GAR["n"][0] * GAR["off"], gb[1] + GAR["n"][1] * GAR["off"])
    gg = LineString([ag, bg]).buffer(GAR["wid"] / 2, cap_style=2, join_style=2)
    m.drape("concrete", gg, YARD, 2, "#a5a29a")


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, dz in (
        ("furniture/bin_steel", -541.2, -2126.2, 20, PAV),     # Ралевица 73Б gate A (pavement)
        ("furniture/bin_steel", -567.2, -2108.2, 200, PAV),    # gate B (pavement)
        ("furniture/picnic_table", -565.8, -2148.6, 30, 0.06), # the bench court by the playground
        ("furniture/slide", -429.74, -2004.36, -121, 0.06),    # Pateta yard
        ("furniture/swing", -431.91, -2007.97, -121, 0.06),
    ):
        if R.in_lane(x, y, 0.4):
            continue
        yield n, x, y, float(ground(x, y)) + dz, rot + r.uniform(-4, 4), 0.95 + 0.08 * r.random()