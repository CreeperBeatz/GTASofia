"""Cell c-1_-5 (Gardova glava East, west of bul. Александър Пушкин): the fenced
construction site at the old маломир plot - sheet-metal fence on posts around the
bare ground, soil and gravel heaps, stacked bricks, pipe pieces and a site cabin
inside; a few clothes lines strung in the village gardens along Маломир and
Майска роза.  Nothing tall stands in a traffic lane or inside a building."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import Wall, ground, rng, surfaces

FENCE_H = 1.9            # sheet panels on posts, a little above head height
POST_STEP = 2.45         # posts every ~2.5 m of fence
GATE_AT = (-1877.2, -2529.4)   # opening in the east sheet fence, toward the pavement
GATE_HALF = 2.0          # metres of fence skipped on each side of the gate

# soil / gravel heaps inside the site: x, y, radius, height
HEAPS = [
    (-1893.0, -2536.0, 3.2, 1.7),    # excavated soil, south-west corner
    (-1885.0, -2518.0, 2.6, 1.3),    # soil, north end
    (-1880.5, -2536.5, 2.4, 1.1),    # gravel / sand, south end
]
PANELS = ("#8f979b", "#86908f", "#7d8a80", "#98a0a2", "#8a9296", "#87918d", "#9a7a62")   # galvanised, faded greens; one rusty in seven


def _mound(m, x, y, r, h, mat, n=9):
    """Low cone of a few rings: a spoil heap, not a smooth dome."""
    z = ground(x, y) - 0.05
    ring0 = [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    ring1 = [(x + r * .55 * math.cos(2 * math.pi * i / n + .2), y + r * .55 * math.sin(2 * math.pi * i / n + .2), z + h * .55) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        m.tri(mat, (ring1[i], ring1[j], (x, y, z + h)))
        m.quad(mat, ring0[i], ring0[j], ring1[j], ring1[i])


def _fence(m, r):
    """Sheet-metal fence on posts around the bare-ground polygon, gate opening east."""
    bare = surfaces("c-1_-5").get("bare")
    if bare is None or bare.is_empty:
        return
    ring = LineString(list(bare.exterior.coords))
    gate_s = ring.project(Point(GATE_AT))
    n = max(8, int(ring.length / POST_STEP))
    pts = [ring.interpolate(ring.length * i / n) for i in range(n + 1)]
    cols = [r.choice(PANELS) for _ in range(n + 2)]
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        sa = ring.project(a); sb = ring.project(b)
        mid = (sa + sb) / 2
        dg = min(abs(mid - gate_s), ring.length - abs(mid - gate_s))
        if dg < GATE_HALF:                                   # the gate: posts only
            for p in (a,):
                m.box("metal_dark", (p.x, p.y, ground(p.x, p.y) + .1 + FENCE_H / 2), (.09, .09, FENCE_H + .2), 0, "#6d7478")
            continue
        za, zb = ground(a.x, a.y), ground(b.x, b.y)
        for p, zp in ((a, za), (b, zb)):                     # post
            m.box("wood", (p.x, p.y, zp + .1 + .95), (.09, .09, 1.9), 0, "#7a6a52")
        L = math.hypot(b.x - a.x, b.y - a.y)
        if L < .3:
            continue
        ux, uy = (b.x - a.x) / L, (b.y - a.y) / L
        nx, ny = -uy, ux
        col = cols[i]
        for off in (.015, -.015):                            # two faces, no flicker
            o = off
            m.quad("metal",
                   (a.x + nx * o, a.y + ny * o, za + .1),
                   (b.x + nx * o, b.y + ny * o, zb + .1),
                   (b.x + nx * o, b.y + ny * o, zb + .1 + 1.8),
                   (a.x + nx * o, a.y + ny * o, za + .1 + 1.8), col)
        m.quad("metal_dark",                                 # top rail, ties the sheets
               (a.x, a.y, za + .1 + 1.8), (b.x, b.y, zb + .1 + 1.8),
               (b.x - nx * .05, b.y - ny * .05, zb + .1 + 1.8),
               (a.x - nx * .05, a.y - ny * .05, za + .1 + 1.8), "#6d7478")


def _site_stuff(m, r):
    for x, y, rad, h in HEAPS:
        _mound(m, x, y, rad, h, "soil")
    _mound(m, -1880.5, -2536.5, 2.0, 0.9, "gravel", 8)       # one heap is gravel, not soil
    # stacked bricks on pallets, against the west fence
    for k in range(2):
        px, py = -1895.6 + k * 1.4, -2517.6 + k * .3
        z = ground(px, py)
        m.box("wood", (px, py, z + .07), (1.0, .8, .14), 20 + k * 35, "#8d7d64")
        for layer in range(3):
            m.box("brick", (px, py, z + .14 + .12 + layer * .24), (.95, .75, .24), 20 + k * 35, "#a08a72" if layer % 2 else "#96705a")
    # concrete pipe pieces lying near the middle
    for k, (px, py, ln) in enumerate(((-1888.6, -2531.2, 2.2), (-1888.2, -2530.2, 1.6))):
        z = ground(px, py) + .3
        m.tube("concrete", [(px - ln / 2, py, z), (px + ln / 2, py, z)], .3, 8, "#b0aca2")
    # site cabin at the north end, door facing south
    cx, cy = -1891.0, -2516.6
    z = ground(cx, cy)
    m.box("concrete_panel", (cx, cy, z + 1.3), (6.0, 2.5, 2.6), 0, "#7c8890")
    m.panel("door", Wall((cx - 3, cy - 1.25), (cx + 3, cy - 1.25), z, z + 2.6), 1.0, 0, .9, 2.0, -.02, "#5c666e")
    m.box("metal", (cx, cy, z + 2.68), (6.3, 2.8, .08), 0, "#6f7a80")


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - .05), (x, y, gz + 1.9)], .05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - .24 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .012, 4, "#71695f")
    for t in sorted(r.uniform(.28, .72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * .55 for k in range(3))
        drop, sway = r.uniform(.9, 1.15), r.uniform(-.15, .15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-.06, .06))
        col = r.choice(("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0"))
        for off in (.015, -.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]), (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]), (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


LINES = [
    ((-1922.0, -2592.5), (-1918.0, -2591.0)),    # garden east of Маломир 5
    ((-1976.0, -2575.5), (-1972.0, -2574.5)),    # garden south of Майска роза 1
    ((-1895.0, -2580.5), (-1892.5, -2578.5)),    # garden west of the bul. junction house
]


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "site")
    _fence(m, r)
    if lod == 0:
        _site_stuff(m, r)
    for p0, p1 in LINES:
        _clothesline(m, p0, p1, r)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, dz in (
        ("furniture/bin_steel", -1884.5, -2486.5, 100, .13),  # pavement, by the bus stop
        ("furniture/bin_steel", -1883.5, -2487.0, 20, .13),   # pavement, by the bus stop
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 1.0