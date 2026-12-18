"""c46_23 — Vasil Levski East / Han Kardam, the 1960s-90s house district.

Hand-made details for this one cell:
  build()  clotheslines in six verified backyards (two posts, sagging wire, cloth)
  place()  the north-west park gets what the map data does not carry: benches by the
           paved path, bins at its ends, two picnic tables and a small playground in
           the tree-free grass. Nothing stands in a lane, nothing inside a building.

Standalone: no imports from other gen/cells files.
"""
import math
from shapely.geometry import Point
from ks import ground, rng, surfaces

# ---- clotheslines: (x, y, direction deg) — verified inside yards, >= 2.5 m from
#      the nearest house wall, posts inside the cell, no lane anywhere near
LINES = [
    (7439.1, 3003.5, 104.0),
    (7472.1, 3027.5, 103.6),
    (7517.6, 3017.7, 13.5),
    (7541.6, 3023.7, 10.8),
    (7484.6, 3047.7, 176.3),
    (7520.6, 3044.7, 86.3),
]
LINE_L = 7.0            # post to post, metres
POST_W = 0.09           # square section
POST_H = 2.20           # above ground
POST_SINK = 0.15        # into the ground
WIRE_Z = 2.10           # above ground
WIRE_R = 0.012
SAG = 0.12              # droop at mid-span
CLOTH = ["#d9d5cb", "#b9c0c6", "#8fa0ad", "#c9b8a4", "#a7ab9b", "#77808a"]


def _wire_z(t, z1, z2):
    """height of the sagging wire at fraction t of the span"""
    return z1 + (z2 - z1) * t - SAG * (1.0 - (2.0 * t - 1.0) ** 2)


def _clothesline(m, x, y, ang):
    r = rng(x, y, "line")
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    p1 = (x - ux * LINE_L / 2, y - uy * LINE_L / 2)
    p2 = (x + ux * LINE_L / 2, y + uy * LINE_L / 2)
    z1 = float(ground(*p1))
    z2 = float(ground(*p2))
    # posts
    for p, gz in ((p1, z1), (p2, z2)):
        m.box("wood", (p[0], p[1], gz + (POST_H - POST_SINK) / 2), (POST_W, POST_W, POST_H + POST_SINK), rot=0.0,
              color="#7d6748")
    # wire: three points so it sags
    mid = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
    m.tube("metal_dark", [(p1[0], p1[1], z1 + WIRE_Z), (mid[0], mid[1], (z1 + z2) / 2 + WIRE_Z - SAG),
                          (p2[0], p2[1], z2 + WIRE_Z)], WIRE_R, sides=4, caps=False, color="#4c4a46")
    # cloth: 2-4 pieces, never right at the posts
    n = 2 + int(r.random() * 3)
    for k in range(n):
        t = 0.18 + 0.64 * (k + 0.5) / n + r.uniform(-0.03, 0.03)
        w = r.uniform(0.8, 1.3)
        h = r.uniform(0.9, 1.35)
        cx = p1[0] + (p2[0] - p1[0]) * t
        cy = p1[1] + (p2[1] - p1[1]) * t
        zt = _wire_z(t, z1 + WIRE_Z, z2 + WIRE_Z)
        col = CLOTH[int(r.random() * len(CLOTH))]
        m.quad("fabric",
               (cx - ux * w / 2, cy - uy * w / 2, zt),
               (cx + ux * w / 2, cy + uy * w / 2, zt),
               (cx + ux * w / 2, cy + uy * w / 2, zt - h),
               (cx - ux * w / 2, cy - uy * w / 2, zt - h),
               color=col)


def build(cell, m, lod):
    for x, y, ang in LINES:
        _clothesline(m, x, y, ang)


# ---- park furniture: verified spots (grass beside the paved path, >= 8 m from any
#      tree, no lane). rot faces the path. z = ground + 0.06 grass / +0.13 paved.
_PARK = [
    # name,                x,       y,       rot,    scale topic
    ("furniture/bench_iron", 7409.6, 3134.2, 0.4, "seat1"),
    ("furniture/bench_iron", 7410.3, 3145.6, -59.7, "seat2"),
    ("furniture/bench", 7455.0, 3117.0, -91.5, "seat3"),
    ("furniture/bench", 7401.3, 3116.0, 147.2, "seat4"),
    ("furniture/bin_steel", 7404.0, 3118.0, 35.0, "bin1"),
    ("furniture/bin_steel", 7408.0, 3150.0, 210.0, "bin2"),
    ("furniture/bin_stone", 7452.0, 3114.0, 120.0, "bin3"),
    ("furniture/bin_stone", 7456.0, 3170.0, 300.0, "bin4"),
    ("furniture/picnic_table", 7412.0, 3125.0, 142.3, "pic1"),
    ("furniture/picnic_table", 7424.0, 3160.0, -48.2, "pic2"),
    ("furniture/swing", 7444.0, 3140.0, -129.9, "play1"),
    ("furniture/slide", 7448.0, 3144.0, 131.8, "play2"),
    ("furniture/climbing_frame", 7441.0, 3146.0, 131.8, "play3"),
]
_PAVE = ("pavement", "path_paved", "cycleway")


def place(cell):
    sf = surfaces(cell)
    for name, x, y, rot, topic in _PARK:
        r = rng(x, y, topic)
        pt = Point(x, y)
        cls = next((k for k, g in sf.items() if g is not None and g.covers(pt)), None)
        dz = 0.13 if cls in _PAVE else 0.06
        sc = 1.0 if "play" in topic or "pic" in topic else 0.95 + 0.1 * r.random()
        yield name, x, y, float(ground(x, y)) + dz, rot + r.uniform(-4, 4), round(sc, 3)