"""c-6_11 (Овча купел 1, west end): three panel rows (401/402/404) around the old village houses
on 761-ва. Worn desire lines between the staircase entrances, concrete pads at the doors,
village footpaths and kitchen-garden beds between the 1940s-60s houses, benches and waste
containers at the row ends. South is the wooded slope - left alone. Lod 1: nothing."""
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

# staircase entrances (world x, y) and outward normal, from the map data
N_A = (0.53, 0.85)          # rows running SW-NE (870, 872)
N_B = (-0.20, 0.98)         # east row (873), facing NNE
ENT = {
    "870": [(-2925.2, 700.4), (-2946.4, 708.6), (-2961.8, 718.2), (-2979.4, 731.0)],
    "872": [(-2904.7, 737.8), (-2925.2, 746.7), (-2941.0, 756.5), (-2956.8, 766.2), (-2977.6, 775.1)],
    "873": [(-2849.0, 736.2), (-2827.8, 744.3), (-2805.9, 748.7)],
}
ROW_N = {"870": N_A, "872": N_A, "873": N_B}


def _ang(n):
    d = (n[1], -n[0])                       # edge direction, counter-clockwise from the normal
    return math.degrees(math.atan2(d[1], d[0]))


def _roads_cut(cell, bx):
    ls = []
    for r in D.in_cell("roads", cell):
        if r["kind"] == "steps" or r.get("bridge") or r.get("tunnel"): continue
        ls.append(LineString([tuple(p[:2]) for p in r["pts"]]).buffer(float(r.get("width") or 4) / 2 + .25, cap_style=2))
    g = unary_union(ls) if ls else None
    return g.intersection(bx) if g is not None else None


def _track(m, r, pts, w, cut, bx, gravel=True):
    """a worn dirt track: soil with a gravel wheel core, gently crooked; clipped to the cell
    and kept off the carriageways."""
    if len(pts) < 2: return
    a = np.asarray(pts[0], float); b = np.asarray(pts[-1], float)
    L = float(np.hypot(*(b - a)))
    if L < 3: return
    k = max(2, int(L / 8))
    line = LineString(pts)
    for mat, ww, dz, tints in (("soil", w / 2, .08, SOIL), ("gravel", w * .28, .105, GRAVEL)):
        g = line.buffer(ww, cap_style=2).intersection(bx).difference(cut)
        if g.is_empty: continue
        for p in ([g] if g.geom_type == "Polygon" else list(g.geoms)):
            if p.geom_type == "Polygon" and p.area >= .4:
                m.drape(mat, p, dz, 3, r.choice(tints))


def _pad(m, r, x, y, ang, lx=3.2, ly=2.4):
    """concrete pad in front of a staircase entrance"""
    p = affinity.rotate(affinity.translate(sbox(-lx / 2, -ly / 2, lx / 2, ly / 2), x, y), ang, origin=(x, y))
    m.drape("paving_slab", p, .13, 3, r.choice(PAVE))


def build(cell, m, lod):
    if lod: return
    bx = cell_box(cell)
    cut = _roads_cut(cell, bx)
    r = rng(cell, "paths")
    # --- concrete pads at every staircase + a worn spur to the parallel desire line
    keep = bx.buffer(.5)
    for row, ents in ENT.items():
        n = ROW_N[row]; ang = _ang(n)
        off = {"870": 7.5, "872": 8.0, "873": 6.0}[row]
        line_pts = []
        for (x, y) in ents:
            if not keep.contains(Point(x, y)): continue
            _pad(m, r, x + n[0] * 1.7, y + n[1] * 1.7, ang)
            _track(m, rng(cell, "spur", x), [(x + n[0] * 2.6, y + n[1] * 2.6), (x + n[0] * off, y + n[1] * off)], 1.7, cut, bx, gravel=False)
            line_pts.append((x + n[0] * off, y + n[1] * off))
        _track(m, r, line_pts, 2.2, cut, bx)
    # --- links between the rows (desire lines across the courts)
    _track(m, r, [(-2975, 738), (-2974, 760), (-2973, 782)], 2.0, cut, bx)          # 870 W end -> 872 W end
    _track(m, r, [(-2900, 745), (-2875, 741), (-2852, 742)], 2.0, cut, bx)          # 872 E end -> 873 W end
    _track(m, r, [(-2807, 755), (-2803, 760)], 1.8, cut, bx, gravel=False)          # 873 E end -> parking
    _track(m, r, [(-2975, 738), (-2984, 742)], 1.8, cut, bx, gravel=False)          # 870 W end -> footway
    # --- the old village: footpaths between the houses
    main = [(-2949, 657), (-2935, 650), (-2925, 642), (-2908, 650), (-2893, 640), (-2880, 644)]
    east = [(-2880, 644), (-2870, 660), (-2866, 690), (-2862, 697), (-2845, 699), (-2835, 699)]
    _track(m, r, main, 2.6, cut, bx)
    _track(m, r, east, 2.4, cut, bx)
    for p0, p1 in (((-2925, 642), (-2925, 628)), ((-2908, 650), (-2901, 656)), ((-2835, 699), (-2826, 684)),
                   ((-2826, 684), (-2812, 660)), ((-2812, 660), (-2806, 644))):
        _track(m, r, [p0, p1], 1.8, cut, bx, gravel=False)
    _track(m, r, [(-2835, 699), (-2842, 716), (-2848, 732)], 2.0, cut, bx)          # village -> 873
    # --- kitchen-garden beds in front of the village houses
    for hx, hy in ((-2928, 636), (-2920, 636), (-2905, 646), (-2896, 646), (-2890, 636), (-2866, 686), (-2857, 692), (-2841, 695)):
        g = sbox(hx - 2.5, hy - 2.0, hx + 2.5, hy + 2.0).intersection(bx).difference(cut)
        if not g.is_empty:
            m.drape("soil", g, .08, 3, r.choice(SOIL))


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

    for x, y, rot in ((-2942, 713, 58), (-2972, 735, 58), (-2917, 750, 58), (-2948, 761, 58),
                      (-2846, 745, 101), (-2889, 645, 150)):
        if ok(x, y): yield "furniture/bench", x, y, z(x, y), rot + r.uniform(-6, 6), 1.0
    for x, y, rot in ((-2988, 704, 58), (-2994, 772, 58), (-2807, 750, 101), (-2921, 638, 160)):
        if ok(x, y):
            yield "furniture/container", x, y, z(x, y), rot + r.uniform(-5, 5), 1.0
            if r.random() < .7: yield "furniture/trashbag", x + 1.1, y + .5, z(x, y), r.uniform(0, 360), 1.0
    for x, y, rot in ((-2925, 703, 58), (-2905, 740, 58), (-2849, 738, 101), (-2901, 655, 120)):
        if ok(x, y): yield "furniture/bin_steel", x, y, z(x, y), rot + r.uniform(-10, 10), 1.0
    if ok(-2885, 648): yield "furniture/picnic_table", -2885, 648, z(-2885, 648), 30, 1.0
    for x, y in ((-2931, 636), (-2927, 630), (-2920, 644), (-2905, 655), (-2896, 644), (-2890, 646),
                 (-2875, 684), (-2858, 704), (-2843, 697), (-2930, 757), (-2950, 768)):
        if ok(x, y): yield r.choice(("trees/shrub", "trees/shrub_b")), x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.8, 1.2)