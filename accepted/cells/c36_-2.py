"""Cell c36_-2 (TU campus back): the school yard with its paved walk and benches,
the cafe terrace (tables and parasols) in the wedge between the Muzeiko museum
and the school, the warehouse court walk, the garage row with its dirt lane and
concrete apron, and a small tennis cafe pocket by the courts.  Paths follow the
terrain; nothing stands in a traffic lane or inside a footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.15        # worn pavement ribbon: 2 cm above the 0.13 pavement
DIRT_Z = 0.13        # dirt lane: 4 cm above the 0.09 apron, under the 0.2 m check band
APRON_Z = 0.09       # concrete apron over yard or parking

PAVED = [
    ([(5477, -1975), (5476.5, -1962), (5477, -1950)], 2.0, "paving_slab", "#c8c4ba"),   # school yard walk
    ([(5470, -1992), (5471.5, -1978), (5473, -1964)], 2.4, "paving_slab", "#c9c5bb"),   # cafe terrace
    ([(5520, -1906), (5536, -1908), (5552, -1910)], 2.0, "paving_slab", "#c6c2b8"),   # warehouse court
]
DIRT = [
    ([(5475, -1880), (5567, -1831)], 2.4, "gravel", "#c3b9a3"),   # garage front
    ([(5483, -1950), (5478, -1944), (5472, -1938)], 1.4, "gravel", "#c5bba5"),   # school side
    ([(5449, -1921), (5455, -1927), (5462, -1932)], 1.6, "gravel", "#c3b9a3"),   # tennis cafe pocket
]
# concrete apron: strip in front of the garage row doors (SE side)
APRON_LINE = ([(5473.3, -1875.0), (5563.8, -1827.8)], 4.0)
APRONS = []
# soil beds: school yard and two flanking the terrace
BEDS = [
    (5487, -1963, 5497, -1961),
    (5471.6, -1990.5, 5473.6, -1988.5),
    (5473.6, -1975.5, 5475.6, -1973.5),
]
# cafe tables: round table + parasol (x, y); last one at the tennis pocket
TABLES = [(5473.5, -1988), (5475.5, -1977), (5474, -1968), (5451, -1923)]

PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")
SOIL = ("#8a7a62", "#94846c", "#7e7058")
PARASOL = ("#96584a", "#9e6252", "#8d5346")          # dusty brick canvas, low saturation


def _ribbon(m, pts, w, mat, tint, dz, r, patches, patch_cols):
    line = LineString(pts)
    m.ribbon(mat, pts, w, lambda xs, ys: ground(xs, ys) + dz, tint)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    if not patches:
        return
    n = max(2, int(line.length / 12))
    for _ in range(n):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _table(m, x, y, r):
    """Round cafe table with two stools and a parasol, standing on the ground."""
    z = ground(x, y)
    m.tube("metal_dark", [(x, y, z), (x, y, z + 0.72)], 0.035, 6, "#5d5a54")
    m.polygon("flat", [(x + 0.42 * math.cos(t), y + 0.42 * math.sin(t))
                       for t in [i * math.pi / 6 for i in range(12)]], z + 0.74, color="#c2beb2")
    for dx, dy in ((0.75, 0.1), (-0.7, -0.2)):
        m.box("plastic", (x + dx, y + dy, z + 0.23), (0.34, 0.34, 0.46), r.uniform(0, 180), "#98948a")
    if r.random() < 0.8:
        px, py = x + r.uniform(-0.1, 0.1), y + r.uniform(-0.1, 0.1)
        m.tube("metal_dark", [(px, py, z), (px, py, z + 2.3)], 0.03, 6, "#6a675f")
        m.revolve("fabric", [(0.02, 2.34), (0.7, 2.14), (1.25, 1.86)], (px, py, z), 10,
                  r.choice(PARASOL), smooth=False)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "campus")
    fine = lod == 0
    for pts, w, mat, tint in PAVED:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, r, fine, PATCH_DARK + PATCH_LIGHT)
    for pts, w, mat, tint in DIRT:
        _ribbon(m, pts, w, mat, tint, DIRT_Z, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        m.drape("concrete", LineString(APRON_LINE[0]).buffer(APRON_LINE[1] / 2, cap_style=1, join_style=1),
                APRON_Z, 2, "#a9a59d")
        for (x0, y0, x1, y1) in APRONS:
            m.drape("concrete", shapely.box(x0, y0, x1, y1), APRON_Z, 8, "#a9a59d")
            for _ in range(3):
                cx, cy = r.uniform(x0 + 0.5, x1 - 0.5), r.uniform(y0 + 0.5, y1 - 0.5)
                s = r.uniform(0.5, 1.2)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for (x0, y0, x1, y1) in BEDS:
            m.drape("soil", shapely.box(x0, y0, x1, y1), DIRT_Z, 4, r.choice(SOIL))
            for _ in range(3):                      # sparse dry tufts, muted colours
                cx, cy = r.uniform(x0 + 0.3, x1 - 0.3), r.uniform(y0 + 0.3, y1 - 0.3)
                m.drape("grass_dry", shapely.buffer(shapely.Point(cx, cy), r.uniform(0.16, 0.3)), DIRT_Z + 0.02, 2,
                        r.choice(("#a49c78", "#93906c", "#aca47e")))
        for (x, y) in TABLES:
            _table(m, x, y, r)


def _z(cell, x, y):
    from ks import surfaces
    for cls, g in surfaces(cell).items():
        if cls in ("pavement", "path_paved", "steps") and g.contains(shapely.Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y) + 0.06


def place(cell):
    for n, x, y, rot in (
        ("furniture/bench", 5486.0, -1962.0, 170),          # school yard, under the trees
        ("furniture/bench_iron", 5484.0, -1952.0, 200),
        ("furniture/bike_rack", 5491.0, -1962.0, 90),
        ("furniture/bin_steel", 5488.0, -1960.0, 0),
        ("furniture/picnic_table", 5473.0, -1982.0, 20),    # cafe terrace
        ("furniture/bin_steel", 5470.0, -1972.0, 0),
        ("furniture/picnic_table", 5455.0, -1927.5, 300),   # tennis cafe pocket
        ("furniture/bench", 5458.0, -1930.0, 120),
        ("furniture/bin_steel", 5548.0, -1914.0, 0),        # warehouse court
        ("furniture/bench", 5553.0, -1911.0, 260),
        ("furniture/bin_steel", 5510.0, -1854.0, 0),        # garage row
        ("furniture/cabinet_s", 5464.0, -1851.5, 0),
    ):
        yield n, x, y, _z(cell, x, y), rot, 1.0