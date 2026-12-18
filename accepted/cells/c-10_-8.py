"""c-10_-8 - the wooded hillside south-west of the Belovodski path hairpin (Boyana west).
Almost all forest; one 1997 apartment block (Belovodski path 62A) and two bus stops on the road above
the wood. What is missing: a paved forecourt and driveway for the block, a couple of cars in it,
bushes along its edge, a bench and a bin at each bus stop."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

BLOCK = "w169801279"


def _near(x, y, rad=40):
    Ri, L, T = R._index()
    out = []
    for i in T.query(Point(x, y).buffer(rad)):
        r = Ri[i][1]
        if r.get("bridge"): continue
        out.append((L[i].distance(Point(x, y)), i, r, L[i]))
    out.sort(key=lambda t: t[0])
    return out


def _front(b, ln):
    ring = list(b["ring"]); n = len(ring)
    c = np.array(Polygon(ring).centroid.coords[0])
    best = None
    for k in range(n):
        p, q = np.array(ring[k], float), np.array(ring[(k + 1) % n], float)
        d = ln.distance(LineString([p, q]))
        if best is None or d < best[0]: best = (d, p, q)
    _, p, q = best
    u = q - p; u = u / (np.linalg.norm(u) or 1)
    nrm = np.array([-u[1], u[0]])
    if np.dot(nrm, (p + q) / 2 - c) < 0: nrm = -nrm
    return p, q, nrm


def _stops(cell):
    """Bus stops of the cell with the road direction and the pavement-side normal at the stop."""
    out = []
    for s in [p for p in D.points.get("bus_stop", []) if p.get("cell") == cell]:
        nr = _near(s["x"], s["y"], 25)
        if not nr: continue
        _, i, rec, ln = nr[0]
        sg = ln.project(Point(s["x"], s["y"]))
        a = np.array(ln.interpolate(max(0, sg - .5)).coords[0])
        bb = np.array(ln.interpolate(min(ln.length, sg + .5)).coords[0])
        n = np.array([-(bb[1] - a[1]), bb[0] - a[0]]); n /= np.linalg.norm(n) or 1
        out.append((s, np.array(ln.interpolate(sg).coords[0]), n, (bb - a) / (np.linalg.norm(bb - a) or 1)))
    return out


def build(cell, m, lod):
    sf = surfaces(cell)
    no_road = shapely.union_all([sf[q] for q in ("carriageway", "pavement", "path_paved", "path_unpaved")
                                 if sf.get(q) is not None and not sf[q].is_empty] or [Polygon()]).buffer(.4)
    b = D.by_id.get(BLOCK)
    if not b: return
    nr = _near(*b["centre"], 70)
    if not nr: return
    ln = nr[0][3]; r = nr[0][2]
    p, q, nrm = _front(b, ln)
    u = q - p; u = u / (np.linalg.norm(u) or 1)
    a, z = p - u * 1.5, q + u * 1.5
    # paved forecourt between the block and the street, for cars and the entrance
    rect = Polygon([a, z, z + nrm * 7.0, a + nrm * 7.0])
    rect = rect.difference(ln.buffer(r["width"] / 2 + .15, cap_style=2))
    for ob in D.in_cell("buildings", cell):
        if ob["id"] != BLOCK: rect = rect.difference(Polygon(ob["ring"]).buffer(.5))
    bx0, bx1, by0, by1 = D.cells[cell]["bounds"]
    rect = rect.intersection(SBox(bx0, by0, bx1, by1))
    if not rect.is_empty and rect.area > 6 and lod < 2:
        m.drape("paving_slab", rect, .10, 2)


def place(cell):
    sf = surfaces(cell)
    no_bld = sf.get("building")
    b = D.by_id.get(BLOCK)
    if b:
        nr = _near(*b["centre"], 70)
        if nr:
            ln = nr[0][3]
            p, q, nrm = _front(b, ln)
            u = q - p; u = u / (np.linalg.norm(u) or 1)
            c = (p + q) / 2
            # two cars in the forecourt, noses to the block
            for k, mod in enumerate(("hatch5", "minivan")):
                w = c + u * (-3.5 + k * 7.0) + nrm * 2.6
                if not R.in_lane(w[0], w[1], .3):
                    yield "vehicles/" + mod, w[0], w[1], ground(w[0], w[1]) + .02, math.degrees(math.atan2(u[1], u[0])), 1.0
            # bushes along the forecourt edge
            rr = rng(BLOCK, "bush")
            for k in range(6):
                w = c + u * (-6.0 + k * 2.4) + nrm * 5.6
                if R.in_lane(w[0], w[1], .3) or (no_bld and no_bld.covers(Point(w[0], w[1]))): continue
                yield "trees/shrub", w[0], w[1], ground(w[0], w[1]) + .08, rr.uniform(0, 360), rr.uniform(.8, 1.2)

    # bench + bin at each bus stop, on the pavement side
    pv = sf.get("pavement")
    for s, c, n, t in _stops(cell):
        for off in (3.2, 4.0, 4.6, 5.2, 5.8):
            done = False
            for side in (1, -1):
                q = (c[0] + n[0] * side * off, c[1] + n[1] * side * off)
                if pv and pv.covers(Point(q)) and not R.in_lane(*q, .2):
                    ang = math.degrees(math.atan2(-n[1] * side, -n[0] * side))
                    yield "furniture/bench_iron", q[0], q[1], ground(*q) + .13, ang, 1.0
                    q2 = (q[0] + t[0] * 2.2, q[1] + t[1] * 2.2)
                    yield "furniture/bin_steel", q2[0], q2[1], ground(*q2) + .06, rng(round(q2[0]), round(q2[1]), "bin").uniform(0, 360), 1.0
                    done = True
                    break
            if done: break