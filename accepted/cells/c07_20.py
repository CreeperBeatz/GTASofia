"""c07_20 - Krasno Pole 1, east end: two 3-floor brick rows (101/102), panel 137A + 14-floor towers 137B,
kindergarten, small shops, car parks and a ball pitch. Courtyard life: worn dirt paths between the
parking and the entrances, clothes lines and small fenced gardens between the brick rows,
a sand pit in the kindergarten yard, benches and bins where people actually stand."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, Mesh, Wall, surfaces, cell_box
from ks import roads as R

LAUNDRY = ["#c8c2b2", "#a9b7c2", "#c2a48a", "#b9c2b0", "#d8d2c0", "#8f9aa8"]


def _site(cell):
    """free ground: cell box minus buildings (nearby included) minus car lanes and tram beds"""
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
    for t in r.sample(range(1, n), r.randint(2, 4)):                     # a few sheets of laundry
        x, y, z = pts[t]
        w, h = r.uniform(.7, 1.2), r.uniform(.9, 1.4)
        dx, dy = (b[0] - a[0]), (b[1] - a[1]); L = math.hypot(dx, dy); ux, uy = dx / L * w / 2, dy / L * w / 2
        m.quad("fabric", (x - ux, y - uy, z), (x + ux, y + uy, z), (x + ux * .9, y + uy * .9, z - h), (x - ux * .9, y - uy * .9, z - h),
               color=r.choice(LAUNDRY))


def _garden(m, x0, y0, x1, y1, r):
    """small fenced vegetable plot: soil bed + low wire fence"""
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
    for i in range(r.randint(2, 5)):                                          # a few raised rows
        cx = r.uniform(x0 + .5, x1 - .5); cy = r.uniform(y0 + .5, y1 - .5)
        _drape(m, sbox(cx - .35, cy - .35, cx + .35, cy + .35), .22, 2.0, "grass", color="#4c7a3d")


def _sandbox(m, cx, cy, s=2.6):
    _drape(m, sbox(cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2), .07, 2.0, "sand")
    z = ground(cx, cy)
    for dx, dy, sx, sy in ((0, s / 2 + .05, s + .2, .1), (0, -s / 2 - .05, s + .2, .1),
                           (s / 2 + .05, 0, .1, s), (-s / 2 - .05, 0, .1, s)):
        m.box("wood", (cx + dx, cy + dy, z + .08), (sx, sy, .16), color="#86643f")


def build(cell, m, lod):
    if lod >= 2:
        return
    sf, keep = _site(cell)
    r = rng(cell, "life")
    step = 2.0 if lod == 0 else 6.0

    # ---- worn paths: parking <-> tower and pitch entrances, panel 137A to the service road
    _path(m, keep, [
        [(-255, 2489), (-255, 2501)],                      # tower 137B entrance -> parking
        [(-268, 2491), (-268, 2506)],                      # parking -> second parking
        [(-262, 2508), (-262, 2530)],                      # parking -> ball pitch
        [(-275, 2443), (-273, 2445)],                       # panel 137A -> east service road
        [(-288, 2413), (-288, 2405)],                       # panel 137A south -> south street
        [(-350, 2445), (-350, 2432)],                      # between the rows -> south street
        [(-334, 2434), (-334, 2441)],                       # kindergarten gate -> street
        [(-232, 2440), (-222, 2437)],                      # shop -> houses
    ], w=1.7, step=step)

    if lod == 0:
        # ---- courtyard between the brick rows (between the two service roads): lines and plots
        _clothesline(m, (-348.0, 2472), (-352.0, 2494), r)
        _garden(m, -351.5, 2469.0, -346.5, 2474.0, r)
        _garden(m, -355.5, 2496.0, -350.5, 2501.0, r)
        _garden(m, -346.0, 2454.0, -341.0, 2458.5, r)
        # ---- kindergarten corner: sand pits by the fence line
        _sandbox(m, -322.6, 2435.0, 2.6)
        _sandbox(m, -319.5, 2438.5, 2.0)
        # ---- ball pitch: bench and bin at the fence line
        _drape(m, LineString([(-266, 2524), (-262, 2556)]).buffer(.9, cap_style=2).intersection(keep), .09, step, "gravel")


def place(cell):
    sf, keep = _site(cell)
    out = []

    def z(x, y):
        c = None
        pt = Point(x, y)
        for k, g in sf.items():
            if g is not None and shapely.covers(g, pt):
                c = k
        return ground(x, y) + {"pavement": .13, "path_paved": .13, "grass": .06, "yard": .06,
                               "bare": .02, "pitch": .06, "playground": .06, "parking": 0}.get(c, .03)

    spots = [(-250.0, 2495.0, 90), (-261.0, 2531.0, 0), (-325.5, 2437.0, 0), (-290.0, 2409.0, 0),
             (-348.5, 2478.0, 0), (-366.0, 2444.0, 0), (-245.0, 2441.0, 0)]
    for x, y, rot in spots:
        out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    for x, y in [(-244.0, 2495.0), (-272.0, 2506.0), (-334.0, 2440.0), (-283.0, 2408.0), (-324.0, 2440.0)]:
        out.append(("furniture/bin_steel", x, y, z(x, y), rng(x, y).uniform(0, 360), 1.0))
    for x, y in [(-248.0, 2496.0), (-290.0, 2510.0)]:
        out.append(("furniture/container", x, y, z(x, y), 90 + rng(x, y).uniform(-6, 6), 1.0))
    return out