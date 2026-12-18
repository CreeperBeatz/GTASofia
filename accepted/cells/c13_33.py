"""Cell c13_33 (Надежда 1, south of bul. Хан Кубрат, west of the retail strip): the
entrance court of the three slab rows, the worn gravel spur through the north garden
patchwork, the concrete aprons along the garage row and the retail building's east
face, and the benches and bins people actually use.  Nothing tall goes near a
carriageway or into a building footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.16        # path surface above terrain (mapped paths are 0.13 - stay clear)
GRAVEL_Z = 0.08      # worn dirt shortcut, just above the grass (0.06)
CONC_Z = 0.13        # concrete apron

# --- worn gravel spur from the pavement band into the north garden patchwork
SPUR_N = [
    ([(900.0, 5181.5), (901.0, 5184.5), (899.5, 5187.5)], 1.2, "gravel", "#c3b9a3"),
]

# --- concrete aprons: along the garage row (south doors face the service road,
# --- north doors the apron over grass) and in front of the retail east facade
APRON_POLYS = [
    # garage row: a 3 m wide strip parallel to the row (verified 0.08 m facade clearance)
    ("garage", LineString([(958.0, 5070.6), (882.6, 5063.1)]).buffer(1.5, cap_style=2, join_style=2)),
    # retail w442964113: the strip in front of its 19.4 m east facade
    ("retail", shapely.Polygon([(962.99, 5018.46), (959.19, 5037.46), (961.84, 5038.0), (965.64, 5019.0)])),
]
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


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "c13_33")
    step = 4 if lod == 0 else 12
    fine = lod == 0
    for pts, w, mat, tint in SPUR_N:
        _ribbon(m, pts, w, mat, tint, GRAVEL_Z, step,
                r if fine else None, STAIN if fine else ())
    if fine:
        for kind, g in APRON_POLYS:
            m.drape("concrete", g, CONC_Z, 4, "#a9a59d" if kind == "garage" else "#aca8a0")
            x0, y0, x1, y1 = g.bounds
            for _ in range(3):                          # oil stains and patched pours
                cx = r.uniform(x0 + 0.4, x1 - 0.4); cy = r.uniform(y0 + 0.4, y1 - 0.4)
                s = r.uniform(0.25, 0.6)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        CONC_Z + 0.02, 2, r.choice(STAIN))


def place(cell):
    from ks import roads as R
    r = rng(cell, "place")
    def z(x, y, base): return float(ground(x, y)) + base
    for n, x, y, rot, base in (
        # entrance court of the slab rows: benches on the paved entrance path,
        # bins where the doors meet the pavement
        ("furniture/bench_iron", 886.5, 5148.0, 90, 0.13),
        ("furniture/bench_iron", 904.5, 5148.0, 90, 0.13),
        ("furniture/bench_iron", 921.5, 5148.0, 90, 0.13),
        ("furniture/bin_steel", 890.0, 5149.5, 0, 0.13),
        ("furniture/bin_steel", 918.0, 5149.5, 0, 0.13),
        # pavement strip along the service road, mid-cell
        ("furniture/bench", 880.0, 5132.0, 0, 0.13),
        ("furniture/bin_steel", 898.0, 5131.8, 0, 0.13),
        # bollards across the pavement mouth, so cars cannot park on the walk
        ("furniture/bollard", 876.0, 5131.2, 0, 0.13),
        ("furniture/bollard", 884.0, 5131.3, 0, 0.13),
        ("furniture/bollard", 892.0, 5131.4, 0, 0.13),
        # north garden patchwork: bench and bin at the end of the gravel spur,
        # two benches on the pavement band by the north road
        ("furniture/bench_flat", 898.6, 5188.6, 200, 0.06),
        ("furniture/bin_steel", 901.8, 5185.6, 0, 0.06),
        ("furniture/bench", 906.0, 5180.7, 180, 0.13),
        ("furniture/bench", 912.0, 5180.7, 180, 0.13),
        # east gardens: benches and a bin under the trees
        ("furniture/bench", 990.0, 5183.5, 260, 0.06),
        ("furniture/bench", 988.0, 5175.5, 300, 0.06),
        ("furniture/bin_steel", 993.2, 5182.3, 0, 0.06),
    ):
        if R.in_lane(x, y, 0.3):
            q = R.push_out(x, y, 0.6)
            if q is None:
                continue
            x, y = q
        yield n, x, y, z(x, y, base), rot + r.uniform(-5, 5), 0.95 + 0.1 * r.random()