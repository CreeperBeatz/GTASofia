"""Cell c34_-21 (Simeonovo North / Симеоново-север): the last village houses on the
dry slope above the Околовръстен път interchange.  Two small lime-washed houses and
a sheet-iron shed stand in a clearing at the edge of the scrub wood.  This file adds
what the generic modules leave empty: the worn dirt courts in front of the doors,
the footpaths between house, shed and wood, two fenced kitchen gardens (gradini)
with vegetable beds, a clothes line, a wood pile and tyres by the shed, and the
fruit trees of the gardens.  Nothing goes into the traffic lanes of the ramps."""
import math
import shapely
from shapely.geometry import LineString, Polygon
from ks import ground, rng

COURT_Z = 0.10        # worn dirt above the wood/grass surface (which sits at 0.06)
PATCH_Z = 0.12        # darker / lighter pours on the court
SOIL_Z = 0.10         # garden soil over the grass
BED_H = 0.14          # height of a vegetable bed above the garden soil
FENCE_H = 1.0         # wire fence of the kitchen gardens
POST_STEP = 2.2

DIRT = "#c9bda6"
DIRT_DARK = ("#b3a68e", "#a89c86", "#bcae96")
DIRT_LIGHT = ("#d6ccb6", "#ded5c0")
WOODCOL = ("#98826a", "#8b765e", "#a18d73")
WIRE = "#6f6a62"
POSTC = "#7d6b55"
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")

# worn paths: polyline, width
PATHS = [
    # house 1 door -> past the corner -> house 2 door
    ([(5127.6, -5653.8), (5130.5, -5651.0), (5133.5, -5648.0), (5136.5, -5645.5), (5139.5, -5643.5), (5141.8, -5642.2)], 1.6),
    # house 2 door -> the yard gate in the palissade
    ([(5142.4, -5641.4), (5145.0, -5642.0), (5147.5, -5643.0), (5149.0, -5643.8)], 1.6),
    # shed door -> west into the scrub wood
    ([(5119.6, -5660.4), (5116.5, -5659.5), (5113.0, -5658.5), (5110.0, -5658.0)], 1.8),
    # shed door -> house 1 door
    ([(5120.5, -5659.0), (5123.0, -5657.0), (5125.8, -5655.0), (5127.4, -5654.2)], 1.4),
]

# dirt courts: centre x, y, radius x, radius y
COURTS = [
    (5129.8, -5652.3, 3.4, 2.6),    # in front of house 1
    (5143.8, -5640.6, 2.6, 3.0),    # in front of house 2
    (5119.8, -5660.6, 2.6, 2.2),    # apron of the shed, by its door
]

# kitchen gardens: (x0, y0, x1, y1), bed direction "x" or "y", gate side + gap
GARDENS = [
    ((5126.2, -5663.8, 5133.8, -5657.8), "x", "n", (5129.0, 5130.4)),   # south of house 1, east of the shed
    ((5136.8, -5636.2, 5144.2, -5630.6), "y", "s", (5139.6, 5140.8)),   # north of house 2
]

