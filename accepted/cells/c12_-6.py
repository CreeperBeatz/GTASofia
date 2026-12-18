"""c12_-6: the villa gardens of Георги Черкин / Борис Ибришимов / Луи Айер / 418-та.
What the map leaves empty: low garden fences at the street side (wire on posts,
tube rails, low plaster walls, trimmed hedges), worn driveway paths from the gate
to each front door, clothes lines in the side yards, a few cars parked in the
yard. Everything on the ground, nothing in the traffic lanes, heights from
ground(x, y)."""
import functools
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng
from ks import roads as R

CARS = ["hatch", "saloon", "wagon", "punto", "logan", "suzuki", "compact", "vaz"]
FENCE_COL = ["#cfc6b1", "#d8d2c0", "#c9c4ba", "#d3c9b2"]
HEDGE = ["#4d5a3e", "#556349", "#465239", "#5b674c"]
POST = "#b3aea5"


@functools.lru_cache(maxsize=None)
def _lanes(cell):
    """the traffic lanes near the cell, measured exactly like the checker does"""
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(30)
    ls = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
          for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    return shapely.union_all(ls) if ls else Point(1e9, 1e9)


def _xy(p):
    return (p.x, p.y) if hasattr(p, "x") else (p[0], p[1])


def _angle(p, q):
    p, q = _xy(p), _xy(q)
    return math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))


def _line(g):
    if g.is_empty:
        return None
    if g.geom_type == "LineString":
        return g
    ls = [x for x in getattr(g, "geoms", []) if x.geom_type == "LineString"]
    return max(ls, key=lambda x: x.length) if ls else None


def _clear(seg, bad):
    """the middle part of seg that stays 0.45 m clear of the buildings, or None"""
    for k in range(4):
        f = 1 - .22 * k
        if f < .35:
            break
        a = seg.interpolate((1 - f) / 2, normalized=True)
        b = seg.interpolate((1 - f) / 2 + f, normalized=True)
        s2 = LineString([a, b])
        if not s2.buffer(.45).intersects(bad):
            return s2
    return None


def _yards(cell):
    """per house: the street-facing edge, the fence line at the garden border,
    the gate point, the lateral direction and the nearest road width. The street
    side comes from geometry (nearest drivable road in front of an edge), because
    half the lanes here are unnamed service roads."""
    bx = D.cells[cell]["bounds"]
    clip = shapely.box(bx[0] + .4, bx[1] + .4, bx[2] - .4, bx[3] - .4)
    near = shapely.box(*bx).buffer(60)
    rlines = [(R.line(r), r["width"]) for r in R.drivable() if shapely.intersects(R.line(r), near)]
    hs = shapely.union_all([b.poly() for b in D.buildings if shapely.intersects(b.poly(), near)])
    lanes = _lanes(cell)
    for b in D.in_cell("buildings", cell):
        r = rng(b.id, "yard")
        n = len(b.ring)
        best = None                                              # (edge-to-road dist, edge no, offset, width)
        for e in b.edges:
            if e["party"] >= .5:
                continue
            p0, p1 = b.ring[e["i"]][:2], b.ring[(e["i"] + 1) % n][:2]
            seg = LineString([p0, p1])
            mid = seg.interpolate(.5, normalized=True)
            nrm = e["normal"]
            cand = None
            for rl, w in rlines:
                d = seg.distance(rl)
                if d > 16:
                    continue
                q = rl.interpolate(rl.project(mid), normalized=True)   # the road must lie in front of the edge
                if (q.x - mid.x) * nrm[0] + (q.y - mid.y) * nrm[1] <= 0:
                    continue
                if cand is None or d < cand[0]:
                    cand = (d, w)
            off = cand[0] - cand[1] / 2 - 1.8 if cand else 99
            if cand and off >= .6 and (best is None or cand[0] < best[0]):
                best = (cand[0], e["i"], off, cand[1])
        if best is None:
            continue
        d, i, off, w = best
        p0, p1 = b.ring[i][:2], b.ring[(i + 1) % n][:2]
        nrm = b.edges[i]["normal"]
        f0 = (p0[0] + nrm[0] * off, p0[1] + nrm[1] * off)
        f1 = (p1[0] + nrm[0] * off, p1[1] + nrm[1] * off)
        fs = _line(LineString([f0, f1]).intersection(clip))
        if fs is None or fs.length < 4.5:
            continue
        fs = _clear(fs, hs)
        if fs is None:
            continue
        # nothing in the traffic lanes: the fence itself, and no road running
        # between the house and its fence (unnamed service roads do that here)
        if fs.buffer(.6).intersects(lanes) or shapely.Polygon([p0, p1, f1, f0]).intersects(lanes):
            continue
        yield r, b, None, fs, nrm, w, off, (p0, p1), clip, hs


def _posts(m, seg, step, h, wd, col):
    n = max(2, int(seg.length / step) + 1)
    for k in range(n):
        p = seg.interpolate(k / (n - 1), normalized=True)
        z = ground(p.x, p.y)
        m.box("concrete", (p.x, p.y, z + h / 2 - .05), (wd, wd, h), 0, col)


