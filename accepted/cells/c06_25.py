"""c06_25 - кв. Гевгелийски: the courtyard side of the 1967-72 slabs.

What the generic modules leave empty here:
  - worn gravel paths from the mapped stairwell doors to the pavements
  - two clothes lines in the sun of bl.5 / bl.6 (poles, wires, faded blankets)
  - a container group beside bl.7 and benches under the trees by the doors
  - the small playground the map names south of bl.5 (swing + slide)
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, cell_box


# ---------------------------------------------------------------- helpers (self-contained)
def _ccw(b):
    R = [tuple(p) for p in b["ring"]]
    a = sum(R[i][0] * R[(i + 1) % len(R)][1] - R[(i + 1) % len(R)][0] * R[i][1] for i in range(len(R)))
    return R, (1.0 if a > 0 else -1.0)


def _wall_pt(b, edge_i, at):
    """point on edge `edge_i` at `at` metres, plus the outward unit normal"""
    R, s = _ccw(b)
    p, q = R[edge_i], R[(edge_i + 1) % len(R)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    nx, ny = s * uy, -s * ux
    return (p[0] + ux * at, p[1] + uy * at), (nx, ny)


def _strip(m, cell, p, n, L, w, mat, dz=.10, step=4.0, color=None):
    g = LineString([p, (p[0] + n[0] * L, p[1] + n[1] * L)]).buffer(w / 2, cap_style=2)
    g = g.intersection(cell_box(cell))
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, color)


def _clothesline(m, x, y, along_deg, r):
    """3 wooden posts, 2 sagging wires, a few faded blankets; along_deg = line direction"""
    a = math.radians(along_deg)
    ux, uy = math.cos(a), math.sin(a)
    span = 9.0
    posts = []
    for t in (-span / 2, 0.0, span / 2):
        cx, cy = x + ux * t, y + uy * t
        gz = float(ground(cx, cy)) + .06
        m.box("wood", (cx, cy, gz + 1.1), (.09, .09, 2.2), rot=along_deg, color="#8b7355")
        posts.append((cx, cy, gz))
    for h, sag in ((2.0, .12), (1.7, .18)):
        for k in (0, 1):
            p0, p1 = posts[k], posts[k + 1]
            n = 6
            pts = []
            for i in range(n + 1):
                t = i / n
                zz = (p0[2] + h) - sag * math.sin(math.pi * t)
                pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, zz))
            for i in range(n):
                m.quad("metal_dark",
                       (pts[i][0], pts[i][1], pts[i][2] + .012), (pts[i + 1][0], pts[i + 1][1], pts[i + 1][2] + .012),
                       (pts[i + 1][0], pts[i + 1][1], pts[i + 1][2] - .012), (pts[i][0], pts[i][1], pts[i][2] - .012))
    # faded blankets hanging over the low wire
    BLANK = ["#b9ae9c", "#a8b0ae", "#c2b8a4", "#9d8f88", "#b5c0c4"]
    for i in range(r.randint(2, 3)):
        t0 = r.uniform(-.42, .28)
        wdt = r.uniform(.7, 1.1)
        x0 = p0 = posts[1] if t0 > 0 else posts[0]
        bx = x0[0] + ux * (t0 * span) + r.uniform(-.5, .5)
        by = x0[1] + uy * (t0 * span) + r.uniform(-.5, .5)
        top = x0[2] + 1.7 - .15
        hgt = r.uniform(.9, 1.3)
        col = BLANK[r.randrange(len(BLANK))]
        m.quad("fabric", (bx, by, top), (bx + ux * wdt, by + uy * wdt, top),
               (bx + ux * wdt, by + uy * wdt, top - hgt), (bx, by, top - hgt), color=col)
        m.quad("fabric", (bx + ux * wdt, by + uy * wdt, top), (bx, by, top),
               (bx, by, top - hgt), (bx + ux * wdt, by + uy * wdt, top - hgt), color=col)


def _region(cell):
    from ks.data import locate
    reg = locate(cell)[0]
    if reg:
        D.use(reg)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 0:
        return
    _region(cell)
    r = rng(cell, "yard")

    # ---- worn gravel paths from the stairwell doors of the four slabs
    for bid in ("w167326225", "w167326145", "w167325973", "w167326052"):
        b = D.by_id.get(bid)
        if not b:
            continue
        for e in (b.get("entrances") or [])[:3]:
            p, n = _wall_pt(b, e["edge"], e["at"])
            rd = None
            for ed in b["edges"]:
                if ed["i"] == e["edge"]:
                    rd = ed.get("road_dist")
            L = 11.0 if rd is None else max(5.0, min(13.0, rd - 1.0))
            L *= r.uniform(.85, 1.15)
            _strip(m, cell, (p[0] + n[0] * .8, p[1] + n[1] * .8), n, L, 2.0, "gravel", dz=.10)

    # ---- clothes lines in the sun of the yard beside the 6-floor slabs
    _clothesline(m, -528.0, 3555.0, 66, rng(cell, "cl1"))
    _clothesline(m, -520.0, 3555.0, 0, rng(cell, "cl2"))
    _clothesline(m, -500.0, 3575.0, 90, rng(cell, "cl3"))


# ---------------------------------------------------------------- props
def place(cell):
    _region(cell)
    from ks import roads as R
    g = lambda x, y: float(ground(x, y)) + .06

    def ok(x, y):
        return not R.in_lane(x, y, .4)

    # benches by the door of bl.8 (Konstantin Popandov side) and bl.7 (service side)
    for x, y, rot in ((-508.5, 3462.5, 10), (-505.0, 3464.0, -6), (-428.0, 3534.0, 95)):
        if ok(x, y):
            yield "furniture/bench", x, y, g(x, y), rot, 1.0

    # container group beside the service road by bl.7
    for x, y, rot in ((-424.0, 3536.0, 95), (-421.5, 3536.6, 95)):
        if ok(x, y):
            yield "furniture/container", x, y, g(x, y), rot, 1.0

    # the mapped playground south of bl.5: a swing and a slide
    for name, x, y, rot in (("furniture/swing", -567.5, 3497.0, 20), ("furniture/slide", -563.8, 3499.5, 200)):
        if ok(x, y):
            yield name, x, y, g(x, y), rot, 1.0