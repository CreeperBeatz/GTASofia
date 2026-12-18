"""c45_20 - Vasil Levski East: villa / garden suburb at the old village's east edge.

The cell is plots of 8-20 m houses in deep gardens between four quiet residential
streets. Street details, all kept off the traffic lanes and out of the buildings:
worn earth door-paths across the gardens (soil ribbon 3 cm above the yard), gravel
aprons in front of garages and sheds, low post-and-rail garden fences on the plots
that are set back from the street (split where a door-path crosses), clothes-lines
and wood piles in a few yards. place(): bollards and bins along the small shop
frontages, two benches, a picnic table in a yard grove, waste containers at the
garage colonies, fruit trees in gardens.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as RO

# standing heights of the surfaces we place props on (docs/CONTRACT.md)
DZ = {"pavement": .13, "path_paved": .13, "steps": .13, "yard": .06, "grass": .06,
      "path_unpaved": .02, "carriageway": 0.0, "parking": 0.0}
POST_C = ["#a8a49c", "#9d9a92", "#8a7a68"]              # concrete posts / weathered wood
RAIL_C = ["#5d6266", "#6d5a49", "#77857b"]              # tube rails: steel, rusty, faded green
SHOPS = ("w391617206", "w391617209", "w391990098", "w178278939")


def _ctx(cell):
    """Cell box, drivable roads near it, and the surface unions the details clip against."""
    box = shapely.box(*D.cells[cell]["bounds"])
    near = box.buffer(30)
    roads = []
    for r in RO.drivable():
        if r.get("tunnel") or r.get("bridge"): continue
        L = LineString([p[:2] for p in r["pts"]])
        if L.intersects(near): roads.append((L, r["width"]))
    sf = surfaces(cell)

    def g(k):
        q = sf.get(k)
        return q if q is not None and not q.is_empty else shapely.Polygon()
    yardg = shapely.union_all([g(k) for k in ("yard", "grass")])
    bad = shapely.union_all([g(k) for k in ("building", "carriageway", "pavement", "steps", "path_paved")])
    bs = [b for b in D.buildings if b["cell"] == cell]
    bunion = shapely.union_all([b.poly() for b in bs])
    for q in (yardg, bad, bunion): shapely.prepare(q)
    return box, roads, yardg, bad, bunion, bs


def _nearest(roads, poly):
    best = None
    for L, w in roads:
        d = L.distance(poly)
        if best is None or d < best[0]: best = (d, L, w)
    return best


def _frame(roads_poly, L, poly):
    """(centre point, unit normal pointing from the road towards the plot, road angle rad)
    of the road point closest to the plot's centre."""
    s = L.project(poly.centroid)
    c = L.interpolate(s)
    a = L.interpolate(max(0, s - .5)); b = L.interpolate(min(L.length, s + .5))
    nrm = (-(b.y - a.y), (b.x - a.x)); nn = math.hypot(*nrm) or 1.0
    nrm = (nrm[0] / nn, nrm[1] / nn)
    if (poly.centroid.x - c.x) * nrm[0] + (poly.centroid.y - c.y) * nrm[1] < 0: nrm = (-nrm[0], -nrm[1])
    return c, nrm, math.atan2(b.y - a.y, b.x - a.x), (a, b)


def _door(b):
    """Door point: middle of the main (street) edge, pushed a little out of the wall."""
    e = b.main_edge()
    i = e["i"]; p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
    nx, ny = e["normal"]; n = math.hypot(nx, ny) or 1.0
    return (p[0] + q[0]) / 2 + nx / n * .55, (p[1] + q[1]) / 2 + ny / n * .55, e


def _runs(line, ok, step=1.0):
    """Contiguous runs of a line whose sample points all pass ok(x, y), >= 2.5 m long."""
    if line.is_empty: return
    n = max(2, int(line.length / step))
    good = []
    for t in range(n + 1):
        p = line.interpolate(line.length * t / n)
        good.append(ok(p.x, p.y))
    start = None
    for t, g in enumerate(good):
        if g and start is None: start = t
        if (not g or t == n) and start is not None:
            end = t if not g else t + 1
            a, b = line.interpolate(line.length * start / n), line.interpolate(line.length * (end - 1) / n)
            if b.distance(a) >= 2.5: yield LineString([a, b])
            start = None


def _fence(m, line, r):
    """Low fence: concrete or wood posts every ~2.2 m, two tube rails."""
    pc, rc = r.choice(POST_C), r.choice(RAIL_C)
    parts = shapely.get_parts(line) if line.geom_type.startswith("Multi") else [line]
    for part in parts:
        if part.geom_type != "LineString" or part.length < 1.2: continue
        n = max(1, round(part.length / 2.2))
        pts = [part.interpolate(part.length * t / n) for t in range(n + 1)]
        for p in pts:
            m.box("concrete", (p.x, p.y, ground(p.x, p.y) + .52), (.08, .08, 1.05), 0, pc)
        for h in (.55, .95):
            m.tube("metal_dark", [[p.x, p.y, ground(p.x, p.y) + h] for p in pts], .03, 4, rc)


