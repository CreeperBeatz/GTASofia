"""c06_18 — the park under the blk 22 slope, the Св. Възкресение Христово church and
its forecourt, blk 22 itself and the volleyball courts at the south edge. What the
generic modules leave empty, this fills:
  * a gravel walk through the park: west along the boulevards' north side, around
    the big L-building, down to the church, with benches facing the green,
  * a paved church forecourt with two benches, a bin and flower beds,
  * worn desire-lines from the four entrances of blk 22 to a parallel path,
  * bollards in front of the garages, a bench + bin by the volleyball courts,
  * the house on Румяна: low garden fence, gate path and a clothes line.
Sizes in metres; everything deterministic (rng seeded from the cell name).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

CELL = "c06_18"
WORN_DZ = 0.085          # worn dirt over the yard (yard lies at .06)
STUB_W = 1.5
PAR_W = 2.2
PAR_OFF = 3.4
GRAVEL_DZ = 0.085        # park walk over the grass (grass lies at .06)
PAVE_DZ = 0.135
G_H = 1.1
CHURCH = (-415.5, 2087.0)      # forecourt centre, south of the church
CH_R = 6.0

# =====================================================================
#  helpers (standalone: nothing is imported from other cell files)
# =====================================================================
def _clip(g, cb, cut):
    if g is None or g.is_empty:
        return None
    g = g.intersection(cb).difference(cut)
    return g if not g.is_empty and g.area > 0.5 else None


def _path(g, w, cb, cut):
    return _clip(g.buffer(w / 2, cap_style=2, join_style=2), cb, cut)


def _z(x, y, dz=0.0):
    return float(ground(x, y)) + dz


def _worn_soil(m, worn, sf, step):
    """Worn paths must not vanish under the pavement slabs (.13): the part over
    yard/grass is drawn at .085, the part crossing paving at .155 (2 cm clear)."""
    hi = unary_union([sf[k] for k in ("pavement", "path_paved", "cycleway", "steps")
                      if k in sf and sf[k] is not None]) if any(k in sf for k in ("pavement", "path_paved")) else None
    lo = worn.difference(hi) if hi is not None else worn
    if not lo.is_empty and lo.area > .5:
        m.drape("soil", lo, WORN_DZ, step, "#c8b79c")
    up = worn.intersection(hi) if hi is not None else None
    if up is not None and not up.is_empty and up.area > .5:
        m.drape("soil", up, .155, step, "#c8b79c")


def _lane():
    """The traffic-lane area the checker uses: drivable roads near this cell."""
    near = cell_box(CELL).buffer(30)
    polys = [RO.line(rd).buffer(rd["width"] / 2 - .1, cap_style=2)
             for rd in RO.drivable()
             if not rd.get("tunnel") and not rd.get("bridge") and RO.line(rd).intersects(near)]
    return unary_union(polys) if polys else Point(1e7, 1e7)


def _entrances(b):
    ring = b.ring
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)
    out = []
    for e in (b.entrances or []):
        i, at = e["edge"], e["at"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q)
        if L < 1e-6:
            continue
        d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        n = (d[1], -d[0])
        mx, my = p[0] + d[0] * at, p[1] + d[1] * at
        if (mx + n[0] - cx) ** 2 + (my + n[1] - cy) ** 2 < (mx - cx) ** 2 + (my - cy) ** 2:
            n = (-n[0], -n[1])
        out.append(((mx + n[0] * .5, my + n[1] * .5), n, p, q))
    return out


def _clump(m, x, y, z, w, h, color):
    """Two crossed quads: one flower clump."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
        m.quad("plastic", (x - ca, y - sa, z), (x + ca, y + sa, z),
               (x + ca, y + sa, z + h), (x - ca, y - sa, z + h), color)


