"""Place details of c-17_03 (villa plots on Люлински поток / 742-ра / Войнишко въстание / Вейници).
What the generic modules leave empty here: the paved driveway of every plot, the low garden
wall or metal fence with a gate at the driveway, the worn path from gate to porch, fruit trees
in the front gardens and cars standing in the yard. Heights from ground(); nothing in a lane
or inside a building; everything inside the cell box."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

# sun-faded garden wall plaster, bare brick, coping, metal
WALLC = ["#d9cfc0", "#cfc4b2", "#c9bfae", "#d6cbb8", "#c4bba9", "#dcd2c2", "#cbb9a4"]
BRICKW = ["#a87e64", "#9e755c", "#ab8268", "#a07860"]
COPING = "#b3aea5"
METAL = "#5d6165"
CONC = "#b0aca2"
DW = 3.0            # driveway width
FENCE_OFF = 2.0     # fence line this far behind the kerb
GATE_W = 3.4        # gate opening at the driveway


def _plots(cell):
    """One record per plot: the road it faces, the driveway line, the fence line, the gate.
    Pure function of the map data with fixed rng seeds, so build() and place() agree."""
    bx = D.cells[cell]["bounds"]; BOX = SBox(*bx).buffer(1.0); near = SBox(*bx).buffer(40)
    roads = [r for r in R.drivable() if R.line(r).intersects(near)]
    polys = {b["id"]: b.poly() for b in D.buildings if b.poly().intersects(near)}
    pav = surfaces(cell).get("pavement")
    out = []
    for b in D.in_cell("buildings", cell):
        kind = (b.get("kind") or "").lower()
        if kind not in ("house", "yes", "garages", "garage"): continue
        poly = polys[b["id"]]
        line, road = min(((R.line(r), r) for r in roads), key=lambda t: t[0].distance(poly))
        w2 = road["width"] / 2
        depth = line.distance(poly) - w2
        if depth > 34: continue
        # the edge that faces the street
        Rr = b["ring"]; best = None
        for e in b.get("edges") or []:
            if e["party"] > .6: continue
            i = e["i"]
            M = ((Rr[i][0] + Rr[(i + 1) % len(Rr)][0]) / 2, (Rr[i][1] + Rr[(i + 1) % len(Rr)][1]) / 2)
            d = line.distance(Point(M))
            if best is None or d < best[0]: best = (d, M, e)
        if best is None: continue
        _, M, e = best
        cen = poly.centroid
        nin = np.array([cen.x - M[0], cen.y - M[1]]); nin /= np.linalg.norm(nin) or 1
        s = line.project(Point(M)); P = np.array(line.interpolate(s).coords[0])
        n_out = np.array(M) - P; n_out /= np.linalg.norm(n_out) or 1
        rec = {"b": b, "M": M, "line": line, "P0": P + n_out * (w2 + .25), "n_out": n_out, "s": s, "w2": w2,
               "depth": depth, "el": e["len"], "drive": None, "fence": None, "gate": None}
        r = rng(b["id"], "plot")
        if 2.5 <= depth <= 30 and r.random() < .8:
            g = LineString([rec["P0"], M])
            ok = True
            for t in np.linspace(0, 1, max(2, int(g.length))):
                p = g.interpolate(t, normalized=True).coords[0]
                if not BOX.contains(Point(p)): ok = False; break
                if any(pid != b["id"] and q.buffer(-.25).contains(Point(p)) for pid, q in polys.items()): ok = False; break
                if any(r2 is not road and R.line(r2).buffer(r2["width"] / 2 + .5).contains(Point(p)) for r2 in roads): ok = False; break
            rec["drive"] = g if ok else None
        out.append(rec)
    # ---- fences, after all driveways so gates and neighbours are known
    drives = [rec["drive"] for rec in out if rec["drive"] is not None]
    for rec in out:
        r = rng(rec["b"]["id"], "fence")
        if not (3.5 <= rec["depth"] <= 26) or r.random() >= .62: continue
        line = rec["line"]; s = rec["s"]
        a = np.array(line.interpolate(max(0, s - .5)).coords[0]); bq = np.array(line.interpolate(min(line.length, s + .5)).coords[0])
        d = bq - a; d /= np.linalg.norm(d) or 1
        P = np.array(line.interpolate(s).coords[0])
        off = rec["w2"] + FENCE_OFF
        C = P + rec["n_out"] * off
        hl = min(11.0, max(4.5, rec["el"] / 2 + 2.0))
        A = C - d * hl; B = C + d * hl
        for _ in range(4):                                            # off the pavement, out of the lane, out of neighbours
            mid = (A + B) / 2; bad = pav is not None and pav.contains(Point(mid))
            bad = bad or any(R.line(r2).buffer(r2["width"] / 2 - .1).contains(Point(mid)) for r2 in roads)
            bad = bad or any(q.buffer(-.3).contains(Point(mid)) for q in polys.values())
            if not bad: break
            off += .4; A = A + rec["n_out"] * .4; B = B + rec["n_out"] * .4; C = C + rec["n_out"] * .4
        else:
            continue
        for P_ in (0, 1):                                             # trim the ends out of buildings
            p = A if P_ == 0 else B; q = B if P_ == 0 else A
            for _ in range(20):
                if not any(bb.buffer(-.3).contains(Point(p)) for bb in polys.values()): break
                p = p + (q - p) / np.linalg.norm(q - p) * .5
            if P_ == 0: A = p
            else: B = p
        if np.linalg.norm(B - A) < 3.0: continue
        if not BOX.contains(Point(*A)) or not BOX.contains(Point(*B)): continue   # fence stays in the cell
        gapA = None
        gv = rec["drive"]
        if gv is not None:
            q = gv.intersection(LineString([A, B]))
            if not q.is_empty:
                pt = np.array(shapely.get_coordinates(q)[0])
                gA = float(np.linalg.norm(pt - A))
                if 1.9 < gA < np.linalg.norm(B - A) - 1.9: gapA = gA
        if any(g2 is not gv and g2.intersects(LineString([A, B]).buffer(.3)) for g2 in drives): continue
        rec["fence"] = {"A": A, "B": B, "d": d, "gapA": gapA, "kind": r.random()}
        if gapA is not None: rec["gate"] = A + d * gapA
    return out, BOX


def _wall(m, A, B, h, mat, col, t=.15):
    """Solid garden wall segment over the ground, with a coping."""
    n = max(2, int(np.linalg.norm(B - A) / 1.5))
    pts = [tuple(A + (B - A) * u) for u in np.linspace(0, 1, n)]
    m.sweep(mat, [(-t / 2, 0), (t / 2, 0), (t / 2, h), (-t / 2, h)], pts,
            z=(lambda xs, ys: ground(xs, ys)), closed=True, color=col)
    m.sweep("concrete", [(-t / 2 - .04, 0), (t / 2 + .04, 0), (t / 2 + .04, .10), (-t / 2 - .04, .10)], pts,
            z=(lambda xs, ys: ground(xs, ys) + h - .02), closed=True, color=COPING)


def _metal(m, A, B):
    """Plinth + square bars + top rail: the open metal fence of the newer plots."""
    n = max(2, int(np.linalg.norm(B - A) / 1.5))
    pts = [tuple(A + (B - A) * u) for u in np.linspace(0, 1, n)]
    m.sweep("concrete", [(-.06, 0), (.06, 0), (.06, .40), (-.06, .40)], pts,
            z=(lambda xs, ys: ground(xs, ys)), closed=True, color=CONC)
    k = max(2, int(np.linalg.norm(B - A) / .5))
    for u in np.linspace(0, 1, k + 1):
        p = A + (B - A) * u
        m.box("metal_dark", (p[0], p[1], ground(p[0], p[1]) + 1.05), (.05, .05, 1.30), color=METAL)
    m.tube("metal_dark", [(A[0], A[1], ground(*A) + 1.70), (B[0], B[1], ground(*B) + 1.70)], .03, 4, color=METAL)


def build(cell, m, lod):
    if lod: return                                                            # far away: the houses carry it
    plots, BOX = _plots(cell)
    for rec in plots:
        g = rec["drive"]
        if g is not None:
            r = rng(rec["b"]["id"], "dw")
            p0, p1 = tuple(g.coords[0]), tuple(g.coords[-1])
            if r.random() < .68:
                m.ribbon("paving_slab", [p0, p1], DW, lambda xs, ys: ground(xs, ys) + .10, color="#b6b1a8")
            else:
                m.ribbon("gravel", [p0, p1], DW, lambda xs, ys: ground(xs, ys) + .08)
            gate = rec["gate"]
            if gate is not None and rec["depth"] > 7:                        # worn path gate -> porch
                m.ribbon("paving", [tuple(gate), rec["M"]], 1.2, lambda xs, ys: ground(xs, ys) + .12, color="#b8b3aa")
        f = rec["fence"]
        if f is None: continue
        A, B, d, gapA = f["A"], f["B"], f["d"], f["gapA"]
        r = rng(rec["b"]["id"], "fw")
        segs = [(A, B)] if gapA is None else [(A, A + d * (gapA - GATE_W / 2)), (A + d * (gapA + GATE_W / 2), B)]
        for a, bb in segs:
            if np.linalg.norm(bb - a) < 1.0: continue
            k = f["kind"]
            if k < .55:
                _wall(m, a, bb, r.uniform(1.05, 1.45), "plaster", WALLC[int(r.random() * len(WALLC)) % len(WALLC)])
            elif k < .80:
                _wall(m, a, bb, r.uniform(.9, 1.1), "brick", BRICKW[int(r.random() * len(BRICKW)) % len(BRICKW)])
            else:
                _metal(m, a, bb)
        if gapA is not None:                                                  # gate posts
            for u in (gapA - GATE_W / 2, gapA + GATE_W / 2):
                p = A + d * u
                m.box("plaster", (p[0], p[1], ground(p[0], p[1]) + .75), (.30, .30, 1.5), color=WALLC[0])
                m.box("concrete", (p[0], p[1], ground(p[0], p[1]) + 1.53), (.36, .36, .08), color=COPING)


def place(cell):
    plots, BOX = _plots(cell)
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", [])
             if SBox(*D.cells[cell]["bounds"]).buffer(30).contains(Point(p["x"], p["y"]))]
    for rec in plots:
        b = rec["b"]; g = rec["drive"]
        # no cars in the driveways: the gardens here fall 10-25% towards the houses and the
        # car modules are rigid, they would float; the street parking from the data is enough
        rt = rng(b["id"], "tree")
        if rt.random() < .42 and rec["depth"] > 4:                            # a fruit tree in the front garden
            u = rt.uniform(.4, .62); lat = rt.choice([-1, 1]) * rt.uniform(2.5, 5.0)
            M = np.array(rec["M"]); P0 = rec["P0"]
            uu = (P0 - M) / np.linalg.norm(P0 - M); vv = np.array([-uu[1], uu[0]])
            p = M + (P0 - M) * u + vv * lat
            if not BOX.contains(Point(p)) or R.in_lane(p[0], p[1], 1.0): continue
            if b.poly().buffer(-.2).contains(Point(p)): continue
            if g is not None and g.distance(Point(p)) < 2.2: continue
            if any(math.dist(p, t_) < 3.2 for t_ in trees): continue
            yield "trees/fruit", float(p[0]), float(p[1]), float(ground(p[0], p[1]) + .06), rt.uniform(0, 360), rt.uniform(.7, 1.0)
    # the orchard track of Вейници: a table and a bench where the unpaved path bends
    if cell == "c-17_03":
        pu = surfaces(cell).get("path_unpaved")
        if pu is not None:
            c = pu.centroid
            x, y = c.x + 6, c.y - 4
            if not R.in_lane(x, y):
                yield "furniture/picnic_table", x, y, float(ground(x, y) + .02), 20, 1.0
                x2, y2 = x - 9, y + 3
                yield "furniture/bench_iron", x2, y2, float(ground(x2, y2) + .02), 110, 1.0