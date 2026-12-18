"""c35_16: the dense 1970s quarter east of Serdika Center - village gardens behind the
north blocks, the fenced DG151 kindergarten yard with its own playground, worn paths
between the panel rows and a little green in the west yards."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R


# ---------------------------------------------------------------- small helpers
def _z(S, x, y):
    """Standing height: pavement level on paving, a bit above grass and yards."""
    for k in ("pavement", "path_paved", "steps", "cycleway"):
        g = S.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y) + 0.06


def _free(x, y, m=.6):
    return not R.in_lane(x, y, m)


def _path(m, pts, w=1.2, color="#d6cbb2"):
    """Worn dirt path: jittered gravel ribbon laid on the ground (dz .02 like path_unpaved)."""
    r = rng(pts[0][0], pts[0][1], "path")
    P = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.dist((x0, y0), (x1, y1)) / 3))
        for i in range(n):
            t = i / n
            x = x0 + (x1 - x0) * t + r.uniform(-.4, .4)
            y = y0 + (y1 - y0) * t + r.uniform(-.4, .4)
            if _free(x, y):
                P.append((x, y))
    if len(P) > 1:
        m.ribbon("gravel", P, w, lambda xs, ys: ground(xs, ys) + 0.10, color=color)


def _clothes(m, a, b):
    """Two wooden posts and a wire with laundry, as in every Sofia courtyard."""
    r = rng(a[0], a[1], "cl")
    (x0, y0), (x1, y1) = a, b
    z0, z1 = ground(x0, y0), ground(x1, y1)
    for (x, y, z) in ((x0, y0, z0), (x1, y1, z1)):
        m.tube("wood", [(x, y, z), (x, y, z + 2.1)], .05, 5, "#7a6046")
    m.tube("metal", [(x0, y0, z0 + 2.0), (x1, y1, z1 + 2.0)], .012, 4, "#8a8a8a")
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    n = r.randrange(3, 6)
    for i in range(n):
        t = (i + 1) / (n + 1)
        x, y = x0 + dx * t, y0 + dy * t
        z = z0 + (z1 - z0) * t + 1.98
        wd, hh = r.uniform(.5, .9), r.uniform(.6, 1.0)
        col = r.choice(["#d8d3c5", "#9db2c8", "#c8a2a2", "#b9cf95", "#e0d9c0", "#8fa3b8"])
        for s in (1, -1):
            ax, ay = x - ux * wd / 2 + nx * .05 * s, y - uy * wd / 2 + ny * .05 * s
            bx, by = x + ux * wd / 2 + nx * .05 * s, y + uy * wd / 2 + ny * .05 * s
            m.quad("fabric", (ax, ay, z), (bx, by, z), (bx, by, z - hh), (ax, ay, z - hh), color=col)


def _bed(m, cx, cy, w=1.1, l=5.0):
    """Narrow vegetable bed with plank edging and dark soil."""
    z = ground(cx, cy)
    a, b = w / 2, l / 2
    ring = [(cx - a, cy - b), (cx + a, cy - b), (cx + a, cy + b), (cx - a, cy + b)]
    t = .06
    inner = [(cx - a + t, cy - b + t), (cx + a - t, cy - b + t), (cx + a - t, cy + b - t), (cx - a + t, cy + b - t)]
    m.prism("wood", ring, z, z + .2, holes=[inner], top=False, color="#7d6248")
    m.polygon("soil", inner, z + .12, color="#6a5238")
    for i in range(int(l / .8)):                                    # rows of young plants
        y = cy - b + .5 + i * .8
        m.polygon("grass_dry", [(cx - a + .2, y - .18), (cx + a - .2, y - .18), (cx + a - .2, y + .18), (cx - a + .2, y + .18)], z + .16, color="#7d8a4f")


def _sand(m, cx, cy, rr, color="#ddd6b8"):
    """Irregular sand / dirt patch under playground equipment."""
    r = rng(cx, cy, "sand")
    ring = []
    for i in range(11):
        a = 2 * math.pi * i / 11
        q = rr * r.uniform(.8, 1.15)
        ring.append((cx + q * math.cos(a), cy + q * math.sin(a)))
    m.drape("sand", Polygon(ring), .10, 2.0, color=color)


def _fence(m, pts, h=1.3, gate=None):
    """Low metal rail fence on concrete posts; gate=(t0,t1) fraction of the run left open."""
    r = rng(pts[0][0], pts[0][1], "fence")
    posts = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.dist((x0, y0), (x1, y1)) / 2.4))
        for i in range(n + 1):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            if gate and gate[0] <= t <= gate[1]:
                continue
            posts.append((x, y, ground(x, y)))
    for (x, y, z) in posts:
        m.tube("concrete", [(x, y, z), (x, y, z + h)], .05, 5, "#a9a49a")
    for (xa, ya, za), (xb, yb, zb) in zip(posts, posts[1:]):
        if math.dist((xa, ya), (xb, yb)) > 3.6:
            continue                                   # gate gap: no rail across it
        for zz in (.45, h - .12):
            m.tube("metal", [(xa, ya, za + zz), (xb, yb, zb + zz)], .018, 4, "#787d81")


def _hopscotch(m, cx, cy):
    """Faded painted squares for games, laid flat on the yard."""
    z = ground(cx, cy) + .10
    s = .45
    cols = ["#c8cbaa", "#c9b8a0", "#b8c2c8", "#c8b8c0"]
    for i in range(4):
        x = cx + (i % 2) * s * 1.05 - s / 2
        y = cy + (i // 2) * s * 1.05 - s / 2
        m.polygon("marking", [(x, y), (x + s, y), (x + s, y + s), (x, y + s)], z + .002 * i, color=cols[i])


# ---------------------------------------------------------------- the cell
def build(cell, m, lod):
    if lod != 0:
        return

    # ---- village gardens behind the north blocks (between the 1970s rows)
    _bed(m, 5258, 1660, 1.1, 5.0)
    _bed(m, 5262, 1664, 1.1, 5.0)
    _bed(m, 5266, 1668, 1.1, 5.0)
    _clothes(m, (5256, 1668), (5263, 1671))
    _path(m, [(5254, 1654), (5258, 1658), (5262, 1664), (5266, 1670), (5270, 1674)], 1.0)

    # ---- north green by the pavement: a worn path and a bench
    _path(m, [(5222, 1612), (5230, 1615), (5238, 1618), (5244, 1621)], 1.0)

    # ---- west yard path and clothes line
    _path(m, [(5206, 1710), (5209, 1716), (5211, 1722), (5212, 1728)], 0.9)
    _clothes(m, (5205, 1723), (5211, 1726))

    # ---- DG 151 kindergarten: fenced yard, sand play area, painted games
    _fence(m, [(5356, 1740), (5384, 1735)], gate=(.43, .58))       # south fence with the gate
    _fence(m, [(5382, 1717), (5384.5, 1735)])                      # east fence, beside the neighbours
    _sand(m, 5374, 1723, 3.2)
    _hopscotch(m, 5372, 1731)
    # ---- worn path from the pavement up to the kindergarten gate
    _path(m, [(5358, 1742), (5363, 1742), (5368, 1740), (5370, 1737), (5372, 1733)], 1.1)


def place(cell):
    S = surfaces(cell)
    # ---- kindergarten playground
    yield "furniture/swing", 5372.0, 1721.0, _z(S, 5372.0, 1721.0), 200, .9
    yield "furniture/slide", 5377.0, 1725.0, _z(S, 5377.0, 1725.0), 60, .9
    yield "furniture/spring_rider", 5375.0, 1717.0, _z(S, 5375.0, 1717.0), 300, .9
    # ---- benches: one for the teachers by the play area, two outside
    yield "furniture/bench", 5378.0, 1731.0, _z(S, 5378.0, 1731.0), 260, 1.0
    yield "furniture/bench", 5234.0, 1616.0, _z(S, 5234.0, 1616.0), 190, 1.0
    yield "furniture/bench", 5212.0, 1726.0, _z(S, 5212.0, 1726.0), 100, 1.0
    # ---- picnic table by the village gardens
    yield "furniture/picnic_table", 5266.0, 1673.0, _z(S, 5266.0, 1673.0), 100, 1.0
    # ---- shrubs along the outside of the kindergarten fence
    for i, (x, y) in enumerate(((5360, 1743.5), (5364, 1743.0), (5358, 1741.5))):
        yield "trees/shrub", x, y, _z(S, x, y), 55 * i, .85 + .12 * (i % 3)