# =====================================================================
#  geometry
# =====================================================================
def build(cell, m, lod):
    if lod >= 2:
        return
    r = rng(cell, "detail")
    sf, cb = surfaces(cell), cell_box(cell)
    cut = unary_union([sf[k] for k in ("building", "carriageway", "tram_bed", "water", "cut")
                       if k in sf and sf[k] is not None])
    step = 4 if lod == 0 else 8

    # ---- gravel walk through the park, round the L-building to the church
    walk = LineString([(-596, 2094), (-566, 2091), (-540, 2089), (-516, 2087), (-508, 2092),
                       (-510, 2106), (-508, 2120), (-498, 2128), (-480, 2131), (-462, 2128),
                       (-448, 2120), (-438, 2110), (-428, 2102), (-421, 2096)])
    g = _path(walk, 1.9, cb, cut)
    if g is not None:
        m.drape("gravel", g, GRAVEL_DZ, step, "#c6b494")     # pale trodden gravel, not tarmac
    # a short spur up to the mapped pavement on the west
    spur = LineString([(-588, 2093), (-586, 2104), (-588, 2114)])
    g = _path(spur, 1.7, cb, cut)
    if g is not None:
        m.drape("gravel", g, GRAVEL_DZ, step, "#c6b494")

    # ---- worn desire-lines from the entrances of blk 22
    worn = []
    for b in D.in_cell("buildings", CELL):
        for (dx, dy), n, p, q in _entrances(b):
            par = LineString([(p[0] + n[0] * PAR_OFF, p[1] + n[1] * PAR_OFF),
                              (q[0] + n[0] * PAR_OFF, q[1] + n[1] * PAR_OFF)])
            g = _path(par, PAR_W, cb, cut)
            if g is not None:
                worn.append(g)
            stub = LineString([(dx, dy), (dx + n[0] * (PAR_OFF + .3), dy + n[1] * (PAR_OFF + .3))])
            g = _path(stub, STUB_W, cb, cut)
            if g is not None:
                worn.append(g)
    if worn:
        _worn_soil(m, unary_union(worn), sf, step)

    # ---- paved church forecourt
    fore = Point(CHURCH).buffer(CH_R, quad_segs=12)
    g = _clip(fore, cb, cut)
    if g is not None:
        m.drape("paving", g, PAVE_DZ, 2)

    if lod:
        return

    # ---- flower beds flanking the forecourt
    for (bx, by) in ((-421.5, 2084.0), (-409.5, 2084.5)):
        bed = _clip(Point(bx, by).buffer(1.15, quad_segs=8), cb, cut)
        if bed is None:
            continue
        m.drape("soil", bed, PAVE_DZ + .03, 2)
        x0, y0, x1, y1 = bed.bounds
        for _ in range(int(bed.area * 1.4)):
            fx, fy = r.uniform(x0, x1), r.uniform(y0, y1)
            p = Point(fx, fy)
            if not bed.contains(p):
                continue
            z = _z(fx, fy, PAVE_DZ + .03)
            _clump(m, fx, fy, z, r.uniform(.2, .3), r.uniform(.28, .4),
                   r.choice(["#a8503c", "#c9a227", "#d8d3c8", "#8a5a7c", "#b8663f"]))

    # ---- the house on Румяна (w167323711): low garden fence + clothes line
    b = D.by_id.get("w167323711")
    if b is not None:
        lane = _lane().buffer(.4)
        xs = [p[0] for p in b.ring]
        ys = [p[1] for p in b.ring]
        x0, x1, y0, y1 = min(xs) - 2.4, max(xs) + 2.4, min(ys) - 2.4, max(ys) + 2.4
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        gate_pt = ((x0 + x1) / 2, y0)                 # gate on the street side (south)
        def _blocked(px, py):
            return (cut.contains(Point(px, py)) or lane.contains(Point(px, py))
                    or not cb.buffer(1.0).contains(Point(px, py)))
        runs, cur = [], []
        for i in range(4):
            a, bb = ring[i], ring[i + 1]
            ls = LineString([a, bb])
            k = max(1, int(ls.length / 2.2))
            for t in np.linspace(0, 1, k + 1):
                p = ls.interpolate(t * ls.length)
                seg_mid = ls.interpolate(min(t * ls.length + 1.1, ls.length))
                if (_blocked(p.x, p.y)
                        or math.dist((seg_mid.x, seg_mid.y), gate_pt) < 2.3):
                    if len(cur) > 1:
                        runs.append(cur)
                    cur = []
                    continue
                cur.append((p.x, p.y))
        if len(cur) > 1:
            runs.append(cur)
        col = r.choice(["#8a7458", "#7a6248", "#6e5a42"])
        for run in runs:
            for (px, py) in run:
                m.box("wood", (px, py, _z(px, py, .06) + G_H / 2), (.07, .07, G_H), 0, col)
            for i in range(len(run) - 1):
                (ax, ay), (bx2, by2) = run[i], run[i + 1]
                dx, dy = bx2 - ax, by2 - ay
                L = math.hypot(dx, dy)
                if L < 1e-6 or L > 3.2:
                    continue
                ang = math.degrees(math.atan2(dy, dx))
                zm = (_z(ax, ay, .06) + _z(bx2, by2, .06)) / 2
                for h in (.42, .92):
                    m.box("wood", ((ax + bx2) / 2, (ay + by2) / 2, zm + h), (L, .035, .09), ang, col)
        gp = LineString([(gate_pt[0], min(ys) + .2), (gate_pt[0], gate_pt[1] - 6)])
        g = _path(gp, 1.4, cb, cut)
        if g is not None:
            _worn_soil(m, g, sf, 2)
        if not cut.contains(Point((x0 + x1) / 2, y1 + 1.5)) and not lane.contains(Point((x0 + x1) / 2, y1 + 1.5)):
            # clothes line behind the house
            z = _z((x0 + x1) / 2, y1 + 1.5, .07)
            for s in (-2, 2):
                m.box("wood", ((x0 + x1) / 2 + s, y1 + 1.5, z + 1.0), (.07, .07, 2.0), 0, "#7a6248")
            m.box("metal_dark", ((x0 + x1) / 2, y1 + 1.5, z + 1.92), (4.0, .025, .025), 0, "#4a4640")
            for k in range(3):
                cx = (x0 + x1) / 2 - 1.2 + k * 1.2
                m.quad("fabric", (cx - .3, y1 + 1.5, z + 1.88), (cx + .3, y1 + 1.5, z + 1.88),
                       (cx + .34, y1 + 1.56, z + 1.1), (cx - .34, y1 + 1.56, z + 1.1),
                       r.choice(["#e8e4da", "#b9c3c9", "#c9b896"]))

    # ---- worn grass where the park paths bend (the grass everyone walks on)
    for (cx2, cy2, rad) in ((-516, 2087, 3.5), (-508, 2106, 3.0), (-448, 2120, 3.0),
                            (-560, 2090, 3.0), (-536, 2088, 2.5)):
        a = np.linspace(0, 2 * math.pi, 10, endpoint=False)
        rr = rng(cx2, cy2, "blob")
        rad2 = rad * (1 + np.array([rr.uniform(-.4, .4) for _ in range(10)]))
        blob = shapely.Polygon(np.column_stack([cx2 + rad2 * np.cos(a), cy2 + rad2 * np.sin(a)]))
        blob = _clip(blob, cb, cut)
        if blob is not None and blob.area > 8:
            m.drape("grass_dry", blob, GRAVEL_DZ, 4, "#cfc6ae")


