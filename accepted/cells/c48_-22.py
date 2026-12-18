"""Cell c48_-22 (Младост 4 - юг, ring-road corner): the Kaufland forecourt - a paved
walk along the shop front with the EV charging posts and the pizza vending machine,
the apron of the old garage, the roadside billboard and the lattice mast the map
names.  Parking bays and cars belong to the ground/props modules."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13
APRON_Z = 0.13

# ribbons: polyline, width, material, base tint
PATHS = [
    # walk along the Kaufland south shop front, between shop and the parking
    ([(7802.0, -5937.8), (7818.0, -5938.6), (7832.0, -5939.3), (7838.0, -5939.6)], 1.8, "paving_slab", "#c4c0b6"),
]

APRONS = [
    ((7830.0, -5806.4), (7841.0, -5804.6)),   # m2783514199 garage, south side
]

PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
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


def _ev_post(m, x, y, rot, r):
    """A 1.2 m EV charging post: dark grey box, pale face, short cable stub."""
    gz = ground(x, y)
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    w, d, h = 0.38, 0.28, 1.25

    def P(u, v):   # u along the face, v depth; the pale face looks along -v
        return (x + u * ca - v * sa, y + u * sa + v * ca, gz)
    a, b = P(-w / 2, -d / 2), P(w / 2, -d / 2)
    c, dd = P(w / 2, d / 2), P(-w / 2, d / 2)
    m.prism("metal_dark", [a[:2], b[:2], c[:2], dd[:2]], gz, gz + h, color="#4a4e52")
    f0, f1 = P(-w / 2 + 0.04, -d / 2 - 0.012), P(w / 2 - 0.04, -d / 2 - 0.012)
    m.quad("pvc", (f0[0], f0[1], gz + 0.55), (f1[0], f1[1], gz + 0.55),
           (f1[0], f1[1], gz + h - 0.08), (f0[0], f0[1], gz + h - 0.08), "#c9ccc9")
    # cable hanging on the side
    s0 = P(w / 2 + 0.02, 0.0)
    m.tube("rubber", [(s0[0], s0[1], gz + 1.0), (s0[0] + 0.06 * sa, s0[1] - 0.06 * ca, gz + 0.55),
                      (s0[0], s0[1], gz + 0.35)], 0.02, 5, "#2e3134")


def _vending(m, x, y, rot, r):
    """Pizza vending machine: grey-green box, dark glass front, small light band."""
    gz = ground(x, y)
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    w, d, h = 0.95, 0.85, 1.95

    def P(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca, gz)
    ring = [P(-w / 2, -d / 2)[:2], P(w / 2, -d / 2)[:2], P(w / 2, d / 2)[:2], P(-w / 2, d / 2)[:2]]
    m.prism("metal", ring, gz, gz + h, color="#77817b")
    g0, g1 = P(-w / 2 + 0.08, -d / 2 - 0.012), P(w / 2 - 0.30, -d / 2 - 0.012)
    m.quad("glass", (g0[0], g0[1], gz + 0.35), (g1[0], g1[1], gz + 0.35),
           (g1[0], g1[1], gz + 1.65), (g0[0], g0[1], gz + 1.65), "#3c4448")
    k0, k1 = P(w / 2 - 0.26, -d / 2 - 0.012), P(w / 2 - 0.06, -d / 2 - 0.012)
    m.quad("pvc", (k0[0], k0[1], gz + 0.9), (k1[0], k1[1], gz + 0.9),
           (k1[0], k1[1], gz + 1.5), (k0[0], k0[1], gz + 1.5), "#b9bcb8")


def _billboard(m, x, y, r):
    """Roadside billboard: two posts, 6 x 3 m blank faded panel facing the road."""
    gz = ground(x, y)
    # road runs NNW here (Проф. Александър Танев); panel looks west at it
    nx, ny = -0.954, 0.298              # panel normal (towards the road)
    ax, ay = 0.298, 0.954               # along the panel
    W, H, Z0, Z1 = 6.0, 3.0, 2.6, 5.6
    for s in (-1, 1):
        px, py = x + ax * s * (W / 2 - 0.5), y + ay * s * (W / 2 - 0.5)
        m.tube("metal", [(px, py, gz - 0.05), (px, py, gz + Z1 - 0.4)], 0.14, 8, "#8f9494")
    for (zz, mat, col) in ((Z0, "metal", "#9a9c98"), (Z1, "metal", "#9a9c98")):
        m.tube("metal", [(x - ax * W / 2, y - ay * W / 2, gz + zz), (x + ax * W / 2, y + ay * W / 2, gz + zz)], 0.07, 6, col)
    a0 = (x - ax * W / 2, y - ay * W / 2)
    a1 = (x + ax * W / 2, y + ay * W / 2)
    for off in (0.03, -0.03):
        ox, oy = nx * off, ny * off
        m.quad("plaster",
               (a0[0] + ox, a0[1] + oy, gz + Z0), (a1[0] + ox, a1[1] + oy, gz + Z0),
               (a1[0] + ox, a1[1] + oy, gz + Z1), (a0[0] + ox, a0[1] + oy, gz + Z1),
               "#cfc9ba" if off > 0 else "#b5afa2")
    m.quad("plaster", (a0[0], a0[1], gz + Z0 + 0.25), (a1[0], a1[1], gz + Z0 + 0.25),
           (a1[0], a1[1], gz + Z1 - 0.25), (a0[0], a0[1], gz + Z1 - 0.25), "#d8d2c4")


def _mast(m, x, y, r):
    """The lattice mast the map names at this spot: 3 legs, braces, red lamp."""
    gz = ground(x, y)
    H, RB = 13.0, 1.1
    for i in range(3):
        a = math.radians(90 + i * 120)
        bx, by = x + RB * math.cos(a), y + RB * math.sin(a)
        m.tube("metal_dark", [(bx, by, gz - 0.05), (x, y, gz + H)], 0.06, 5, "#6d7276")
    for k in range(1, 7):
        z = gz + H * k / 7.0
        s = RB * (1 - k / 7.0)
        ring = [(x + s * math.cos(math.radians(90 + i * 120)), y + s * math.sin(math.radians(90 + i * 120))) for i in range(3)]
        for i in range(3):
            p, q = ring[i], ring[(i + 1) % 3]
            m.tube("metal_dark", [(p[0], p[1], z), (q[0], q[1], z)], 0.03, 4, "#6d7276")
    m.revolve("light_red", [(0.0, 0.0), (0.09, 0.05), (0.12, 0.18), (0.09, 0.31), (0.0, 0.36)],
              (x, y, gz + H + 0.05), 8, "#c0392b")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    if fine:
        for (x0, y0), (x1, y1) in APRONS:
            g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
            m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
            for _ in range(2):
                cx = r.uniform(min(x0, x1) + 0.4, max(x0, x1) - 0.4)
                cy = r.uniform(min(y0, y1) + 0.4, max(y0, y1) - 0.4)
                s = r.uniform(0.3, 0.8)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        # EV charging posts and the pizza vending machine, by the shop corner
        _ev_post(m, 7839.6, -5939.9, 5, r)
        _ev_post(m, 7842.0, -5940.2, 8, r)
        _vending(m, 7840.6, -5941.4, 3, r)
        _billboard(m, 7967.0, -5990.0, r)
        _mast(m, 7828.0, -5963.0, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 7925.1, -5806.2, 222),   # stop corner, on the pavement by the bin
        ("furniture/bin_steel", 7834.0, -5940.4, 15),     # shop front strip, by the EV posts
        ("furniture/bike_rack", 7930.5, -5871.5, 90),     # blk.481 door
        ("furniture/bollard", 7836.5, -5940.8, 0),        # shop front walk, by the EV posts
        ("furniture/bollard", 7803.2, -5939.0, 0),        # shop front walk head
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()