"""c22_03 — Lozenets south: the Maria Luiza clothing school with its yard and playground to the south,
the 1982 panel bl. 1-7 along Мала планина, the brick rows towards Персенк, the garages at the north-east
corner. Details the generic modules leave empty: worn entrance paths from the stair doors, the school-yard
desire line down to the playground, a gravel apron in front of the garages, clothes lines in the gaps."""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from ks import ground, rng, surfaces, D
from ks import roads as R

# ---------------------------------------------------------------- helpers (self-contained)

def _cls(cell, x, y):
    """Surface class at a point, or None."""
    sf = _SF.setdefault(cell, surfaces(cell))
    for k, g in sf.items():
        if not g.is_empty and g.contains(Point(x, y)):
            return k
    return None

_SF = {}
FREE = ("grass", "yard", "bare", "industrial")          # ground a worn path may cross

def _free(cell, x, y, ok=FREE):
    if R.in_lane(x, y, .3):
        return False
    return _cls(cell, x, y) in ok

def path(m, cell, pts, w=1.5, mat="soil", dz=.085, color="#c6c0b2"):
    """A worn dirt ribbon following the terrain."""
    p = [q for q in pts]
    if len(p) < 2:
        return
    m.ribbon(mat, p, w, lambda xs, ys: ground(xs, ys) + dz, color=color)

def entrance_stubs(m, cell, ids, length=5.0):
    """Short concrete aprons in front of every mapped stair door."""
    for bid in ids:
        b = D.by_id[bid]
        Rr = b["ring"]
        for e in (b.get("entrances") or []):
            i = e["edge"] % len(Rr)
            p, q = Rr[i], Rr[(i + 1) % len(Rr)]
            dx, dy = q[0] - p[0], q[1] - p[1]
            L = math.hypot(dx, dy)
            if L < .3:
                continue
            ux, uy, nx, ny = dx / L, dy / L, dy / L, -dx / L
            t = (e.get("at") or L / 2) / L
            x0, y0 = p[0] + dx * t + nx * .35, p[1] + dy * t + ny * .35
            for ln in (length, length * .6, 3.0):
                x1, y1 = x0 + nx * ln, y0 + ny * ln
                if _free(cell, x1, y1) and _free(cell, (x0 + x1) / 2, (y0 + y1) / 2):
                    m.ribbon("concrete", [(x0, y0), (x1, y1)], 1.7,
                             lambda xs, ys: ground(xs, ys) + .09, color="#c9c4b8")
                    break

def clothesline(m, cell, x, y, ang, n=7.0, col=None):
    """Two steel poles, a sagging wire and a few pieces of laundry."""
    r = rng(round(x * 10), round(y * 10), "cl")
    for dx, dy, an in ((x, y, ang),):
        if not all(_free(cell, dx + math.cos(math.radians(an)) * n * s, dy + math.sin(math.radians(an)) * n * s) for s in (-.5, 0, .5)):
            return
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    H = 2.0
    for s in (-.5, .5):
        px, py = x + ca * n * s, y + sa * n * s
        gz = ground(px, py)
        m.tube("metal_dark", [(px, py, gz - .05), (px, py, gz + H)], .035, 5)
    pts = []
    for i in range(7):
        t = i / 6
        px, py = x + ca * n * (t - .5), y + sa * n * (t - .5)
        pts.append((px, py, ground(px, py) + H - .18 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .012, 4)
    col = col or ["#8a5a4a", "#5b6878", "#b0a996", "#6e7565", "#7d7484"]
    for k in range(r.randrange(2, 5)):
        t = r.uniform(.12, .88)
        px, py = x + ca * n * (t - .5), y + sa * n * (t - .5)
        pz = ground(px, py) + H - .18 * math.sin(math.pi * t)
        w = r.uniform(.6, .95)
        h = r.uniform(.75, 1.1)
        c = r.choice(col)
        ex, ey = -sa * w / 2, ca * w / 2
        m.quad("fabric", (px - ex, py - ey, pz), (px + ex, py + ey, pz),
               (px + ex, py + ey, pz - h), (px - ex, py - ey, pz - h), color=c)

def flowerbed(m, cell, cx, cy, rad=1.1, n=16):
    """A little round bed with a kerb ring and coloured clumps."""
    r = rng(round(cx * 10), round(cy * 10), "bed")
    if not _free(cell, cx, cy, ("grass", "yard")):
        return
    ring = [(cx + rad * math.cos(t), cy + rad * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
    m.polygon("soil", ring, lambda xs, ys: ground(xs, ys) + .10)
    m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, .14), (-.05, .14)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys) + .0, caps=False)
    FLOW = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a"]
    for _ in range(n):
        t = r.uniform(0, 2 * math.pi)
        rr = rad * r.uniform(.1, .78)
        px, py = cx + rr * math.cos(t), cy + rr * math.sin(t)
        gz = ground(px, py) + .10
        h = r.uniform(.22, .4)
        w = r.uniform(.16, .26)
        c = r.choice(FLOW)
        for rot in (0, math.pi / 2):
            dx, dy = math.cos(rot) * w / 2, math.sin(rot) * w / 2
            m.quad("plastic", (px - dx, py - dy, gz), (px + dx, py + dy, gz),
                   (px + dx, py + dy, gz + h), (px - dx, py - dy, gz + h), color=c)

# ---------------------------------------------------------------- the cell

IDS = ("w166218854", "w166219126", "w166219255", "w166217032", "w166219225",   # the 1970s-80s blocks
       "w166218514", "w166219214", "w166218265", "w166218280", "w166218718",
       "w166216969", "w166217117", "w166213578")                                # and the school

def build(cell, m, lod):
    if lod > 0:
        return
    entrance_stubs(m, cell, IDS)
    # the school-yard desire line: from the school's south face down towards the playground,
    # split in two so the worn gravel does not run across the residential street at y~-924
    # (the yard is paved, so the "worn" line reads as grey gravel, not orange soil)
    path(m, cell, [(2636, -848), (2637, -880), (2638, -917)], 2.0, mat="gravel", color="#a29c8e")
    path(m, cell, [(2640, -932), (2641, -955), (2641, -972)], 2.0, mat="gravel", color="#a29c8e")
    # a shortcut across the yard towards the bus stop on Мала планина
    path(m, cell, [(2637, -902), (2620, -906), (2606, -912)], 1.2, mat="gravel", color="#a29c8e")
    # clothes lines in the courtyard gaps between the blocks
    clothesline(m, cell, 2712, -955, 0)
    clothesline(m, cell, 2760, -905, 0)
    clothesline(m, cell, 2706, -900, 90)
    clothesline(m, cell, 2733, -856, 4)
    # two little beds where the yard path leaves the school
    flowerbed(m, cell, 2631, -852, 1.0)
    flowerbed(m, cell, 2642, -852, 1.0)
    # gravel apron in front of the garages (their doors face south)
    m.polygon("gravel", [(2766, -811.7), (2778, -811.7), (2778.4, -816.4), (2765.6, -816.4)],
              lambda xs, ys: ground(xs, ys) + .10)

def place(cell):
    yield "furniture/bench_iron", 2634.5, -870, ground(2634.5, -870) + .02, 0, 1.0
    yield "furniture/bench_iron", 2636.5, -910, ground(2636.5, -910) + .02, 0, 1.0
    yield "furniture/bin_steel", 2640.6, -948, ground(2640.6, -948) + .02, 60, 1.0