def _clothes(m, a, b, r):
    for p in (a, b):
        m.box("wood", (p[0], p[1], ground(p[0], p[1]) + 1.0), (.09, .09, 2.0), 0, r.choice(["#8a7a68", "#7c6a54"]))
    m.tube("metal", [[a[0], a[1], ground(*a) + 1.86], [b[0], b[1], ground(*b) + 1.86]], .012, 4, "#8b8880")


def _woodpile(m, x, y, ang, r):
    for k, (w, d, h) in enumerate(((1.15, .75, .34), (1.05, .7, .3), (.9, .65, .28))):
        m.box("wood", (x + (k % 2) * .1, y, ground(x, y) + h / 2 + k * .32), (w, d, h), ang, r.choice(["#8a7a68", "#93805f", "#7c6a54"]))


def build(cell, m, lod):
    box, roads, yardg, bad, bunion, bs = _ctx(cell)
    clip = box.buffer(1.8)

    def ok(x, y):
        """Garden ground inside the cell, off the buildings and off the traffic lanes."""
        pt = Point(x, y)
        return clip.contains(pt) and yardg.covers(pt) and not bunion.covers(pt) and not RO.in_lane(x, y, .3)

    paths = []
    for b in bs:
        poly = b.poly()
        if not poly.intersects(box): continue
        r = rng(b["id"], "suburb")
        d, L, w = _nearest(roads, poly)
        c, nrm, ang, (a2, b2) = _frame(None, L, poly)
        ca, sa = math.cos(ang), math.sin(ang)
        door, door2, e = _door(b)
        small = min(b.box) <= 5.5 and max(b.box) >= 9            # outbuilding proportions
        garage = b.kind in ("garages", "garage", "shed") or small
        # ---- worn earth door-path across the garden
        if b["area"] >= 55 and (b.levels or 1) <= 2 and d >= 6 and r.random() < .85 and not garage:
            proj = L.interpolate(L.project(Point(door, door2)))
            corr = LineString([(door, door2), proj]).buffer(.55, cap_style=2)
            g = corr.intersection(yardg).difference(bad).intersection(clip)
            if not g.is_empty and g.area >= 3:
                m.drape("soil", g, .09, 2.0)
                paths.append(corr)
        # ---- gravel apron in front of garages / sheds
        if garage:
            i = e["i"]; p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
            nx, ny = e["normal"]; n = math.hypot(nx, ny) or 1.0
            ap = shapely.Polygon([(p[0], p[1]), (q[0], q[1]),
                                  (q[0] + nx / n * 3.5, q[1] + ny / n * 3.5), (p[0] + nx / n * 3.5, p[1] + ny / n * 3.5)])
            g = ap.intersection(yardg).difference(bad).intersection(clip)
            if not g.is_empty and g.area >= 4:
                m.drape("gravel", g, .07, 2.0)
        if lod: continue
        # ---- low garden fence where the plot is set back from the street
        if d - w / 2 >= 6 and r.random() < .55:
            off = w / 2 + 3.0
            u0 = u1 = None
            for p2 in poly.exterior.coords:
                u = (p2[0] - c.x) * ca + (p2[1] - c.y) * sa
                u0, u1 = (u, u) if u0 is None else (min(u0, u), max(u1, u))
            fl = LineString([(c.x + ca * (u0 - .5) + nrm[0] * off, c.y + sa * (u0 - .5) + nrm[1] * off),
                             (c.x + ca * (u1 + .5) + nrm[0] * off, c.y + sa * (u1 + .5) + nrm[1] * off)])
            if paths:
                fl = fl.difference(shapely.union_all([q2.buffer(.9) for q2 in paths]))
            for run in _runs(fl, ok): _fence(m, run, r)
        # ---- clothes-line in a few gardens, between wall and fence
        if d - w / 2 >= 5 and r.random() < .16:
            off = w / 2 + 4.5
            mid = Point(c.x + nrm[0] * off, c.y + nrm[1] * off)
            a4 = (mid.x - ca * 3, mid.y - sa * 3); b4 = (mid.x + ca * 3, mid.y + sa * 3)
            if ok(*a4) and ok(*b4) and ok(mid.x, mid.y):
                _clothes(m, a4, b4, r)
        if garage and r.random() < .6:
            i = e["i"]; p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
            nx, ny = e["normal"]; n = math.hypot(nx, ny) or 1.0
            x, y = (p[0] + q[0]) / 2 + nx / n * 1.6, (p[1] + q[1]) / 2 + ny / n * 1.6
            if ok(x, y):
                _woodpile(m, x, y, math.degrees(ang), r)


