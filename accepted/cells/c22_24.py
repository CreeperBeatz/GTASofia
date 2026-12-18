"""Cell c22_24 — Centre, Vazrazhdane East (old mahala between the Central Bus
station and the centre).

Hand-placed details on top of the archetypes:
  * the worn courts behind Knyaz Boris I / Kozloduy: dirt patches, clothes
    lines, low wooden fences, firewood stacks, a water standpipe;
  * the little garden + grass court south of Seliolu (bakery yard);
  * the fenced construction plot north of Klokotnica (gravel, pipes, blocks);
  * the mapped playground point by the service road: sand pit + equipment
    (the equipment itself comes from place(), there is no mapped area);
  * the Favourit restaurant pavement on Knyaz Boris I.

Standalone: only ks + shapely, nothing imported from other cell files.
"""
import math
from shapely.geometry import Polygon
from ks import ground, rng, surfaces

# ---- muted, sun-faded palette (docs/SOFIA.md) ---------------------------------
DIRT  = "#8d8172"     # worn courtyard dirt (over the gravel/soil ground)
DIRT2 = "#7d7364"
SAND  = "#c8b98d"
WOOD  = "#6b5136"     # weathered brown slats
WOOD2 = "#5d4630"
POST  = "#4c4438"
FENCE = "#8a8378"     # dusty grey-brown picket / panel
CLOTH = ("#c9c5bb", "#5d7186", "#94503f", "#b3a687", "#77806b", "#c9c5bb")
STEEL  = "#7f868b"    # galvanised
STEEL2 = "#949a9e"
CONC   = "#a9a49a"
BOARD  = "#c9ccc6"


