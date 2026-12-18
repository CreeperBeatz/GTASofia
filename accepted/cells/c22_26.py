"""Cell c22_26: the kiosk and ticket row along the north-east side of bul.
Княгиня Мария Луиза, between the Central Bus station and the Сердика metro
entrances.  The three mapped ticket / coffee vending machines stand as small
steel boxes; worn paving ribbons link the bus-stop approach and the row front
to the metro entrances; a couple of benches, bins and a bike rack on the
paved strips."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.145        # worn ribbon just above the 0.13 pavement

# worn paths: polyline, width, material, tint
PATHS = [
    # along the row front, north side (ticket offices <-> coffee machine)
    ([(2694, 3767), (2703, 3772), (2710, 3777)], 1.8, "paving_slab", "#c6c2b8"),
    # bus stop approach at the west end
    ([(2636, 3739), (2645, 3743), (2653, 3746)], 1.8, "paving_slab", "#c9c5bb"),
    # from the Сердика metro entrance towards the row
    ([(2757, 3679), (2748, 3684), (2740, 3690)], 1.8, "paving_slab", "#c4c0b6"),
]

PATCH_DARK = ("#b2aea4", "#a8a49a")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")

# vending machines: x, y, body colour, kind ("ticket" | "coffee")
# the two mapped ticket machines at (2720.5, 3650.5) / (2718.5, 3646.4) sit
# inside the bus-lane buffer -> stood a little east on the free yard
VENDING = [
    (2723.0, 3650.6, "#46525a", "ticket"),
    (2724.6, 3650.6, "#46525a", "ticket"),
    (2701.6, 3779.2, "#6a6e70", "coffee"),
]

VM_W, VM_D, VM_H = 0.85, 0.75, 1.90      # body width (x), depth (y), height


def _ribbon(m, pts, w, mat, tint, step, r, patches):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, PAVE_Z, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.0)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, PAVE_Z + 0.02, 2, r.choice(PATCH_DARK + PATCH_LIGHT))


def _vending(m, x, y, z, body, kind, r):
    """A small steel vending box, front (glass + sign) facing -y."""
    m.box("metal_dark", (x, y, z + VM_H / 2), (VM_W, VM_D, VM_H), color=body)
    fy = y - VM_D / 2 - 0.02                            # 2 cm in front of the body
    if kind == "ticket":
        # glass window, ticket slot, sign band on top
        m.quad("glass_shop", (x - 0.28, fy, z + 0.85), (x + 0.28, fy, z + 0.85),
               (x + 0.28, fy, z + 1.55), (x - 0.28, fy, z + 1.55), color="#39424a")
        m.quad("flat", (x - 0.30, fy - 0.01, z + 1.62), (x + 0.30, fy - 0.01, z + 1.62),
               (x + 0.30, fy - 0.01, z + 1.82), (x - 0.30, fy - 0.01, z + 1.82), color="#e8e6df")
        m.quad("flat", (x - 0.30, fy - 0.02, z + 1.66), (x + 0.30, fy - 0.02, z + 1.66),
               (x + 0.30, fy - 0.02, z + 1.74), (x - 0.30, fy - 0.02, z + 1.74), color="#b53233")
    else:
        m.quad("glass_shop", (x - 0.24, fy, z + 0.95), (x + 0.24, fy, z + 0.95),
               (x + 0.24, fy, z + 1.50), (x - 0.24, fy, z + 1.50), color="#4a4438")
        m.quad("flat", (x - 0.26, fy - 0.01, z + 1.60), (x + 0.26, fy - 0.01, z + 1.60),
               (x + 0.26, fy - 0.01, z + 1.80), (x - 0.26, fy - 0.01, z + 1.80), color="#e8e6df")
        m.quad("flat", (x - 0.26, fy - 0.02, z + 1.64), (x + 0.26, fy - 0.02, z + 1.64),
               (x + 0.26, fy - 0.02, z + 1.72), (x - 0.26, fy - 0.02, z + 1.72), color="#6b4a30")
    hw = VM_W / 2 - 0.06
    m.quad("metal_dark", (x - hw, fy, z + 0.10), (x + hw, fy, z + 0.10),
           (x + hw, fy, z + 0.34), (x - hw, fy, z + 0.34), color="#33383c")


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "row")
    step = 4 if lod == 0 else 16
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, step, r, lod == 0)
    if lod == 0:
        for x, y, body, kind in VENDING:
            _vending(m, x, y, ground(x, y), body, kind, r)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, dz, rot in (
        # waiting spots on the paved strip between the row and the boulevard
        ("furniture/bench_iron", 2737.0, 3692.0, 0.13, 250),
        ("furniture/bench_iron", 2759.0, 3671.0, 0.13, 200),   # by the Сердика entrance
        # bins: row front and bus-station end
        ("furniture/bin_steel", 2700.0, 3772.0, 0.13, 0),
        ("furniture/bin_steel", 2620.0, 3762.0, 0.13, 0),
        # bike rack by the Централна гара bus stop
        ("furniture/bike_rack", 2643.0, 3742.0, 0.13, 0),
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()
