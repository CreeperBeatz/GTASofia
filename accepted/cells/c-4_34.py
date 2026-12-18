"""c-4_34: Люлин 1 (bl. 32, 32А, 33, 34) between Проф. Ватев and Марко Рясков, the garage co-op row
towards Стойчо Мошанов and the last old houses of the village.
Left empty by the generic modules: the lawns between the slabs have no paths, the two mapped
playgrounds have no sand and no equipment, the garage yard has no worn track, no clothes lines and no
bins, and the mapped stop has no sign. Added: worn paths door-to-door, sand pads + playground
equipment, clothes lines between the garages, bins, benches, recycling pairs, a stop sign and lamps."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

CX, CY = -2500, 5300


# ---------------------------------------------------------------- helpers (copied, files stand alone)
def _open(S):
    gs = [S[c] for c in ("grass", "yard", "bare", "industrial", "wood") if c in S and not S[c].is_empty]
    return shapely.union_all(gs) if gs else None


def _near():
    return [b for b in D.buildings if abs(b.centre[0] - CX) < 260 and abs(b.centre[1] - CY) < 260]


def _blocked(x, y, near):
    if R.in_lane(x, y): return True
    for b in near:
        if b.poly().buffer(-.3).contains(Point(x, y)): return True
    return False


def worn_path(m, S, near, pts, width=1.6, mat="gravel", dz=.09, color=None, step=4):
    """A worn path people actually take: soft strip on the open ground, clipped off roads and buildings."""
    g = LineString(pts).buffer(width / 2, cap_style=1).intersection(_open(S))
    for b in near:
        if g.is_empty: break
        if b.poly().buffer(.4).intersects(g): g = g.difference(b.poly().buffer(.4))
    if not g.is_empty: m.drape(mat, g, dz, step=step, color=color)


def bed(m, x, y, r):
    """Small flower bed: soil box with a few leaf cards."""
    zg = ground(x, y)
    m.box("soil", (x, y, zg + .12), (r * 2, r * 1.4, .24), color="#6b5a44")
    rr = rng("c-4_34", "bed", round(x), round(y))
    for j in range(6):
        m.box("leaf", (x + rr.uniform(-r * .8, r * .8), y + rr.uniform(-r * .5, r * .5), zg + .3),
              (.34, .34, .34), color=["#8a8f4a", "#7a8f5a", "#96904e", "#a06a4a"][j % 4])


def clothes_line(m, p, q, n_cloth=3):
    """Two steel posts and a wire with a few hung sheets, in the garage yard."""
    zg = ground(*p)
    for (x, y) in (p, q):
        m.tube("metal_dark", [(x, y, ground(x, y)), (x, y, ground(x, y) + 1.7)], .03, 6, "#5a5d60")
    m.tube("metal_dark", [(p[0], p[1], zg + 1.66), (q[0], q[1], zg + 1.66)], .012, 4, "#77797c")
    rr = rng("c-4_34", "cloth", round(p[0]), round(p[1]))
    for k in range(n_cloth):
        t = .2 + .3 * k + rr.uniform(-.05, .05)
        x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
        w = rr.uniform(.7, 1.1); h = rr.uniform(.9, 1.3)
        dy = .16 if k % 2 == 0 else -.16   # sheets hang tilted, not flat boards
        m.quad("fabric", (x, y, zg + 1.62), (x + w, y, zg + 1.62), (x + w, y + dy, zg + 1.62 - h), (x, y + dy, zg + 1.62 - h),
               color=["#cfc9ba", "#a9b19f", "#bfa87e", "#a2b2b2"][k % 4])


def sand_pad(m, x, y, r):
    """Playground sand: pale pad on the ground with a low kerb ring of soil.
    dz .11: the terrain's dry-grass yard patches drape at .06, so sand must stay above them."""
    ring = [(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
    m.drape("sand", Polygon(ring), .11, step=4)


# ---------------------------------------------------------------- the ground
def build(cell, m, lod):
    S = surfaces(cell)
    near = _near()
    if _open(S) is None: return
    step = 4 if lod == 0 else 8

    # worn paths: slab 32 both facades, the gap to bl. 33, bl. 34 doors, garage yard, houses
    worn_path(m, S, near, [(-2608, 5284), (-2597, 5298), (-2587, 5313), (-2577, 5327), (-2565, 5341), (-2555, 5356)], 1.6, step=step)
    worn_path(m, S, near, [(-2580, 5346), (-2569, 5361)], 1.4, step=step)
    worn_path(m, S, near, [(-2540, 5308), (-2528, 5316), (-2516, 5322)], 1.5, step=step)
    worn_path(m, S, near, [(-2468, 5228), (-2460, 5236), (-2452, 5244)], 1.5, step=step)
    worn_path(m, S, near, [(-2448, 5254), (-2442, 5260)], 1.4, step=step)
    worn_path(m, S, near, [(-2446, 5338), (-2450, 5350), (-2452, 5362), (-2450, 5372)], 1.8, mat="soil", color="#93897a", step=step)
    worn_path(m, S, near, [(-2478, 5262), (-2468, 5276), (-2458, 5290)], 1.6, mat="soil", color="#93897a", step=step)
    worn_path(m, S, near, [(-2430, 5276), (-2421, 5280), (-2413, 5283)], 1.2, mat="soil", color="#93897a", step=step)
    if lod > 0: return

    # the two mapped playgrounds: sand pads (no leisure=playground area is mapped here)
    sand_pad(m, -2581.5, 5392.0, 7.5)
    sand_pad(m, -2542.0, 5358.0, 6.0)
    # flower beds: bl. 34 door, playgrounds, bl. 32 corner
    for (x, y, r) in [(-2467.3, 5226.0, .9), (-2468.7, 5224.0, .8), (-2574.0, 5389.0, .9), (-2586, 5399, .9),
                      (-2538, 5354, .8), (-2590, 5286, .9)]:
        bed(m, x, y, r)
    # clothes lines in the garage yard, along the rows
    clothes_line(m, (-2455.5, 5341.0), (-2447.0, 5352.0), 3)
    clothes_line(m, (-2465.0, 5352.0), (-2458.3, 5360.7), 2)


def place(cell):
    S = surfaces(cell)
    near = _near()
    z = lambda x, y: ground(x, y) + (.13 if any(S.get(c) and not S[c].is_empty and shapely.contains(S[c], Point(x, y)) for c in ("pavement", "path_paved")) else .02)

    def ok(x, y): return not _blocked(x, y, near)

    PADS = [(-2581.5, 5392.0, 7.5), (-2542.0, 5358.0, 6.0)]

    def zz(x, y):
        """Ground height, raised to the sand surface where a prop stands on a playground pad."""
        return z(x, y) + (.11 if any((x - px) ** 2 + (y - py) ** 2 < pr * pr for px, py, pr in PADS) else 0)

    # playground equipment on the two sand pads
    for nm, x, y, rot in [("furniture/swing", -2584.0, 5394.0, 200), ("furniture/slide", -2578.5, 5398.0, 20),
                          ("furniture/climbing_frame", -2580.0, 5392.5, 110),
                          ("furniture/seesaw", -2542.0, 5356.5, 55), ("furniture/spring_rider", -2544.5, 5360.0, 55),
                          ("furniture/swing", -2539.5, 5359.5, 235)]:
        if ok(x, y): yield nm, x, y, zz(x, y), rot, 1.0
    # benches: around the playgrounds, at the slab doors, in the garage yard
    for nm, x, y, rot in [("furniture/bench", -2578.5, 5388.5, 130), ("furniture/bench", -2586.0, 5399.5, 205),
                          ("furniture/bench", -2538.5, 5354.5, 55), ("furniture/bench", -2545.0, 5361.0, 235),
                          ("furniture/bench_iron", -2472.0, 5229.0, 125), ("furniture/bench_iron", -2590.0, 5313.0, 55),
                          ("furniture/bench_iron", -2566.0, 5341.0, 55), ("furniture/bench", -2447.0, 5350.0, 53),
                          ("furniture/bench", -2516.0, 5322.0, 235)]:
        if ok(x, y): yield nm, x, y, zz(x, y), rot, 1.0
    # bins: garage yard, slab doors, playgrounds
    for nm, x, y in [("furniture/bin_steel", -2448.5, 5345.0), ("furniture/bin_steel", -2451.0, 5366.5),
                     ("furniture/bin_steel", -2512.0, 5320.0), ("furniture/bin_steel", -2475.0, 5227.0),
                     ("furniture/bin_steel", -2579.0, 5394.0), ("furniture/bin_steel", -2592.0, 5287.0)]:
        if ok(x, y): yield nm, x, y, zz(x, y), 0, 1.0
    # recycling pairs at the two mapped points
    for nm, x, y, rot in [("furniture/container", -2519.0, 5367.6, 55), ("furniture/container_green", -2517.8, 5368.6, 55),
                          ("furniture/container", -2561.9, 5381.3, 135), ("furniture/container_green", -2560.7, 5382.3, 135)]:
        if ok(x, y): yield nm, x, y, z(x, y), rot, 1.0
    # the mapped stop without shelter: sign pole and a bin
    for nm, x, y, rot in [("furniture/bus_sign", -2597.3, 5231.1, 53.6), ("furniture/bin_steel", -2596.0, 5232.5, 0)]:
        if ok(x, y): yield nm, x, y, z(x, y), rot, 1.0
    # a table by the big playground; bikes and a couple of cars in the garage yard
    for nm, x, y, rot in [("furniture/picnic_table", -2577.0, 5398.5, 20), ("furniture/bike_rack", -2592.0, 5285.0, 55),
                          ("vehicles/punto", -2446.0, 5343.0, 53), ("vehicles/wagon", -2453.0, 5368.0, 53)]:
        if ok(x, y): yield nm, x, y, z(x, y), rot, 1.0
    # lamps in the courtyards and the garage yard
    for x, y in [(-2540, 5318), (-2560, 5352), (-2450, 5346), (-2470, 5234), (-2580, 5390)]:
        if ok(x, y): yield "lights/lamp_park", x, y, zz(x, y), 0, 1.0