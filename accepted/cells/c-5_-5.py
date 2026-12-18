"""Ground details of c-5_-5: the south end of Studen Kladenets (village lanes, two garage
rows, a construction site) and the new apartment cluster at the north edge.

build(): worn dirt footpaths (village lane, garage apron, construction-site entrance,
apartment yard), worn spots where people cut corners, post-and-wire garden fences,
clothes lines with laundry, construction material piles (gravel/sand/brick).
place(): the paved walk + benches/bin/bike rack of the apartment cluster, a small
playground on the grass, the construction container and refuse bags, parked cars at the
garage rows and in the village, and a bench by the mapped gate at (-2783,-2600).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box

CELL = "c-5_-5"

PATH_W = 1.4          # worn village footpath
PATH_DZ = 0.09        # over grass/yard (0.06) and soil, under the 0.2 lane-check band
SOIL = "#c6cdd6"      # cool tint keeps the russet soil dusty
SOIL2 = "#ced5dd"
PAV_DZ = 0.10         # my paving over the yard / grass
FENCE_H = 1.15        # garden fence posts
CL_H = 2.2            # clothes-line post
CL_SAG = 0.16
CLOTH = ("#d9d5c9", "#9fb2bd", "#c4ae97", "#8d979f", "#b7c0b2")
WOOD = "#7d6a4e"
POST = "#6f6350"


def _gz(dz):
    return lambda xs, ys: ground(xs, ys) + dz


def _walk(m, pts, w=PATH_W, dz=PATH_DZ, color=SOIL):
    """a worn dirt footpath, slightly bent so it was walked, not drawn"""
    r = rng(pts[0], pts[-1], "path")
    q = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / 3.5))
        for k in range(1, n + 1):
            t = k / n
            j = r.uniform(-.5, .5) if k < n else 0.
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy) or 1.
            q.append((a[0] + dx * t - dy / L * j, a[1] + dy * t + dx / L * j))
    m.ribbon("soil", q, w, _gz(dz), color)


def _oval(m, mat, x, y, rx, ry, dz, ang=0.0, color=None, step=2):
    t = np.linspace(0, 2 * math.pi, 12, endpoint=False)
    ca, sa = math.cos(ang), math.sin(ang)
    ring = [(x + rx * math.cos(a) * ca - ry * math.sin(a) * sa,
             y + rx * math.cos(a) * sa + ry * math.sin(a) * ca) for a in t]
    m.drape(mat, Polygon(ring), dz, step, color)


def _patch(m, x, y, rx, ry, ang=0.0):
    _oval(m, "soil", x, y, rx, ry, PATH_DZ, ang, SOIL2)


def _fence(m, p, q, r):
    """wooden posts with two sagging wires - the village garden fence"""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    if L < 1.2: return
    n = max(2, round(L / 2.6))
    tops = []
    for i in range(n + 1):
        t = i / n
        x, y = p[0] + dx * t, p[1] + dy * t
        z = ground(x, y)
        hh = FENCE_H * r.uniform(.88, 1.06)
        tilt = r.uniform(-.07, .07)
        m.tube("wood", [(x, y, z), (x + tilt, y - tilt, z + hh)], .05, 5, POST)
        tops.append((x + tilt, y - tilt, z + hh - .05))
    for v in (.92, .5):
        wire = [(x, y, z - (1 - v) * FENCE_H * .5) for x, y, z in tops]
        m.tube("metal_dark", wire, .011, 4, "#4c4a45")


def _clothesline(m, p, q, r, lod):
    zp, zq = ground(*p), ground(*q)
    for e, z in ((p, zp), (q, zq)):
        m.tube("metal", [(e[0], e[1], z), (e[0], e[1], z + CL_H)], .035, 5, "#6f7476")
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    if L < .5: return
    wire = []
    for t in np.linspace(0, 1, 5):
        wire.append((p[0] + dx * t, p[1] + dy * t,
                     zp + (zq - zp) * t + CL_H - CL_SAG * math.sin(math.pi * t)))
    m.tube("metal_dark", wire, .012, 4, "#43464a")
    if lod: return
    ux, uy = dx / L, dy / L
    for t in r.sample(np.linspace(.12, .88, 6).tolist(), r.randint(2, 5)):
        if r.random() < .3: continue
        wdt, lng = r.uniform(.5, .8), r.uniform(.55, .85)
        col = r.choice(CLOTH)
        a = (p[0] + dx * t, p[1] + dy * t, zp + (zq - zp) * t + CL_H - CL_SAG * math.sin(math.pi * t) - .02)
        b = (a[0] + ux * wdt, a[1] + uy * wdt, a[2])
        m.quad("fabric", a, b, (b[0], b[1], b[2] - lng), (a[0], a[1], a[2] - lng), col)
        m.quad("fabric", (a[0], a[1], a[2] - lng), (b[0], b[1], b[2] - lng), b, a, col)


def _mound(m, x, y, profile, mat, color):
    z = ground(x, y)
    m.revolve(mat, profile, (x, y, z), 10, color)


def build(cell, m, lod):
    if cell != CELL: return
    # ---- worn footpaths of the village and the garage rows
    _walk(m, [(-2652, -2566), (-2664, -2564.8), (-2680, -2564.5), (-2694, -2564.8), (-2706, -2560), (-2713, -2553.5)])
    _walk(m, [(-2783, -2597), (-2782.5, -2588), (-2782, -2579)], w=1.2)
    _walk(m, [(-2634, -2541), (-2633.5, -2535.5), (-2633, -2530.5)], w=1.6)
    _walk(m, [(-2650, -2513), (-2648, -2500), (-2646.5, -2488), (-2645.5, -2478), (-2645, -2471)], w=2.0)
    _walk(m, [(-2670, -2445.5), (-2688, -2446.5), (-2705, -2447.5)], w=1.2)
    # ---- the paved walk of the new apartment cluster (yard -> service road)
    m.ribbon("paving_slab", [(-2662, -2446), (-2648, -2447), (-2636, -2447.5), (-2632, -2452), (-2631.5, -2458), (-2632, -2463.8)],
             2.0, _gz(PAV_DZ), "#e3ded1")
    _oval(m, "paving", -2634, -2539.5, 5.0, 2.2, PAV_DZ)          # concrete apron of the garage row
    # ---- worn spots where people cut corners
    _patch(m, -2633, -2531, 2.0, 1.6, .3)
    _patch(m, -2649, -2512, 2.2, 1.8, -.2)
    _patch(m, -2664, -2565.5, 2.4, 1.6, 0)
    _patch(m, -2782, -2579, 1.8, 1.6, .5)
    _patch(m, -2630, -2448, 2.6, 1.8, 0)
    _patch(m, -2645, -2470, 2.0, 1.5, .2)
    if not lod:
        _patch(m, -2658, -2445, 1.8, 1.4, 0)
        _patch(m, -2694, -2565, 1.5, 1.2, .4)
    # ---- garden fences of the village houses
    rf = rng(CELL, "fence")
    _fence(m, (-2761, -2568.5), (-2747, -2568.5), rf)
    _fence(m, (-2790, -2565.5), (-2775, -2565.5), rf)
    _fence(m, (-2604.5, -2570), (-2604.5, -2584), rf)
    _fence(m, (-2696, -2562.8), (-2688, -2562.8), rf)
    # ---- clothes lines
    _clothesline(m, (-2656, -2568), (-2650.5, -2566.5), rng(CELL, "cl1"), lod)
    _clothesline(m, (-2697, -2564), (-2691, -2563), rng(CELL, "cl2"), lod)
    _clothesline(m, (-2687, -2491.5), (-2681, -2490.5), rng(CELL, "cl3"), lod)
    if lod: return
    # ---- construction site: material piles between the two half-built blocks
    _mound(m, -2655, -2489.5, [(0, 1.1), (1.0, .8), (2.0, .25), (2.4, 0)], "gravel", "#c9c2b4")
    _mound(m, -2649.4, -2481.7, [(0, .75), (.8, .45), (1.3, 0)], "sand", "#d6cfc0")
    z = ground(-2649, -2476)
    m.box("brick", (-2649.8, -2475.4, z + .5), (1.15, .95, 1.0), 14, "#a8624a")
    m.box("brick", (-2648.4, -2476.6, z + .4), (1.1, .9, .8), -8, "#9d5a44")
    m.box("wood", (-2650.6, -2477.8, z + .3), (2.2, 1.0, .12), 22, "#8a765a")   # formwork boards
    # a rutted dirt track through the bare ground
    _walk(m, [(-2660, -2472), (-2655, -2479), (-2651.5, -2486), (-2649.5, -2494), (-2649, -2502)], w=2.6, color="#c2c9d2")


def place(cell):
    if cell != CELL: return
    g = ground
    Z = .06
    # ---- apartment cluster: benches, bins, bike rack, playground on the grass
    yield "furniture/bench", -2652., -2443.5, g(-2652, -2443.5) + Z, 180., 1.0
    yield "furniture/bench_iron", -2640., -2450., g(-2640, -2450.) + Z, 95., 1.0
    yield "furniture/bin_steel", -2647., -2445.5, g(-2647, -2445.5) + Z, 20., 1.0
    yield "furniture/bin_steel", -2632.5, -2456., g(-2632.5, -2456.) + Z, 200., 1.0
    yield "furniture/bike_rack", -2658., -2444.5, g(-2658, -2444.5) + Z, 90., 1.0
    zp = g(-2666, -2446) + .09                                   # playground on its sand bed
    yield "furniture/swing", -2668., -2447.2, zp, 20., 1.0
    yield "furniture/slide", -2664.6, -2445.2, zp, 200., 1.0
    yield "furniture/climbing_frame", -2666.2, -2448.8, zp, 65., 1.0
    yield "furniture/bench", -2662.5, -2449.8, g(-2662.5, -2449.8) + Z, 20., 1.0
    # ---- construction site: container, refuse bags
    yield "furniture/container", -2649., -2474., g(-2649, -2474.) + Z, 80., 1.0
    yield "furniture/trashbag", -2656.5, -2470.5, g(-2656.5, -2470.5) + Z, 0., 1.0
    yield "furniture/trashbag", -2640., -2486., g(-2640, -2486.) + Z, 120., .9
    yield "furniture/trashbag", -2648., -2490., g(-2648, -2490.) + Z, 240., 1.0
    # ---- the gate at the south-west corner: a bench to sit on
    yield "furniture/bench", -2786.5, -2596.5, g(-2786.5, -2596.5) + Z, 115., 1.0
    yield "furniture/bin_steel", -2781.5, -2595.5, g(-2781.5, -2595.5) + Z, 30., 1.0
    # ---- cars: at the curb of Studen Kladenets by the first garage row
    for x, y, rot in ((-2635.5, -2529.1, -42.), (-2630.3, -2532.5, -42.), (-2640.7, -2525.8, -42.)):
        yield "vehicles/" + rng(x, y, "car").choice(("punto", "hatch", "logan", "compact", "saloon", "wagon", "suzuki", "vaz")), x, y, g(x, y) + .02, rot, 1.0
    # ---- cars in the yard of the second garage row
    for x, y, rot, k in ((-2760.6, -2469., 172., "compact"), (-2755.8, -2469.7, 172., "logan")):
        yield "vehicles/" + k, x, y, g(x, y) + .02, rot, 1.0
    # ---- village cars and a van by the industry shed
    yield "vehicles/vaz", -2648., -2570., g(-2648, -2570.) + .02, 80., 1.0
    yield "vehicles/compact", -2688.5, -2567., g(-2688.5, -2567.) + .02, 85., 1.0
    yield "vehicles/ducato", -2706., -2494.5, g(-2706, -2494.5) + .02, 60., 1.0
    yield "vehicles/hatch5", -2708.5, -2496., g(-2708.5, -2496.) + .02, 60., 1.0
    # ---- shrubs softening the walks
    for x, y, s in ((-2672., -2563.5, .9), (-2688., -2563., 1.0), (-2702., -2551.8, .85),
                    (-2645., -2444.8, .9), (-2636.5, -2452.5, 1.0), (-2678., -2566.5, .8)):
        yield "trees/shrub", x, y, g(x, y) + Z, 0., s