"""Cell c20_20 — Centre, Vazrazhdane East (old town quarter).

The map data carries the blocks, the tram and the big paved parking; what it
does not carry is the worn everyday layer inside the four courtyard blocks:
dirt paths worn between the back doors and the gates, clothes lines strung
across the yards, and the few benches / bins / shrubs where people sit.
Nothing here touches a traffic lane or the inside of a building.
"""
import math

import shapely
from shapely.geometry import LineString, Point

from ks import D, ground, rng, surfaces

# ------------------------------------------------------------------ constants
PATH_DZ = 0.09          # worn dirt over yard (yard sits at 0.06): 3 cm clear
PATH_W = 1.1            # half-width of the worn ribbon
YARD_DZ = 0.06          # height of the yard drape, props stand on it
PAVE_DZ = 0.13          # pavement / paved path height
POST_H = 1.9            # clothes-line posts
WIRE_R = 0.012
WIRE_Z = 1.72
SAG = 0.07

# worn paths through the courtyards: (points, width multiplier).
# Clipped to the yard surface at build time, so they never leave the courtyard.
PATHS = [
    # central block: from Пиротска side down between the Ботев row and the parking
    ([(2276, 2510), (2280, 2494), (2286, 2478), (2294, 2462), (2302, 2446), (2310, 2430), (2316, 2416)], 1.0),
    ([(2286, 2478), (2298, 2476), (2312, 2474), (2326, 2472)], 0.8),
    ([(2286, 2500), (2285, 2486), (2288, 2470), (2292, 2452), (2296, 2436)], 0.9),
    # north-east block: gate at Чипровци side, gate at Пиротска side
    ([(2317, 2586), (2320, 2568), (2322, 2552), (2321, 2536), (2321, 2526)], 1.0),
    ([(2322, 2552), (2336, 2548), (2352, 2546), (2366, 2544)], 0.8),
    # west strip behind the Ботев row
    ([(2222, 2410), (2226, 2430), (2224, 2452), (2228, 2474), (2226, 2496), (2230, 2518), (2229, 2530)], 0.9),
    # south block in front of the Стамболов row
    ([(2316, 2406), (2322, 2422), (2328, 2438), (2332, 2454)], 0.8),
    # north-east corner, towards the Чипровци gates
    ([(2352, 2590), (2360, 2576), (2368, 2562)], 0.7),
]

# clothes lines: (post_a, post_b, n_posts) — kept only if both ends are clear
LINES = [
    ((2298, 2480), (2304, 2483), 3),
    ((2295, 2474), (2301, 2480), 2),
    ((2332, 2562), (2340, 2563), 3),
    ((2340, 2558), (2349, 2561), 2),
]

# extra furniture for place(): benches stand 2.2 m from a trunk, facing the yard
# bench trunk (x, y) -> look-at point in the open
BENCHES = [
    ((2292.2, 2476.3), (2305, 2455)),
    ((2325.7, 2553.8), (2335, 2540)),
    ((2349.6, 2554.3), (2340, 2565)),
    ((2206.5, 2454.7), (2215, 2445)),
    ((2203.4, 2532.8), (2212, 2525)),
    ((2320.2, 2433.7), (2310, 2445)),
]
BINS = [
    (2296.5, 2477.5),      # central courtyard, by the bench under the chestnut
    (2332.0, 2561.0),      # north-east courtyard
    (2255.0, 2500.1),      # by the Пиротска tram stop
    (2219.1, 2413.7),      # by the west gate
]
SHRUBS = [
    (2305, 2450), (2330, 2560), (2352, 2545), (2226, 2495),
    (2278, 2560), (2344, 2570), (2296, 2440), (2232, 2440),
]


def _clear_of(sf, x, y, rad=0.4):
    """True if a disc at (x, y) stays out of buildings, roads, tram and parking."""
    p = Point(x, y)
    for k in ("building", "carriageway", "tram_bed", "parking", "water", "steps"):
        g = sf.get(k)
        if g is None or g.is_empty:
            continue
        if shapely.intersects(g, p.buffer(rad)):
            return False
    return True


def _stand_z(sf, x, y):
    """z a prop stands on: yard drape, pavement, or bare terrain."""
    z = ground(x, y)
    p = Point(x, y)
    for k, dz in (("yard", YARD_DZ), ("pavement", PAVE_DZ), ("path_paved", PAVE_DZ), ("grass", YARD_DZ)):
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.contains(g, p):
            return z + dz
    return z


def build(cell, m, lod):
    sf = surfaces(cell)
    yard = sf.get("yard")
    if yard is None or yard.is_empty:
        return
    r = rng(cell, "courtyards")

    # ---- worn dirt paths, draped 3 cm over the yard
    for pts, wm in PATHS:
        line = LineString(pts).buffer(PATH_W * wm, cap_style=2, join_style=2)
        worn = line.intersection(yard)
        if worn.is_empty or worn.area < 4:
            continue
        mat = "gravel" if r.random() < 0.5 else "soil"
        tint = None if r.random() < 0.5 else ("#c9c2b4" if mat == "gravel" else "#b7a894")
        m.drape(mat, worn, PATH_DZ, 4 if lod == 0 else 10, tint)

    if lod:                       # lod 1: paths only, nothing else
        return

    # ---- clothes lines: wooden posts + sagging wire
    for (xa, ya), (xb, yb), n in LINES:
        if not all(_clear_of(sf, x, y, .3) for x, y in ((xa, ya), (xb, yb))):
            continue
        ts = [i / (n - 1) for i in range(n)] if n > 1 else [0.0, 1.0]
        posts = [(xa + (xb - xa) * t, ya + (yb - ya) * t) for t in ts]
        for x, y in posts:
            z = _stand_z(sf, x, y)
            m.tube("wood", [(x, y, z), (x, y, z + POST_H)], .045, 6, "#8a7458")
        for i in range(len(posts) - 1):
            x0, y0 = posts[i]; x1, y1 = posts[i + 1]
            z0 = ground(x0, y0) + WIRE_Z; z1 = ground(x1, y1) + WIRE_Z
            zm = (z0 + z1) / 2 - SAG
            m.tube("metal_dark", [(x0, y0, z0), ((x0 + x1) / 2, (y0 + y1) / 2, zm), (x1, y1, z1)],
                   WIRE_R, 4, "#5c5f63", caps=False)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    for (tx, ty), (lx, ly) in BENCHES:
        dx, dy = lx - tx, ly - ty
        L = math.hypot(dx, dy) or 1.0
        x, y = tx + dx / L * 2.2, ty + dy / L * 2.2          # 2.2 m from the trunk
        if not _clear_of(sf, x, y, .5):
            continue
        rot = math.degrees(math.atan2(-dy, -dx)) + 180.0    # seat faces the yard, not the trunk
        rot += r.uniform(-6, 6)
        yield "furniture/bench_iron", x, y, _stand_z(sf, x, y), rot, 0.95
    for x, y in BINS:
        if not _clear_of(sf, x, y, .4):
            continue
        yield "furniture/bin_steel", x, y, _stand_z(sf, x, y), r.uniform(0, 360), 1.0
    for x, y in SHRUBS:
        if not _clear_of(sf, x, y, .8):
            continue
        yield "trees/shrub", x, y, _stand_z(sf, x, y), r.uniform(0, 360), 0.85 + 0.3 * r.random()