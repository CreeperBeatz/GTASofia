"""Cell c53_-21 (Gorublyane south-west, the shop corner): the two-storey retail
with its bakery and barbers already wears shopfronts on the loop road; the cell
adds what stands in front of them - a paved apron with two parked cars, a bench,
litter bins and concrete planters - plus the concrete aprons and backed-in cars
of the long garage row (m2888114242) and the narrow row (m2882214263), worn
footpaths out to the sheds on the east trefoil, and two lamp posts on the loop."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13
UNPAVE_Z = 0.02

# the loop road past the shops and the garage row (kept clear of the aprons)
LOOP = [(8835.5, -5691.2), (8850.7, -5695.1), (8861.5, -5705.0), (8862.2, -5717.2),
        (8858.7, -5730.6), (8852.1, -5737.4), (8829.9, -5748.6), (8794.9, -5760.9)]

# retail frontage: shopfront wall A->B and D->A, apron strips 5 m deep
SHOP_A, SHOP_B, SHOP_D = (8850.7, -5705.1), (8831.8, -5697.3), (8838.7, -5734.0)
NAB = (0.38, 0.93)          # outward normal of the AB frontage (toward the road)
NDA = (0.92, -0.38)         # outward normal of the DA frontage

# concrete aprons at the garage doors
GARAGE_APRON = [(8865.5, -5746.2), (8861.6, -5754.9), (8857.0, -5752.9), (8860.9, -5744.2)]
ROW_APRON = (8810.6, -5739.6, 8814.9, -5733.6)          # m2882214263, door at the west end

# worn footpaths out to the sheds and down to the garage row
PATH_SHEDS = [(8903.0, -5756.0), (8910.0, -5753.5), (8917.0, -5752.8), (8920.2, -5752.9)]
PATH_SHED2 = [(8905.0, -5745.0), (8912.0, -5742.5), (8919.3, -5741.0)]
PATH_GAR = [(8852.0, -5730.0), (8860.0, -5737.0), (8868.0, -5742.0), (8876.0, -5745.5)]

# street furniture hugging the shopfront (offset ~2.2 m out of the wall)
PLANTERS = [(8842.2, -5698.9, 157)]
OIL = ("#8f8b83", "#b6b2aa", "#848078")
DIRT = ("#b0a48e", "#a89c86", "#cfc4ac")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 14))):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _strip(m, p, q, n, depth, road, r, fine):
    """A paved strip in front of a shopfront wall p->q, `depth` m along normal n."""
    ring = [p, q, (q[0] + n[0] * depth, q[1] + n[1] * depth), (p[0] + n[0] * depth, p[1] + n[1] * depth)]
    g = shapely.Polygon(ring).difference(road)
    m.drape("paving_slab", g, PAVE_Z, 4, "#c2beb4")
    if not fine:
        return
    for _ in range(3):
        t = r.uniform(0.15, 0.85)
        cx = p[0] + (q[0] - p[0]) * t + n[0] * r.uniform(1.0, depth - 1.0)
        cy = p[1] + (q[1] - p[1]) * t + n[1] * r.uniform(1.0, depth - 1.0)
        s = r.uniform(0.8, 1.8)
        poly = shapely.box(cx - s, cy - s * 0.6, cx + s, cy + s * 0.6).intersection(g)
        if not poly.is_empty and poly.area > 0.4:
            m.drape("paving_slab", poly, PAVE_Z + 0.02, 2, r.choice(("#b2aea4", "#d0ccc2")))


def _slab(m, ring, r, fine, col="#a9a59d"):
    g = shapely.Polygon(ring)
    m.drape("concrete", g, PAVE_Z, 8, col)
    if not fine:
        return
    xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
    for _ in range(2):
        cx = r.uniform(min(xs) + 0.4, max(xs) - 0.4)
        cy = r.uniform(min(ys) + 0.4, max(ys) - 0.4)
        s = r.uniform(0.3, 0.9)
        poly = shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7).intersection(g)
        if not poly.is_empty and poly.area > 0.3:
            m.drape("concrete", poly, PAVE_Z + 0.02, 2, r.choice(OIL))


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "shops")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    road = LineString(LOOP).buffer(2.2, cap_style=2)
    _strip(m, SHOP_B, SHOP_A, NAB, 5.0, road, r, fine)     # north frontage
    _strip(m, SHOP_D, SHOP_A, NDA, 5.0, road, r, fine)     # east frontage
    _slab(m, GARAGE_APRON, r, fine)                        # long garage row
    x0, y0, x1, y1 = ROW_APRON
    _slab(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], r, fine)
    _ribbon(m, PATH_SHEDS, 1.8, "gravel", "#c3b9a3", UNPAVE_Z, step, r, fine, DIRT)
    _ribbon(m, PATH_SHED2, 1.5, "gravel", "#c6bca6", UNPAVE_Z, step, r, fine, DIRT)
    _ribbon(m, PATH_GAR, 1.8, "gravel", "#c2b8a2", UNPAVE_Z, step, r, fine, DIRT)
    if fine:
        for px, py, rot in PLANTERS:                       # precast planter, soil heaped on top
            gzp = ground(px, py)
            m.box("concrete", (px, py, gzp + 0.2), (1.15, 0.55, 0.44), rot, "#b0aca1")
            g = shapely.affinity.rotate(shapely.box(-0.46, -0.17, 0.46, 0.17), rot, origin=(0, 0))
            m.drape("soil", shapely.affinity.translate(g, xoff=px, yoff=py), gzp + 0.47, 2, "#6f5d4a")


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        # two cars parallel to the shopfronts, clear of the carriageway
        ("vehicles/compact", 8839.9, -5695.7, 157),
        ("vehicles/hatch", 8844.6, -5698.7, 157),
        # backed into the long garage row
        ("vehicles/logan", 8861.9, -5747.3, 337),
        ("vehicles/punto", 8860.9, -5749.4, 337),
        ("vehicles/wagon", 8860.0, -5751.6, 337),
        # the narrow row to the west
        ("vehicles/saloon", 8812.6, -5734.8, 348),
        ("vehicles/suzuki", 8812.2, -5738.0, 348),
        # house and sheds down the line
        ("vehicles/tucson", 8893.5, -5731.0, 120),
        ("vehicles/minivan", 8917.5, -5752.5, 75),
        # shopfront furniture and lights
        ("furniture/bench_iron", 8838.5, -5697.3, 157),
        ("furniture/bin_steel", 8846.0, -5700.4, 0),
        ("furniture/bin_steel", 8833.5, -5695.5, 0),
        ("furniture/bin_steel", 8859.3, -5745.1, 0),
        ("furniture/container_green", 8916.5, -5743.5, 30),
        ("lights/lamp_steel", 8852.5, -5693.0, 200),
        ("lights/lamp_steel", 8864.0, -5727.0, 250),
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-5, 5), 0.97 + 0.06 * r.random()