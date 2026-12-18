"""Streets and courtyards of c40_-6 (ЖК Дървеница bl. 33-35, the church on Sofijско поле,
the old houses on Plovdivsko pole and the wood edge with "Чешмата на Наплатанов"):
the worn dirt paths between the stairwell doors and the pavements, the two little
playgrounds south of bl. 35, benches by the entries, and the old stone fountain in
the trees that the map only names as a point.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- levels above the terrain ------------------------------------------------
DIRT_Z = 0.075         # worn earth path over grass/yard (grass itself sits at .06)
GRAVEL_Z = 0.085
SLAB_Z = 0.13          # same as the mapped paving
SAND_Z = 0.17          # raised sand bed with a kerb
KERB_H = 0.18
DIRT = ("#b09d7e", "#a89478", "#b5a284")
SLAB = ("#d8d4cc", "#c8c4bc", "#bcb8b0")
SAND = ("#e4e7e6", "#dae0df", "#d1d8d7")
STONE = "#98948c"
WOOD_C = "#7d7060"

BX = cell_box("c40_-6")
CELL = box(*BX.bounds)
_S = surfaces("c40_-6")
# everything already built on the ground: never drape over the same plane again
TAKEN = unary_union([_S[k] for k in ("pavement", "path_paved", "path_unpaved", "steps", "carriageway") if k in _S])
BLD = unary_union([Polygon(b["ring"]) for b in D.in_cell("buildings", "c40_-6")])
FREE = TAKEN.union(BLD)

PLAY_A = (6207.58, -2762.96)          # the two mapped playground points, south of bl. 35
PLAY_B = (6231.65, -2764.22)
FOUNT = (6363.48, -2719.76)           # "Чешмата на Наплатанов", in the wood by house 61


def _inb(x, y, k=0.6):
    return BX.bounds[0] + k < x < BX.bounds[2] - k and BX.bounds[1] + k < y < BX.bounds[3] - k


def _cut(g):
    """Clip to the cell and off everything that already exists."""
    if g is None or g.is_empty:
        return None
    g = g.intersection(CELL).difference(FREE)
    return None if g.is_empty else g


def _path(m, pts, w, mat, dz, tints, r, lod):
    """A worn path: a slightly crooked line, buffered, draped in tinted patches."""
    line = LineString(pts)
    if line.length < 2:
        return
    # one gentle bend so nothing looks ruler-drawn
    a, b = pts[0], pts[-1]
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1
    off = r.uniform(-0.12, 0.12) * L
    mid = (mx - dy / L * off, my + dx / L * off)
    line = LineString([a, mid, b] if len(pts) == 2 else pts)
    g = _cut(line.buffer(w / 2, cap_style=2, join_style=1))
    if g is None:
        return
    if lod == 0 and g.area > 30:                       # worn unevenly: a couple of darker patches
        m.drape(mat, g, dz, 4.0, r.choice(tints))
        for _ in range(2):
            p = g.representative_point()
            q = g.intersection(Point(p.x + r.uniform(-6, 6), p.y + r.uniform(-6, 6)).buffer(r.uniform(1.5, 3.0)))
            if q is not None and not q.is_empty and q.area > 3:
                m.drape(mat, q, dz + 0.012, 3.0, r.choice(tints))
    else:
        m.drape(mat, g, dz, 6.0 if lod else 3.0, r.choice(tints))


def _sand_bed(m, c, rx, ry, ang, r, lod):
    """Raised sand playground bed with a low kerb ring."""
    ca, sa = math.cos(ang), math.sin(ang)
    ring = [(c[0] + ca * rx * math.cos(t) - sa * ry * math.sin(t),
             c[1] + sa * rx * math.cos(t) + ca * ry * math.sin(t)) for t in [2 * math.pi * k / 14 for k in range(14)]]
    g = _cut(Polygon(ring))
    if g is None:
        return
    z = float(ground(*c))
    m.drape("sand", g, SAND_Z - 0.0, 3.0, r.choice(SAND))
    if lod == 0:
        big = max(g.geoms, key=lambda q: q.area) if g.geom_type.startswith("Multi") else g
        m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, KERB_H), (-.06, KERB_H)],
                list(big.exterior.coords), z=lambda xs, ys: ground(xs, ys), closed=True, caps=False)


def _fountain(m, r, lod):
    """The old stone chesma: trough on legs, back wall with niche, spout, little shed roof."""
    x, y = FOUNT
    z = float(ground(x, y))
    rot = 118.0                                      # back to the slope, face to the path
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def P(u, v, w=0.0):
        return (x + ca * u - sa * v, y + sa * u + ca * v, z + w)

    if lod >= 2:
        m.box("stone", P(0, 0, .45), (1.7, 1.0, 0.9), rot=rot, color=STONE)
        return
    # trough: four legs, slab bottom, low walls
    for u, v in ((-.62, -.28), (.62, -.28), (-.62, .28), (.62, .28)):
        m.box("stone", P(u, v, .18), (.16, .16, .36), rot=rot, color=STONE)
    m.box("stone", P(0, 0, .40), (1.55, .82, .12), rot=rot, color=STONE)
    for u, v, wd, dp in ((0, -.40, 1.55, .10), (0, .40, 1.55, .10), (-.76, 0, .10, .82), (.76, 0, .10, .82)):
        m.box("stone", P(u, v, .58), (wd, dp, .26), rot=rot, color=STONE)
    m.polygon("water", [P(-.68, -.33)[:2], P(.68, -.33)[:2], P(.68, .33)[:2], P(-.68, .33)[:2]], z + .52, color="#4d7c94")
    # back wall with an arched niche and the spout
    m.box("stone", P(0, -.62, 1.05), (1.30, .22, 1.30), rot=rot, color=STONE)
    if lod == 0:
        m.box("stone", P(0, -.62, 1.86), (1.44, .30, .16), rot=rot, color="#8b867e")     # cornice
        m.box("metal_dark", P(0, -.47, 1.28), (.07, .16, .07), rot=rot, color="#4a4640")  # spout
        m.tube("metal", [P(0, -.44, 1.24), P(0, -.40, 1.05)], .02, 5, "#6a6660")          # trickling water
        # little shed roof on two posts
        for u in (-.62, .62):
            m.box("wood", P(u, .30, 1.05), (.09, .09, 2.10), rot=rot, color=WOOD_C)
        m.box("roof_metal", P(0, -.10, 2.16), (1.70, 1.30, .06), rot=rot, color="#7a7670")


def build(cell, m, lod):
    if lod >= 2:
        return
    r = rng(cell, "court")

    # ---- worn paths: stairwell doors to the mapped pavements ------------------
    links = [
        ((6212, -2734), (6206, -2726), .95),
        ((6253, -2730), (6255, -2722), .95),
        ((6231, -2732), (6242, -2718), .95),
        ((6215, -2665), (6223, -2683), .95),
        ((6236, -2667), (6240, -2676), .95),
        ((6255, -2659), (6259, -2667), .95),
        ((6266, -2631), (6286, -2629), 1.1),
        ((6260, -2611), (6284, -2608), 1.1),
        ((6254, -2593), (6228, -2600), 1.0),
        # the social trail along the west side of bl. 34/35 and down to the plays
        ((6206, -2726), (6210, -2700), (6223, -2683), .85),
        ((6242, -2718), (6238, -2745), (6231.7, -2761.5), .9),
        ((6238, -2745), (6215, -2757), (6208.5, -2761.5), .85),
        # house 61 yard to the fountain in the trees
        ((6341, -2722), (6352, -2721), (6362, -2720), .8),
    ]
    for spec in links:
        pts, w = spec[:-1], spec[-1]
        _path(m, list(pts), w, "gravel", DIRT_Z, DIRT, r, lod)

    # ---- paved apron and kerb round the fountain ------------------------------
    if lod == 0:
        g = _cut(Point(*FOUNT).buffer(1.9, resolution=16))
        if g is not None:
            m.drape("paving_slab", g, SLAB_Z, 3.0, r.choice(SLAB))

    # ---- the two little playgrounds -------------------------------------------
    _sand_bed(m, PLAY_A, 3.1, 2.4, 0.3, rng((PLAY_A, "s")), lod)
    _sand_bed(m, PLAY_B, 3.6, 2.7, -0.2, rng((PLAY_B, "s")), lod)

    if lod == 0:
        _fountain(m, r, lod)


def place(cell):
    out = []
    r = rng(cell, "place")
    blds = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]

    def ok(x, y, margin=0.4):
        if not _inb(x, y, 1.0) or R.in_lane(x, y, 0.5):
            return False
        p = Point(x, y)
        return not any(b.buffer(margin).covers(p) for b in blds)

    def zof(x, y):
        s = _S.get("pavement")
        t = _S.get("path_paved")
        on = (s is not None and s.distance(Point(x, y)) < .01) or (t is not None and t.distance(Point(x, y)) < .01)
        return float(ground(x, y)) + (0.13 if on else 0.0)

    # benches: by the stairwell doors, facing the path they stand on
    for x, y, rot in ((6208.6, -2728.8, 100), (6235.4, -2725.6, 95), (6241.8, -2673.4, 265),
                      (6259.8, -2664.6, 260), (6211.4, -2757.6, 20), (6234.6, -2760.0, 340),
                      (6284.6, -2626.6, 170)):
        if ok(x, y):
            out.append(("furniture/bench_iron", x, y, zof(x, y), rot + r.uniform(-5, 5), 1.0))
    # steel bins by the two busiest doors and the plays
    for x, y in ((6213.2, -2733.0), (6256.0, -2728.6), (6229.8, -2759.6)):
        if ok(x, y, .3):
            out.append(("furniture/bin_steel", x, y, zof(x, y), r.uniform(0, 360), 1.0))
    # playground sets on the sand beds (swing + slide south-west, swing + seesaw south-east)
    for nm, x, y, rot in (("furniture/swing", 6206.6, -2762.4, 15), ("furniture/slide", 6209.6, -2764.3, 195),
                          ("furniture/swing", 6230.6, -2763.6, -12), ("furniture/seesaw", 6233.4, -2765.0, 168)):
        if ok(x, y, .3):
            out.append((nm, x, y, float(ground(x, y)) + SAND_Z, rot + r.uniform(-6, 6), 0.9))
    return out