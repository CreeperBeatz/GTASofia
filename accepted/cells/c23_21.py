"""c23_21 - Krasno Selo old town (Vazrazhdane East).

The generic modules build the buildings and the streets. This file fills what they
leave empty, the way a neighbour who lives there knows it:
  * the fenced yard of the kindergarten DG 104 "Moyat svet" (Veslets 31):
    paved path from the gate, sand box, slide, swings, benches,
  * the gate courtyard between Tsar Simeon 82 and Struma 2: worn gravel path off
    the service lane, clothes line, a small fenced garden, a shed, a bench,
  * the garage-cooperative yard behind Struma 3: gravel path, two fenced
    vegetable plots (people here really keep them),
  * the side courts of the old Tsar Simeon houses: worn paths, clothes lines,
    a wooden shed, low wire fences around the front gardens.
All heights come from ground(x, y); nothing stands in a traffic lane or inside a
building. lod 1 gets nothing (far views keep the plain ground).
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as shbox
from ks import ground, rng, surfaces

# ------------------------------------------------------------------ sizes (m)
POST, POST_H = .08, 1.15            # wire-fence post
KG_POST_H = 1.35                    # kindergarten fence, a little higher
RAIL_T = .05                        # rail / wire thickness
CLOTH_H = 1.8                       # clothes-line posts
SAND = (3.0, 2.2)                   # sand box, along x
SHED = (2.6, 2.2, 2.3)              # wooden shed: length, width, wall height
GARDEN_H = .9                       # low garden fence


# ------------------------------------------------------------------ helpers
def _sf(cell):
    return surfaces(cell)


def _on(sf, x, y, classes):
    p = Point(x, y)
    for k in classes:
        g = sf.get(k)
        if g is not None and shapely.covers(g, p):
            return True
    return False


def _z(x, y):
    return float(ground(x, y))


def _strip(m, mat, a, b, w, dz, step=2.0, color=None):
    """A worn path: a strip polygon of width w from a to b, draped on the ground."""
    ln = LineString([a, b])
    g = ln.buffer(w / 2, cap_style=2, join_style=2).intersection(
        shbox(2801, 2601, 2999, 2799))
    m.drape(mat, g, dz, step=step, color=color)


def _post(m, x, y, h, mat="metal_dark", t=POST, color="#636864"):
    z = _z(x, y)
    m.box(mat, (x, y, z + h / 2), (t, t, h), color=color)


def _rail(m, a, b, z, t=RAIL_T, mat="metal_dark", color="#4c514e"):
    """One horizontal rail (or wire) from a to b at height z above ground."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    if L < .05:
        return
    rot = math.degrees(math.atan2(dy, dx))
    m.box(mat, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z), (L, t, t), rot=rot, color=color)


def _wire_fence(m, pts, h=GARDEN_H, posts=2.2, wires=3, gate=None, mat="metal_dark"):
    """Low wire fence along a polyline; gate = (index, t0, t1) leaves a gap on
    segment `index` between fractions t0..t1."""
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.dist(a, b)
        n = max(1, round(L / posts))
        za, zb = _z(*a), _z(*b)
        seg = [(0.0, 0.0)] if gate is None or gate[0] != i else \
              [(0.0, gate[1]), (gate[2], 1.0)]
        for (t0, t1) in seg:
            if t1 - t0 < .02:
                continue
            p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
            p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            zs0, zs1 = za + (zb - za) * t0, za + (zb - za) * t1
            k = max(1, round(L * (t1 - t0) / posts))
            for j in range(k + 1):
                t = t0 + (t1 - t0) * j / k
                x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                _post(m, x, y, h + .1, mat)
            for f in (.35, .7, 1.0) if wires >= 3 else (.45, .95):
                _rail(m, p0, p1, (zs0 + zs1) / 2 + (h - .12) * f, t=RAIL_T, mat=mat)


def _clothesline(m, pts):
    """posts + sagging wires through a list of (x, y) anchor points."""
    for (x, y) in pts:
        _post(m, x, y, CLOTH_H, t=.07)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        za, zb = _z(*a) + CLOTH_H - .08, _z(*b) + CLOTH_H - .08
        n = 5
        q = []
        for k in range(n + 1):
            t = k / n
            q.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                      za + (zb - za) * t - .18 * math.sin(math.pi * t)))
        for k in range(n):
            p0, p1 = q[k], q[k + 1]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dy, p1[2] - p0[2])
            # thin box wire: a flat ribbon would be invisible edge-on from eye level
            m.box("metal_dark", ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (p0[2] + p1[2]) / 2),
                  (L, .045, .045), rot=math.degrees(math.atan2(dy, dx)), color="#4c514e")


