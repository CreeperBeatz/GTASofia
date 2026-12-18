"""c-9_-9 - the villa quarter on Belovodski path / Star Belovodski path / Akatsiya (Boyana west).
What the generic modules leave empty here: gravel and slab forecourts in front of the garages and
houses, clothes lines in side yards, small flower beds, extra trees on the bare grass, a bench and a
bin at the bus stop, waste containers by the garages, cars parked before the garage doors.
Nothing is placed in a traffic lane, inside a building or floating: heights come from ground()."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

# tree models (copy of props/trees NOMINAL - cell files stand alone)
NOMINAL = {"lime": 16.2, "maple": 12.7, "ash_b": 13.0, "chestnut": 15.4, "fruit": 5.5}
MIX = ["lime", "maple", "ash_b", "chestnut", "fruit"]
MIXW = [.3, .22, .18, .15, .15]

GARAGES = ("w494294607", "w494024925", "w494024910", "w494024937", "w494024935")
YARDS = ("w494294600", "w517632121")
LINES = ("w500788226", "w169801308", "w169801239")
BEDS = ("w494024959", "w500788199", "w169801330", "w500788224", "w169801309", "w169801246")


def _near(x, y, rad=40):
    """Roads near a point, nearest first: (distance, id, record, line)."""
    Ri, L, T = R._index()
    out = []
    for i in T.query(Point(x, y).buffer(rad)):
        r = Ri[i][1]
        if r.get("bridge"): continue
        out.append((L[i].distance(Point(x, y)), i, r, L[i]))
    out.sort(key=lambda t: t[0])
    return out


def _front(b, ln):
    """The outline edge of b nearest to line ln, as (p, q, outward unit normal)."""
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


def _apron(b, depth, back=1.2):
    """Flat forecourt in front of the wall of b that faces the nearest road, clipped off the carriageway."""
    nr = _near(*b["centre"], 70)
    if not nr: return None
    ln = nr[0][3]; r = nr[0][2]
    p, q, nrm = _front(b, ln)
    u = q - p; u = u / (np.linalg.norm(u) or 1)
    a, z = p - u * back, q + u * back
    rect = Polygon([a, z, z + nrm * depth, a + nrm * depth])
    rect = rect.difference(ln.buffer(r["width"] / 2 + .15, cap_style=2))
    for ob in D.in_cell("buildings", b["cell"]):
        if ob["id"] != b["id"]: rect = rect.difference(Polygon(ob["ring"]).buffer(.5))
    x0, x1, y0, y1 = D.cells[b["cell"]]["bounds"]
    rect = rect.intersection(SBox(x0, y0, x1, y1))
    return rect if (not rect.is_empty and rect.area >= 6) else None


def _surfaces(cell):
    sf = surfaces(cell)
    g = lambda *k: shapely.union_all([sf[q] for q in k if sf.get(q) is not None and not sf[q].is_empty] or [Polygon()])
    return sf, g("carriageway", "pavement", "path_paved", "path_unpaved").buffer(.4), g("building")


def _free(x, y, sf, no_road, no_bld, trees, gap=1.2):
    """True on open grass/yard, away from roads, buildings and existing trees."""
    p = Point(x, y)
    if not (sf["grass"].covers(p) or sf["yard"].covers(p)): return False
    if no_road.intersects(p.buffer(gap)): return False
    if no_bld.intersects(p): return False
    return all(math.dist(t, (x, y)) >= 6.0 for t in trees)


def _trees(cell, sf, no_road, no_bld, want=14):
    """Candidate spots for new trees on the bare grass, greedily spaced."""
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
    x0, x1, y0, y1 = D.cells[cell]["bounds"]
    r = rng(cell, "trees")
    cand = []
    for x in np.arange(x0 + 6, x1 - 5, 8.5):
        for y in np.arange(y0 + 6, y1 - 5, 8.5):
            xx, yy = x + r.uniform(-3, 3), y + r.uniform(-3, 3)
            if _free(xx, yy, sf, no_road, no_bld, trees): cand.append((xx, yy))
    r.shuffle(cand)
    picked = []
    for x, y in cand:
        if len(picked) >= want: break
        if any(math.dist(p, (x, y)) < 9 for p in picked): continue
        picked.append((x, y))
    return picked


def build(cell, m, lod):
    sf, no_road, no_bld = _surfaces(cell)
    x0, x1, y0, y1 = D.cells[cell]["bounds"]
    inbox = lambda x, y: x0 + .3 <= x <= x1 - .3 and y0 + .3 <= y <= y1 - .3

    # ---- forecourts: gravel before the garages and the yard buildings, slabs before houses on a street
    for b in D.in_cell("buildings", cell):
        bid = b["id"]
        if bid in GARAGES or bid in YARDS:
            ap = _apron(b, 3.6)
            if ap is not None: m.drape("gravel", ap, .09, 2)
        elif b["kind"] in ("house", "detached", "semidetached_house", "apartments", "yes"):
            nr = _near(*b["centre"], 30)
            if nr and nr[0][0] < 18:
                ap = _apron(b, 4.2)
                if ap is not None and lod < 2: m.drape("paving_slab", ap, .10, 2)
                # a driveway strip from the forecourt to the kerb
                d0, i, rec, ln = nr[0]
                p, q, nrm = _front(b, ln)
                u = q - p; L = np.linalg.norm(u); u = u / (L or 1)
                c = (p + q) / 2 + u * (L * .22)
                dd = ln.distance(Point(c)) + 4.0
                strip = Polygon([c - u * 1.5 - nrm * .3, c + u * 1.5 - nrm * .3,
                                 c + u * 1.5 + nrm * dd, c - u * 1.5 + nrm * dd])
                strip = strip.difference(ln.buffer(rec["width"] / 2 + .15, cap_style=2))
                for ob in D.in_cell("buildings", cell):
                    if ob["id"] != bid: strip = strip.difference(Polygon(ob["ring"]).buffer(.5))
                strip = strip.intersection(SBox(x0, y0, x1, y1))
                if not strip.is_empty and strip.area > 5 and lod < 2: m.drape("paving_slab", strip, .10, 2)

    # ---- clothes lines in three side yards
    for bid in LINES:
        b = D.by_id.get(bid)
        if not b: continue
        nr = _near(*b["centre"], 40)
        if not nr: continue
        ln = nr[0][3]
        p, q, nrm = _front(b, ln)
        u = q - p; L = np.linalg.norm(u); u = u / (L or 1)
        c = (p + q) / 2 + nrm * 3.2 + u * (L * .3)
        a, z = c - u * 3.0, c + u * 3.0
        if not (inbox(*a) and inbox(*z)): continue
        za, zb = ground(*a), ground(*z)
        for e in (a, z):
            m.tube("metal_dark", [(e[0], e[1], ground(*e) - .1), (e[0], e[1], ground(*e) + 2.35)], .035, 5)
        mid = (a + z) / 2
        for h in (2.3, 1.95):
            m.tube("rail", [(a[0], a[1], za + h), (mid[0], mid[1], (za + zb) / 2 + h - .12), (z[0], z[1], zb + h)], .012, 4)
        r = rng(bid, "laundry")
        for i in range(r.randint(3, 5)):
            t = .12 + .76 * (i + r.random() * .5) / 5
            px, py = a + (z - a) * t
            pz = za + (zb - za) * t - .1
            wd, hgt = r.uniform(.7, 1.3), r.uniform(.75, 1.05)
            col = r.choice(["#ccd2d6", "#d9d3c4", "#b4bcc2", "#c9b8a4", "#aebfae"])
            vv = np.array([-u[1], u[0]]) * wd / 2
            m.quad("fabric", (px - vv[0], py - vv[1], pz), (px + vv[0], py + vv[1], pz),
                   (px + vv[0], py + vv[1], pz - hgt), (px - vv[0], py - vv[1], pz - hgt), col)

    # ---- small flower beds before a few houses (bushes go in as props from place())
    for bid in BEDS:
        b = D.by_id.get(bid)
        if not b: continue
        nr = _near(*b["centre"], 40)
        if not nr: continue
        ln = nr[0][3]
        p, q, nrm = _front(b, ln)
        u = q - p; L = np.linalg.norm(u); u = u / (L or 1)
        c = (p + q) / 2 + nrm * 2.0 - u * min(L * .3, 3.0)
        bed = Point(c).buffer(1.0).union(Point(c + u * 2.2).buffer(1.0)).difference(no_road)
        bed = bed.intersection(SBox(x0, y0, x1, y1))
        if bed.is_empty or bed.area < 2: continue
        m.drape("soil", bed, .12, 2)


def place(cell):
    """Extra props: trees on bare grass, shrubs in the flower beds, cars before the garages,
    bench and bin at the bus stop, waste containers by the garages."""
    sf, no_road, no_bld = _surfaces(cell)
    x0, x1, y0, y1 = D.cells[cell]["bounds"]

    for x, y in _trees(cell, sf, no_road, no_bld):
        rr = rng(round(x), round(y), "sp")
        n = rr.choices(MIX, MIXW)[0]
        h = rr.uniform(6.5, 13) if n != "fruit" else rr.uniform(4.2, 5.6)
        yield "trees/" + n, x, y, ground(x, y) + .05, rr.uniform(0, 360), round(h / NOMINAL[n], 3)

    # low junipers on the steep bare banks between road and houses
    picked = []
    r = rng(cell, "bank")
    for x in np.arange(x0 + 4, x1 - 4, 6.0):
        for y in np.arange(y0 + 4, y1 - 4, 6.0):
            xx, yy = x + r.uniform(-2, 2), y + r.uniform(-2, 2)
            p = Point(xx, yy)
            if not (sf["grass"].covers(p) or sf["yard"].covers(p)): continue
            if no_road.intersects(p.buffer(.8)) or no_bld.covers(p): continue
            sl = math.hypot(ground(xx + 1.5, yy) - ground(xx - 1.5, yy), ground(xx, yy + 1.5) - ground(xx, yy - 1.5)) / 3.0
            if sl < .28: continue
            if any(math.dist(q, (xx, yy)) < 4.5 for q in picked): continue
            picked.append((xx, yy))
            if len(picked) >= 14: break
        if len(picked) >= 14: break
    for xx, yy in picked:
        rr = rng(round(xx), round(yy), "jun")
        yield "trees/thuja", xx, yy, ground(xx, yy) + .06, rr.uniform(0, 360), rr.uniform(.55, .95)

    # shrubs in the flower beds
    for bid in BEDS:
        b = D.by_id.get(bid)
        if not b: continue
        nr = _near(*b["centre"], 40)
        if not nr: continue
        ln = nr[0][3]
        p, q, nrm = _front(b, ln)
        u = q - p; L = np.linalg.norm(u); u = u / (L or 1)
        c = (p + q) / 2 + nrm * 2.0 - u * min(L * .3, 3.0)
        rr = rng(bid, "bed")
        for k in range(4):
            t = (k / 3 - .5) * 2.4
            x, y = c + u * t + nrm * rr.uniform(-.3, .3)
            if no_road.intersects(Point(x, y).buffer(.4)) or no_bld.covers(Point(x, y)): continue
            yield "trees/shrub", x, y, ground(x, y) + .1, rr.uniform(0, 360), rr.uniform(.75, 1.15)

    # cars before three garage doors, noses to the street
    for bid, mod in (("w494024925", "hatch"), ("w494024910", "wagon"), ("w494294607", "logan")):
        b = D.by_id.get(bid)
        if not b: continue
        nr = _near(*b["centre"], 40)
        if not nr: continue
        ln = nr[0][3]
        p, q, nrm = _front(b, ln)
        c = (p + q) / 2 + nrm * 2.3
        if R.in_lane(c[0], c[1], .3): continue
        u = q - p
        yield "vehicles/" + mod, c[0], c[1], ground(c[0], c[1]) + .02, math.degrees(math.atan2(u[1], u[0])) + 90, 1.0

    # bench + bin at the bus stop, on the pavement
    for s in [p for p in D.points.get("bus_stop", []) if p.get("cell") == cell]:
        nr = _near(s["x"], s["y"], 25)
        if not nr: continue
        _, i, rec, ln = nr[0]
        sg = ln.project(Point(s["x"], s["y"]))
        a = np.array(ln.interpolate(max(0, sg - .5)).coords[0])
        bb = np.array(ln.interpolate(min(ln.length, sg + .5)).coords[0])
        n = np.array([-(bb[1] - a[1]), bb[0] - a[0]]); n /= np.linalg.norm(n) or 1
        c = np.array(ln.interpolate(sg).coords[0])
        pv = sf.get("pavement")
        t = (bb - a) / (np.linalg.norm(bb - a) or 1)
        for off in (3.2, 4.0, 4.6, 5.2, 5.8):
            for side in (1, -1):
                q = (c[0] + n[0] * side * off, c[1] + n[1] * side * off)
                if pv and pv.covers(Point(q)) and not R.in_lane(*q, .2):
                    ang = math.degrees(math.atan2(-n[1] * side, -n[0] * side))
                    yield "furniture/bench_iron", q[0], q[1], ground(*q) + .13, ang, 1.0
                    q2 = (q[0] + t[0] * 2.2, q[1] + t[1] * 2.2)
                    yield "furniture/bin_steel", q2[0], q2[1], ground(*q2) + .06, rng(round(q2[0]), round(q2[1]), "bin").uniform(0, 360), 1.0
                    break
            else:
                continue
            break

    # two waste containers where the garage row meets the service road
    for x, y in ((-3524.5, -3282.0), (-3543.0, -3270.0)):
        if not R.in_lane(x, y, .3) and not no_bld.covers(Point(x, y)):
            yield "furniture/container", x, y, ground(x, y) + .06, rng(round(x), round(y), "wd").uniform(0, 180), 1.0