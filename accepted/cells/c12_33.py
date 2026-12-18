"""Cell c12_33 (Надежда 1, north of bul. Хан Кубрат): the park by бл.134/135 with its
memorial to Никола Котков, the playground, worn spur paths through the grass, benches
under the old trees, clothes lines in the back yards of the old houses along Kalendera
and the concrete aprons in front of the garage row at the east end.  Nothing tall goes
near a carriageway or into a building footprint."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng

PAVE_Z = 0.16        # path surface above terrain (mapped paths are 0.13 - stay 3 cm clear)
GRAVEL_Z = 0.08      # worn dirt shortcut, just above the grass (0.06)
CONC_Z = 0.13        # concrete apron

# --- park: paved spur from the main path to the memorial, and to the playground
MEM = (637.6, 5137.1)                      # D.points memorial "Никола Котков"
SPURS = [
    ([MEM, (641.0, 5141.0), (645.0, 5145.0), (647.0, 5148.0)], 1.6, "paving_slab", "#c8c4ba"),
    ([(676.0, 5140.0), (681.0, 5139.5), (685.0, 5139.0)], 2.0, "paving_slab", "#c6c2b8"),
]

# --- worn dirt shortcuts across the park grass
WORN = [
    ([(652.0, 5130.0), (660.0, 5136.0), (666.0, 5141.0)], 1.2, "gravel", "#bfb5a0"),
    ([(668.0, 5150.0), (676.0, 5154.0), (686.0, 5157.0)], 1.2, "gravel", "#c0b6a1"),
]

# --- clothes lines in the back yards of the Dragovets row (all on "yard" ground,
# --- positions verified against the building footprints)
LINES = [
    ((694.0, 5052.5), (699.0, 5053.5)),
    ((726.0, 5045.0), (731.0, 5046.0)),
    ((744.0, 5044.0), (749.0, 5045.5)),
    ((760.0, 5030.0), (764.0, 5031.5)),
]

# --- garage aprons (concrete, in front of the doors), east end of the cell;
# --- boxes verified free of neighbouring footprints
APRONS = [
    (777.6, 5029.4, 783.8, 5032.0),   # w442964079, door north
    (791.6, 5037.9, 794.2, 5043.4),   # w932793588, door east
    (781.8, 5048.5, 785.2, 5057.5),   # w362482459, door west
    (792.1, 5057.5, 797.8, 5060.0),   # w932793589, door north
]
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
STAIN = ("#8f8b83", "#a09c94", "#7d7a72")


def _ribbon(m, pts, w, mat, tint, dz, step, r=None, patches=()):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches or not r:
        return
    n = max(2, int(line.length / 12))
    for _ in range(n):
        s = r.uniform(0, line.length)
        x, y = line.interpolate(s).coords[0]
        s2 = r.uniform(0.35, 0.9)
        m.drape(r.choice(mat) if isinstance(mat, tuple) else mat,
                shapely.box(x - s2, y - s2 * 0.7, x + s2, y + s2 * 0.7),
                dz + 0.02, 2, r.choice(patches))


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


def _memorial(m, lod):
    """Stone stele with a bronze plaque on a paved plaza - Никола Котков, 637.6, 5137.1."""
    x, y = MEM
    z = float(ground(x, y))
    ring = [(x + 2.4 * math.cos(a), y + 2.2 * math.sin(a)) for a in
            [math.radians(d) for d in (15, 65, 115, 165, 215, 265, 315)]]
    m.polygon("paving_slab", ring, z + PAVE_Z, color="#c7c3b9")
    m.prism("concrete", shapely.box(x - 1.15, y - 0.85, x + 1.15, y + 0.85).exterior.coords[:], z + PAVE_Z, z + PAVE_Z + 0.22, color="#b0aca2")
    m.prism("concrete", shapely.box(x - 0.85, y - 0.62, x + 0.85, y + 0.62).exterior.coords[:], z + PAVE_Z + 0.22, z + PAVE_Z + 0.40, color="#b8b4aa")
    m.prism("stone", shapely.box(x - 0.5, y - 0.24, x + 0.5, y + 0.24).exterior.coords[:], z + PAVE_Z + 0.40, z + PAVE_Z + 1.95, color="#8d887c")
    m.prism("stone", shapely.box(x - 0.38, y - 0.18, x + 0.38, y + 0.18).exterior.coords[:], z + PAVE_Z + 1.95, z + PAVE_Z + 2.15, color="#97928a")
    if lod == 0:
        m.box("metal_dark", (x + 0.52, y, z + PAVE_Z + 1.35), (0.03, 0.42, 0.46), color="#5d5340")   # plaque on the east face
        for sx in (-3.1, 3.1):                                                                                      # raised planter beds, outside the plaza
            m.prism("concrete",
                    shapely.box(x + sx - 0.68, y - 0.98, x + sx + 0.68, y + 0.98).exterior.coords[:],
                    z - 0.04, z + 0.24, color="#a5a199")                                                            # curb wall
            m.drape("soil", shapely.box(x + sx - 0.55, y - 0.85, x + sx + 0.55, y + 0.85), 0.19, 2, "#7b6852")     # dry earth inside


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "c12_33")
    step = 4 if lod == 0 else 12
    fine = lod == 0
    for pts, w, mat, tint in SPURS + WORN:
        _ribbon(m, pts, w, mat, tint, PAVE_Z if mat == "paving_slab" else GRAVEL_Z, step,
                r if fine else None, STAIN if fine else ())
    if fine:
        for x0, y0, x1, y1 in APRONS:
            g = shapely.box(x0, y0, x1, y1)
            m.drape("concrete", g, CONC_Z, 4, "#a9a59d")
            for _ in range(2):                                  # oil stains and patched pours
                cx = r.uniform(x0 + 0.3, x1 - 0.3); cy = r.uniform(y0 + 0.3, y1 - 0.3)
                s = r.uniform(0.25, 0.6)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        CONC_Z + 0.02, 2, r.choice(STAIN))
        for p0, p1 in LINES:
            _clothesline(m, p0, p1, r)
    _memorial(m, lod)


def place(cell):
    from ks import roads as R
    r = rng(cell, "place")
    def z(x, y, base): return float(ground(x, y)) + base
    for n, x, y, rot, base in (
        # memorial plaza: two benches and a bin
        ("furniture/bench_iron", 641.2, 5134.6, 148, 0.06),
        ("furniture/bench_iron", 633.8, 5139.6, -38, 0.06),
        ("furniture/bin_steel", 640.4, 5138.9, 20, 0.06),
        # park: benches under the old trees, by the spur paths
        ("furniture/bench_iron", 668.6, 5152.4, 250, 0.06),
        ("furniture/bench", 684.6, 5143.0, 205, 0.06),
        ("furniture/bench_flat", 660.5, 5128.5, 120, 0.06),
        ("furniture/bin_steel", 666.5, 5147.5, 0, 0.06),
        # playground at 693,5139: equipment is auto-placed by furniture on the mapped
        # playground; only the parents' bench goes outside the east edge
        ("furniture/bench", 705.5, 5137.5, 180, 0.06),
        # tower courts by бл.134/135: bins and a bench on the paved court
        ("furniture/bin_steel", 752.0, 5159.3, 0, 0.13),
        ("furniture/bin_steel", 776.0, 5161.0, 0, 0.13),
        ("furniture/bench_iron", 764.0, 5163.5, 0, 0.13),
    ):
        if R.in_lane(x, y, 0.3):
            q = R.push_out(x, y, 0.6)
            if q is None:
                continue
            x, y = q
        yield n, x, y, z(x, y, base), rot + r.uniform(-5, 5), 0.95 + 0.1 * r.random()