CLOTHESLINE = ((5131.5, -5656.2), (5134.6, -5653.2))     # in house 1's court, clear of the path


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, dz, step, r, fine):
    """A worn dirt path: the ribbon, then darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape("gravel", g, dz, step, DIRT)
    if not fine:
        return
    for _ in range(max(2, int(line.length / 10))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.8, 1.9)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.3:
            continue
        m.drape(r.choice(("gravel", "soil")), poly, PATCH_Z, 2, r.choice(DIRT_DARK + DIRT_LIGHT))


def _court(m, cx, cy, rx, ry, dz, step, r, fine):
    """A worn dirt court: an irregular blob of soil around the door."""
    n = 14 if fine else 8
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1.0 + (r.uniform(-0.22, 0.22) if fine else 0.0)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    g = Polygon(pts)
    m.drape("soil", g, dz, step, DIRT)
    if not fine:
        return
    for _ in range(3):                                        # old damp / swept patches
        px = cx + r.uniform(-0.5, 0.5) * rx
        py = cy + r.uniform(-0.5, 0.5) * ry
        s = r.uniform(0.5, 1.2)
        q = [(px + s * dx, py + s * 0.8 * dy) for dx, dy in ((-0.6, -0.5), (0.7, -0.6), (0.6, 0.55), (-0.5, 0.6))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.3:
            continue
        m.drape("soil", poly, PATCH_Z, 2, r.choice(DIRT_DARK))


def _bed(m, x0, y0, x1, y1, r):
    """One raised vegetable bed: soil ridge, green row on top."""
    g = shapely.box(x0, y0, x1, y1)
    m.drape("soil", g, SOIL_Z + BED_H, 2, "#8a7358" if r.random() < 0.7 else "#93805f")
    if r.random() < 0.85:                                     # most beds carry a row
        long = (x1 - x0) > (y1 - y0)
        if long:
            m.drape("grass", shapely.box(x0 + 0.15, y0 + 0.18, x1 - 0.15, y1 - 0.18), SOIL_Z + BED_H + 0.05, 2, "#77855c")
        else:
            m.drape("grass", shapely.box(x0 + 0.18, y0 + 0.15, x1 - 0.18, y1 - 0.15), SOIL_Z + BED_H + 0.05, 2, "#6f7f56")


def _garden(m, box, axis, gate_side, gate, r, fine):
    """A kitchen garden: wire fence on posts with a gate gap, vegetable beds inside."""
    x0, y0, x1, y1 = box
    step = 2.0 if fine else 8.0
    # soil over the whole plot
    m.drape("soil", shapely.box(x0, y0, x1, y1), SOIL_Z, step, "#a08a68")
    # beds
    if axis == "x":
        ys = [y0 + 0.8 + i * 1.55 for i in range(4)]
        for y in ys:
            if r.random() < 0.12:
                continue
            _bed(m, x0 + 0.7, y - 0.35, x1 - 0.7, y + 0.35, r)
    else:
        xs = [x0 + 0.8 + i * 1.55 for i in range(4)]
        for x in xs:
            if r.random() < 0.12:
                continue
            _bed(m, x - 0.35, y0 + 0.7, x + 0.35, y1 - 0.7, r)
    if not fine:
        return
    # fence: posts + 3 strands of wire, gate gap on one side (sides in corner order: s e n w)
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        (ax, ay), (bx, by) = corners[i], corners[(i + 1) % 4]
        side = "senw"[i]
        L = math.hypot(bx - ax, by - ay)
        cuts = [(0.0, L)]
        if side == gate_side:
            cuts = [(0.0, gate[0] - ax if side in "ns" else gate[0] - ay),
                    (gate[1] - ax if side in "ns" else gate[1] - ay, L)]
        for u0, u1 in cuts:
            if u1 - u0 < 0.3:
                continue
            n = max(1, round((u1 - u0) / POST_STEP))
            for k in range(n + 1):
                t = (u0 + (u1 - u0) * k / n) / L
                px, py = ax + (bx - ax) * t, ay + (by - ay) * t
                gz = ground(px, py)
                m.tube("wood", [(px, py, gz - 0.05), (px, py, gz + FENCE_H)], 0.035, 5, POSTC)
            for h in (0.42, 0.70, 0.95):
                pts = []
                n2 = max(2, round((u1 - u0) / 1.6))
                for k in range(n2 + 1):
                    t = (u0 + (u1 - u0) * k / n2) / L
                    px, py = ax + (bx - ax) * t, ay + (by - ay) * t
                    sag = 0.03 * math.sin(math.pi * k / n2)
                    pts.append((px, py, ground(px, py) + h - sag))
                m.tube("metal_dark", pts, 0.009, 4, WIRE)
    # a water butt and an old tyre by the gate
    gx, gy = sum(gate) / 2, (y1 if gate_side == "n" else y0)
    bx = gx + 1.2 if gx + 1.2 < x1 - 0.4 else gx - 1.2
    gz = ground(bx, gy + (0.6 if gate_side == "n" else -0.6))
    m.tube("plastic", [(bx, gy + (0.6 if gate_side == "n" else -0.6), gz),
                       (bx, gy + (0.6 if gate_side == "n" else -0.6), gz + 0.85)], 0.32, 10, "#5d6a70")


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
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def _woodpile(m, cx, cy, r):
    """A stack of cut logs and two old tyres by the shed."""
    gz = ground(cx, cy)
    ang = math.radians(20)
    for row, (dx, dy, z) in enumerate(((0.0, 0.0, 0.14), (0.0, 0.28, 0.14), (0.14, 0.14, 0.40))):
        n = 4 if row < 2 else 3
        for k in range(n):
            u = (k - (n - 1) / 2) * 0.27
            px = cx + dx + u * math.cos(ang)
            py = cy + dy + u * math.sin(ang)
            m.tube("bark", [(px - 0.6 * math.cos(ang), py - 0.6 * math.sin(ang), gz + z),
                            (px + 0.6 * math.cos(ang), py + 0.6 * math.sin(ang), gz + z)],
                   0.13, 7, r.choice(WOODCOL))
    for (tx, ty) in ((cx + 1.6, cy - 0.8), (cx + 2.1, cy - 0.2)):
        tz = ground(tx, ty)
        ring = [(tx + 0.30 * math.cos(a), ty + 0.30 * math.sin(a), tz + 0.09)
                for a in [2 * math.pi * i / 10 for i in range(11)]]
        m.tube("rubber", ring, 0.09, 6, "#3a3d40")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    step = 3 if lod == 0 else 16
    fine = lod == 0
    for pts, w in PATHS:
        _ribbon(m, pts, w, COURT_Z, step, r, fine)
    for cx, cy, rx, ry in COURTS:
        _court(m, cx, cy, rx, ry, COURT_Z, step, r, fine)
    if fine:
        for (box, axis, gate_side, gate) in GARDENS:
            _garden(m, box, axis, gate_side, gate, r, fine)
        _clothesline(m, *CLOTHESLINE, r)
        _woodpile(m, 5112.6, -5656.2, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, sc in (
        ("trees/fruit", 5132.6, -5662.6, 0, 0.9),      # apple in garden 1
        ("trees/fruit", 5143.0, -5631.8, 0, 0.75),     # cherry north of house 2
        ("furniture/bench", 5144.6, -5644.0, -40, 1.0),    # in house 2's court, facing the slope
        ("furniture/bin_steel", 5146.6, -5645.2, 15, 1.0), # by the yard gate
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-5, 5), sc