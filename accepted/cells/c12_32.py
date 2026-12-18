"""Cell c12_32 (the rail yard block south of Надежда 1): the concrete aprons east of
the old hall m2061424833 (two verified pieces - the huge neighbour m2062224795 in
c12_31 blocks the rest), the containers and bin by the hall, the bollards along the
apron edge, and a clothes line in the yard of the house on the north border."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

CONC_Z = 0.13        # concrete apron
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
STAIN = ("#8f8b83", "#a09c94", "#7d7a72")

# --- hall aprons: strip along the east wall + pad at its north-east corner,
# --- both verified free of the neighbouring industrial footprint
APRONS = [
    shapely.box(618.3, 4827.2, 620.0, 4835.5),
    shapely.box(618.4, 4835.9, 621.6, 4840.3),
]

# --- clothes line in the yard of house w362482474 (yard/yard verified)
LINE = ((757.0, 4992.0), (762.5, 4993.5))


def _clothesline(m, p0, p1, r):
    z0 = float(ground(*p0))
    for (x, y) in (p0, p1):
        m.tube("wood", [(x, y, float(ground(x, y))), (x, y, float(ground(x, y)) + 1.75)], 0.045, 5, "#6b4a33")
    za = z0 + 1.68
    pts = [(p0[0], p0[1], za), ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, za - 0.12), (p1[0], p1[1], za)]
    m.tube("metal_dark", pts, 0.012, 4, "#3a3a3c")
    ax, ay = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(ax, ay); ux, uy = ax / L, ay / L
    for i in range(3 + (r.random() < 0.5)):
        t = 0.15 + 0.7 * (i + r.uniform(-0.08, 0.08)) / 3
        cx, cy = p0[0] + ax * t, p0[1] + ay * t
        sag = 0.12 * math.sin(math.pi * t)
        w = r.uniform(0.55, 0.95); h = r.uniform(0.7, 1.05)
        col = r.choice(FABRIC)
        m.quad("fabric", (cx - uy * w / 2, cy + ux * w / 2, za - sag - 0.02),
               (cx + uy * w / 2, cy - ux * w / 2, za - sag - 0.02),
               (cx + uy * w / 2, cy - ux * w / 2, za - sag - h),
               (cx - uy * w / 2, cy + ux * w / 2, za - sag - h), color=col)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "c12_32")
    step = 4 if lod == 0 else 12
    if lod == 0:
        for g in APRONS:
            m.drape("concrete", g, CONC_Z, 4, "#a9a59d")
            x0, y0, x1, y1 = g.bounds
            for _ in range(2):                          # oil stains and patched pours
                cx = r.uniform(x0 + 0.2, x1 - 0.2); cy = r.uniform(y0 + 0.2, y1 - 0.2)
                s = r.uniform(0.2, 0.5)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        CONC_Z + 0.02, 2, r.choice(STAIN))
        _clothesline(m, *LINE, r)


def place(cell):
    from ks import roads as R
    r = rng(cell, "place")
    def z(x, y, base): return float(ground(x, y)) + base
    for n, x, y, rot, base in (
        # bollards along the aprron edge so trucks cannot drive onto the walk
        ("furniture/bollard_stone", 620.0, 4829.5, 0, 0.13),
        ("furniture/bollard_stone", 620.4, 4833.5, 0, 0.13),
        ("furniture/bollard_stone", 620.8, 4837.5, 0, 0.13),
        # bin and the waste containers by the hall corner
        ("furniture/bin_steel", 619.5, 4825.0, 0, 0.13),
        ("furniture/container", 620.3, 4842.8, 90, 0.13),
        ("furniture/container_green", 620.3, 4841.2, 90, 0.13),
    ):
        if R.in_lane(x, y, 0.3):
            q = R.push_out(x, y, 0.6)
            if q is None:
                continue
            x, y = q
        yield n, x, y, z(x, y, base), rot + r.uniform(-5, 5), 0.95 + 0.1 * r.random()