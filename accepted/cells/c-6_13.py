"""c-6_13 (Овча купел 1, east end): the 9-storey 412 slab, 413/415/416 rows, the new 7-storey
block and the construction site by the service road. Worn desire lines from every staircase,
a gravel approach and benches at the two football pitches, the waste corner with containers,
site hoarding around the construction plot (west and north sides, the road closes the south).
Lod 1: nothing."""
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
SHEET = ("#7c8286", "#6e7d84", "#8d8578", "#77807a")

ENT = {
    "412n": ([(-2882.7, 977.8), (-2864.1, 980.7), (-2842.5, 985.0)], (-0.15, 0.99), 7.0),
    "412e": ([(-2898.1, 976.4), (-2913.2, 987.2), (-2928.3, 997.9), (-2942.9, 1008.2), (-2957.3, 1018.3), (-2972.1, 1028.9), (-2987.5, 1039.6)], (0.58, 0.82), 7.0),
    "413": ([(-2905.9, 1068.3), (-2925.7, 1077.8), (-2941.1, 1088.1), (-2959.1, 1101.8)], (0.56, 0.83), 7.0),
    "415": ([(-2868.0, 1122.6), (-2847.6, 1130.7), (-2824.8, 1135.6)], (-0.21, 0.98), 7.0),
    "416": ([(-2919.8, 1124.4), (-2938.2, 1136.9), (-2955.8, 1144.5), (-2971.1, 1154.9), (-2988.7, 1164.1)], (0.56, 0.83), 7.0),
    "416w": ([(-2988.7, 1164.1), (-2994.0, 1185.0)], (0.98, 0.19), 6.0),
}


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


def _hoard(m, r, a, b, cut, bx):
    """2 m site hoarding: sheet panels on posts, a to b in 2.5 m steps"""
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    ang = math.degrees(math.atan2(d[1], d[0]))
    n = max(1, int(round(L / 2.5)))
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        p = a + d * ((t0 + t1) / 2)
        z = ground(p[0], p[1])
        m.box("metal", (p[0], p[1], z + .95), (L / n - .1, .06, 1.9), ang, r.choice(SHEET))
        q = a + d * t0
        m.box("metal_dark", (q[0], q[1], ground(q[0], q[1]) + 1.0), (.1, .1, 2.0), 0, "#4a4d50")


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
    # --- links: east corridor 412 -> 415, rows joined, pitch approach
    _track(m, r, [(-2842, 991), (-2840, 1020), (-2838, 1060), (-2840, 1100), (-2846, 1118)], 2.0, cut, bx)
    _track(m, r, [(-2955, 1107), (-2940, 1112), (-2922, 1126)], 2.0, cut, bx)          # 413 W -> 416
    _track(m, r, [(-2984, 1170), (-2983, 1165)], 1.8, cut, bx, gravel=False)
    _track(m, r, [(-2820, 1138), (-2810, 1148), (-2812, 1154)], 2.0, cut, bx)          # 415 -> pitch
    _track(m, r, [(-2998, 1057), (-2999, 1070)], 1.8, cut, bx, gravel=False)           # 412 W end -> footway
    # --- waste corner and pitch apron on gravel
    for cx, cy in ((-2809, 1156), (-2812, 1157)):
        g = Point(cx, cy).buffer(3.2).intersection(bx).difference(cut)
        if not g.is_empty:
            m.drape("gravel", g, .08, 3, r.choice(GRAVEL))
    # --- site hoarding: west and north sides of the construction plot (south is the road)
    _hoard(m, r, (-2836, 1006), (-2836, 1036), cut, bx)
    _hoard(m, r, (-2833, 1037), (-2820, 1037), cut, bx)
    _hoard(m, r, (-2812, 1037), (-2802, 1037), cut, bx)


def place(cell):
    s = surfaces(cell)
    bs = [shapely.Polygon(b["ring"]) for b in D.in_cell("buildings", cell) if shapely.Polygon(b["ring"]).is_valid]
    r = rng(cell, "props")

    def z(x, y):
        p = Point(x, y)
        dz = .06
        for k in ("pavement", "path_paved", "cycleway"):
            g = s.get(k)
            if g is not None and g.contains(p): dz = .13; break
        return ground(x, y) + dz

    def ok(x, y):
        if R.in_lane(x, y, .4): return False
        p = Point(x, y)
        return not any(q.buffer(.6).contains(p) for q in bs)

    # benches: pitch side, courts
    for x, y, rot in ((-2816, 1150, 200), (-2810, 1162, 180), (-2870, 984, 350), (-2848, 988, 350),
                      (-2852, 1128, 350), (-2916, 1076, 124)):
        if ok(x, y): yield "furniture/bench", x, y, z(x, y), rot + r.uniform(-6, 6), 1.0
    # waste corner: two containers + bells + bags
    if ok(-2808, 1155):
        yield "furniture/container", -2808, 1155, z(-2808, 1155), 90, 1.0
        yield "furniture/trashbag", -2807, 1153.5, z(-2807, 1153.5), r.uniform(0, 360), 1.0
    if ok(-2806, 1158): yield "furniture/container_green", -2806, 1158, z(-2806, 1158), 90, 1.0
    if ok(-2806, 1152): yield "furniture/bell_green", -2806, 1152, z(-2806, 1152), 90, 1.0
    # containers at the row ends
    for x, y, rot in ((-2996, 1052, 125), (-2998, 1168, 124), (-2957, 1104, 124)):
        if ok(x, y):
            yield "furniture/container", x, y, z(x, y), rot + r.uniform(-5, 5), 1.0
            if r.random() < .6: yield "furniture/trashbag", x + 1.1, y + .5, z(x, y), r.uniform(0, 360), 1.0
    if ok(-2955, 1106): yield "furniture/bell_blue", -2955, 1106, z(-2955, 1106), 124, 1.0
    for x, y, rot in ((-2882, 980, 350), (-2919, 1127, 124), (-2868, 1125, 350)):
        if ok(x, y): yield "furniture/bin_steel", x, y, z(x, y), rot + r.uniform(-10, 10), 1.0
    # shrubs: new block and the 415 front
    for x, y in ((-2884, 1062), (-2878, 1060), (-2856, 1096), (-2850, 1094), (-2840, 1132), (-2830, 1135)):
        if ok(x, y): yield r.choice(("trees/shrub", "trees/shrub_b")), x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.8, 1.2)