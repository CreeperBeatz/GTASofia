"""Cell c33_11 (ж.к. Яворов, north end): the mapped playground point gets its
sandy bed, kerb and worn patches; the memorial in the wood gets a paved clearing
with two benches; concrete pads under the recycling bells and the shelter hut;
paved aprons in front of the corner shop "Джим"; three billboards by the roads
(no billboard prop exists, so they are built here); one clothes line in the
бл.5 / бл.6 court.  Nothing tall goes near a carriageway or into a building."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

SAND_DZ = 0.10        # sand bed on top of the 0.06 grass, 4 cm clear of it
PAVE_DZ = 0.13        # concrete / paving, same as a pavement
KERB_H = 0.14

PLAY_C = (4877.5, 783.5)          # mapped playground point (4879.4, 785.6), pulled
PLAY_RX, PLAY_RY = 8.8, 7.4       # clear of the residential lane at the NE rim
MEMORIAL = (4993.6, 744.1)        # mapped memorial point (statue auto-places)
PLAZA_R = 5.6

SAND_TINTS = ("#e4e7e6", "#dae0df", "#d1d8d7")
SAND_WORN = ("#cfd4d1", "#c6ccc9", "#d8dcda")
PAV = ("#c8c4ba", "#c2beb4", "#ccc8be")
PAV_WORN = ("#b2aea4", "#a8a49a")
CONC = "#a9a59d"
CONC_STAIN = ("#8f8b83", "#b6b2aa")

# billboards: mapped points, face rotated towards the nearest road (verified
# outside every traffic lane, panel corners included)
BILLBOARDS = [
    (4824.3, 706.0, 62.7, 6.0),    # by the Михай Еминеску link
    (4800.8, 675.8, 46.0, 6.0),    # Цариградско шосе, pulled 0.7 m inside the cell
    (4937.2, 611.6, 227.7, 6.0),   # by the trunk link south of the tower
]
POSTER = ("#c8c2b4", "#b9c0c2", "#cfc6ae", "#aebfb0", "#b03a2e", "#2e5f8a", "#d0a02c")

CLOTHLINE = ((4848.0, 738.0), (4852.0, 741.5))   # бл.5 court, clear of the gravel lane
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")

CELL_BOX = shapely.box(4800, 600, 5000, 800)     # the shop aprons straddle the south
                                                 # edge; c32/c33_10 draws the rest


# ---------------------------------------------------------------- helpers
def _ellipse(cx, cy, rx, ry, n=26, rot=0.0):
    ca, sa = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return shapely.Polygon(pts)


def _rbox(cx, cy, w, h, rot):
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    return shapely.Polygon([(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
                            for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))])


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches=()):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1).intersection(CELL_BOX)
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 14))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patches))


def _blob(m, mat, cx, cy, rad, dz, step, r, tint, wob=0.6, sq=0.8):
    a0 = r.uniform(0, 2 * math.pi)
    pts = []
    for i in range(11):
        a = a0 + 2 * math.pi * i / 11
        rad_i = rad * (1 + wob * (r.random() * 2 - 1))
        pts.append((cx + rad_i * math.cos(a), cy + rad_i * math.sin(a) * sq))
    m.drape(mat, shapely.Polygon(pts), dz, step, tint)


def _billboard(m, x, y, rot, w, r, lod):
    """Steel-post billboard: two posts, framed panel, one poster sheet.  The
    poster is a sign, so a saturated colour is allowed here and nowhere else."""
    gz = ground(x, y)
    a = math.radians(rot)
    fx, fy = math.cos(a), math.sin(a)      # face normal, towards the road
    tx, ty = -fy, fx                       # along the panel
    hw = w / 2
    zb, ph = gz + 2.5, 2.3
    col = r.choice(POSTER)
    for s in (-0.30, 0.30):
        px, py = x - fx * 0.30 + tx * s * w, y - fy * 0.30 + ty * s * w
        m.tube("metal_dark", [(px, py, gz - 0.05), (px, py, gz + 2.62)], 0.10, 6, "#4e5358")
    if lod:                                # far: one flat box, right colours
        # box rot turns its x-axis to (cos, sin); the panel runs along (-sin, cos)
        m.box("flat", (x, y, zb + ph / 2), (w, 0.24, ph), rot + 90, col, bottom=False)
        return
    f = 0.10
    A = (x + fx * f + tx * hw, y + fy * f + ty * hw)
    B = (x + fx * f - tx * hw, y + fy * f - ty * hw)
    C = (x - fx * f - tx * hw, y - fy * f - ty * hw)
    D = (x - fx * f + tx * hw, y - fy * f + ty * hw)
    for (P, Q) in ((A, B), (C, D)):        # front and back sheet, both windings
        for (p, q) in ((P, Q), (Q, P)):
            m.quad("flat", (p[0], p[1], zb), (q[0], q[1], zb), (q[0], q[1], zb + ph), (p[0], p[1], zb + ph), col)
    for (P, Q) in ((A, B), (B, C), (C, D), (D, A)):   # top and bottom edges
        m.quad("metal_dark", (P[0], P[1], zb + ph), (Q[0], Q[1], zb + ph), (Q[0], Q[1], zb + ph + 0.08), (P[0], P[1], zb + ph + 0.08), "#4e5358")
        m.quad("metal_dark", (P[0], P[1], zb), (Q[0], Q[1], zb), (Q[0], Q[1], zb - 0.08), (P[0], P[1], zb - 0.08), "#4e5358")
    # a lighter pasted sheet on top of the poster, 2 cm out, no flicker;
    # both windings, pasted a little off-centre like a real flyer;
    # seen from both sides of the frame
    s = 0.78
    o = 0.10 * hw
    cA = (x + fx * (f + 0.02) + tx * (hw * s + o), y + fy * (f + 0.02) + ty * (hw * s + o))
    cB = (x + fx * (f + 0.02) - tx * (hw * s - o), y + fy * (f + 0.02) - ty * (hw * s - o))
    z0, z1 = zb + ph * 0.12, zb + ph * 0.88
    for (p, q) in ((cA, cB), (cB, cA)):
        m.quad("flat", (p[0], p[1], z0), (q[0], q[1], z0), (q[0], q[1], z1), (p[0], p[1], z1),
               "#e8e4d8" if r.random() < 0.5 else "#dcd8cc")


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
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)))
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


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "streets")
    step = 4 if lod == 0 else 16
    fine = lod == 0

    # -- playground: sandy bed, kerb all round, worn patches
    pad = _ellipse(*PLAY_C, PLAY_RX, PLAY_RY)
    m.drape("sand", pad, SAND_DZ, step, r.choice(SAND_TINTS))
    if fine:
        m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, KERB_H), (-.06, KERB_H)],
                list(pad.exterior.coords), closed=True, z=lambda xs, ys: ground(xs, ys) + SAND_DZ, caps=False)
        for k in range(3):
            a = r.uniform(0, 2 * math.pi)
            _blob(m, "sand", PLAY_C[0] + math.cos(a) * 3.5, PLAY_C[1] + math.sin(a) * 3.0,
                  r.uniform(2.6, 4.2), SAND_DZ + 0.02, 6, r, SAND_WORN[k % 3])

    # -- memorial clearing in the wood: paved circle + worn pours
    plaza = _ellipse(*MEMORIAL, PLAZA_R, PLAZA_R - 0.4, rot=0.4)
    m.drape("paving_slab", plaza, PAVE_DZ, step, r.choice(PAV))
    if fine:
        for _ in range(3):
            a = r.uniform(0, 2 * math.pi)
            _blob(m, "paving_slab", MEMORIAL[0] + math.cos(a) * 2.6, MEMORIAL[1] + math.sin(a) * 2.4,
                  r.uniform(1.2, 2.2), PAVE_DZ + 0.02, 6, r, r.choice(PAV_WORN), sq=0.9)

    # -- concrete pad under the recycling bells
    m.drape("concrete", shapely.box(4982.0, 628.0, 4988.6, 632.4), PAVE_DZ, step, CONC)
    if fine:
        for _ in range(2):
            _blob(m, "concrete", r.uniform(4983.0, 4987.6), r.uniform(629.0, 631.4),
                  r.uniform(0.4, 0.9), PAVE_DZ + 0.02, 3, r, r.choice(CONC_STAIN), sq=0.7)

    # -- apron at the shelter hut (south-west side, towards the trunk link)
    m.drape("concrete", _rbox(4919.6, 625.1, 7.4, 3.4, -45), PAVE_DZ, step, "#aca89f")

    # -- aprons in front of the corner shop "Джим" (pavilion at Цариградско / Даниел Неф)
    _ribbon(m, [(4985.9, 609.6), (4975.7, 598.7)], 3.2, "paving_slab", r.choice(PAV), PAVE_DZ, step, r)
    _ribbon(m, [(4981.5, 592.6), (4991.7, 603.3)], 3.0, "paving_slab", "#c5c1b7", PAVE_DZ, step, r)

    # -- billboards
    for (x, y, rot, w) in BILLBOARDS:
        _billboard(m, x, y, rot, w, rng(x, y, "billboard"), lod)

    # -- clothes line in the бл.5 court
    if fine:
        _clothesline(m, *CLOTHLINE, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    # playground equipment on the sand (the point is not an area, so nothing
    # auto-places here)
    for n, x, y, rot in (
        ("furniture/swing", 4874.5, 785.5, 200),
        ("furniture/slide", 4879.8, 781.8, 30),
        ("furniture/climbing_frame", 4876.5, 780.2, 90),
        ("furniture/seesaw", 4880.5, 785.8, 160),
        ("furniture/spring_rider", 4873.2, 781.5, 250),
    ):
        yield n, x, y, ground(x, y) + SAND_DZ, rot + r.uniform(-8, 8), 1.0
    for n, x, y, z_add, rot in (
        # memorial clearing: benches towards the statue, bin at the edge
        ("furniture/bench", 4990.8, 742.0, PAVE_DZ, 37),
        ("furniture/bench", 4991.5, 746.5, PAVE_DZ, 311),
        ("furniture/bin_steel", 4992.0, 744.0, PAVE_DZ, 0),
        # benches under the trees by бл.5
        ("furniture/bench_iron", 4807.5, 742.5, 0.06, 330),
        ("furniture/bench_iron", 4819.0, 729.5, 0.06, 315),
        # bins: recycling pad, shop apron, bus stop (shelter auto-places, bin does not)
        ("furniture/bin_steel", 4984.3, 631.8, PAVE_DZ, 15),
        ("furniture/bin_steel", 4977.5, 600.5, PAVE_DZ, 0),
        ("furniture/bin_steel", 4909.3, 620.6, 0.06, 0),
    ):
        yield n, x, y, ground(x, y) + z_add, rot + r.uniform(-6, 6), 0.96 + 0.08 * r.random()