"""c27_-8 (Vitosha Northeast, Trifon Kunev / Ya na Yazova quarter): the everyday ground life
the map data does not carry - worn concrete paths from the blocks into the courtyards, clinker
patches at the entrances, benches in the shade of the old trees, bins by the shop frontages,
playground at the kindergarten and a hoarding fence around the bare construction ground."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks.data import D, ground, rng, surfaces
from ks import roads as RO

WORN = "#b5ad9e"          # sun-bleached courtyard concrete, never fresh grey
WORN_D = "#a79e8d"        # the darker half of a worn path
CLINKER = "#9c8e7e"       # old clinker apron at doors
FENCE = "#90979c"         # galvanised hoarding sheet
FENCE_D = "#7c8286"       # hoarding post
F_H = 2.0                 # hoarding height
KINDER = "w330301592"     # the kindergarten whose yard gets a playground
SHOPS = ("w330301590", "w226724400", "w231063072", "w226724463", "w330301743", "w330302980")


def _soft(cell):
    """Everything a path may cross: yard + grass, clipped to the cell."""
    S = surfaces(cell)
    parts = [S[k] for k in ("yard", "grass") if k in S and not S[k].is_empty]
    g = shapely.union_all(parts) if parts else shapely.GeometryCollection()
    return g.intersection(sbox(*D.cells[cell]["bounds"]))


def _clear(x, y, lane, hs):
    return not lane.contains(Point(x, y)) and not hs.contains(Point(x, y))


def _fences(cell, m, lod, lane, hs, bx):
    """Hoarding around bare construction ground: sheet panels on posts, one gap left open."""
    S = surfaces(cell)
    bare = S.get("bare")
    if bare is None or bare.is_empty: return
    for part in shapely.get_parts(bare):
        if part.area < 200: continue                            # a stripped corner is not a site
        ring = part.buffer(1.2, join_style=2).intersection(sbox(*bx).buffer(1.9)).boundary
        for q in shapely.get_parts(ring):
            if q.geom_type != "LineString" or q.length < 3: continue
            r = rng(cell, "fence", round(q.length * 7))
            pts = [p for p in q.coords]
            for a, b in zip(pts, pts[1:]):
                L = math.dist(a, b)
                if L < 1e-6: continue
                n = max(1, int(L / (2.6 if lod == 0 else 5.0)))
                for i in range(n):
                    t0, t1 = i / n, (i + 1) / n
                    x0, y0 = a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0
                    x1, y1 = a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1
                    if not all(_clear(x, y, lane, hs) for x, y in ((x0, y0), (x1, y1))): continue
                    if r.random() < .06: continue                   # a missing sheet here and there
                    z0 = ground(x0, y0); z1 = ground(x1, y1)
                    m.quad("metal", (x0, y0, z0 + .05), (x1, y1, z1 + .05), (x1, y1, z1 + F_H), (x0, y0, z0 + F_H),
                           color=FENCE if i % 2 else FENCE_D)
                    if lod == 0:
                        m.box("metal_dark", (x0, y0, ground(x0, y0) + F_H / 2 + .1), (.09, .09, F_H + .2), 0, FENCE_D)


def build(cell, m, lod):
    bx = D.cells[cell]["bounds"]
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r["tunnel"] and not r["bridge"]])
    near = sbox(*bx).buffer(30)
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
                           or [Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs)
    soft = _soft(cell)
    r = rng(cell, "paths")

    # ---- worn paths: every block gets one walk from its door towards the courtyard
    for b in D.in_cell("buildings", cell):
        if b.area < 110: continue
        rr = rng(b.id, "walk")
        # nearest piece of soft ground to this building
        best, bd = None, 1e9
        for q in shapely.get_parts(soft):
            if q.geom_type != "Polygon": continue
            d = q.distance(b.poly())
            if d < bd: bd, best = d, q
        if best is None or bd > 45: continue
        w = 1.5 + rr.random() * 1.1
        seg = LineString([b.centre, best.representative_point()]).buffer(w / 2, cap_style=2, join_style=2)
        g = seg.intersection(soft)
        if g.is_empty or g.area < 6: continue
        m.drape("concrete", g, .06, 2 if lod == 0 else 8, WORN)
        if lod == 0:                                        # a darker wheel-worn strip inside it
            inner = LineString([b.centre, best.representative_point()]).buffer(w * .22, cap_style=2)
            q = inner.intersection(g)
            if not q.is_empty and q.area > 3: m.drape("concrete", q, .075, 2, WORN_D)
        if lod == 0 and rr.random() < .45:                  # clinker apron at the door side
            p = b.poly().exterior.interpolate(.5, normalized=True)
            d = shapely.shortest_line(p, best.representative_point())
            apron = LineString([p, d.coords[1]]).buffer(1.6, cap_style=2).intersection(soft)
            if not apron.is_empty and apron.area > 4:
                m.drape("clinker", apron, .07, 2, CLINKER)

    _fences(cell, m, lod, lane, hs, bx)


def place(cell):
    bx = D.cells[cell]["bounds"]
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r["tunnel"] and not r["bridge"]])
    near = sbox(*bx).buffer(30)
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
                           or [Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs)
    out = []

    def ok(x, y, gap=0.0):
        return (bx[0] + 1 < x < bx[2] - 1 and bx[1] + 1 < y < bx[3] - 1
                and not lane.contains(Point(x, y)) and not hs.contains(Point(x, y)))

    # ---- benches in the shade of the mature trees
    trees = [p for p in D.points["tree"] if p["cell"] == cell and p.get("h", 0) >= 7]
    n = 0
    for p in trees:
        if n >= 9: break
        rr = rng(p["x"], p["y"], "seat")
        if rr.random() > .16: continue
        a = rr.uniform(0, 2 * math.pi); d = 1.5 + rr.random() * .8
        x, y = p["x"] + math.cos(a) * d, p["y"] + math.sin(a) * d
        if not ok(x, y): continue
        out.append(("furniture/bench_iron" if rr.random() < .5 else "furniture/bench",
                    x, y, ground(x, y), math.degrees(a) + 90, .95 + .1 * rr.random()))
        n += 1

    # ---- bins at the shop frontages and at the bus stop
    for b in D.in_cell("buildings", cell):
        if b.id not in SHOPS: continue
        rr = rng(b.id, "bin")
        p = b.poly().exterior.interpolate(.25 + .5 * rr.random(), normalized=True)
        x, y = p.x + (p.x - b.centre[0]) * .12, p.y + (p.y - b.centre[1]) * .12
        if ok(x, y, .5):
            out.append(("furniture/bin_steel", x, y, ground(x, y), rr.uniform(0, 360), 1.0))
    for p in D.points["bus_stop"]:
        if p["cell"] != cell: continue
        x, y = p["x"] + 1.2, p["y"] + 1.0
        if ok(x, y): out.append(("furniture/bin_steel", x, y, ground(x, y), 20.0, 1.0))

    # ---- kindergarten playground in its yard
    kb = D.by_id.get(KINDER)
    if kb:
        soft = _soft(cell)
        best, bd = None, 1e9
        for q in shapely.get_parts(soft):
            if q.geom_type != "Polygon": continue
            d = q.distance(kb.poly())
            if d < bd: bd, best = d, q
        if best is not None and bd < 30:
            c = best.representative_point()
            for name, dx, dy in (("furniture/climbing_frame", 0, 0), ("furniture/slide", 5.5, 2.0),
                                 ("furniture/swing", -5.0, 3.0), ("furniture/spring_rider", 2.0, -5.0)):
                x, y = c.x + dx, c.y + dy
                if ok(x, y):
                    out.append((name, x, y, ground(x, y), rng(name, x, y).uniform(0, 360), 1.0))
            for dx, dy in ((7.0, -2.0), (-6.5, -3.5)):
                x, y = c.x + dx, c.y + dy
                if ok(x, y):
                    out.append(("furniture/bench", x, y, ground(x, y), math.degrees(math.atan2(-dy, -dx)) + 90, 1.0))
    return out