"""c59_-14 - the old village at the foot of Gorublyane North (Pavel Krasov and
the service roads behind it), south of the trunk crossroads.

What the streets really look like (photos, survey 2026): no pavements on the
village tertiary, only a footway on one side of Pavel Krasov; people and carts
have worn a dirt track along the house side and to every gate; clothes lines
stretch across the back yards; benches stand by the track, not at a bus stop
with a shelter.  This cell adds exactly that: the worn track and its aprons,
back-yard clothes lines, and a couple of benches / a bin on the track.
Fences, hedges, gates and bollards belong to ground/barriers, cars to props.
"""
import math

import shapely
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points

from ks import D, ground, rng

# ------------------------------------------------------------------ constants
DIRT_Z = 0.08            # worn dirt stands 2 cm above the grass (0.06) and hides nothing
TRACK_WIDTH = 3.0           # main village track, metres
APRON_W = 2.6            # gate-to-road apron
LINE_H = 2.15            # clothes-line pole height
CLOTH_W = 1.15           # a sheet on the line
CLOTH_H = 0.9

# the tracks: the west one leaves the village tertiary at its south end and runs
# between the house rows and the road to the back of the village; the link joins
# the service road behind the shops.  (An east spur was removed: it started in
# the middle of the two-road fork and ran straight into the yard wall.)
TRACK_W = [(10098.0, -4314.0), (10092.0, -4332.0), (10088.0, -4348.0), (10084.0, -4362.0),
           (10086.0, -4376.0)]
LINK_W = [(10063.0, -4336.0), (10075.0, -4340.0), (10087.0, -4344.0), (10088.0, -4348.0)]


# ------------------------------------------------------------------ helpers
def _z(xs, ys):
    """terrain + a constant offset; ground() is vectorised"""
    return ground(xs, ys) + DIRT_Z


def _dirt(m, pts, width, seed):
    """worn strip: centre ribbon plus two ragged side ribbons, all terrain-hugging"""
    r = rng(seed, "jit")
    J = []
    P = list(pts)
    for i, (x, y) in enumerate(P):
        a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1.0
        j = r.uniform(-0.3, 0.3) * width
        J.append((x - dy / n * j, y + dx / n * j))
    m.ribbon("soil", J, width, _z)
    for s, w in ((0.46, 0.42), (-0.44, 0.36)):
        r2 = rng(seed, s)
        K = [(x + r2.uniform(-0.4, 0.4), y + r2.uniform(-0.4, 0.4)) for x, y in J]
        m.ribbon("soil", K, width * w, _z, offset=width * s)


def _apron(m, a, b, width=APRON_W):
    """gate apron: straight worn gravel from the road edge to the house"""
    m.ribbon("gravel", [a, b], width, _z)


def _clothesline(m, x, y, ang, r):
    """two poles and a sagging wire with a sheet or two on it, in the back yard"""
    ca, sa = math.cos(ang), math.sin(ang)
    gz = ground(x, y)
    for s in (-2.4, 2.4):
        px, py = x + ca * s, y + sa * s
        m.tube("metal_dark", [(px, py, gz), (px, py, gz + LINE_H)], 0.045, sides=5, color="#6f757a")
    top1 = (x - ca * 2.4, y - sa * 2.4, gz + LINE_H)
    top2 = (x + ca * 2.4, y + sa * 2.4, gz + LINE_H)
    mid = (x, y, gz + LINE_H - 0.16)
    m.tube("metal_dark", [top1, mid, top2], 0.012, sides=4, color="#4c5156")
    for _ in range(r.choice((1, 2, 3))):
        t = r.uniform(0.18, 0.8)
        cx, cy = x + ca * (2 * t - 1) * 2.0, y + sa * (2 * t - 1) * 2.0
        zt = gz + LINE_H - 0.16 * math.sin(math.pi * t) - 0.02
        sway = r.uniform(-0.12, 0.12)
        col = r.choice(("#d8d4c8", "#b9c4cc", "#c9b8a8", "#cfd3c6"))
        a = (cx - ca * CLOTH_W / 2, cy - sa * CLOTH_W / 2, zt)
        b = (cx + ca * CLOTH_W / 2, cy + sa * CLOTH_W / 2, zt)
        c = (b[0] + sway, b[1] + sway, zt - CLOTH_H)
        d = (a[0] + sway, a[1] + sway, zt - CLOTH_H)
        m.quad("fabric", a, b, c, d, color=col)


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if cell != "c59_-14":
        return
    roads = D.in_cell("roads", cell)
    track_lns = [LineString(p) for p in (TRACK_W, LINK_W)]
    _dirt(m, TRACK_W, TRACK_WIDTH, "trackw")
    _dirt(m, LINK_W, 2.2, "linkw")

    if lod == 0:
        # gate aprons: houses and sheds close to a track
        homes = [b for b in D.buildings if b["cell"] == cell and (b.get("kind") in ("house", "apartments", "yes", "shed"))]
        for ln in track_lns:
            for b in homes:
                poly = b.poly()
                a, g = nearest_points(poly, ln)
                if 1.5 < a.distance(g) < 12.0:
                    _apron(m, (g.x, g.y), (a.x, a.y), 2.4 + rng(b["id"], "ap").uniform(-0.3, 0.5))

        # clothes lines in the back yards of the village houses
        r = rng(cell, "lines")
        made = 0
        for b in D.buildings:
            if b["cell"] != cell or made >= 7:
                continue
            if b.get("kind") not in ("house", "apartments", "yes"):
                continue
            c = b.poly().centroid
            if c.y > -4349.0:                       # only the old village in the south
                continue
            # nearest road of any kind, step away from it into the yard
            best = None
            for rd in roads:
                ln = LineString(rd["pts"])
                p = ln.interpolate(ln.project(Point(c.x, c.y)))
                d = c.distance(p)
                if best is None or d < best[0]:
                    best = (d, p)
            dx, dy = c.x - best[1].x, c.y - best[1].y
            n = math.hypot(dx, dy) or 1.0
            dx, dy = dx / n, dy / n
            rad = math.sqrt(b.poly().area) / 2.0
            lx, ly = c.x + dx * (rad + 2.4), c.y + dy * (rad + 2.4)
            if not (10002 <= lx <= 10198 and -4398 <= ly <= -4202):
                continue
            box = shapely.box(lx - 3.2, ly - 3.2, lx + 3.2, ly + 3.2)
            if any(b2 is not b and shapely.intersects(box, b2.poly()) for b2 in D.buildings if b2["cell"] == cell):
                continue
            _clothesline(m, lx, ly, math.atan2(dy, dx) + math.pi / 2 + r.uniform(-0.2, 0.2), rng(b["id"], "cl"))
            made += 1


def place(cell):
    if cell != "c59_-14":
        return
    g = ground
    # benches stand by the tracks where the village sits down, not at a shelter
    yield "furniture/bench_iron", 10090.0, -4371.0, g(10090.0, -4371.0) + 0.08, 270.0, 1.0
    yield "furniture/bench", 10170.0, -4349.0, g(10170.0, -4349.0) + 0.08, 80.0, 1.0
    yield "furniture/bin_steel", 10083.0, -4357.5, g(10083.0, -4357.5) + 0.08, 200.0, 1.0
    yield "furniture/trashbag", 10083.6, -4358.3, g(10083.6, -4358.3) + 0.06, 140.0, 1.0