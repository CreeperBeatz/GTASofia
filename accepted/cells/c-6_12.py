"""c-6_12 (Овча купел 1, middle): the 9-storey 405 slab, four 6-storey rows (406/407/408/410)
and a little village of one-storey houses by the garage. Worn desire lines from every
staircase to a parallel footpath, the playground (sand pad, equipment) in the court between
405 and 407, kitchen gardens by the houses, containers at the row ends. Lod 1: nothing."""
import math
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

SOIL = ("#a29a8a", "#9a9282", "#a69d8c", "#928a7a")
GRAVEL = ("#b6b2aa", "#aca8a0", "#beb9b1")
PAVE = ("#a8a49c", "#9e9a92", "#b0aca4")

# staircase entrances and outward normals
ENT = {
    "405n": ([(-2871.2, 785.6), (-2853.0, 789.2), (-2834.5, 792.9), (-2812.9, 798.1)], (-0.20, 0.98), 7.0),
    "405e": ([(-2889.8, 782.4), (-2904.6, 793.2), (-2919.3, 803.2), (-2934.8, 813.7), (-2949.2, 823.5), (-2967.4, 837.3)], (0.56, 0.83), 7.0),
    "407": ([(-2875.2, 883.4), (-2901.1, 883.9)], (-0.17, 0.99), 7.0),
    "406": ([(-2949.6, 892.3), (-2967.5, 905.4), (-2982.6, 921.5)], (0.59, 0.81), 7.0),
    "410n": ([(-2888.5, 925.9), (-2870.4, 928.7), (-2848.0, 932.2)], (-0.15, 0.99), 7.0),
    "410e": ([(-2906.6, 923.9), (-2925.4, 935.6)], (0.59, 0.81), 7.0),
    "409": ([(-2955.3, 956.9), (-2973.8, 969.4), (-2988.5, 979.5)], (0.56, 0.83), 7.0),
}
PLAY = (-2875, 842)          # the playground point from the map data


def _ang(n):
    d = (n[1], -n[0])
    return math.degrees(math.atan2(d[1], d[0]))


def _roads_cut(cell, bx):
    ls = []
    for r in D.in_cell("roads", cell):
        if r["kind"] == "steps" or r.get("bridge") or r.get("tunnel"): continue
        ls.append(LineString([tuple(p[:2]) for p in r["pts"]]).buffer(float(r.get("width") or 4) / 2 + .25, cap_style=2))
    g = unary_union(ls) if ls else None
    return g.intersection(bx) if g is not None else None


def _track(m, r, pts, w, cut, bx, gravel=True):
    if len(pts) < 2: return
    L = float(np.hypot(pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]))
    if L < 3: return
    line = LineString(pts)
    for mat, ww, dz, tints in (("soil", w / 2, .08, SOIL), ("gravel", w * .28, .105, GRAVEL)):
        g = line.buffer(ww, cap_style=2).intersection(bx).difference(cut)
        if g.is_empty: continue
        for p in ([g] if g.geom_type == "Polygon" else list(g.geoms)):
            if p.geom_type == "Polygon" and p.area >= .4:
                m.drape(mat, p, dz, 3, r.choice(tints))


def _pad(m, r, x, y, ang, lx=3.2, ly=2.4):
    p = affinity.rotate(affinity.translate(sbox(-lx / 2, -ly / 2, lx / 2, ly / 2), x, y), ang, origin=(x, y))
    m.drape("paving_slab", p, .13, 3, r.choice(PAVE))


