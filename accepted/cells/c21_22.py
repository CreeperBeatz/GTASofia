"""c21_22 - the old low quarter between Miladinovi, Tsar Samuil and the Cyril&Methodius diagonal.
Hand-made details the generic modules leave out:
  - the corner park (west of the market strip): a footpath loop tying the two mapped
    walks together, an entrance from the Tsar Samuil pavement, a paved plaza with the
    stone public fountain (cheshma), flower beds by the entrance;
  - worn gravel tracks through the garden alleys between the houses;
  - site fencing around the two mapped construction plots;
  - shutter doors on the blind garage row by the car park (the utility module finds
    no road there and draws a closed box);
  - a few cars standing in front of the garages.
Nothing in traffic lanes; heights from ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, Mesh, Wall, ground, rng, surfaces, cell_box
from ks import roads as R

PAV = 0.14          # park paths a little above the grass (grass sits at 0.06)
PAV_Z = 0.10        # worn gravel tracks in the yards (grass sits at .06)
FENCE_H = 2.0

# --- the park and its mapped walks (from D surfaces / footways) ---
PARK = Polygon([(2582.7, 2837.4), (2612.7, 2866.2), (2559.2, 2877.8), (2551.3, 2844.9)])
NODE = (2574.3, 2859.8)                       # where the two mapped walks meet
LOOP = [NODE, (2565.0, 2863.5), (2557.0, 2863.0), (2554.5, 2852.0), (2558.0, 2843.0), (2569.9, 2837.6)]
ENTRANCE = [(2557.0, 2863.0), (2560.0, 2865.0), (2562.0, 2870.0), (2561.0, 2873.5)]
PLAY_BRANCH = [(2577.0, 2858.0), (2579.0, 2852.5)]
FOUNT = (2574.3, 2859.8)

# --- worn tracks between the houses (each segment machine-checked: clear of
# buildings by .35 m, of traffic lanes and of the park) ---
TRACKS = [
    [(2506.5, 2875.8), (2502.8, 2871.0)],
    [(2432.3, 2850.2), (2423.1, 2853.3)],
    [(2585.7, 2818.4), (2586.4, 2831.3)],
    [(2504.5, 2967.5), (2514.4, 2968.9)],
    [(2547.6, 2913.1), (2553.2, 2908.6)],
    [(2420.9, 2936.3), (2420.6, 2948.3)],
    [(2414.1, 2893.1), (2424.5, 2890.9)],
    [(2581.6, 2934.3), (2586.5, 2928.3)],
    [(2520.5, 2836.7), (2516.0, 2846.8)],
]

# --- the two mapped construction plots; the fence is drawn 2.5 m inside and
# any run that would touch a lane or a building is skipped ---
SITES = [
    [(2421.9, 2869.1), (2417.6, 2851.6), (2438.4, 2846.8), (2442.5, 2864.8)],
    [(2441.6, 2906.2), (2436.6, 2884.2), (2447.5, 2881.7), (2452.5, 2903.7)],
]

# --- the blind garage row (utility draws no doors: no road within range) ---
GARAGE = [(2536.9, 2991.2), (2533.8, 2977.2), (2544.4, 2974.9), (2547.4, 2988.9)]

FLOWERS = ["#b04a3a", "#c8a03a", "#c9c2b8", "#8a5a8c", "#c05a78"]

_BUILDINGS = None


def _bld_list():
    """The footprints of this cell's buildings, built once (for the fence check)."""
    global _BUILDINGS
    if _BUILDINGS is None:
        from shapely.validation import make_valid
        _BUILDINGS = []
        for b in D.by_id.values():
            if b["cell"] != "c21_22":
                continue
            p = Polygon(b["ring"])
            if not p.is_valid:
                p = make_valid(p)
            _BUILDINGS.append(p)
    return _BUILDINGS


def _clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: one flower clump (as in ground/areas)."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
        A, B = (x - ca, y - sa, z), (x + ca, y + sa, z)
        C, D = (x + ca, y + sa, z + h), (x - ca, y - sa, z + h)
        m.tri("plastic", [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


def _bed(m, r, cx, cy, rad, n=9):
    """A small round flower bed: soil, kerb ring, flowers."""
    g = Point(cx, cy).buffer(rad, 12)
    m.drape("soil", g, 0.10, 2)
    ring = list(g.exterior.coords)
    m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, .16), (-.05, .16)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys), caps=False)
    inner = Point(cx, cy).buffer(rad - .25)
    x0, y0, x1, y1 = inner.bounds
    for _ in range(n):
        for _ in range(6):
            fx, fy = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(fx, fy)):
                break
        else:
            continue
        _clump(m, fx, fy, ground(fx, fy) + .10, r.uniform(.5, .9), r.uniform(.22, .4), r.choice(FLOWERS))


def _site_free(p, q):
    """True when the whole run p..q keeps clear of lanes (half a metre) and of
    buildings (30 cm) - the fence then stays inside the plot, off the pavement."""
    n = max(2, int(math.dist(p, q) / .8))
    for i in range(n + 1):
        x = p[0] + (q[0] - p[0]) * i / n
        y = p[1] + (q[1] - p[1]) * i / n
        if R.in_lane(x, y, .5):
            return False
        for b in _bld_list():
            if b.buffer(.3).contains(Point(x, y)):
                return False
    return True