def _shed(m, x, y, rot=0.0):
    """A old wooden shed of a Sofia courtyard: plank walls, single-slope roof."""
    L, W, H = SHED
    z = _z(x, y)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def P(u, v):
        return (x + u * c - v * s, y + u * s + v * c)
    # walls as a prism
    ring = [P(-L / 2, -W / 2), P(L / 2, -W / 2), P(L / 2, W / 2), P(-L / 2, W / 2)]
    m.prism("wood", ring, z, z + H, color="#75654f")
    # lean-to roof, higher at the back
    r = m
    a0, a1 = P(-L / 2 - .15, W / 2 + .15), P(L / 2 + .15, W / 2 + .15)
    b0, b1 = P(-L / 2 - .15, -W / 2 - .25), P(L / 2 + .15, -W / 2 - .25)
    za, zb = z + H + .75, z + H - .05
    r.tri("roof_metal", [(*a0, za), (*a1, za), (*b1, zb), (*a0, za), (*b1, zb), (*b0, zb)],
          color="#6e6d69")
    # gable ends
    for (p, q, zz) in ((a0, b0, None), (a1, b1, None)):
        r.tri("wood", [(*p, z), (*q, z), (*q, zb), (*p, z), (*q, zb), (*p, za)], color="#75654f")


def _sandbox(m, x, y, rot=0.0):
    """Wood frame sand box with sand inside."""
    L, W = SAND
    z = _z(x, y)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def P(u, v):
        return (x + u * c - v * s, y + u * s + v * c)
    t = .06
    H = .3
    for (a, b) in ((P(-L / 2, -W / 2), P(L / 2, -W / 2)), (P(-L / 2, W / 2), P(L / 2, W / 2)),
                   (P(-L / 2, -W / 2), P(-L / 2, W / 2)), (P(L / 2, -W / 2), P(L / 2, W / 2))):
        dx, dy = b[0] - a[0], b[1] - a[1]
        Lg = math.hypot(dx, dy)
        rot_d = math.degrees(math.atan2(dy, dx))
        m.box("wood", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + H / 2), (Lg, t, H), rot=rot_d, color="#96754e")
    m.polygon("sand", [P(-L / 2 + t, -W / 2 + t), P(L / 2 - t, -W / 2 + t),
                       P(L / 2 - t, W / 2 - t), P(-L / 2 + t, W / 2 - t)], z + .12)


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    r = rng(cell, "details")

    # ============ 1. kindergarten DG 104 "Moyat svet", Veslets 31 ============
    # plot: (2979, 2702) - (3005, 2702) - (3001, 2737) - (2974.5, 2733);
    # the building covers the north, m2299022711 stands in the middle.
    # fence along the street (south) and the east plot edge, gate at the west.
    _wire_fence(m, [(2979.6, 2704.6), (2999.6, 2704.3)], h=KG_POST_H, posts=2.4,
                gate=(0, .02, .16))                                   # gate near the west end
    _wire_fence(m, [(2999.6, 2704.3), (2997.6, 2735.0)], h=KG_POST_H, posts=2.4)
    # paved path from the gate to the kindergarten door
    _strip(m, "paving", (2980.6, 2705.0), (2983.0, 2712.0), 1.6, .13)
    _strip(m, "paving", (2983.0, 2712.0), (2986.0, 2718.5), 1.6, .13)
    # sand box and a bench by the path
    _sandbox(m, 2982.2, 2708.2, rot=8)
    # little bushes along the fence (leaf cards, two crossed quads each)
    for (bx, by) in ((2990.5, 2705.4), (2994.0, 2705.3), (2998.6, 2708.5), (2998.0, 2716.0)):
        z = _z(bx, by)
        for k, a in enumerate((0.0, 1.05)):
            w = .55
            m.tri("leaf", [(bx - w * math.cos(a), by - w * math.sin(a), z),
                           (bx + w * math.cos(a), by + w * math.sin(a), z),
                           (bx + w * math.cos(a) * .3, by + w * math.sin(a) * .3, z + .8),
                           (bx - w * math.cos(a), by - w * math.sin(a), z),
                           (bx + w * math.cos(a) * .3, by + w * math.sin(a) * .3, z + .8),
                           (bx - w * math.cos(a) * .3, by - w * math.sin(a) * .3, z + .8)],
                  uv=[(0, 0), (1, 0), (.5, 1), (0, 0), (.5, 1), (.5, 1)])

    # ==== 2. gate courtyard between Tsar Simeon 82 and Struma 2 (2844-2909, 2633-2697)
    # the service lane ends at (2884, 2658); a worn path leads off it.
    _strip(m, "gravel", (2885.5, 2657.0), (2890.0, 2663.0), 1.8, .07, color="#8f887c")
    _strip(m, "gravel", (2890.0, 2663.0), (2893.0, 2669.0), 1.8, .07, color="#8f887c")
    _strip(m, "gravel", (2890.0, 2663.0), (2884.0, 2670.0), 1.4, .07, color="#8f887c")
    _strip(m, "gravel", (2882.0, 2668.5), (2891.5, 2666.5), 1.4, .07, color="#8f887c")
    # clothes line between two posts, a bench and a shed by the path
    _clothesline(m, [(2882.0, 2671.0), (2887.0, 2675.5), (2892.0, 2673.0)])
    _shed(m, 2891.0, 2684.0, rot=112)
    # small fenced garden with flowers, kept by one of the flats
    _wire_fence(m, [(2894.5, 2649.0), (2901.5, 2650.0), (2901.0, 2655.5), (2894.0, 2654.5), (2894.5, 2649.0)],
                h=GARDEN_H, posts=1.8, wires=3, gate=(3, .3, .8))
    m.drape("soil", shbox(2894.8, 2649.6, 2901.0, 2654.8), .09, step=2, color="#7a6a52")
    for (fx, fy) in ((2896.0, 2651.0), (2898.5, 2652.5), (2900.0, 2650.8), (2897.0, 2653.5)):
        z = _z(fx, fy)
        m.tri("leaf", [(fx - .3, fy, z), (fx + .3, fy, z), (fx, fy, z + .55),
                       (fx - .3, fy, z), (fx, fy, z + .55), (fx, fy, z + .55)],
              color="#c96a6a", uv=[(0, 0), (1, 0), (.5, 1), (0, 0), (.5, 1), (.5, 1)])

    # ==== 3. garage-cooperative yard behind Struma 3 (2861-2917, 2737-2800)
    _strip(m, "gravel", (2903.5, 2752.0), (2903.0, 2768.0), 1.6, .06, color="#8f887c")
    _strip(m, "gravel", (2903.0, 2768.0), (2889.0, 2775.5), 1.6, .06, color="#8f887c")
    _strip(m, "gravel", (2889.0, 2775.5), (2874.0, 2773.0), 1.4, .06, color="#8f887c")
    # two fenced vegetable plots behind the garage
    for (gx0, gy0, gx1, gy1, rot) in ((2878.0, 2777.0, 2888.0, 2785.0, 4), (2890.0, 2779.0, 2900.0, 2787.0, -3)):
        _wire_fence(m, [(gx0, gy0), (gx1, gy0 + rot * .1), (gx1, gy1), (gx0, gy1 - rot * .1), (gx0, gy0)],
                    h=.8, posts=2.0, wires=2, gate=(0, .4, .7))
        m.drape("soil", shbox(gx0 + .3, gy0 + .3, gx1 - .3, gy1 - .3), .15, step=2, color="#7a6a52")

    # ==== 4. side courts of the old Tsar Simeon houses (2942-2996, 2632-2652)
    # court between Tsar Simeon 76 and 72
    _strip(m, "gravel", (2950.0, 2633.0), (2950.5, 2641.0), 1.3, .06, color="#8f887c")
    _clothesline(m, [(2946.5, 2638.5), (2952.0, 2641.0), (2957.0, 2637.5)])
    _shed(m, 2953.0, 2645.5, rot=-78)
    # low wire fence around a front garden, gate to the court
    _wire_fence(m, [(2966.0, 2636.5), (2975.5, 2637.5), (2975.0, 2644.0), (2966.5, 2643.0), (2966.0, 2636.5)],
                h=GARDEN_H, posts=1.8, wires=3, gate=(3, .2, .6))
    m.drape("grass", shbox(2966.6, 2637.2, 2974.8, 2643.2), .07, step=2)
    # (east of the service lane the 8-floor panel w1353914218 and the
    # 2-floor houses leave no open ground - nothing goes there)
    # a couple of bins by the court entrance, where the blocks meet the lane
    m.box("metal_dark", (2886.8, 2655.5, _z(2886.8, 2655.5) + .55), (1.1, 1.0, 1.1), rot=15, color="#6d7a70")


