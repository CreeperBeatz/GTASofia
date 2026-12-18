"""c-10_11: the back of the boulevard - blk.13 (9 storey slab), a row of small shops,
garage sheds, the village houses on Централна, and the big park with the 5-a-side
pitch and the playground. Worn paths from doors to the pavement, a cage fence round
the pitch, benches and a picnic table in the park, one MKTP hut."""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from ks import ground, rng, surfaces, D, Wall
from ks import roads as R

def _gy(x, y): return float(ground(x, y))

def door_xy(b):
    """The door point of a building, on its facade."""
    ring = b["ring"]; ed = b.get("entrances") or []
    if ed:
        e = ed[0]; i = int(e.get("edge") or 0)
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q) or 1.0; t = min(max((e.get("at") or L / 2) / L, .05), .95)
        return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    me = b.main_edge()
    if me:
        i = me["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    return tuple(b["centre"])

def worn_path(m, p0, p1, w=1.1, r=None, block=None):
    """A trodden dirt path between two points, draped on the terrain just above the grass.
    Trimmed where it would cross a traffic lane or another building."""
    a, b = Point(p0), Point(p1)
    if a.distance(b) < 2.0: return
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    if r is not None:
        mx, my = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(mx, my) or 1
        mid = (mid[0] - my / L * r.uniform(-.8, .8), mid[1] + mx / L * r.uniform(-.8, .8))
    full = [p0, mid, p1]
    dense = []
    for i in range(2):
        for t in np.linspace(0, 1, 25)[:-1]:
            dense.append((full[i][0] + (full[i + 1][0] - full[i][0]) * t, full[i][1] + (full[i + 1][1] - full[i][1]) * t))
    dense.append(full[-1])
    cut = len(dense)
    for k, p in enumerate(dense):
        if R.in_lane(p[0], p[1]) or (block is not None and block.contains(Point(p[0], p[1]))):
            cut = k; break
    pts = dense[:max(2, cut)]
    m.ribbon("soil", pts, w, lambda xs, ys: ground(xs, ys) + .10)

def mkt_p(m, x, y, rot=0.0, col="#9aa08c"):
    """A grey-green metal MKTP transformer hut: box, plinth, door, vent louvres."""
    z = _gy(x, y); a = math.radians(rot)
    ux, uy = math.cos(a), math.sin(a); nx, ny = -uy, ux
    m.box("metal", (x, y, z + 1.05), (2.4, 1.7, 2.1), rot, col)
    m.box("concrete", (x, y, z + .08), (2.5, 1.8, .16), rot, "#a5a199")
    m.box("metal_dark", (x, y, z + 2.16), (2.6, 1.9, .12), rot, "#7c8078")
    w = Wall((x - ux * .4 + nx * .86, y - uy * .4 + ny * .86), (x + ux * .4 + nx * .86, y + uy * .4 + ny * .86), z, z + 2.1)
    m.panel("metal_dark", w, 0, .25, w.L, 1.5, .03, "#6e7268")
    m.panel("plastic", w, w.L * .6, 1.18, .16, .16, .05, "#c9b23b")       # HV warning plate on the door
    for k in range(3):
        w2 = Wall((x + ux * .7 + nx * .86, y + uy * .7 + ny * .86), (x + ux * 1.1 + nx * .86, y + uy * 1.1 + ny * .86), z + 1.5 + k * .18, z + 1.6 + k * .18)
        m.block("metal_dark", w2, 0, 0, w2.L, .08, 0, .05, "#5c5f5e")
        w3 = Wall((x + ux * 1.1 - nx * .86, y + uy * 1.1 - ny * .86), (x + ux * .7 - nx * .86, y + uy * .7 - ny * .86), z + 1.5 + k * .18, z + 1.6 + k * .18)
        m.block("metal_dark", w3, 0, 0, w3.L, .08, 0, .05, "#5c5f5e")     # louvres on the back too

def cage_fence(m, ring, gate_t=.5):
    """Low wire fence of steel posts around the pitch, with one gate gap."""
    Rr = list(ring)
    n = len(Rr)
    side_len = [math.dist(Rr[i], Rr[(i + 1) % n]) for i in range(n)]
    # walk the perimeter, sample every ~3 m
    per = []
    for i in range(n):
        p, q = Rr[i], Rr[(i + 1) % n]
        k = max(1, int(side_len[i] / 3))
        for j in range(k):
            t = j / k
            per.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, i, side_len[i], t))
    # the gate gap sits on the longest side, around gate_t of its length
    gi = max(range(n), key=lambda i: side_len[i])
    def in_gate(p):
        x, y, i, L, t = p
        return i == gi and abs(t - gate_t) * L < 1.2
    for p in per:
        if in_gate(p): continue
        z = _gy(p[0], p[1])
        m.tube("metal_dark", [(p[0], p[1], z - .05), (p[0], p[1], z + 1.2)], .04, 5, "#5c5f5e")
    for lvl in (.4, .7, 1.0, 1.18):
        for k in range(len(per) - 1):
            a, b = per[k], per[k + 1]
            if in_gate(a) or in_gate(b): continue
            z0, z1 = _gy(a[0], a[1]) + lvl, _gy(b[0], b[1]) + lvl
            m.tube("metal", [(a[0], a[1], z0), (b[0], b[1], z1)], .012, 4, "#8a8d8c")