def _fence_edge(m, p, q, gate=False, r=None):
    """One 2 m sheet-fence run, optionally with a 3 m gate opening in the middle."""
    L = math.dist(p, q)
    if L < 1: return
    u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    segs = [(0.0, L)] if not gate else [(0.0, L / 2 - 1.5), (L / 2 + 1.5, L)]
    for u0, u1 in segs:
        if u1 - u0 < .3: continue
        a = (p[0] + u[0] * u0, p[1] + u[1] * u0); b = (p[0] + u[0] * u1, p[1] + u[1] * u1)
        w = Wall(a, b, ground(*a) - .05, ground(*a) + FENCE_H)
        m.wall("metal", w, color="#6e7f88")
        m.wall("metal", Wall(b, a, ground(*a) - .05, ground(*a) + FENCE_H), color="#6e7f88")   # both sides
        n = max(1, round((u1 - u0) / 3))
        for k in range(n + 1):
            s = u0 + (u1 - u0) * k / n
            x, y = p[0] + u[0] * s, p[1] + u[1] * s
            m.box("metal_dark", (x, y, ground(x, y) + FENCE_H / 2 + .05), (.09, .09, FENCE_H + .1),
                  math.degrees(math.atan2(u[1], u[0])), color="#5d6a70")


def build(cell, m, lod):
    r = rng(cell, "cells")
    # ---------- park paths ----------
    for pts, wd in ((LOOP, 1.8), (ENTRANCE, 1.8), (PLAY_BRANCH, 1.5)):
        m.ribbon("paving_slab", pts, wd, lambda xs, ys: ground(xs, ys) + PAV, color="#d8d4c8")
    # paved plaza under the fountain where the walks meet
    m.drape("paving_slab", Point(*FOUNT).buffer(3.4, 16), PAV + .012, 2, color="#d8d4c8")
    # kerb around the plaza
    ring = list(Point(*FOUNT).buffer(3.4, 16).exterior.coords)
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .15), (-.06, .15)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys), caps=False)
    if not lod:
        _bed(m, r, 2563.0, 2872.0, 1.2)
        _bed(m, r, 2565.0, 2867.0, 1.0)
        _bed(m, r, 2566.5, 2856.0, 1.2)
    # ---------- worn tracks in the garden alleys ----------
    for pts in TRACKS:
        m.ribbon("gravel", pts, 1.1, lambda xs, ys: ground(xs, ys) + PAV_Z, color="#c9c4ba")
    # ---------- the plots themselves: bare earth, not mown grass (buildings kept out) ----------
    for site in SITES:
        earth = Polygon(site).buffer(-.4)
        for b in _bld_list():
            earth = earth.difference(b.buffer(.3))
        if not earth.is_empty:
            m.drape("soil", earth, .09, 3)
    # ---------- construction site fences (inset, runs that touch lane/building skipped) ----------
    for i, site in enumerate(SITES):
        inset = Polygon(site).buffer(-2.5)
        if inset.is_empty:
            continue
        ring = list(inset.exterior.coords)
        n = len(ring) - 1
        for k in range(n):
            if not _site_free(ring[k], ring[k + 1]):
                continue
            _fence_edge(m, ring[k], ring[k + 1], gate=(k == 0 and i == 0), r=r)
    # ---------- garage shutters on the blind row (north and east walls; the west
    # one nearly touches the house next door) ----------
    zg = ground(2540.6, 2983.0)
    for k in (2, 3):                                   # east and north walls
        p, q = GARAGE[k], GARAGE[(k + 1) % 4]
        L = math.dist(p, q)
        w = Wall(p, q, zg - .3, zg + 3.0)
        nd = max(1, round(L / 3.4))
        s = L / nd
        for k2 in range(nd):
            u0 = k2 * s + (s - 2.7) / 2
            col = r.choice(["#8a8f8c", "#b3ada0", "#77685a", "#6e7a72", "#8a7f6e"])
            m.block("door", w, u0, .12, 2.7, 2.15, .03, .10, color=col)          # shutter leaf, 3 cm out
            for zs in (.5, 1.0, 1.5, 1.95):                                       # corrugation ribs, proud of the leaf
                m.block("metal_dark", w, u0 + .04, zs, 2.62, .05, .125, .025, color="#565b56")
            m.block("metal_dark", w, u0 - .12, .12, .12, 2.4, .02, .12, color="#6a6f6c")   # guide rails
            m.block("metal_dark", w, u0 + 2.7, .12, .12, 2.4, .02, .12, color="#6a6f6c")
            m.block("concrete", w, u0 - .12, 2.27, 2.94, .14, .02, .12, color="#a99d87")   # lintel


def place(cell):
    g = ground(*FOUNT)
    yield "furniture/fountain", FOUNT[0], FOUNT[1], g + PAV + .01, 25.0, 1.0
    # two benches facing the fountain
    for bx, by in ((2570.6, 2862.6), (2569.0, 2856.6)):
        rot = math.degrees(math.atan2(FOUNT[1] - by, FOUNT[0] - bx))
        yield "furniture/bench", bx, by, ground(bx, by) + PAV, rot, 1.0
    # bins by the plaza and along the entrance walk (checked clear of the lane)
    for bx, by in ((2571.5, 2861.0), (2560.0, 2865.0)):
        yield "furniture/bin_steel", bx, by, ground(bx, by) + PAV, 0.0, 1.0
    # cars in front of the garage shutters and by the car park
    r = rng(cell, "cars")
    for cx, cy in ((2538.0, 2992.5), (2541.5, 2993.5), (2544.5, 2993.5), (2549.5, 2980.0)):
        x, y = R.push_out(cx, cy, .6) if R.in_lane(cx, cy, .4) else (cx, cy)
        if x is None or r.random() < .3:
            continue
        yield "vehicles/" + r.choice(["hatch", "saloon", "logan", "compact", "wagon"]), x, y, ground(x, y) + .02, \
            90.0 + r.uniform(-6, 6), 1.0