# =====================================================================
#  props
# =====================================================================
def _ok(x, y, margin=.5):
    if RO.in_lane(x, y, margin):
        return False
    for b in D.in_cell("buildings", CELL):
        if Polygon(b.ring).buffer(.3).contains(Point(x, y)):
            return False
    return True


def place(cell):
    # benches facing the park walk
    for (x, y, rot) in ((-560.0, 2092.6, 270.0), (-527.0, 2089.6, 270.0), (-511.6, 2112.0, 0.0),
                        (-472.0, 2132.6, 90.0), (-436.5, 2108.5, 135.0)):
        if _ok(x, y, .6):
            yield "furniture/bench_iron", x, y, _z(x, y, .09), rot, 0.95
    # church forecourt: two benches, a bin
    for (x, y, rot) in ((-420.0, 2085.5, 90.0), (-411.0, 2085.5, 90.0)):
        if _ok(x, y, .6):
            yield "furniture/bench_iron", x, y, _z(x, y, PAVE_DZ), rot, 0.95
    if _ok(-415.5, 2083.0, .6):
        yield "furniture/bin_steel", -415.5, 2083.0, _z(-415.5, 2083.0, PAVE_DZ), 0.0, 1.0
    # blk 22 entrances: benches + bins by the parallel path
    for (x, y, rot) in ((-536.8, 2172.5, 90.0), (-519.6, 2175.0, 90.0), (-502.3, 2177.5, 90.0)):
        if _ok(x, y, .6):
            yield "furniture/bench", x, y, _z(x, y, .07), rot, 0.95
    for (x, y) in ((-556.4, 2169.5), (-534.5, 2172.0), (-517.5, 2174.5), (-500.3, 2177.0)):
        if _ok(x, y, .6):
            yield "furniture/bin_steel", x, y, _z(x, y, .07), 20.0, 1.0
    # volleyball courts at the south edge: a bench and a bin at the court side
    for (x, y, rot) in ((-498.5, 2004.5, 180.0), (-513.0, 2002.0, 0.0)):
        if _ok(x, y, .6):
            yield "furniture/bench", x, y, _z(x, y, .07), rot, 0.95
    if _ok(-495.5, 2002.5, .6):
        yield "furniture/bin_steel", -495.5, 2002.5, _z(-495.5, 2002.5, .07), 90.0, 1.0
    # bollards in front of the garages (east side)
    for y in (2003.0, 2009.0, 2015.0, 2021.0):
        x = -524.0
        if _ok(x, y, .3):
            yield "furniture/bollard", x, y, _z(x, y, .06), 0.0, 1.0
    # drinking fountain + bin where the park walk meets the church spur
    if _ok(-424.0, 2098.0, .6):
        yield "furniture/bin_steel", -424.0, 2098.0, _z(-424.0, 2098.0, .09), 180.0, 1.0