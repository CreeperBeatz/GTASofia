"""c20_22 - the west end of bul. Христо Ботев.

What is here: the 1940s school (ОУ "Константин Фотинов") with its yard, car
park and playground on the west; the park strip with the outdoor fitness
corner; the 1988 panel slab that the service road drives through; the two
small restaurant terraces on the boulevard (Сия-Бела-Нече, Таратор).

build(): worn dirt footpaths across the park and the school yard, and the
school's steel-bar fence on a concrete base along the west / south / east
plot edges - the north frontage stays open to Пордим, as mapped.  Gate
openings where the footpaths leave the yard.

place(): only what the point data does not already carry - benches, a bin
and a bike rack at the school entrance, benches by the panel slab, terrace
tables at the two restaurants, a drinking fountain by the playground.
(The playground and fitness sets themselves are placed by props/furniture
from the area data.)
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, roads, surfaces

# ---------------------------------------------------------------- constants
# plot of the school (amenity=school, w267650888), counter-clockwise
YARD_NW = (2249.12, 2884.62)
YARD_SW = (2238.73, 2833.68)
YARD_SE = (2313.96, 2815.76)
YARD_NE = (2323.96, 2869.48)
EDGES = (("W", YARD_NW, YARD_SW), ("S", YARD_SW, YARD_SE), ("E", YARD_SE, YARD_NE))
GATES = {"W": (2243.4, 2856.5), "S": (2276.3, 2824.7)}   # footpath gates, 3 m wide
GATE_HALF = 1.6                                          # metres along the edge

FENCE_H = 1.70          # steel-bar fence on a concrete base
BASE_H = 0.44           # concrete base height
POST_STEP = 4.0
BAR_PITCH = 0.5
CONCRETE = "#b2aea5"
METAL = "#7d8388"
METAL_D = "#666c72"
RUST = "#7d6b55"

# worn footpaths: (points, width m, soil tint) - they join the mapped footways
PATHS = (
    (((2219.6, 2886.4), (2222.0, 2888.8), (2224.3, 2890.8)), 1.3, "#d6cab2"),   # park -> playground
    (((2208.0, 2848.4), (2210.2, 2850.2), (2211.2, 2851.8)), 1.1, "#d0c4ac"),   # park footway -> fitness corner
    (((2211.1, 2863.4), (2214.6, 2869.5), (2217.4, 2876.5), (2219.6, 2886.4)), 1.0, "#dcd2bc"),  # park cross-cut
    (((2294.5, 2874.5), (2286.0, 2872.0), (2277.5, 2868.5), (2269.0, 2862.0), (2263.5, 2857.0)), 1.6, "#d4c8b0"),  # school gate -> car park
    (((2243.6, 2856.4), (2250.0, 2852.6), (2257.5, 2849.5)), 1.2, "#d0c4ac"),   # west gate -> car park
    (((2276.3, 2825.4), (2274.2, 2834.0), (2272.2, 2845.0), (2271.2, 2855.0), (2272.5, 2861.8)), 1.2, "#d6cab2"),  # south gate round the school
)

# place() items: (prop, x, y, rot facing) - all verified off the lanes and clear of the buildings
ITEMS = (
    # school entrance, frontage to Пордим (benches face the road)
    ("furniture/bench", 2290.5, 2871.8, 77),
    ("furniture/bench", 2294.5, 2871.2, 80),
    ("furniture/bin_steel", 2297.5, 2871.3, 0),
    ("furniture/bike_rack", 2301.0, 2872.0, 347),
    # panel slab front, along Св. Св. Кирил и Методий
    ("furniture/bench", 2222.0, 2947.8, 77),
    ("furniture/bench", 2245.0, 2943.5, 77),
    ("furniture/bin_steel", 2236.0, 2945.5, 0),
    # terrace of Сия-Бела-Нече, yard strip east of the house
    ("furniture/picnic_table", 2334.3, 2904.5, 352),
    ("furniture/picnic_table", 2334.6, 2908.3, 348),
    ("furniture/bench_iron", 2333.8, 2911.3, 170),
    # terrace of Таратор, pavement east of the office block
    ("furniture/picnic_table", 2344.0, 2946.0, 348),
    ("furniture/picnic_table", 2344.4, 2950.0, 352),
    ("furniture/picnic_table", 2343.8, 2954.0, 350),
    # park: drinking fountain by the playground entrance
    ("furniture/drinking_fountain", 2223.5, 2889.6, 20),
)

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13, "parking": .10,
       "playground": .06, "grass": .06, "yard": .06, "bare": .05, "path_unpaved": .02}


# ---------------------------------------------------------------- helpers (copied, kept local)
def _ds(m, mat, a, b, c, d, color=None):
    """One flat quad, visible from both sides."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _faces(m, mat, P, z, v0, v1, color=None):
    """Double-sided vertical strip along the 3D line (P, z), from z+v0 to z+v1."""
    for i in range(len(P) - 1):
        a = (P[i][0], P[i][1], z[i] + v0); b = (P[i + 1][0], P[i + 1][1], z[i + 1] + v0)
        c = (P[i + 1][0], P[i + 1][1], z[i + 1] + v1); d = (P[i][0], P[i][1], z[i] + v1)
        _ds(m, mat, a, b, c, d, color)


