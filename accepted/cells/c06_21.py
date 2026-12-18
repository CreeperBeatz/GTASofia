"""c06_21 - Zapaden Park: 1950s brick co-op rows (bl. 3,4,5,13,14) south and north of bul. Aleksander
Stamboliyski, 6-floor EPS panel rows (132-134) and a 10-floor panel (12) with Fantastico, school,
sports hall, industrial shed. Courtyard life: a worn front path along the rows' gardens, paths from the
school and sports hall to the pavement, container groups by the panel entrances, benches at the stop."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, Mesh, Wall, surfaces, cell_box
from ks import roads as R

LAUNDRY = ["#c8c2b2", "#a9b7c2", "#c2a48a", "#b9c2b0", "#d8d2c0", "#8f9aa8"]


def _site(cell):
    bx = cell_box(cell)
    near = bx.buffer(35)
    bl = [shapely.Polygon(b["ring"]).buffer(.45) for b in D.buildings
          if shapely.Polygon(b["ring"]).intersects(near)]
    skip = ("footway", "path", "steps", "cycleway", "rail_subway")
    avoid = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in R.drivable()
             if R.kind(r) not in skip and not r.get("tunnel") and not r.get("bridge")
             and R.line(r).intersects(near)]
    keep = bx.difference(unary_union(bl)).difference(unary_union(avoid))
    return surfaces(cell), keep


def _drape(m, g, dz, step, mat, color=None):
    for q in shapely.get_parts(g) if g.geom_type.startswith("Multi") else [g]:
        if q.is_empty or q.geom_type != "Polygon" or q.area < 1.5:
            continue
        m.drape(mat, q, dz, step, color)


def _path(m, keep, segs, w=1.7, dz=.09, mat="gravel", step=2.0):
    for pts in segs:
        _drape(m, LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(keep), dz, step, mat)


def _pole(m, x, y, h, r=.035, mat="metal_dark", z=None):
    z = ground(x, y) if z is None else z
    m.tube(mat, [(x, y, z - .05), (x, y, z + h)], r, 6)


def _clothesline(m, a, b, r, sag=.12):
    za, zb = ground(*a), ground(*b)
    _pole(m, *a, 2.05, z=za)
    _pole(m, *b, 2.05, z=zb)
    n = 5
    pts = [(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n,
            za + (zb - za) * t / n + 1.98 - sag * math.sin(math.pi * t / n)) for t in range(n + 1)]
    m.tube("metal_dark", pts, .006, 4)
    for t in r.sample(range(1, n), r.randint(2, 4)):
        x, y, z = pts[t]
        w, h = r.uniform(.7, 1.2), r.uniform(.9, 1.4)
        dx, dy = (b[0] - a[0]), (b[1] - a[1]); L = math.hypot(dx, dy); ux, uy = dx / L * w / 2, dy / L * w / 2
        m.quad("fabric", (x - ux, y - uy, z), (x + ux, y + uy, z), (x + ux * .9, y + uy * .9, z - h), (x - ux * .9, y - uy * .9, z - h),
               color=r.choice(LAUNDRY))


def _garden(m, x0, y0, x1, y1, r):
    _drape(m, sbox(x0, y0, x1, y1), .1, 2.0, "soil")
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    for h, rad in ((.85, .015), (.5, .012)):
        m.tube("metal_dark", [(p[0], p[1], ground(*p) + h) for p in ring], rad, 4)
    per = []
    for (ax, ay), (bx_, by_) in zip(ring[:-1], ring[1:]):
        n = max(1, int(math.hypot(bx_ - ax, by_ - ay) / 1.7))
        for i in range(n):
            t = i / n
            per.append((ax + (bx_ - ax) * t, ay + (by_ - ay) * t))
    for x, y in per:
        _pole(m, x, y, .88, .018)
    for i in range(r.randint(2, 5)):
        cx = r.uniform(x0 + .5, x1 - .5); cy = r.uniform(y0 + .5, y1 - .5)
        _drape(m, sbox(cx - .35, cy - .35, cx + .35, cy + .35), .22, 2.0, "grass", color="#4c7a3d")


def build(cell, m, lod):
    if lod >= 2:
        return
    sf, keep = _site(cell)
    r = rng(cell, "life")
    step = 2.0 if lod == 0 else 6.0

    # ---- worn front path along the south side of the brick rows (between the rows and Suhodolska)
    _path(m, keep, [
        [(-590, 2641), (-556, 2646), (-528, 2651), (-500, 2655), (-472, 2659), (-446, 2663)],
        [(-596, 2646), (-596, 2642)],                       # bl. 5 doors -> front path
        [(-514, 2659), (-514, 2654)],                       # bl. 4
        [(-460, 2666), (-460, 2661)],                       # bl. 3
        [(-540, 2646), (-540, 2656)],                       # sports hall -> Suhodolska pavement
        [(-553, 2648), (-553, 2643)],                       # sports hall door
        [(-427, 2630), (-427, 2642)],                       # school door -> pavement
        [(-420, 2632), (-412, 2636)],
        [(-518, 2607), (-516, 2618)],                       # panel 132 entrance -> south pavement
        [(-464, 2617), (-462, 2628)],                       # panel 133
        [(-404, 2628), (-402, 2638)],                       # panel 134
        [(-520, 2760), (-524, 2770)],                       # bl. 13 -> north street
        [(-596, 2750), (-596, 2758)],                       # bl. 14
        [(-453, 2770), (-462, 2772)],                       # bl. 12 / Fantastico -> service road
        [(-470, 2757), (-472, 2768)],                       # industrial shed
    ], w=1.7, step=step)

    if lod == 0:
        # ---- back gardens south of the north rows: fenced plots and clothes lines
        _garden(m, -540.0, 2735.0, -534.0, 2740.0, r)
        _clothesline(m, (-528, 2738), (-518, 2738), r)
        _garden(m, -600.0, 2728.0, -594.0, 2733.0, r)
        _clothesline(m, (-590, 2730), (-580, 2730), r)
        # ---- school yard: notice board path apron + sandbox play corner
        _drape(m, LineString([(-427, 2628), (-424, 2636)]).buffer(1.4, cap_style=2).intersection(keep), .09, step, "gravel")
        _drape(m, sbox(-432.25, 2635.75, -429.75, 2638.25), .07, 2.0, "sand")


def place(cell):
    sf = surfaces(cell)
    out = []

    def z(x, y):
        c = None
        pt = Point(x, y)
        for k, g in sf.items():
            if g is not None and shapely.covers(g, pt):
                c = k
        return ground(x, y) + {"pavement": .13, "path_paved": .13, "grass": .06, "yard": .06,
                               "bare": .02, "playground": .06, "parking": 0}.get(c, .03)

    for x, y, rot in [(-560, 2689, 0), (-520, 2653, 0), (-436, 2691, 0), (-425, 2640, 180),
                      (-558, 2645, 0), (-522, 2772, 0)]:
        out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    for x, y in [(-503, 2612), (-449, 2622), (-404, 2661), (-456, 2747), (-575, 2731), (-427, 2638)]:
        out.append(("furniture/bin_steel", x, y, z(x, y), rng(x, y).uniform(0, 360), 1.0))
    for x, y, rot in [(-503, 2600, 90), (-448, 2620, 90), (-388, 2630, 90), (-486, 2772, 0)]:
        out.append(("furniture/container", x, y, z(x, y), rot + rng(x, y).uniform(-5, 5), 1.0))
    out.append(("furniture/bike_rack", -424.0, 2634.0, z(-424, 2634), 0, 1.0))
    return out