def build(cell, m, lod):
    r = rng(cell, "det")
    S = surfaces(cell)
    pav = S.get("pavement")
    bs = {b["id"]: b for b in D.in_cell("buildings", cell)}
    if pav is not None:
        blk = shapely.union_all([shapely.Polygon(b["ring"]) for b in bs.values()])
        for bid in ("w167325256", "w390142009", "w584245473", "w390142012", "w390142011",
                    "w390142005", "w390142008", "w700263596", "w390142013", "w584245472",
                    "w390142010", "w700518208", "m1627520724", "m1627720678"):
            b = bs.get(bid)
            if b is None: continue
            d = door_xy(b)
            bd = pav.boundary
            near = bd.interpolate(bd.project(Point(d)))
            worn_path(m, d, (near.x, near.y), 1.2 if b["levels"] >= 4 else 1.0, r, blk)

    if lod == 0:
        mkt_p(m, -3746.0, 765.0, 35)
        # two coffee/food vending machines mapped at the east end of the shop row
        for vx, vy, col in ((-3733.0, 632.59, "#7a4b3a"), (-3732.07, 632.03, "#3f4a52")):
            z = _gy(vx, vy); a = math.radians(122)
            nx, ny = -math.sin(a), math.cos(a)
            m.box("metal", (vx, vy, z + .95), (.85, .75, 1.9), 122, col)
            m.box("concrete", (vx, vy, z + .05), (.9, .8, .1), 122, "#a5a199")
            m.box("glass", (vx + nx * .38, vy + ny * .38, z + 1.25), (.6, .06, .9), 122, "#2c3438")
        # the cage round the 5-a-side pitch
        pitch = [a for a in D.in_cell("areas", cell) if (a.get("tags") or {}).get("sport")]
        if pitch:
            cage_fence(m, pitch[0]["ring"])

def place(cell):
    def z_on(x, y):
        return _gy(x, y) + .06
    # the shared furniture module places the 8 mapped benches and the waste
    # containers itself; these are the pieces it does not know about
    yield "furniture/bench_iron", -3660.0, 688.0, z_on(-3660.0, 688.0), 270, 1.0
    yield "furniture/picnic_table", -3676.0, 644.0, z_on(-3676.0, 644.0), 15, 1.0
    # a bin at the shop-row entrance, away from the mapped container groups
    yield "furniture/bin_steel", -3752.0, 652.0, z_on(-3752.0, 652.0), 0, 1.0