def _sample(p, q, step):
    n = max(1, int(math.ceil(math.dist(p, q) / step)))
    return [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n + 1)]


def _edge_runs(p, q, gate, r, lod):
    """Sample one plot edge, drop the gate opening and anything in a traffic
    lane; returns the list of continuous runs (each a list of (x, y, z))."""
    step = 2.5
    pts = _sample(p, q, step)
    L = math.dist(p, q)
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    keep = []
    for x, y in pts:
        if gate and abs((x - gate[0]) * ux + (y - gate[1]) * uy) < GATE_HALF: keep.append(False); continue
        keep.append(not roads.in_lane(x, y, .35))
    runs, cur = [], []
    for (x, y), k in zip(pts, keep):
        if k: cur.append((x, y, float(ground(x, y))))
        elif cur:
            if len(cur) > 1: runs.append(cur)
            cur = []
    if len(cur) > 1: runs.append(cur)
    return runs


def _bar_fence(m, run, r, lod):
    """Steel bars on a concrete base along one run (the standard Sofia yard fence)."""
    P = np.array([(x, y) for x, y, _ in run]); z = np.array([q[2] for q in run])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    col = METAL if r.random() < .5 else METAL_D
    if lod:                                     # far: base, posts and top rail only
        _faces(m, "concrete", P, z, -.15, BASE_H, CONCRETE)
        _faces(m, "metal", P, z, FENCE_H - .05, FENCE_H, col)
        n = max(2, int(round(s[-1] / 6.0)) + 1)
        for k in np.linspace(0, s[-1], n):
            i = min(int(np.searchsorted(s, k, "right")) - 1, len(P) - 2)
            m.box("metal", (P[i, 0], P[i, 1], z[i] + (BASE_H + FENCE_H) / 2), (.08, .08, FENCE_H - BASE_H), 0, col, bottom=False)
        return
    _faces(m, "concrete", P, z, -.20, BASE_H, CONCRETE)          # base
    _faces(m, "concrete", P, z, BASE_H, BASE_H + .04)            # base top edge
    n = max(2, int(round(s[-1] / POST_STEP)) + 1)                # posts
    for k in np.linspace(0, s[-1], n):
        i = min(int(np.searchsorted(s, k, "right")) - 1, len(P) - 2)
        m.box("metal", (P[i, 0], P[i, 1], z[i] + (BASE_H + FENCE_H - .04) / 2),
              (.08, .08, FENCE_H - .04 - BASE_H), 0, col, bottom=False)
    nb = max(1, int(s[-1] / BAR_PITCH))                          # bars
    top = FENCE_H - .04
    for k in range(nb + 1):
        u = s[-1] * k / nb
        i = min(int(np.searchsorted(s, u, "right")) - 1, len(P) - 2)
        t = (u - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
        zz = z[i] + (z[i + 1] - z[i]) * t + BASE_H + .04
        dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
        L2 = math.hypot(dx, dy) or 1; nx, ny = -dy / L2 * .025, dx / L2 * .025
        cb = RUST if r.random() < .12 else col
        _ds(m, "metal", (x - nx, y - ny, zz), (x + nx, y + ny, zz),
            (x + nx, y + ny, zz + top - BASE_H - .04), (x - nx, y - ny, zz + top - BASE_H - .04), cb)
    _faces(m, "metal", P, z, top, top + .05, col)                # top rail


# ---------------------------------------------------------------- the cell
def build(cell, m, lod):
    r = rng(cell, "fence")
    for pts, w, tint in PATHS:
        m.ribbon("soil", list(pts), w, lambda xs, ys: ground(xs, ys) + .04, tint)
    for name, p, q in EDGES:
        gate = GATES.get(name)
        for run in _edge_runs(p, q, gate, r, lod):
            _bar_fence(m, run, r, lod)
        if gate and not lod:                                    # two heavier posts at the gate
            L = math.dist(p, q); ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            for sg in (-1, 1):
                x, y = gate[0] + ux * sg * (GATE_HALF + .3), gate[1] + uy * sg * (GATE_HALF + .3)
                m.box("concrete", (x, y, float(ground(x, y)) + 1.0), (.14, .14, 2.0), 0, CONCRETE)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    for name, x, y, rot in ITEMS:
        pt = Point(x, y)
        dz = .06
        for k in ("pavement", "path_paved", "parking", "playground", "yard", "grass", "bare"):
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt):
                dz = _DZ.get(k, .06); break
        yield name, x, y, float(ground(x, y)) + dz, rot + r.uniform(-3, 3), r.uniform(.96, 1.04)