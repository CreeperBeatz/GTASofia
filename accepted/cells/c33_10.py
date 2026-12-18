"""Cell c33_10 (Гаврил Генов / Цариградско шосе): бл. 49's long service facade
with a concrete paving strip in front of it and a walk-on connector from the
plaza across the trunk link; the corner shop just over the cell edge gets its
apron stub here; two ad frames (no billboard prop exists, so they are built
here).  Nothing tall goes near a carriageway or into a building."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_DZ = 0.13        # concrete / paving, same as a pavement

# paving along the block's service facade; the strip is cut at the cell edge,
# the neighbour cell continues it
STRIP = [(4969.7, 582.5), (4985.0, 568.0), (5000.0, 554.7)]
CONNECTOR = [(4948.0, 561.0), (4958.0, 571.0), (4969.7, 582.5)]   # raised table over the trunk link
# shop aprons (same centre lines as in c33_11, the half that falls in this cell)
SHOP_APONS = (
    ([(4985.9, 609.6), (4975.7, 598.7)], 3.2),
    ([(4981.5, 592.6), (4991.7, 603.3)], 3.0),
)

CONC = "#a9a59d"
CONC_STAIN = ("#8f8b83", "#b6b2aa", "#9c988f")

# billboards: mapped points, verified outside every traffic lane and building
BILLBOARDS = [
    (4906.0, 580.3, 45.9, 6.0),     # by the block's west end, faces the street
    (4956.5, 531.2, 49.0, 5.2),     # open grass by the flyover tunnel, faces Цариградско
]
POSTER = ("#c8c2b4", "#b9c0c2", "#cfc6ae", "#aebfb0", "#b03a2e", "#2e5f8a", "#d0a02c")

CELL_BOX = shapely.box(4800, 400, 5000, 600)


# ---------------------------------------------------------------- helpers
def _ribbon(m, pts, w, mat, tint, dz, step, r, clip=None):
    """A paved strip: the ribbon itself, then a few darker / lighter pours."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    if clip is not None:
        g = g.intersection(clip)
        if g.is_empty:
            return
    m.drape(mat, g, dz, step, tint)
    for _ in range(max(2, int(line.length / 12))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(CONC_STAIN))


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
    B = (x + fx * f - tx * hw, y - fy * f - ty * hw)
    C = (x - fx * f - tx * hw, y - fy * f - ty * hw)
    D = (x - fx * f + tx * hw, y + fy * f + ty * hw)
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


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "streets")
    step = 4 if lod == 0 else 16
    fine = lod == 0

    # -- paving along the block's service facade (cut at the cell edge)
    _ribbon(m, STRIP, 3.0, "paving_slab", "#c8c4ba", PAVE_DZ, step, r, clip=CELL_BOX)

    # -- walk-on connector from the plaza to the strip: dz 0.13 over the trunk
    #    link is a raised table, cars drive over it
    _ribbon(m, CONNECTOR, 2.2, "paving_slab", "#c5c1b7", PAVE_DZ, step, r, clip=CELL_BOX)

    # -- apron stubs of the corner shop, the rest is in c33_11
    for (pts, w) in SHOP_APONS:
        _ribbon(m, pts, w, "paving_slab", "#c8c4ba", PAVE_DZ, step, r, clip=CELL_BOX)

    # -- billboards
    for (x, y, rot, w) in BILLBOARDS:
        _billboard(m, x, y, rot, w, rng(x, y, "billboard"), lod)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, z_add, rot in (
        # benches on the existing paved walk north of the block
        ("furniture/bench_iron", 4917.5, 556.0, PAVE_DZ, 350),
        ("furniture/bench_iron", 4922.0, 561.5, PAVE_DZ, 315),
        ("furniture/bench_iron", 4927.0, 553.0, PAVE_DZ, 120),
        # bin by the bus shelter (the shelter auto-places, its bin does not)
        ("furniture/bin_steel", 4937.0, 543.0, PAVE_DZ, 0),
        # bench and bin on the new strip in front of the block
        ("furniture/bench_iron", 4975.0, 577.0, PAVE_DZ, 227),
        ("furniture/bin_steel", 4972.0, 580.0, PAVE_DZ, 15),
    ):
        yield n, x, y, ground(x, y) + z_add, rot + r.uniform(-6, 6), 0.96 + 0.08 * r.random()