def build(cell, m, lod):
    if lod: return
    bx = cell_box(cell)
    cut = _roads_cut(cell, bx)
    r = rng(cell, "paths")
    # --- concrete pads + spurs + parallel desire lines along every row
    keep = bx.buffer(.5)
    for row, (ents, n, off) in ENT.items():
        ang = _ang(n)
        line_pts = []
        for (x, y) in ents:
            if not keep.contains(Point(x, y)): continue
            _pad(m, r, x + n[0] * 1.7, y + n[1] * 1.7, ang)
            _track(m, rng(cell, "spur", x), [(x + n[0] * 2.6, y + n[1] * 2.6), (x + n[0] * off, y + n[1] * off)], 1.7, cut, bx, gravel=False)
            line_pts.append((x + n[0] * off, y + n[1] * off))
        _track(m, r, line_pts, 2.2, cut, bx)
    # --- links between the courts
    _track(m, r, [(-2814, 804), (-2808, 822), (-2806, 840)], 2.0, cut, bx)          # 405 N E end -> village
    _track(m, r, [(-2964, 843), (-2952, 870), (-2949, 892)], 2.0, cut, bx)          # 405 E end -> 406 W end
    _track(m, r, [(-2874, 890), (-2900, 891), (-2908, 897), (-2910, 929)], 2.0, cut, bx)   # 407 -> 410
    _track(m, r, [(-2848, 938), (-2830, 920), (-2826, 872)], 2.0, cut, bx)          # 410 E -> village N
    _track(m, r, [(-2951, 963), (-2969, 975), (-2984, 985), (-2998, 997)], 2.2, cut, bx)   # 409 line
    # --- the village by the garage: footpath + garden beds
    _track(m, r, [(-2806, 840), (-2816, 838), (-2826, 846), (-2835, 856), (-2846, 860)], 2.2, cut, bx)
    _track(m, r, [(-2826, 846), (-2828, 878), (-2830, 920)], 1.8, cut, bx, gravel=False)
    for hx, hy in ((-2825, 845), (-2835, 856), (-2827, 863), (-2813, 833)):
        g = sbox(hx - 2.5, hy - 4.6, hx + 2.5, hy - 2.6).intersection(bx).difference(cut)
        if not g.is_empty:
            m.drape("soil", g, .08, 3, r.choice(SOIL))
    # --- gravel apron in front of the garage row
    g = sbox(-2931, 820, -2916, 828).intersection(bx).difference(cut)
    if not g.is_empty:
        m.drape("gravel", g, .08, 3, r.choice(GRAVEL))
    # --- playground: sand pad with a worn ring around it
    px, py = PLAY
    sand = Point(px, py).buffer(7.5, resolution=12)
    ring = Point(px, py).buffer(9.0, resolution=12).difference(sand)
    for g in ([ring] if ring.geom_type == "Polygon" else list(ring.geoms)):
        if g.geom_type == "Polygon" and g.area > .4:
            m.drape("soil", g.intersection(bx).difference(cut), .08, 3, r.choice(SOIL))
    m.drape("sand", sand.intersection(bx).difference(cut), .08, 2, "#cbb894")
    _track(m, r, [(-2867, 842), (-2852, 846), (-2846, 860)], 1.8, cut, bx, gravel=False)   # playground -> village
    _track(m, r, [(-2883, 846), (-2890, 860), (-2895, 866)], 1.8, cut, bx, gravel=False)   # playground -> 407 S


def place(cell):
    s = surfaces(cell)
    bs = [shapely.Polygon(b["ring"]) for b in D.in_cell("buildings", cell) if shapely.Polygon(b["ring"]).is_valid]
    r = rng(cell, "props")
    px, py = PLAY

    def z(x, y, on_sand=False):
        p = Point(x, y)
        if on_sand: return ground(x, y) + .08
        dz = .06
        for k in ("pavement", "path_paved", "cycleway"):
            g = s.get(k)
            if g is not None and g.contains(p): dz = .13; break
        return ground(x, y) + dz

    def ok(x, y):
        if R.in_lane(x, y, .4): return False
        p = Point(x, y)
        return not any(q.buffer(.6).contains(p) for q in bs)

    # playground equipment around the sand
    for name, x, y, rot in (("swing", px - 3, py - 1, 20), ("slide", px + 4, py + 2, 200),
                            ("climbing_frame", px - 3, py + 4, 90), ("seesaw", px + 5, py - 4, 10),
                            ("spring_rider", px - 6, py + 1, 300)):
        if ok(x, y): yield "furniture/" + name, x, y, z(x, y, True), rot, 1.0
    if ok(px + 8, py - 6): yield "furniture/bench", px + 8, py - 6, z(px + 8, py - 6), 10, 1.0
    # benches in the courts
    for x, y, rot in ((-2875, 890, 350), (-2899, 890, 350), (-2870, 933, 350), (-2860, 795, 350)):
        if ok(x, y): yield "furniture/bench", x, y, z(x, y), rot + r.uniform(-6, 6), 1.0
    # waste containers at the row ends + recycling bells
    for x, y, rot in ((-2968, 841, 123), (-2994, 893, 123), (-2988, 972, 124), (-2822, 842, 90)):
        if ok(x, y):
            yield "furniture/container", x, y, z(x, y), rot + r.uniform(-5, 5), 1.0
            if r.random() < .7: yield "furniture/trashbag", x + 1.1, y + .5, z(x, y), r.uniform(0, 360), 1.0
    if ok(-2966, 843): yield "furniture/bell_green", -2966, 843, z(-2966, 843), 123, 1.0
    if ok(-2992, 895): yield "furniture/bell_blue", -2992, 895, z(-2992, 895), 123, 1.0
    for x, y, rot in ((-2871, 788, 101), (-2888, 928, 101), (-2949, 895, 123), (-2901, 886, 350)):
        if ok(x, y): yield "furniture/bin_steel", x, y, z(x, y), rot + r.uniform(-10, 10), 1.0
    # kitchen gardens and court shrubs
    for x, y in ((-2828, 848), (-2824, 846), (-2833, 852), (-2837, 858), (-2830, 860), (-2825, 862),
                 (-2816, 836), (-2812, 838), (-2860, 930), (-2852, 933)):
        if ok(x, y): yield r.choice(("trees/shrub", "trees/shrub_b")), x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.8, 1.2)