def place(cell):
    box, roads, yardg, bad, bunion, bs = _ctx(cell)
    sf = surfaces(cell)

    def cls(x, y):
        pt = Point(x, y)
        for k in ("pavement", "path_paved", "steps", "yard", "grass"):
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        return None

    def z(x, y): return float(ground(x, y)) + DZ.get(cls(x, y), 0.0)

    def free(x, y):
        pt = Point(x, y)
        return not RO.in_lane(x, y, .3) and not bunion.contains(pt)

    out = []
    # ---- shop frontages: a line of bollards at the kerb, a bin by the door
    for b in bs:
        if b["id"] not in SHOPS: continue
        r = rng(b["id"], "shopfront")
        for e in sorted(b.edges, key=lambda e: -e["len"])[:2]:
            i = e["i"]; p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
            Lw = e["len"]
            if Lw < 4: continue
            nx, ny = e["normal"]; n = math.hypot(nx, ny) or 1.0
            t = 1.5
            while t < Lw - 1.5:
                x, y = p[0] + (q[0] - p[0]) * t / Lw + nx / n * 1.0, p[1] + (q[1] - p[1]) * t / Lw + ny / n * 1.0
                if free(x, y) and cls(x, y) in ("pavement", "path_paved"):
                    out.append(("furniture/bollard", x, y, z(x, y), 0, 1.0))
                t += 5.5
            x, y = p[0] + (q[0] - p[0]) * .35 + nx / n * 1.2, p[1] + (q[1] - p[1]) * .35 + ny / n * 1.2
            if free(x, y):
                out.append(("furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0))
    # ---- benches: one by the shop row, one in a yard grove with a picnic table
    for b in bs:
        if b["id"] != "w391617206": continue
        e = b.main_edge(); i = e["i"]; p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        x, y = (p[0] + q[0]) / 2 + e["normal"][0] * 1.1, (p[1] + q[1]) / 2 + e["normal"][1] * 1.1
        if free(x, y) and cls(x, y) in ("pavement", "path_paved"):
            d, L, w = _nearest(roads, b.poly())
            cc = L.interpolate(L.project(Point(x, y)))
            out.append(("furniture/bench", x, y, z(x, y), math.degrees(math.atan2(cc.y - y, cc.x - x)), 1.0))
    grove = [b for b in bs if b["area"] >= 120 and (b.levels or 1) <= 2 and _nearest(roads, b.poly())[0] >= 13]
    if grove:
        b = grove[0]; d, L, w = _nearest(roads, b.poly()); r = rng("c45_20", "grove")
        c, nrm, ang, _ = _frame(None, L, b.poly())
        x, y = c.x + nrm[0] * (w / 2 + 7), c.y + nrm[1] * (w / 2 + 7)
        if yardg.covers(Point(x, y)) and free(x, y):
            out.append(("furniture/bench", x, y, z(x, y), r.uniform(0, 360), 1.0))
            px, py = x + 3.5, y + 1.0
            if yardg.covers(Point(px, py)) and free(px, py):
                out.append(("furniture/picnic_table", px, py, z(px, py), r.uniform(0, 360), 1.0))
    # ---- waste containers at the garage colonies, beside the road
    for b in bs:
        if b.kind not in ("garages", "garage"): continue
        r = rng(b["id"], "colony")
        d, L, w = _nearest(roads, b.poly())
        if d < 5: continue
        c, nrm, ang, (a2, b2) = _frame(None, L, b.poly())
        ca, sa = math.cos(ang), math.sin(ang)
        for k in (0, 1):
            x = c.x + nrm[0] * (w / 2 + 2.2) + ca * (k * 2.4 - 1.2)
            y = c.y + nrm[1] * (w / 2 + 2.2) + sa * (k * 2.4 - 1.2)
            if free(x, y) and yardg.covers(Point(x, y)):
                out.append(("furniture/container", x, y, z(x, y), math.degrees(ang) + r.uniform(-4, 4), 1.0))
    # ---- fruit trees in the deep gardens: one or two per plot, spread over all
    #      plots that are set back from the road, so no whole garden stays bare
    cand = [b for b in bs if b["area"] >= 80 and (b.levels or 1) <= 2 and _nearest(roads, b.poly())[0] >= 7]
    planted = 0
    for b in sorted(cand, key=lambda q: q["id"]):
        r = rng(b["id"], "garden-tree")
        big = b["area"] >= 150
        if r.random() > (.8 if big else .55) or planted >= 16: continue
        d, L, w = _nearest(roads, b.poly())
        c, nrm, ang, _ = _frame(None, L, b.poly())
        ca, sa = math.cos(ang), math.sin(ang)
        for _k in range(2 if big else 1):
            for _t in range(3):                      # try a few spots, take the first free one
                off = w / 2 + r.uniform(5, 9)
                along = r.uniform(-b.box[0] / 2 + 2, b.box[0] / 2 - 2)
                x = c.x + nrm[0] * off + ca * along
                y = c.y + nrm[1] * off + sa * along
                if yardg.covers(Point(x, y)) and free(x, y):
                    out.append(("trees/fruit", x, y, float(ground(x, y)), r.uniform(0, 360), r.uniform(.8, 1.15)))
                    planted += 1
                    break
    return out