# ------------------------------------------------------------------ props
def place(cell):
    sf = _sf(cell)
    PAVE = ("pavement", "path_paved")

    def zz(x, y):
        return _z(x, y) + (.13 if _on(sf, x, y, PAVE) else .0)

    # kindergarten: play equipment and seats (props modules own these)
    yield "furniture/slide", 2980.8, 2713.5, zz(2980.8, 2713.5), 200, 1.0
    yield "furniture/swing", 2996.8, 2709.5, zz(2996.8, 2709.5), 90, 1.0
    yield "furniture/spring_rider", 2983.6, 2716.5, zz(2983.6, 2716.5), 250, 1.0
    yield "furniture/bench", 2985.5, 2718.8, zz(2985.5, 2718.8), 178, .95
    yield "furniture/bench_iron", 2991.0, 2705.6, zz(2991.0, 2705.6), 182, .95
    yield "furniture/bike_rack", 2979.9, 2706.8, zz(2979.9, 2706.8), 95, 1.0
    # courtyard: one bench under the trees by the path
    yield "furniture/bench_iron", 2888.5, 2667.0, zz(2888.5, 2667.0), 300, .95
    # garage yard: a bench by the vegetable plots
    yield "furniture/bench", 2884.0, 2770.0, zz(2884.0, 2770.0), 350, .95