"""c57_-21 — the village edge of Gorublyane South along Samokovsko shose.

West of the highway: old lime-washed houses of 1945-1970 (Lyulyak, Boris Rangelov)
with yards, small fenced vegetable gardens, clothes lines and worn gravel paths
from every gate to the street. East of the highway: the fenced yard of kindergarten
No. 123, the church of St. Georgi Pobedonosets on its grass plot with a worn footpath
and flower beds by the steps, and the monument to Boris Rangelov on its grass wedge
at the crossroads where Boris Rangelov and Petar Diplarov meet the highway.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

MON = (9686.0, -5669.7)            # monument to Boris Rangelov, D.points
CROSS = (9700.7, -5670.5)          # zebra at the junction
CHURCH = (9799.0, -5677.0)

FLOWERS = ["#b8452c", "#c9a12e", "#d3d6d9", "#a2486b", "#d06a2e", "#8d5a8f"]
GREENS = ["#5f7a44", "#6d8a4e", "#556b3d"]
PANEL_T = ["#b8b4ac", "#c2beb6", "#ada9a1", "#c6c2ba"]     # kindergarten fence panels
GRAVEL = "#dcd8d0"


def _dbl(m, mat, a, b, c, d, color=None):
    """double-sided quad"""
    m.tri(mat, [a, b, c, a, c, d, c, b, a, d, c, a], None, color)


def _clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
        _dbl(m, "plastic", (x - ca, y - sa, z), (x + ca, y + sa, z),
             (x + ca, y + sa, z + h), (x - ca, y - sa, z + h), color)


def _strip(m, mat, p, q, w, dz, color=None, step=2.0, clip=None):
    """worn path / paving: a draped strip of width w following the ground"""
    p, q = np.asarray(p, float), np.asarray(q, float)
    L = np.hypot(*(q - p)) or 1.0
    n = np.array([-(q - p)[1], (q - p)[0]]) / L * (w / 2)
    ring = [tuple(p + n), tuple(q + n), tuple(q - n), tuple(p - n)]
    g = Polygon(ring)
    if clip is not None:
        g = g.intersection(clip)
        if g.is_empty:
            return
    m.drape(mat, g, dz, step, color)


def _post(m, x, y, h, s=.07, mat="concrete", color=None):
    z = ground(x, y)
    m.box(mat, (x, y, z + h / 2 - .05), (s, s, h + .1), color=color)


def _wire_fence(m, p, q, h=1.0, mat="metal_dark"):
    """one run of wire fence: concrete posts + two thin wire bands, both sides"""
    p, q = np.asarray(p, float), np.asarray(q, float)
    L = float(np.hypot(*(q - p)))
    n = max(1, int(L / 2.6))
    for i in range(n + 1):
        t = i / n
        _post(m, *(p + (q - p) * t), h=h, s=.06)
    for zz in (.42, .86):
        a0 = ground(p[0], p[1]) + zz; a1 = ground(q[0], q[1]) + zz
        _dbl(m, mat, (p[0], p[1], a0), (q[0], q[1], a1),
             (q[0], q[1], a1 + .05), (p[0], p[1], a0 + .05))


def _garden(m, cx, cy, w, h, ang, r):
    """small fenced vegetable garden: wire fence, soil, rows of greens"""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    P = [(cx + u * c - v * s, cy + u * s + v * c) for u, v in
         ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    for i in range(4):
        _wire_fence(m, P[i], P[(i + 1) % 4], h=.95)
    g = Polygon(P).buffer(-.35)
    m.drape("soil", g, .05, 2.0, "#8a7458")
    for k in range(3):                                   # crop rows along the long side
        t = (k - 1) * h / 4
        p = (cx + t * c - (w / 2 - 1.0) * s, cy + t * s + (w / 2 - 1.0) * c)
        q = (cx + t * c + (w / 2 - 1.0) * s, cy + t * s + (w / 2 - 1.0) * c)
        _strip(m, "soil", p, q, .5, .12, "#6f5c42", step=1.5)
        for j in range(5):
            u = (j / 4 - .5) * (w - 2.4)
            x, y = cx + t * c - u * s, cy + t * s + u * c
            _clump(m, x, y, ground(x, y) + .1, r.uniform(.4, .6), r.uniform(.18, .3), r.choice(GREENS))


def _clothes_line(m, cx, cy, ang, r):
    """two steel posts and a sagging line with a few things hanging"""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    a = (cx - 3 * c, cy - 3 * s); b = (cx + 3 * c, cy + 3 * s)
    za, zb = ground(*a), ground(*b)
    _post(m, *a, h=1.25, s=.05, mat="metal_dark")
    _post(m, *b, h=1.25, s=.05, mat="metal_dark")
    pts = [(a[0], a[1], za + 1.2), (cx, cy, min(za, zb) + 1.05), (b[0], b[1], zb + 1.2)]
    m.tube("metal_dark", pts, .008, sides=4, caps=False)
    for t in (.25, .5, .75):                             # shirts and sheets
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        z = za + 1.2 + (zb - za) * t - .28
        w = r.uniform(.5, .8); h = r.uniform(.6, .9)
        _dbl(m, "fabric", (x - w * s / 2, y + w * c / 2, z), (x + w * s / 2, y - w * c / 2, z),
             (x + w * s / 2, y - w * c / 2, z - h), (x - w * s / 2, y + w * c / 2, z - h),
             r.choice(["#e8e6df", "#b9c4cc", "#d8d2c2", "#7d8288"]))


def _fence_run(m, p, q, r):
    """one straight run of kindergarten fence: posts, concrete panel, rail on top"""
    if float(np.hypot(*(q - p))) < .4:
        return
    n = max(1, int(np.hypot(*(q - p)) / 2.2))
    for k in range(n + 1):                                 # posts
        t = k / n
        x, y = p + (q - p) * t
        _post(m, x, y, 1.85, s=.11, color="#9b978f")
    for k in range(n):                                     # panels, slightly different tint
        t0, t1 = k / n, (k + 1) / n
        a0 = p + (q - p) * t0; a1 = p + (q - p) * t1
        z0, z1 = ground(*a0), ground(*a1)
        _dbl(m, "concrete", (a0[0], a0[1], z0 + .02), (a1[0], a1[1], z1 + .02),
             (a1[0], a1[1], z1 + 1.72), (a0[0], a0[1], z0 + 1.72),
             color=r.choice(PANEL_T))
    z0, z1 = ground(*p), ground(*q)                        # rail on top
    _dbl(m, "metal_dark", (p[0], p[1], z0 + 1.78), (q[0], q[1], z1 + 1.78),
         (q[0], q[1], z1 + 1.84), (p[0], p[1], z0 + 1.84))


def build(cell, m, lod):
    if lod >= 1:
        return                                              # far away: the ground and the buildings say it all
    r = rng(cell)
    bx = cell_box(cell)

    # ---- worn gravel paths from every house gate to its street -----------------
    streets = [x for x in D.roads if (x.get("tags") or {}).get("name") in
               ("Борис Рангелов", "Люляк", "12-ти април", "Васил Пешев", "Младен Карадашев", "Петър Дипларов")]
    for b in D.buildings:
        if b.cell != cell or b.kind not in ("house", "apartments") or b.levels > 2:
            continue
        ring = b.poly()
        best = None
        for road in streets:
            ln = LineString([p[:2] for p in road["pts"]])
            d = ring.distance(ln)
            if best is None or d < best[0]:
                best = (d, ln)
        if best is None or best[0] > 40:
            continue
        d, ln = best
        p0 = min(ring.exterior.coords, key=lambda p: ln.distance(Point(p)))
        q1 = ln.interpolate(ln.project(Point(p0)))
        p1 = R.push_out(q1.x, q1.y, .7) or (q1.x, q1.y)
        if math.dist(p0, p1) < 3:
            continue
        _strip(m, "gravel", p0, p1, 1.0, .02, GRAVEL, clip=bx)

    # ---- monument to Boris Rangelov: paved wedge, flowers, a bin ---------------
    # the shared yard fence (ground/barriers) runs east-west just north of the
    # statue, so everything of mine that stands goes on the south, street side
    m.drape("paving_slab", Point(*MON).buffer(2.4), .05, 2.0, "#b6b2aa")
    for k in range(7):
        a = math.pi * (0.15 + 0.7 * k / 6) + math.pi      # south arc only
        x, y = MON[0] + 1.9 * math.cos(a), MON[1] + 1.9 * math.sin(a)
        _clump(m, x, y, ground(x, y) + .05, .55, .34, r.choice(FLOWERS))
    _strip(m, "gravel", CROSS, (9686.2, -5670.3), 1.0, .02, GRAVEL)   # ends at the fence gate

    # ---- church of St. Georgi: worn footpath, flower beds by the steps ---------
    _strip(m, "gravel", (9704.9, -5670.2), (9750, -5672.5), 1.2, .02, GRAVEL)
    _strip(m, "gravel", (9750, -5672.5), (9787.6, -5676.4), 1.2, .02, GRAVEL)
    for fy in (-5673.9, -5678.6):                          # two beds flanking the path end
        g = Polygon([(9783.8, fy - .8), (9787.4, fy - .8), (9787.4, fy + .8), (9783.8, fy + .8)])
        m.drape("soil", g, .06, 2.0)
        m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .16), (-.06, .16)], list(g.exterior.coords),
                closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)
        for k in range(8):                                   # bushes, not confetti
            x, y = r.uniform(9784.1, 9787.1), r.uniform(fy - .6, fy + .6)
            _clump(m, x, y, ground(x, y) + .06, r.uniform(.5, .8), r.uniform(.55, .9), r.choice(GREENS))
        for k in range(6):                                   # a few blooms on top
            x, y = r.uniform(9784.2, 9787.0), r.uniform(fy - .55, fy + .55)
            _clump(m, x, y, ground(x, y) + .55, .22, .16, r.choice(["#b8452c", "#c9a12e", "#d3d6d9"]))

    # ---- kindergarten No. 123: fence with a gate, path inside the yard ---------
    for a in D.in_cell("areas", cell):
        kind = a.get("kind") or (a.get("tags") or {}).get("amenity") or ""
        if "kindergarten" not in kind:
            continue
        g = Polygon(a["ring"]).intersection(bx)
        if g.is_empty:
            continue
        ring = list(g.exterior.coords)
        gate_edge, gate_a, gate_b = None, None, None
        for i in range(len(ring) - 1):
            p, q = np.asarray(ring[i]), np.asarray(ring[i + 1])
            mid = (p + q) / 2
            if p[0] < 9730 and mid[0] < 9730 and (q - p)[1] < -20:   # the long west side facing the road
                gate_edge = (i, p, q)
                gate_a, gate_b = mid - (q - p) / np.linalg.norm(q - p) * 1.3, mid + (q - p) / np.linalg.norm(q - p) * 1.3
        segs = []
        for i in range(len(ring) - 1):
            p, q = np.asarray(ring[i]), np.asarray(ring[i + 1])
            if gate_edge and i == gate_edge[0]:
                segs += [(p, gate_a), (gate_b, q)]
            else:
                segs.append((p, q))
        near = bx.buffer(6)
        bpolys = [b.poly().buffer(.3) for b in D.buildings if near.intersects(b.poly())]
        for p, q in segs:
            L = float(np.hypot(*(q - p)))
            if L < .4:
                continue
            # the run stops where a building footprint stands in the way (a shed
            # sits inside the yard and the west edge of the ring crosses it)
            runs, start = [], None
            nstep = max(8, int(L * 4))
            for k in range(nstep + 1):
                t = k / nstep
                x, y = p + (q - p) * t
                inside = any(gp.contains(Point(x, y)) for gp in bpolys)
                if not inside and start is None:
                    start = t
                elif inside and start is not None:
                    if t - start > .03:
                        runs.append((start, t))
                    start = None
            if start is not None:
                runs.append((start, 1.0))
            for a, b in runs:
                _fence_run(m, p + (q - p) * a, p + (q - p) * b, r)
        if gate_a is not None:                             # path from the gate into the yard
            mid = (gate_a + gate_b) / 2
            _strip(m, "gravel", mid, (9745, -5762), 1.2, .02, GRAVEL)

    # ---- village yards: vegetable gardens and clothes lines --------------------
    _garden(m, 9624, -5775, 6, 4, 8, r)
    _garden(m, 9646, -5684, 6, 4, 84, r)
    _garden(m, 9612, -5683, 6, 4, 12, r)
    _garden(m, 9604, -5716.5, 6.5, 4.5, 80, r)
    _clothes_line(m, 9620, -5770, 130, r)
    _clothes_line(m, 9652, -5682, 90, r)
    _clothes_line(m, 9608, -5680, 100, r)


def place(cell):
    g = ground
    # monument: two benches and a bin on the south (street) side of the yard fence
    yield "furniture/bench", 9684.8, -5671.7, g(9684.8, -5671.7), 35, 1.0
    yield "furniture/bench", 9687.3, -5671.8, g(9687.3, -5671.8), -35, 1.0
    yield "furniture/bin_steel", 9685.2, -5672.7, g(9685.2, -5672.7), 0, 1.0
    # church plot: benches under the trees by the footpath
    yield "furniture/bench", 9780.0, -5674.0, g(9780.0, -5674.0), 170, 1.0
    yield "furniture/bench", 9786.0, -5681.0, g(9786.0, -5681.0), 200, 1.0
    # shop front on Boris Rangelov: bench and bin on the verge
    yield "furniture/bench", 9683.2, -5679.5, g(9683.2, -5679.5), 180, 1.0
    yield "furniture/bin_steel", 9683.4, -5682.5, g(9683.4, -5682.5), 0, 1.0
    # kindergarten gate: bench on the street side of the fence, facing the gate
    yield "furniture/bench", 9709.0, -5757.0, g(9709.0, -5757.0), 90, 1.0