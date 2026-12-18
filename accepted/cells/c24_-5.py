"""c24_-5 — the south-east edge of Hladilnika where the panel blocks give way to the
old village strip (Йордан Стубел side): single- and two-storey houses with tile roofs
along a curving residential street, a wooded grove with worn footpaths to the west,
garage rows and a warehouse hall to the east.

What this file adds (the generic modules leave these empty):
  * worn dirt paths: a pedestrian link from the street parking across to the grove,
    a short loop through the grove, an arm to the paved path by the old house,
    aprons at the warehouse and at the house that sits on the street corner;
  * two small fenced gardens (posts + wire) and two clothes lines in the house yards;
  * place(): benches and picnic tables under the grove trees, bins by the path,
    two groups of waste containers at the street verge, a street cabinet.
Nothing floats: every z comes from ground(x, y); nothing stands in a traffic lane.
"""
import math
import shapely
from shapely.geometry import LineString

from ks import D, ground, rng
from ks import roads as R

CELL = "c24_-5"

# ---- worn paths people really take (centre lines, widths) -----------------------
PATHS = [
    # street parking -> across the verge -> grove edge (the track head)
    ([(3150.0, -2561.0), (3132.0, -2560.5), (3118.0, -2559.5), (3095.5, -2558.0)], 1.3),
    # short loop through the grove, past the trees
    ([(3095.5, -2558.0), (3072.0, -2551.0), (3056.0, -2539.0), (3052.0, -2519.0),
      (3060.0, -2501.0)], 1.1),
    # arm south to the paved path by the old house at the west edge
    ([(3060.0, -2501.0), (3042.0, -2493.0), (3024.0, -2490.0), (3014.0, -2494.0)], 1.0),
    # apron at the warehouse door side
    ([(3149.0, -2547.0), (3156.0, -2546.5), (3162.0, -2546.0)], 2.6),
    # apron in front of the corner house
    ([(3164.0, -2566.0), (3169.0, -2565.5), (3173.0, -2565.0)], 2.0),
    # worn apron along the garage-row shutters
    ([(3145.0, -2414.0), (3152.5, -2411.0), (3153.5, -2418.0), (3154.5, -2426.0)], 3.2),
]

# ---- small fenced gardens: (x0, y0, x1, y1) -------------------------------------
GARDENS = [
    (3167.0, -2498.0, 3174.0, -2492.5),   # between the road and the pentagon house
    (3179.5, -2524.5, 3185.5, -2518.5),   # east yard of the two-storey house
]

# ---- clothes lines: (x1, y1, x2, y2, height) ------------------------------------
LINES = [
    (3168.6, -2496.6, 3172.6, -2495.4, 1.75),  # inside the west garden plot
    (3181.0, -2522.5, 3184.5, -2520.5, 1.7),   # inside the east yard garden
]


def _post(m, x, y, h, r=0.035, color="#8a8578"):
    g = ground(x, y)
    m.tube("wood", [(x, y, g - 0.05), (x, y, g + h)], r, 6, color)


def _fence(m, pts, h=1.05):
    """low wire garden fence: posts + two wires + a top rail, pts closed"""
    for (x, y) in pts:
        _post(m, x, y, h, 0.045)
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        g1, g2 = ground(x1, y1), ground(x2, y2)
        for hh in (0.5, 0.95):
            a = (x1, y1, g1 + hh)
            b = (x2, y2, g2 + hh)
            m.quad("metal_dark", a, b, (b[0], b[1], b[2] - 0.02), (a[0], a[1], a[2] - 0.02))
        a = (x1, y1, g1 + h)
        b = (x2, y2, g2 + h)
        m.tube("wood", [a, b], 0.02, 4, "#8a8578")        # top rail so the fence reads at distance


def build(cell, m, lod):
    if lod:                      # lod 1 and far: the worn paths are not worth triangles
        return
    r = rng(cell, "paths")
    # worn dirt paths, draped on the terrain
    for pts, w in PATHS:
        ln = LineString(pts)
        g = ln.buffer(w / 2 + r.uniform(-0.08, 0.12), cap_style=1, join_style=1)
        m.drape("soil", g, dz=0.10, step=2.5, color="#cfc4ad")
    # fenced gardens: soil inside, wire fence around
    for (x0, y0, x1, y1) in GARDENS:
        m.drape("soil", shapely.box(x0, y0, x1, y1), dz=0.09, step=2.0, color="#d6c9b2")
        _fence(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    # clothes lines: two stout posts and two wires, slightly sagging
    for (x1, y1, x2, y2, h) in LINES:
        g1, g2 = ground(x1, y1), ground(x2, y2)
        _post(m, x1, y1, h, 0.05, "#6b675e")
        _post(m, x2, y2, h, 0.05, "#6b675e")
        for hh in (h - 0.05, h - 0.45):
            a, b = (x1, y1, g1 + hh), (x2, y2, g2 + hh)
            zm = (g1 + g2) / 2 + hh - 0.07
            m.tube("metal_dark", [a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, zm), b], 0.014, 4, "#3f3c37")


def place(cell):
    g = ground
    # benches under the grove trees, facing the light / the path
    yield "furniture/bench", 3097.5, -2561.0, g(3097.5, -2561.0) + 0.06, -8.0, 1.0
    yield "furniture/bench_iron", 3061.0, -2500.0, g(3061.0, -2500.0) + 0.06, 24.0, 1.0
    yield "furniture/bench", 3054.0, -2536.0, g(3054.0, -2536.0) + 0.06, 115.0, 1.0
    # picnic tables in the two clearings
    yield "furniture/picnic_table", 3066.0, -2547.0, g(3066.0, -2547.0) + 0.06, 18.0, 1.0
    yield "furniture/picnic_table", 3052.0, -2516.0, g(3052.0, -2516.0) + 0.06, -64.0, 1.0
    # bins by the path heads
    yield "furniture/bin_steel", 3096.0, -2559.5, g(3096.0, -2559.5) + 0.06, 0.0, 1.0
    yield "furniture/bin_steel", 3062.5, -2548.5, g(3062.5, -2548.5) + 0.06, 0.0, 1.0
    # waste container groups at the street verge (car access side)
    for (x, y, dx, dy, rot) in [(3118.0, -2517.0, -2.4, 1.8, -58.0), (3151.0, -2557.0, -2.4, 1.8, -56.0)]:
        yield "furniture/container_green", x, y, g(x, y) + 0.06, rot, 1.0
        yield "furniture/container", x + dx, y + dy, g(x + dx, y + dy) + 0.06, rot, 1.0
    # a street cabinet at the grove entrance, as on every Sofia verge
    yield "furniture/cabinet", 3146.5, -2556.5, g(3146.5, -2556.5) + 0.06, 122.0, 1.0