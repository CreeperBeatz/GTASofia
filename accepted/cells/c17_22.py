"""c17_22 - Vazrazhdane centre: dense 70s-80s block between Брегалница / Цар Симеон / Осогово / Шар планина.

Hand-made details the shared modules leave empty:
  - the small courtyard west of the block along Брегалница: worn gravel path, a fenced
    vegetable plot, a clothes line between the houses, a bench under the old tree;
  - the kindergarten yard: low pipe fence around the playground (with a gate), worn path
    to the fitness corner, flower beds by the entrance;
  - the green strip and park south of the block: flower beds by the paved path;
  - the private car park east of the block: attendant booth at the entrance, a
    transformer hut among the garages.
Colours are muted, heights come from ground(x, y); nothing stands in a traffic lane.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

X0, Y0, X1, Y1 = 1600.0, 2800.0, 1800.0, 3000.0    # cell box, keep everything inside

GRAVEL = "#dcd8d0"
FENCE_C = "#6f7a70"        # faded green pipe fence
WOOD = "#8a7355"
SOIL = "#6f6a5e"
HEDGE = "#7fa06a"
CONC = "#c9c6ba"
METAL_D = "#54585d"


def _sur(cell):
    return surfaces(cell)


def _free(cell, x, y, pad=0.0, ok=("yard", "grass", "parking", "playground", "bare", "industrial")):
    """True where a thing may stand: not on a building, not in a traffic lane."""
    if not (X0 + 2 <= x <= X1 - 2 and Y0 + 2 <= y <= Y1 - 2): return False
    if R.in_lane(x, y, .3 + pad): return False
    S = _sur(cell)
    for k in ("building",):
        g = S.get(k)
        if g is not None and not g.is_empty and g.buffer(-.2).contains(Point(x, y)): return False
    return True


def _path(m, pts, w=1.6, dz=.03):
    """A worn gravel path: irregular ribbon draped on the ground."""
    r = rng(pts[0][0], pts[0][1], "path")
    line = LineString(pts)
    poly = line.buffer(w / 2, cap_style=2, join_style=2)
    # a little thumbed edges so it does not read as a machined ribbon
    xs, ys = [], []
    for x, y in poly.exterior.coords:
        j = r.uniform(-.12, .12)
        xs.append(x + j); ys.append(y + j * .7)
    poly = Polygon(list(zip(xs, ys)))
    m.drape("gravel", poly, dz, 2, GRAVEL)


def _post(m, x, y, z, h, s=.07, mat="metal", color=FENCE_C):
    m.box(mat, (x, y, z + h / 2), (s, s, h), color=color)


def _rail(m, a, b, z, s=.05, mat="metal", color=FENCE_C):
    """Thin horizontal rail (box) from a to b at height z."""
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
    if L < .05: return
    m.box(mat, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z), (L, s, s), rot=math.degrees(math.atan2(dy, dx)), color=color)


def _fence(m, cell, pts, h=1.15, gap=None, step=2.2):
    """Pipe fence around a closed ring of points; gap = (segment index, from, to) left open for a gate."""
    n = len(pts)
    for i in range(n):
        a, b = np.array(pts[i]), np.array(pts[(i + 1) % n])
        L = float(np.hypot(*(b - a)))
        if L < .3: continue
        d = (b - a) / L
        cuts = [(0.0, 1.0)]
        if gap and gap[0] == i:
            g0, g1 = gap[1] / L, gap[2] / L
            cuts = [(0.0, g0), (g1, 1.0)]
        for u0, u1 in cuts:
            if u1 - u0 < .04: continue
            p0, p1 = a + d * (u0 * L), a + d * (u1 * L)
            k = max(1, round((u1 - u0) * L / step))
            for t in range(k + 1):
                q = p0 + (p1 - p0) * (t / k)
                z = float(ground(q[0], q[1]))
                _post(m, q[0], q[1], z - .05, h + .05)
            z0 = float(ground(*p0)); z1 = float(ground(*p1))
            for hh in (.5, h - .12):
                _rail(m, p0, p1, z0 + hh, color=FENCE_C)
                _rail(m, p0, p1, z1 + hh, color=FENCE_C) if abs(z1 - z0) > .05 else None


def _bed(m, cell, cx, cy, rx, ry, shrubs=5):
    """One raised oval flower bed: stone kerb ring, soil, a few trimmed bushes."""
    r = rng(cx, cy, "bed")
    t = np.linspace(0, 2 * math.pi, 14, endpoint=False)
    ring = [(cx + rx * math.cos(a) * r.uniform(.94, 1.0), cy + ry * math.sin(a) * r.uniform(.94, 1.0)) for a in t]
    z = float(ground(cx, cy))
    inner = Polygon(ring).difference(Polygon(ring).buffer(-.14))
    m.prism("kerb", ring, z - .04, z + .16, top=False, color="#b7b1a4")
    m.polygon("soil", Polygon(ring).buffer(-.13).exterior.coords[:], z + .10)
    for i in range(shrubs):
        a = r.uniform(0, 2 * math.pi); f = r.uniform(0, .6)
        x = cx + rx * f * math.cos(a); y = cy + ry * f * math.sin(a)
        s = r.uniform(.45, .75)
        m.box("hedge", (x, y, z + .12 + s / 2), (s, s, s), rot=r.uniform(0, 90), color=HEDGE)
    for i in range(shrubs * 2):                                # a few dull flower tufts between the bushes
        a = r.uniform(0, 2 * math.pi); f = r.uniform(.2, .8)
        x = cx + rx * f * math.cos(a); y = cy + ry * f * math.sin(a)
        col = r.choice(("#9c6b52", "#b09a55", "#7d7291", "#a3b06a"))
        m.box("hedge", (x, y, z + .16), (.3, .3, .22), rot=r.uniform(0, 90), color=col)


def _swing(m, cell, cx, cy, rot):
    """A-frame swing set: two angled legs each end, a cross bar, two swings."""
    a = math.radians(rot)
    dx, dy = math.cos(a), math.sin(a)                    # along the bar
    z = float(ground(cx, cy))
    h, span, leg = 2.1, 2.4, .55
    for s in (-1, 1):
        px, py = cx + dx * span * s / 2, cy + dy * span * s / 2
        for t in (-1, 1):                               # uprights either side of the bar
            lx, ly = px - dy * .45 * t, py + dx * .45 * t
            _post(m, lx, ly, z - .05, h + .05, s=.08, mat="metal", color="#8f6f4f")
            _rail(m, (lx, ly), (px, py), z + h - .06, s=.05, color="#8f6f4f")     # short tie to the bar
    _rail(m, (cx - dx * span / 2, cy - dy * span / 2), (cx + dx * span / 2, cy + dy * span / 2), z + h, s=.07, color="#8f6f4f")
    for s in (-.35, .35):                               # two swings hanging from the bar
        sx, sy = cx + dx * span * s, cy + dy * span * s
        m.box("metal", (sx + dx * .18, sy + dy * .18, z + 1.28), (.03, .03, 1.66), color="#7c7f83")
        m.box("metal", (sx - dx * .18, sy - dy * .18, z + 1.28), (.03, .03, 1.66), color="#7c7f83")
        m.box("wood", (sx, sy, z + .48), (.42, .06, .05), rot=rot, color=WOOD)               # seat


def _sandbox(m, cell, cx, cy, w, d, rot):
    """Wood-edged sand box."""
    z = float(ground(cx, cy))
    a = math.radians(rot)
    dx, dy = math.cos(a), math.sin(a); nx, ny = -dy, dx
    pts = [(cx + dx * w / 2 * sx + nx * d / 2 * sy, cy + dy * w / 2 * sx + ny * d / 2 * sy)
           for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    m.prism("wood", pts, z - .02, z + .22, top=False, color="#9a8265")
    m.polygon("sand", Polygon(pts).buffer(-.09).exterior.coords[:], z + .16)


def build(cell, m, lod):
    if lod > 0: return                                   # far views: the ground modules carry it
    r = rng(cell, "cell")

    # ---- courtyard west of the block, along the little street off Брегалница
    _path(m, [(1630.5, 2951.5), (1634.0, 2954.0), (1638.0, 2957.0), (1642.5, 2960.5)], w=1.5)
    # fenced vegetable plot
    plot = [(1632.0, 2952.5), (1639.5, 2951.0), (1641.0, 2956.5), (1633.5, 2958.0)]
    z = float(ground(1636, 2954.5))
    m.polygon("soil", plot, z + .02)
    _fence(m, cell, plot, h=.95, step=1.6)
    for i in range(4):                                    # rows of vegetables
        u0 = np.array(plot[0]) + np.array([.7, .25]) * (i + 1) * .5
        u1 = u0 + np.array([6.6, -1.4]) * .95
        z0 = float(ground(*u0)); z1 = float(ground(*u1))
        m.box("grass", ((u0[0] + u1[0]) / 2, (u0[1] + u1[1]) / 2, (z0 + z1) / 2 + .14),
              (float(np.hypot(*(u1 - u0))), .62, .3), rot=math.degrees(math.atan2(u1[1] - u0[1], u1[0] - u0[0])),
              color=["#5d7a4a", "#6d8455", "#556f45", "#75895c"][i])
    # clothes line between the houses, south of the plot
    for px, py in ((1633.5, 2962.5), (1642.0, 2961.0)):
        z = float(ground(px, py))
        _post(m, px, py, z - .05, 2.3, s=.09, mat="metal", color="#8b8f92")
    za, zb = float(ground(1633.5, 2962.5)), float(ground(1642.0, 2961.0))
    _rail(m, (1633.5, 2962.5), (1642.0, 2961.0), za + 2.2, s=.03, color="#9a9a94")
    _rail(m, (1633.5, 2962.5), (1642.0, 2961.0), za + 1.85, s=.03, color="#9a9a94")
    for i, (u, col) in enumerate(((.25, "#c8c2b2"), (.55, "#a8b4c0"), (.8, "#d0b8a8"))):   # a few hung sheets
        x = 1633.5 + (1642.0 - 1633.5) * u; y = 2962.5 + (2961.0 - 2962.5) * u
        z = za + (zb - za) * u
        m.box("fabric", (x, y, z - .45), (.02, .8, .95), rot=r.uniform(-6, 6), color=col)

    # ---- kindergarten yard: fence around the playground, gate on the east side
    pg = [(1644.59, 2808.37), (1664.14, 2804.53), (1665.92, 2813.22), (1660.92, 2818.54), (1647.14, 2821.27)]
    _fence(m, cell, pg, h=1.15, gap=(2, 5.5, 8.5))
    _path(m, [(1665.0, 2815.5), (1671.0, 2818.0), (1676.0, 2820.0)], w=1.4)     # worn path to the fitness corner
    _swing(m, cell, 1655.5, 2812.0, -12)                                          # swing frame in the yard
    _sandbox(m, cell, 1660.5, 2808.0, 2.2, 1.5, -12)
    # flower beds by the kindergarten entrance
    _bed(m, cell, 1614.5, 2846.5, 3.0, 1.3, shrubs=8)
    _bed(m, cell, 1622.5, 2849.5, 2.2, 1.1, shrubs=6)

    # ---- green strip / park south of the block: beds along the paved path
    _bed(m, cell, 1770.0, 2847.5, 3.4, 1.4, shrubs=9)
    _bed(m, cell, 1786.0, 2846.0, 2.8, 1.2, shrubs=7)
    _bed(m, cell, 1752.0, 2812.5, 2.2, 1.2, shrubs=5)                           # by the memorial

    # ---- car park east of the block: attendant booth at the entrance
    bx, by = 1734.3, 2984.2
    if _free(cell, bx, by):
        z = float(ground(bx, by))
        m.box("concrete", (bx, by, z + 1.15), (1.5, 1.4, 2.3), rot=8, color=CONC)
        m.box("metal_dark", (bx, by, z + 2.38), (1.8, 1.7, .16), rot=8, color=METAL_D)
        m.box("glass", (bx + .78, by - .1, z + 1.5), (.06, .8, .7), rot=8, color="#7d8f99")
        # barrier arm over the drive, only where no car drives
        ax, ay = bx + .9, by + .2
        if not R.in_lane(ax + 2.0, ay, .3):
            m.box("marking", (ax + 2.0, ay, z + 1.05), (4.0, .12, .12), rot=4, color="#b8452f")
            m.box("marking", (ax + 3.2, ay, z + 1.05), (1.6, .13, .13), rot=4, color="#e8e4da")

    # ---- transformer hut among the garages, north-east corner
    tx, ty = 1740.5, 2957.0
    if _free(cell, tx, ty, .8):
        z = float(ground(tx, ty))
        m.box("concrete", (tx, ty, z + 1.05), (2.0, 1.4, 2.1), rot=-24, color="#b6b3a7")
        m.box("metal", (tx, ty, z + 2.17), (2.15, 1.55, .14), rot=-24, color="#8f9294")
        m.box("metal_dark", (tx + .5, ty - .75, z + .5), (.5, .06, .8), rot=-24, color="#6a6d70")


def place(cell):
    """Props the shared modules do not place here."""
    def z(x, y, on_pave=.13):
        S = surfaces(cell)
        for k in ("pavement", "path_paved"):
            g = S.get(k)
            if g is not None and not g.is_empty and g.contains(Point(x, y)): return float(ground(x, y)) + on_pave
        return float(ground(x, y))
    yield "furniture/bench", 1635.0, 2958.5, z(1635.0, 2958.5), 205, 1.0        # courtyard, under the old tree
    yield "furniture/bin_steel", 1643.5, 2958.0, z(1643.5, 2958.0), 30, 1.0
    yield "furniture/bench", 1611.0, 2845.0, z(1611.0, 2845.0), 95, 1.0         # by the kindergarten gate
    yield "furniture/bench", 1763.5, 2843.5, z(1763.5, 2843.5), 170, 1.0        # park, next to the mapped ones