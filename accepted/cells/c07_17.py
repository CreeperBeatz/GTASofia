"""c07_17 — Krasno Pole blk 331А/331/334/342/343 and the old villas on Криворечна
паланка. What the generic modules leave empty, this fills:
  * worn dirt desire-lines from every mapped entrance: a stub from each door to a
    parallel path along the facade,
  * three little playgrounds: a full sand-bed set by blk 342, equipment-only sets
    on the paved path near 343 and by the 331А corner,
  * the old houses: low post-and-rail garden fences towards the street, gates,
    clothes lines and worn paths from the gates to the pavement,
  * benches and bins by the entrances and the playgrounds.
Sizes in metres; everything deterministic (rng seeded from the cell name).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

CELL = "c07_17"
WORN_DZ = 0.085          # worn dirt over the yard (yard lies at .06)
STUB_W = 1.5
PAR_W = 2.2
PAR_OFF = 3.4
G_H = 1.1                # garden fence: posts and two rails
GATE_W = 2.4
PLAYS = ((-314.2, 1816.1, True),        # full set with a sand bed
         (-213.3, 1833.6, False),       # equipment only, on the paved path
         (-239.5, 1902.0, False))
HOUSES = ("w167324196", "w167324405", "w167324048", "w167324300")
KRIVARECHNA = "Криворечна паланка"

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
    """(door point, outward normal) for every mapped entrance of building b."""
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


def _street_line():
    for rd in D.roads:
        if (rd.get("tags") or {}).get("name") == KRIVARECHNA:
            return LineString(rd["pts"])
    return None


def _clothesline(m, x, y, ang, r):
    """Two wooden posts, a wire and a few hanging cloths."""
    z = _z(x, y, .07)
    a = math.radians(ang)
    dx, dy = math.cos(a), math.sin(a)
    L = r.uniform(3.6, 4.6)
    for s in (-1, 1):
        px, py = x + dx * L / 2 * s, y + dy * L / 2 * s
        m.box("wood", (px, py, z + 1.0), (.07, .07, 2.0), ang,
              r.choice(["#7a6248", "#8a7458", "#6e5a42"]))
    m.box("metal_dark", (x, y, z + 1.92), (L, .025, .025), ang, "#4a4640")
    for k in range(r.randint(2, 4)):
        t = (k + .5) / 3.5 - .21
        cx, cy = x + dx * L * t, y + dy * L * t
        w, h = r.uniform(.55, .8), r.uniform(.7, 1.0)
        ex, ey = -dy * w / 2, dx * w / 2
        m.quad("fabric", (cx - ex, cy - ey, z + 1.88), (cx + ex, cy + ey, z + 1.88),
               (cx + ex + dx * .06, cy + ey + dy * .06, z + 1.88 - h),
               (cx - ex + dx * .06, cy - ey + dy * .06, z + 1.88 - h),
               r.choice(["#e8e4da", "#b9c3c9", "#c9b896", "#a8b0bc", "#d3c7b2"]))


def _rail_fence(m, run_pts, r):
    """Posts and two rails along a point list; gaps over 3.2 m are not bridged."""
    post_col = r.choice(["#8a7458", "#7a6248", "#6e5a42"])
    for (px, py) in run_pts:
        m.box("wood", (px, py, _z(px, py, .06) + G_H / 2), (.07, .07, G_H), 0, post_col)
    for i in range(len(run_pts) - 1):
        (ax, ay), (bx, by) = run_pts[i], run_pts[i + 1]
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy)
        if L < 1e-6 or L > 3.2:
            continue
        ang = math.degrees(math.atan2(dy, dx))
        za, zb = _z(ax, ay, .06), _z(bx, by, .06)
        zm = (za + zb) / 2
        for h in (.42, .92):
            m.box("wood", ((ax + bx) / 2, (ay + by) / 2, zm + h), (L, .035, .09), ang, post_col)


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

    # ---- worn desire-lines from the entrances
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

    # ---- the full playground: sand bed (equipment from place())
    cx, cy = PLAYS[0][0], PLAYS[0][1]
    bed = sbox(cx - 4.2, cy - 2.8, cx + 4.2, cy + 2.8).buffer(2.4, quad_segs=6)
    bed = _clip(bed, cb, cut)
    if bed is not None:
        m.drape("sand", bed, .09, 4, "#dde2e0")

    if lod:
        return

    # ---- the old villas on Криворечна паланка: low garden fences, clothes lines,
    #      worn paths from the gate to the street
    street = _street_line()
    lane = _lane().buffer(.4)
    for bid in HOUSES:
        b = D.by_id.get(bid)
        if b is None or b.cell != CELL:
            continue
        xs = [p[0] for p in b.ring]
        ys = [p[1] for p in b.ring]
        x0, x1, y0, y1 = min(xs) - 2.6, max(xs) + 2.6, min(ys) - 2.6, max(ys) + 2.6
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        c = ((x0 + x1) / 2, (y0 + y1) / 2)
        if street is not None:
            q = shapely.ops.nearest_points(Point(c), street)[1]
            # which side of the rectangle faces the street: the edge whose midpoint is nearest
            edges = [((ring[i], ring[i + 1])) for i in range(4)]
            side = min(edges, key=lambda e: math.dist(((e[0][0] + e[1][0]) / 2, (e[0][1] + e[1][1]) / 2), (q.x, q.y)))
            gate_pt = ((side[0][0] + side[1][0]) / 2, (side[0][1] + side[1][1]) / 2)
        else:
            gate_pt = (c[0], y0)
        # fence: the four sides, with a gate gap in the middle of the street side;
        # no posts inside neighbours, on drives or outside the cell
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
                        or math.dist((seg_mid.x, seg_mid.y), gate_pt) < GATE_W / 2 + 1.1):
                    if len(cur) > 1:
                        runs.append(cur)
                    cur = []
                    continue
                cur.append((p.x, p.y))
        if len(cur) > 1:
            runs.append(cur)
        for run in runs:
            _rail_fence(m, run, r)
        # worn path from the gate towards the street
        if street is not None:
            d = (q.x - gate_pt[0], q.y - gate_pt[1])
            dl = math.hypot(*d) or 1.0
            gp = LineString([gate_pt, (gate_pt[0] + d[0] / dl * min(dl, 9), gate_pt[1] + d[1] / dl * min(dl, 9))])
            g = _path(gp, 1.4, cb, cut)
            if g is not None:
                _worn_soil(m, g, sf, 2)
        # clothes line in the yard beside the house
        lx = (x0 + x1) / 2 + r.uniform(-1.2, 1.2)
        ly = (y0 + y1) / 2 + r.uniform(-1.2, 1.2)
        if not cut.contains(Point(lx, ly)) and not lane.contains(Point(lx, ly)):
            _clothesline(m, lx, ly, r.uniform(-30, 30) + (0 if (x1 - x0) > (y1 - y0) else 90), r)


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
    # benches + bins by the entrances of 331А / 331 / 334 / 342 / 343
    for (x, y, rot) in ((-383.0, 1813.4, 135.0), (-361.0, 1831.8, 135.0), (-341.0, 1852.9, 135.0),
                        (-301.5, 1890.6, 315.0), (-282.5, 1906.6, 315.0), (-261.0, 1924.7, 315.0),
                        (-275.0, 1827.5, 45.0), (-286.5, 1839.2, 45.0), (-298.2, 1851.2, 45.0),
                        (-232.4, 1869.0, 45.0), (-243.9, 1880.7, 45.0), (-255.6, 1892.7, 45.0),
                        (-201.4, 1917.5, 45.0), (-213.1, 1929.5, 45.0)):
        if _ok(x, y, .6):
            yield "furniture/bench", x, y, _z(x, y, .07), rot, 0.95
    for (x, y) in ((-381.0, 1810.5), (-339.0, 1850.0), (-300.0, 1887.5), (-279.5, 1903.5),
                   (-273.5, 1824.5), (-254.0, 1889.5), (-199.5, 1914.5), (-211.0, 1926.5)):
        if _ok(x, y, .6):
            yield "furniture/bin_steel", x, y, _z(x, y, .07), 20.0, 1.0
    # playground 1 (full set on sand, by blk 342)
    cx, cy = PLAYS[0][0], PLAYS[0][1]
    for (nm, dx, dy, rot) in (("furniture/swing", -3.0, .4, 10.0), ("furniture/slide", 2.8, 1.4, 200.0),
                              ("furniture/climbing_frame", 1.0, -2.4, 80.0),
                              ("furniture/seesaw", -1.2, 2.6, 250.0),
                              ("furniture/spring_rider", 3.4, -1.8, 130.0)):
        x, y = cx + dx, cy + dy
        if _ok(x, y, .4):
            yield nm, x, y, _z(x, y, .09), rot, 1.0
    # playgrounds 2 and 3: equipment only, on the paved path
    for (nm, dx, dy, rot) in (("furniture/swing", -2.4, .2, 340.0), ("furniture/slide", 2.2, 1.0, 160.0),
                              ("furniture/spring_rider", .4, -2.4, 60.0)):
        x, y = PLAYS[1][0] + dx, PLAYS[1][1] + dy
        if _ok(x, y, .4):
            yield nm, x, y, _z(x, y, .13), rot, 1.0
    for (nm, dx, dy, rot) in (("furniture/swing", -2.2, -.6, 20.0), ("furniture/seesaw", 2.4, .8, 200.0)):
        x, y = PLAYS[2][0] + dx, PLAYS[2][1] + dy
        if _ok(x, y, .4):
            yield nm, x, y, _z(x, y, .13), rot, 1.0
    # benches by the two path-only playgrounds
    for (x, y, rot) in ((-216.5, 1831.0, 250.0), (-236.0, 1899.5, 30.0)):
        if _ok(x, y, .6):
            yield "furniture/bench", x, y, _z(x, y, .13), rot, 0.95