def _rail(m, seg, h, col, r=.012):
    a, b = seg.interpolate(0, normalized=True), seg.interpolate(1, normalized=True)
    za, zb = ground(a.x, a.y), ground(b.x, b.y)
    m.tube("metal_dark", [(a.x, a.y, za + h), (b.x, b.y, zb + h)], r, 4, col)


def _fence(m, seg, r):
    t = r.choice(["wire", "wire", "wire", "metal", "wall", "hedge"])
    L = seg.length
    g = min(3.0, L * .3)
    a = seg.interpolate(0, normalized=True)
    b = seg.interpolate(1, normalized=True)
    g0 = seg.interpolate((L - g) / 2 / L, normalized=True)
    g1 = seg.interpolate((L + g) / 2 / L, normalized=True)
    for s in (LineString([a, g0]), LineString([g1, b])):
        if s.length < 1.0:
            continue
        if t == "wire":
            _posts(m, s, 2.6, 1.1, .09, POST)
            for h in (.45, .75, 1.05):
                _rail(m, s, h, "#8b8f92")
        elif t == "metal":
            _posts(m, s, 2.0, 1.2, .05, "#6d7073")
            _rail(m, s, .3, "#787c80", .015)
            _rail(m, s, 1.15, "#787c80", .015)
            n = max(2, int(s.length / .8))
            for k in range(n + 1):
                p = s.interpolate(k / n, normalized=True)
                z = ground(p.x, p.y)
                m.box("metal_dark", (p.x, p.y, z + .62), (.025, .025, 1.06), 0, "#787c80")
        elif t == "wall":
            p, q = s.interpolate(0, normalized=True), s.interpolate(1, normalized=True)
            m.sweep("plaster", [(-.11, -.15), (.11, -.15), (.11, .72), (-.11, .72)],
                    [(p.x, p.y), (q.x, q.y)], z=lambda xs, ys: ground(xs, ys), closed=True,
                    color=r.choice(FENCE_COL))
            mx, my = (p.x + q.x) / 2, (p.y + q.y) / 2                      # a darker coping on top
            m.box("plaster", (mx, my, ground(mx, my) + .755), (s.length + .06, .3, .07),
                  _angle(p, q), "#b3ada1")
        else:
            p, q = s.interpolate(0, normalized=True), s.interpolate(1, normalized=True)
            mx, my = (p.x + q.x) / 2, (p.y + q.y) / 2
            hh = r.uniform(1.0, 1.35)
            m.box("flat", (mx, my, ground(mx, my) + hh / 2 - .05), (s.length, .42, hh),
                  _angle(p, q), r.choice(HEDGE), bottom=False)
    if t == "wall":
        for p in (g0, g1):
            z = ground(p.x, p.y)
            m.box("plaster", (p.x, p.y, z + .5), (.3, .3, 1.0), 0, "#c9c4ba")


def build(cell, m, lod):
    lanes = _lanes(cell)
    for r, b, e, fs, nrm, w, off, ends, clip, hs in _yards(cell):
        gc = fs.interpolate(.5, normalized=True)
        # worn path: from just outside the carriageway, through the gate, to the front door
        p0, p1 = ends
        out = (gc.x + nrm[0] * 1.85, gc.y + nrm[1] * 1.85)         # just past the kerb, at the garden border
        door = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        path = LineString([out, (gc.x, gc.y), door]).buffer(.7, cap_style=2)
        m.drape(r.choice(["gravel", "gravel", "paving"]), path, .08, 2)
        if lod:
            continue
        _fence(m, fs, r)
        td = (nrm[1], -nrm[0])                                   # lateral, along the street
        if r.random() < .3 and off >= 3.2:                       # clothes line, only with yard depth
            pa = (gc.x - td[0] * 1.7 - nrm[0] * 2.4, gc.y - td[1] * 1.7 - nrm[1] * 2.4)
            pb = (gc.x + td[0] * 1.7 - nrm[0] * 2.4, gc.y + td[1] * 1.7 - nrm[1] * 2.4)
            cl = LineString([pa, pb]).buffer(.3)
            if cl.intersects(lanes) or cl.intersects(hs):
                continue
            for (px, py) in (pa, pb):
                m.box("metal_dark", (px, py, ground(px, py) + .95), (.05, .05, 1.95), 0, "#7d8286")
            m.tube("metal_dark", [(pa[0], pa[1], ground(*pa) + 1.9), (pb[0], pb[1], ground(*pb) + 1.9)],
                   .006, 4, "#3a3d40")


def place(cell):
    for r, b, e, fs, nrm, w, off, ends, clip, hs in _yards(cell):
        if r.random() > .4 or off < 2.8:
            continue
        gc = fs.interpolate(.5, normalized=True)
        td = (nrm[1], -nrm[0])
        sgn = 1 if r.random() < .5 else -1
        cx, cy = gc.x + td[0] * sgn * 2.6 - nrm[0] * 1.6, gc.y + td[1] * sgn * 2.6 - nrm[1] * 1.6
        if not clip.contains(Point(cx, cy)) or hs.contains(Point(cx, cy)) or R.in_lane(cx, cy):
            continue
        yield "vehicles/" + r.choice(CARS), cx, cy, float(ground(cx, cy)), _angle(gc, (gc.x + td[0], gc.y + td[1])) + r.uniform(-6, 6), 1.0