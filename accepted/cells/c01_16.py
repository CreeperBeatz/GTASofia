"""Cell c01_16 - the old village mahala west of Boris Sarafov street.

Dense one-storey houses with gardens, outbuildings behind them, a small
Orthodox church with a paved apron at the Knizhovnik junction, a wood strip
along the south edge.  The shared ground modules already build the garden
fences, the trees and the mapped light poles; what this cell adds is:

  build()  worn dirt paths from every front door to its gate at the fence
           (the village paths are unmapped, so the automatic fences have no
           gate gaps - the path and the concrete doorstep mark where the gate
           stands), plus yard life on part of the plots: clothes lines,
           vegetable patches, wood stacks.
  place()  street lamps along the roads (only 4 poles are mapped, all in the
           north-east), benches on the church apron and in the south wood,
           a picnic table, a waste container by the shed cluster.

Nothing stands in a traffic lane (R.in_lane / R.blocks_lane), every height
comes from ground(x, y), all variety from rng(ids).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from ks.build import arch_of
from ground import barriers as GB

SOILS = ["#8d7f6a", "#94897b", "#7f7263", "#9a8d78", "#87796a"]     # worn dirt, never fresh
CLOTH = ["#b0413a", "#3f5d8a", "#c8b48a", "#5d7a5a", "#8a8578", "#a06a4a"]   # muted laundry
WOODC = ["#7a6a52", "#6e5f4a", "#84705a", "#5f5346"]
EARTH = "#5a4a38"


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g.contains(pt): return k
    return None


def _garden_runs(cell, sf):
    """The same fence runs ground/barriers._gardens builds: yard edges on the pavement side."""
    yards, pav = sf.get("yard"), sf.get("pavement")
    if yards is None or pav is None: return []
    houses = [b for b in D.in_cell("buildings", cell) if arch_of(b) == "house"]
    if not houses: return []
    hp = [Polygon(b.ring) for b in houses]
    pb = pav.buffer(0.9)
    mapped = [LineString(l["pts"]) for l in D.in_cell("lines", cell) if l["kind"].startswith("barrier")]
    runs, accepted = [], []
    for y in GB._polys(yards):
        if y.geom_type != "Polygon" or y.area < 60: continue
        if not any(y.distance(h) < 14 for h in hp): continue
        segs = []
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString": continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0: segs.append((p, q))
        for run in GB._chain_segments(segs):
            ls = LineString(run)
            if ls.length < 3: continue
            if any(ls.distance(mp) < 1.3 for mp in mapped): continue
            if any(ls.distance(acc) < 1.2 for acc in accepted): continue
            accepted.append(ls); runs.append(ls)
    return runs


def _front(b):
    """(door point, outward normal) of the street-facing entrance / main edge."""
    ring = b.ring
    for en in b.entrances or []:
        e = b.edges[en["edge"]]
        if e.get("party", 0) < .5:
            p, q = np.asarray(ring[e["i"]]), np.asarray(ring[(e["i"] + 1) % len(ring)])
            u = (q - p) / max(np.hypot(*(q - p)), 1e-9)
            at = min(max(en.get("at") or 0.0, 0.6), e["len"] - 0.6)
            return p + u * at, np.asarray(e["normal"], dtype=float)
    e = b.main_edge()
    if e is None or e.get("party", 1) > .5: return None
    p, q = np.asarray(ring[e["i"]]), np.asarray(ring[(e["i"] + 1) % len(ring)])
    u = (q - p) / max(np.hypot(*(q - p)), 1e-9)
    return (p + q) / 2, np.asarray(e["normal"], dtype=float)


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 1: return
    sf = surfaces(cell)
    runs = _garden_runs(cell, sf)
    if not runs: return
    houses = [b for b in D.in_cell("buildings", cell) if arch_of(b) == "house"]
    bpolys = shapely.union_all([Polygon(b.ring) for b in D.in_cell("buildings", cell)])
    bx = cell_box(cell).buffer(-1.2)                    # nothing of mine may poke past the cell
    bxin = cell_box(cell).buffer(-3.6)                  # room for a whole yard-life prop
    hard = shapely.union_all([g for k, g in sf.items() if k in ("carriageway", "pavement", "water")]).buffer(-.25) if sf else None

    def ok(p, pad=.6):
        """Footprint point of a yard item: inside the cell margin, out of any traffic
        lane, clear of every building (the checker tests 0.3 m inside outlines)."""
        if not bxin.contains(Point(float(p[0]), float(p[1]))): return False
        if R.in_lane(float(p[0]), float(p[1]), 0.0): return False
        return bpolys.distance(Point(float(p[0]), float(p[1]))) >= pad

    for b in houses:
        f = _front(b)
        if f is None: continue
        door, n = f
        r = rng(b.id, "gate")
        # nearest fence run in front of the door: outward side, close, no road between
        best = None
        for ls in runs:
            s = ls.project(Point(door))
            q = ls.interpolate(s)
            g = np.array([q.x, q.y])
            v = g - door
            d = float(np.hypot(*v))
            if not (2.5 < d < 20 and v @ n > .3 * d): continue
            if hard is not None and hard.intersects(LineString([tuple(door), tuple(g)])): continue
            if best is None or d < best[0]: best = (d, ls, s, q)
        if best is None: continue
        d, ls, s, q = best
        gate = np.array([q.x, q.y])
        if not (bx.contains(Point(door)) and bx.contains(Point(gate))): continue
        tan = np.array(ls.interpolate(min(ls.length, s + .5)).coords[0]) - np.array(ls.interpolate(max(0, s - .5)).coords[0])
        tan = tan / max(np.hypot(*tan), 1e-9)

        # worn path: door -> gate, slightly wanderers, ends 0.45 m short of the fence
        end = gate - (gate - door) / d * 0.45
        npts = max(2, int(d / (1.2 if not lod else 2.6)) + 1)
        pts = []
        for i in range(npts):
            t = i / (npts - 1)
            p = door + (end - door) * t
            if 0 < i < npts - 1:
                w = r.uniform(-.14, .14) * math.sin(math.pi * t)
                p = p + np.array([-tan[1], tan[0]]) * w
            pts.append((p[0], p[1]))
        m.ribbon("soil", pts, r.uniform(.9, 1.3), lambda xs, ys: ground(xs, ys) + .085,
                 color=r.choice(SOILS))
        if not lod:
            # concrete doorstep where the gate stands, on the yard side of the fence
            st = gate - (gate - door) / d * .55
            m.box("concrete", (st[0], st[1], ground(st[0], st[1]) + .075), (1.15, .55, .11),
                  math.degrees(math.atan2(tan[1], tan[0])), color="#a8a49a")

        # ---- yard life on part of the plots (near views only): the free ground
        #      is behind and beside the house, so sample a ring around it
        if lod: continue
        ry = rng(b.id, "yard")
        if ry.random() > .45: continue
        ctr = np.array(b.centre, dtype=float)
        r0 = min(b.box) / 2
        path = LineString([pts[0], pts[-1]])
        spot = None
        for _ in range(24):
            ang = ry.uniform(0, 2 * math.pi)
            c = ctr + np.array([math.cos(ang), math.sin(ang)]) * ry.uniform(r0 + 1.2, r0 + 7.0)
            yg = sf.get("yard")
            if yg is None or not shapely.contains(yg, Point(c)): continue
            if not ok(c, .8): continue
            if path.distance(Point(c)) < 1.5: continue
            spot = c; break
        if spot is None: continue
        what = ry.choices(("line", "veg", "wood"), (42, 33, 25))[0]
        ang = math.atan2(tan[1], tan[0]) + (ry.uniform(-.35, .35) if what != "veg" else 0)
        u = np.array([math.cos(ang), math.sin(ang)])

        lat = np.array([-u[1], u[0]])

        if what == "line":                                   # clothes line with a few cloths
            half = ry.uniform(2.2, 3.0)
            a, c2 = spot - u * half, spot + u * half
            if not all(ok(p, .8) for p in (a, (a + c2) / 2, c2)): continue
            za, zc = ground(*a), ground(*c2)
            for p, z in ((a, za), (c2, zc)):
                m.box("wood", (p[0], p[1], z + .88), (.09, .09, 1.76), 0, color="#6e5f4a")
            top = max(za, zc) + 1.72
            m.tube("metal_dark", [(a[0], a[1], top - (za - zc) / 2), ((a[0] + c2[0]) / 2, (a[1] + c2[1]) / 2, top - .14),
                                  (c2[0], c2[1], top + (za - zc) / 2)], .014, sides=4)
            ncloth = ry.randint(2, 4)
            for k in range(ncloth):
                t = (k + .5) / ncloth
                cw = ry.uniform(.55, .85); ch = ry.uniform(.7, 1.05)
                p0 = a + (c2 - a) * max(.08, min(.92, t - cw / (2 * half)))
                p1 = a + (c2 - a) * max(.08, min(.92, t + cw / (2 * half)))
                zw = top - .16
                m.quad("fabric", (p0[0], p0[1], zw), (p1[0], p1[1], zw),
                       (p1[0], p1[1], zw - ch), (p0[0], p0[1], zw - ch), color=ry.choice(CLOTH))
        elif what == "veg":                                  # vegetable patch: soil + ridges
            lw, lt = ry.uniform(2.8, 3.6), ry.uniform(3.8, 5.2)
            ring = [tuple(spot + u * sx * lt / 2 + lat * sy * lw / 2)
                    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            if any(not ok(p, .5) for p in ring): continue
            m.drape("soil", Polygon(ring), dz=.10, step=2, color=EARTH)
            for k in range(3):
                c = spot + lat * (k - 1) * lw / 3.2
                if any(not ok(c + u * su * .17 + lat * sv * lt * .4) for su in (-1, 1) for sv in (-1, 1)): continue
                m.box("soil", (c[0], c[1], ground(*c) + .06), (.34, lt * .8, .12),
                      math.degrees(ang), color="#63523e")
        else:                                                # wood stack against nothing in particular
            if not all(ok(spot + u * su * .85 + lat * sv * .475, .5) for su in (-1, 1) for sv in (-1, 1)): continue
            m.box("wood", (spot[0], spot[1], ground(*spot) + .26), (1.7, .95, .52),
                  math.degrees(ang), color=ry.choice(WOODC))
            m.box("wood", (spot[0], spot[1], ground(*spot) + .70), (1.5, .8, .38),
                  math.degrees(ang) + 90, color=ry.choice(WOODC))


# ------------------------------------------------------------------ place
_DZ = {"pavement": .13, "path_paved": .13, "grass": .06, "yard": .06, "wood": .06,
       "path_unpaved": .02, "bare": .04}
_OKS = ("pavement", "path_paved", "grass", "yard", "path_unpaved")


def place(cell):
    sf = surfaces(cell)
    for g in sf.values(): shapely.prepare(g)
    box = cell_box(cell).buffer(-2.5)
    bpolys = shapely.union_all([Polygon(b.ring) for b in D.in_cell("buildings", cell)])
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
    poles = [(p["x"], p["y"]) for p in D.points.get("light_pole", []) if p.get("cell") == cell]
    mine = []

    def free(x, y, tree_gap=2.2):
        if not box.contains(Point(x, y)): return False
        if R.in_lane(x, y, .4): return False
        if bpolys.distance(Point(x, y)) < .9: return False
        if any(math.hypot(x - t[0], y - t[1]) < tree_gap for t in trees): return False
        if any(math.hypot(x - p[0], y - p[1]) < 15 for p in poles + mine): return False
        return True

    # ---------------- street lamps along the mapped roads ----------------
    for rd in D.in_cell("roads", cell):
        if rd["kind"] not in ("residential", "service") or len(rd.get("pts") or []) < 2: continue
        ln = LineString(rd["pts"]); w = rd.get("width") or 6.0
        if ln.length < 55: continue
        gravel = (rd.get("tags") or {}).get("surface") == "gravel"
        n = max(1, round(ln.length / 38))
        for k in range(n):
            c = ln.interpolate((k + .5) * ln.length / n)
            a = ln.interpolate(max(0, (k + .5) * ln.length / n - .5)); b2 = ln.interpolate(min(ln.length, (k + .5) * ln.length / n + .5))
            dirdeg = math.degrees(math.atan2(b2.y - a.y, b2.x - a.x))
            px, py = math.cos(math.radians(dirdeg + 90)), math.sin(math.radians(dirdeg + 90))
            spot = None
            for sgn in ((1, -1) if k % 2 == 0 else (-1, 1)):
                for off in np.arange(w / 2 + 1.0, w / 2 + 7.5, .4):
                    x, y = c.x + px * off * sgn, c.y + py * off * sgn
                    cl = _cls(sf, x, y)
                    if cl not in _OKS: continue
                    if not free(x, y, 2.6): continue
                    spot = (x, y, cl); break
                if spot: break
            if spot is None: continue
            x, y, cl = spot
            r = rng(rd["id"], "lamp", k)
            kind = "lights/" + ("lamp_conc" if (gravel or r.random() < .2) else ("lamp_steel2" if r.random() < .25 else "lamp_steel"))
            rot = math.degrees(math.atan2(c.y - y, c.x - x))
            yield kind, x, y, ground(x, y) + _DZ.get(cl, .06), rot, r.uniform(.95, 1.08)
            mine.append((x, y))

    # ---------------- benches on the church apron, facing the junction ----------------
    apron = sf.get("path_paved")
    if apron is not None and not apron.is_empty:
        ax, ay = -1494.5, 1748.5                                     # by the junction corner
        if apron.contains(Point(ax, ay)) and free(ax, ay, .5):
            yield "furniture/bench", ax, ay, ground(ax, ay) + .13, math.degrees(math.atan2(1742 - ay, -1493 - ax)), 1.0
        bx, by = -1498.0, 1760.0                                      # a bench in a front yard, facing the road
        if free(bx, by, .5):
            yield "furniture/bench_iron", bx, by, ground(bx, by) + .13, math.degrees(math.atan2(1742 - by, -1493 - bx)), 1.0
        yield "furniture/bin_steel", -1496.5, 1752.0, ground(-1496.5, 1752.0) + .13, 210, 1.0

    # ---------------- the south wood: a place to sit in the shade ----------------
    wood = sf.get("wood")
    if wood is not None and not wood.is_empty:
        for gx, gy, rot, kind in ((-1478, 1622, 200, "furniture/bench"), (-1452, 1616, 160, "furniture/bench"),
                                  (-1466, 1630, 20, "furniture/picnic_table")):
            if not wood.contains(Point(gx, gy)) or not free(gx, gy, 1.2): continue
            yield kind, gx, gy, ground(gx, gy) + .06, rot, 1.0

    # ---------------- waste container by the shed cluster ----------------
    cx, cy, cang = -1546.0, 1633.0, 25.0
    if not R.blocks_lane(cx, cy, cang, 3.2, 1.5):
        q = R.push_out(cx, cy, .8)
        if q and _cls(sf, *q) in _OKS + ("bare",) and free(*q, 1.0):
            yield "furniture/container_green", q[0], q[1], ground(*q) + .06, cang, 1.0
            for k, (dx, dy) in enumerate(((2.2, -1.4), (2.9, -2.2))):
                yield "furniture/trashbag", q[0] + dx, q[1] + dy, ground(q[0] + dx, q[1] + dy) + .05, 40 + 90 * k, 1.0