def _strip(p, q, w):
    """Rectangle polygon around the segment p->q, width w."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * w / 2, dx / L * w / 2
    return Polygon([(p[0] + px, p[1] + py), (q[0] + px, q[1] + py),
                    (q[0] - px, q[1] - py), (p[0] - px, p[1] - py)])


def _patch(m, p, q, w, dz=0.10, color=DIRT):
    """One worn dirt patch laid on the terrain."""
    m.drape("gravel", _strip(p, q, w), dz, 4.0, color)


def _post(m, x, y, h, mat="wood", color=POST, s=0.08):
    gz = ground(x, y)
    m.box(mat, (x, y, gz + h / 2 - 0.05), (s, s, h + 0.1), 0.0, color)


def _fence_run(m, p, q, h=0.9, color=FENCE, mat="wood", posts=True):
    """Low fence: one thin prism along p->q plus square posts every ~2.6 m."""
    gz = (ground(*p) + ground(*q)) / 2
    ring = list(_strip(p, q, 0.06).exterior.coords)[:-1]
    m.prism(mat, ring, gz - 0.12, gz + h, color=color)
    if posts:
        n = max(2, int(math.dist(p, q) / 2.6) + 1)
        for i in range(n):
            t = i / (n - 1)
            _post(m, p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, h + 0.12,
                  mat, POST if mat == "wood" else STEEL)


def _clothesline(m, a, b, n=4, sag=0.2, seed="line"):
    """A sagging line between two posts with a few hanging cloths (boxes,
    so it reads from both sides)."""
    _post(m, a[0], a[1], 2.45)
    _post(m, b[0], b[1], 2.45)
    za, zb = ground(*a) + 2.38, ground(*b) + 2.34
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    zm = ground(mx, my) + 2.38 - sag
    m.tube("metal_dark", [(a[0], a[1], za), (mx, my, zm), (b[0], b[1], zb)],
           0.012, 4, "#3a3d40")
    r = rng(seed)
    for i in range(n):
        t = (i + 0.6) / (n + 0.4)
        if t < 0.5:
            u = t / 0.5
            x, y, z = a[0] + (mx - a[0]) * u, a[1] + (my - a[1]) * u, za + (zm - za) * u
        else:
            u = (t - 0.5) / 0.5
            x, y, z = mx + (b[0] - mx) * u, my + (b[1] - my) * u, zm + (zb - zm) * u
        w, hgt = 0.46 + 0.2 * r.random(), 0.5 + 0.28 * r.random()
        m.box("fabric", (x, y, z - 0.04 - hgt / 2), (w, 0.02, hgt),
              0.0, CLOTH[r.randrange(len(CLOTH))])


def _woodpile(m, x, y, rot=0.0, s=1.0):
    """Stacked firewood against a wall."""
    gz = ground(x, y)
    r = rng(x, y, "woodpile")
    m.box("wood", (x, y, gz + 0.42 * s), (0.72 * s, 1.45 * s, 0.84 * s), rot, WOOD)
    m.box("wood", (x + 0.04 * s, y - 0.12 * s, gz + 1.06 * s),
          (0.62 * s, (0.7 + 0.2 * r.random()) * s, 0.48 * s), rot, WOOD2)


def _site_fence(m, p, q, color):
    """2 m construction-panel fence run (thin prism, follows the slope)."""
    gz = (ground(*p) + ground(*q)) / 2
    ring = list(_strip(p, q, 0.05).exterior.coords)[:-1]
    m.prism("metal", ring, gz - 0.2, gz + 2.0, color=color)
    _post(m, p[0], p[1], 2.15, "metal", STEEL, 0.09)


def build(cell, m, lod):
    if lod >= 1:
        return                                    # lod 1: nothing extra
    sf = surfaces(cell)

    # =====================================================================
    #  A. the mahala courts west of Knyaz Boris I (between the house rows)
    # =====================================================================
    # worn dirt patches (informal, they never quite form a net)
    _patch(m, (2640.0, 3256.0), (2649.0, 3265.5), 3.0, 0.10, DIRT)    # G4 pocket
    _patch(m, (2654.0, 3247.0), (2666.5, 3252.0), 2.2, 0.10, DIRT2)    # G1 apron
    _patch(m, (2649.0, 3266.0), (2655.0, 3270.0), 1.6, 0.10, DIRT)     # gap link
    _patch(m, (2655.4, 3269.5), (2655.6, 3289.5), 1.7, 0.10, DIRT2)    # G3 west strip
    _patch(m, (2676.0, 3269.5), (2676.0, 3289.5), 1.7, 0.10, DIRT)     # G3 east strip
    _patch(m, (2657.0, 3288.0), (2674.0, 3288.0), 1.6, 0.10, DIRT2)    # G3 south cross
    _patch(m, (2669.5, 3214.0), (2673.0, 3216.0), 2.4, 0.10, DIRT)     # Kozloduy entry

    # clothes lines in the two pockets
    _clothesline(m, (2639.8, 3260.5), (2649.0, 3260.5), 4, 0.18, "c22_24_L1")
    _clothesline(m, (2657.5, 3286.6), (2672.5, 3286.6), 4, 0.2, "c22_24_L2")

    # low fences around the little houses of court G3
    _fence_run(m, (2672.9, 3271.5), (2672.9, 3284.5), 0.85)
    _fence_run(m, (2660.0, 3285.3), (2671.5, 3285.3), 0.85)

    # firewood + standpipe + electric cabinet pocket
    _woodpile(m, 2650.1, 3258.5, 0.0, 0.95)
    _woodpile(m, 2639.2, 3264.6, 90.0, 0.85)
    gz = ground(2668.0, 3289.6)
    m.tube("metal", [(2668.0, 3289.6, gz), (2668.0, 3289.6, gz + 1.0)], 0.045, 6, STEEL)
    m.box("concrete", (2668.7, 3289.4, gz + 0.16), (0.7, 0.45, 0.32), 0.0, CONC)

    # =====================================================================
    #  B. the garden + grass court south of Seliolu (bakery yard)
    # =====================================================================
    _patch(m, (2653.4, 3306.0), (2653.6, 3318.0), 1.6, 0.10, DIRT)    # entry lane
    _patch(m, (2652.0, 3319.0), (2656.0, 3322.0), 2.6, 0.10, DIRT2)    # to the grass
    # raised vegetable beds in the bakery yard (south of w389790041)
    for bx, by in ((2676.0, 3371.6), (2678.6, 3371.6), (2681.2, 3371.6)):
        ring = [(bx - 1.0, by - 0.42), (bx + 1.0, by - 0.42),
                (bx + 1.0, by + 0.42), (bx - 1.0, by + 0.42)]
        gz = ground(bx, by)
        m.prism("wood", ring, gz - 0.05, gz + 0.2, color=WOOD, top_mat="soil")
    _fence_run(m, (2674.4, 3370.2), (2683.0, 3370.2), 0.6)

    # =====================================================================
    #  C. construction plot north of Klokotnica (bare ground)
    # =====================================================================
    _site_fence(m, (2725.0, 3380.5), (2735.0, 3382.2), STEEL)
    _site_fence(m, (2735.0, 3382.2), (2745.0, 3383.9), STEEL2)
    _site_fence(m, (2745.0, 3383.9), (2755.0, 3385.6), STEEL)
    _site_fence(m, (2755.0, 3385.6), (2763.5, 3387.1), STEEL2)
    _site_fence(m, (2728.6, 3357.0), (2726.5, 3369.0), STEEL2)
    _site_fence(m, (2726.5, 3369.0), (2724.6, 3379.5), STEEL)
    # materials on the plot
    gz = ground(2740.0, 3372.0)
    m.box("gravel", (2740.0, 3372.0, gz + 0.35), (3.0, 2.0, 0.7), 12.0, "#9a938a")
    m.tube("concrete", [(2750.0, 3366.0, gz + 0.28), (2753.2, 3370.2, gz + 0.28)],
           0.26, 8, "#b0aca2")
    m.box("metal", (2744.0, 3383.7, gz + 1.45), (1.2, 0.05, 0.8), 0.0, BOARD)

    # =====================================================================
    #  D. the playground by the service road (mapped point, no area)
    # =====================================================================
    cx, cy = 2768.0, 3277.5
    ring = [(cx + 3.4 * math.cos(math.radians(a)), cy + 2.9 * math.sin(math.radians(a)))
            for a in range(0, 360, 45)]
    m.drape("sand", Polygon(ring), 0.09, 4.0, SAND)


def place(cell):
    """Street furniture and playground equipment for this cell.

    z = ground(x, y) plus the usual 0.13 on pavement / 0.06 on grass.
    Nothing stands in a traffic lane or inside a building (verified against
    the same buffers ks check uses).
    """
    def Z(x, y, off=0.02):
        return ground(x, y) + off

    # --- courts behind Knyaz Boris I
    yield "furniture/bench", 2662.5, 3289.6, Z(2662.5, 3289.6), 90.0, 1.0
    yield "furniture/bin_steel", 2654.9, 3268.6, Z(2654.9, 3268.6), 20.0, 1.0
    yield "furniture/bin_steel", 2675.7, 3269.7, Z(2675.7, 3269.7), 200.0, 1.0
    yield "furniture/bin_steel", 2657.2, 3211.7, Z(2657.2, 3211.7, 0.13), 90.0, 1.0
    yield "furniture/bench", 2670.3, 3214.7, Z(2670.3, 3214.7), 90.0, 0.95
    yield "furniture/bin_steel", 2672.7, 3215.0, Z(2672.7, 3215.0), 160.0, 1.0
    yield "furniture/cabinet_s", 2638.3, 3255.3, Z(2638.3, 3255.3), 180.0, 1.0

    # --- garden / bakery court
    yield "furniture/bench", 2678.5, 3343.5, Z(2678.5, 3343.5, 0.06), 215.0, 1.0
    yield "furniture/picnic_table", 2662.0, 3340.5, Z(2662.0, 3340.5, 0.06), 25.0, 1.0
    yield "furniture/bin_steel", 2671.8, 3345.6, Z(2671.8, 3345.6, 0.06), 300.0, 1.0

    # --- school side (bike racks by the east wall of school 48)
    yield "furniture/bike_rack", 2626.0, 3331.0, Z(2626.0, 3331.0), 0.0, 1.0

    # --- Favourit restaurant pavement on Knyaz Boris I
    yield "furniture/picnic_table", 2731.8, 3250.2, Z(2731.8, 3250.2, 0.13), 90.0, 1.0
    yield "furniture/picnic_table", 2731.8, 3254.6, Z(2731.8, 3254.6, 0.13), 90.0, 1.0

    # --- NE: parking, grass, shops on Klokotnica
    yield "furniture/bin_steel", 2767.2, 3326.2, Z(2767.2, 3326.2, 0.06), 45.0, 1.0
    yield "furniture/bin_steel", 2774.6, 3374.6, Z(2774.6, 3374.6), 0.0, 1.0
    yield "furniture/bin_steel", 2776.4, 3374.6, Z(2776.4, 3374.6), 0.0, 1.0

    # --- construction plot: container, bags, blocks
    yield "furniture/container", 2729.5, 3364.0, Z(2729.5, 3364.0), 15.0, 1.0
    yield "furniture/trashbag", 2730.9, 3363.1, Z(2730.9, 3363.1), 40.0, 1.05
    yield "furniture/trashbag", 2728.1, 3365.9, Z(2728.1, 3365.9), 200.0, 0.9
    yield "furniture/block", 2733.2, 3368.6, Z(2733.2, 3368.6), 15.0, 1.0
    yield "furniture/block", 2735.6, 3369.9, Z(2735.6, 3369.9), -10.0, 1.0

    # --- playground (the mapped point has no area, so no auto equipment)
    yield "furniture/swing", 2765.3, 3275.2, Z(2765.3, 3275.2, 0.05), 115.0, 1.0
    yield "furniture/slide", 2771.2, 3279.3, Z(2771.2, 3279.3, 0.05), 209.0, 1.0
    yield "furniture/seesaw", 2769.8, 3273.6, Z(2769.8, 3273.6, 0.05), 55.0, 1.0
    yield "furniture/bench", 2763.6, 3279.0, Z(2763.6, 3279.0, 0.06), 25.0, 1.0
    yield "furniture/bench", 2772.8, 3275.5, Z(2772.8, 3275.5, 0.06), 190.0, 1.0
    yield "furniture/bin_steel", 2753.2, 3283.2, Z(2753.2, 3283.2, 0.13), 120.0, 1.0