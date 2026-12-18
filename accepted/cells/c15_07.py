"""c15_07 - the "Пазар Иван Вазов" quarter edge: market hall, Т-Маркет, the shop row, bl. 2 (1969 panels),
the Краище 29 tower and the tram stop "ж.к. Иван Вазов".  Aprons at the stairwell doors, a shelter and a
bike rack on the tram platform, two kerbed flowerbeds on the grass by the playground, benches facing the
playground.  Nothing invented on the roads."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PANELS = ("w166218459", "w303554475")
FLOWERS = ((1326.5, -147.0), (1329.3, -125.4))

_DZ = (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("grass", .06),
       ("yard", .06), ("wood", .06), ("path_unpaved", .02), ("parking", .0))

BOX = None


def _box():
    global BOX
    if BOX is None: BOX = cell_box("c15_07")
    return BOX


def _b(i): return D.by_id[i]


def _frame(b, e_i, at):
    r = b.ring; p, q = r[e_i], r[(e_i + 1) % len(r)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    return (p[0] + ux * at, p[1] + uy * at), (ux, uy), (uy, -ux)


def _rect(cx, cy, ux, uy, nx, ny, w, d0, d1):
    return Polygon([(cx + ux * a + nx * t, cy + uy * a + ny * t)
                    for a, t in ((-w / 2, d0), (w / 2, d0), (w / 2, d1), (-w / 2, d1))])


def _dz_at(sf, x, y):
    for k, dz in _DZ:
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return dz
    return .06


def _layout():
    sf = surfaces("c15_07")
    box = _box()
    blocked = [sf[k] for k in ("building", "carriageway", "tram_bed", "water", "path_paved", "pavement")
               if sf.get(k) is not None and not sf[k].is_empty]
    for q in blocked: shapely.prepare(q)
    aprons, planters = [], []
    for bid in PANELS:
        b = _b(bid)
        for e in (b.entrances or []):
            (x, y), (ux, uy), (nx, ny) = _frame(b, e["edge"], e["at"])
            cx, cy = x + nx * 1.35, y + ny * 1.35
            if R.in_lane(cx, cy, .3) or any(q.intersects(Point(cx, cy)) for q in blocked): continue
            g = _rect(cx, cy, ux, uy, nx, ny, 3.2, -1.15, 1.15).intersection(box)
            if g.is_empty or g.area < 1.0 or any(q.intersects(g) for q in blocked): continue
            for part in getattr(g, "geoms", None) or [g]: aprons.append(part)
        me = b.main_edge()
        for f in (.25, .75):
            (x, y), (ux, uy), (nx, ny) = _frame(b, me["i"], me["len"] * f)
            cx, cy = x + nx * 1.9, y + ny * 1.9
            if R.in_lane(cx, cy, .3) or any(q.intersects(Point(cx, cy)) for q in blocked): continue
            g = _rect(cx, cy, ux, uy, nx, ny, 1.8, -.45, .45)
            if not box.buffer(-.05).contains(g) or any(q.intersects(g) for q in blocked): continue
            planters.append((cx, cy, math.degrees(math.atan2(uy, ux))))
    return aprons, planters


def _platform():
    """The tram platform of the "ж.к. Иван Вазов" stop: centre, along-track heading, side normal.
    Same side rule as ground/tram.py so the shelter stands on the platform, not on the ballast."""
    st = next((p for p in D.points.get("tram_stop", []) if p.get("cell") == "c15_07"
               and abs(p["x"] - 1310.6) < 1.5 and abs(p["y"] + 99.9) < 1.5), None)
    if st is None: return None
    lines = [LineString(t["pts"]) for t in D.tram if len(t.get("pts") or []) > 1]
    best, bd = None, 30.0
    for g in lines:
        d = shapely.distance(g, Point(st["x"], st["y"]))
        if d < bd: best, bd = g, d
    if best is None: return None
    s = best.project(Point(st["x"], st["y"]))
    a, b = best.interpolate(max(0, s - .6)), best.interpolate(min(best.length, s + .6))
    dv = np.array([b.x - a.x, b.y - a.y]); dv = dv / (np.hypot(*dv) or 1.0)
    nrm = np.array([-dv[1], dv[0]])
    r = rng(st["x"], st["y"], "plat")
    want = 1 if r.random() < .5 else -1
    near = [g for g in lines if g is not best and shapely.distance(g, Point(st["x"], st["y"])) < 40]

    def score(sgn):
        c = np.array([st["x"], st["y"]]) + nrm * sgn * 2.75
        poly = Polygon([(c[0] + dv[0] * al + nrm[0] * bb, c[1] + dv[1] * al + nrm[1] * bb)
                        for al, bb in ((-22, -1.5), (22, -1.5), (22, 1.5), (-22, 1.5))])
        return min([shapely.distance(poly, L) for L in near] or [99.0])

    side = want if score(want) >= score(-want) else -want
    c = np.array([st["x"], st["y"]]) + nrm * side * 2.75
    return float(c[0]), float(c[1]), math.degrees(math.atan2(dv[1], dv[0])), (float(nrm[0] * side), float(nrm[1] * side)), (float(dv[0]), float(dv[1]))


def _flower_ok():
    """skip a flowerbed if a mapped tree trunk would stand in it"""
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == "c15_07"]
    out = []
    for fx, fy in FLOWERS:
        ok = all(shapely.distance(Point(fx, fy), Point(t["x"], t["y"])) > 2.6 for t in trees)
        out.append(ok)
    return out


APRONS, PLANTERS, PLAT, FOK = None, None, None, None


def _ensure():
    global APRONS, PLANTERS, PLAT, FOK
    if APRONS is None:
        APRONS, PLANTERS = _layout()
        PLAT = _platform()
        FOK = _flower_ok()
    return APRONS, PLANTERS, PLAT, FOK


def build(cell, m, lod):
    if lod > 0: return
    aprons, planters, plat, fok = _ensure()
    box = _box()
    for g in aprons:
        m.drape("paving_slab", g, .10, 2.0)
    for cx, cy, ang in planters:
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        ring = [(cx + a * ca - t * sa, cy + a * sa + t * ca) for a, t in ((.9, -.45), (-.9, -.45), (-.9, .45), (.9, .45))]
        z = ground(cx, cy)
        m.prism("concrete", ring, z, z + .45, top=False, color="#a9a49a")
        m.polygon("soil", ring, z=z + .40)
    for (fx, fy), ok in zip(FLOWERS, fok):                # kerbed flowerbeds on the grass
        if not ok: continue
        g = _rect(fx, fy, 1.0, 0.0, 0.0, 1.0, 4.2, -.65, .65).intersection(box)
        if g.is_empty or g.area < 2.0: continue
        rg = list(g.exterior.coords)[:-1]
        z = ground(fx, fy)
        m.prism("kerb", rg, z - .1, z + .35, top=False, color="#b3aea4")
        m.polygon("soil", rg, z=z + .28)


def place(cell):
    aprons, planters, plat, fok = _ensure()
    r = rng("c15_07", "props")
    sf = surfaces(cell)
    box = _box().buffer(-1.2)
    good = [sf[k] for k in ("grass", "yard", "path_paved", "pavement") if sf.get(k) is not None and not sf[k].is_empty]
    okg = shapely.union_all(good) if good else Polygon(); shapely.prepare(okg)
    for cx, cy, ang in planters:
        yield "trees/shrub" if r.random() < .5 else "trees/shrub_b", cx, cy, ground(cx, cy) + .42, r.uniform(0, 360), .5
    n = 0
    for bid in PANELS:
        b = _b(bid)
        for e in (b.entrances or [])[:2]:
            (x, y), (ux, uy), (nx, ny) = _frame(b, e["edge"], e["at"])
            for side in (1, -1):
                bx, by = x + ux * side * 4.2 + nx * 2.4, y + uy * side * 4.2 + ny * 2.4
                if n >= 8: break
                if R.in_lane(bx, by, .5) or not okg.contains(Point(bx, by)) or not box.contains(Point(bx, by)): continue
                if any(abs(bx - px) < 2.2 and abs(by - py) < 2.2 for px, py, _ in planters): continue
                rot = 90 - math.degrees(math.atan2(ny, nx)) + r.uniform(-6, 6)
                yield r.choice(["furniture/bench", "furniture/bench_iron"]), bx, by, ground(bx, by) + _dz_at(sf, bx, by), rot, .95 + .1 * r.random()
                n += 1
    if plat:                                               # tram shelter, bench and bike rack on the platform
        px, py, rot, nrm, dv = plat
        z = ground(px, py) + .22
        if box.contains(Point(px, py)):
            yield "furniture/shelter", px, py, z, rot, 1.0
            yield "furniture/bench", px - dv[0] * 6.0 + nrm[0] * .5, py - dv[1] * 6.0 + nrm[1] * .5, z, rot, .95
            bx, by = px + dv[0] * 9.0, py + dv[1] * 9.0
            if okg.contains(Point(bx, by)) and box.contains(Point(bx, by)):
                yield "furniture/bike_rack", bx, by, ground(bx, by) + _dz_at(sf, bx, by), rot, 1.0
    # benches facing the playground circle, west and east end
    pg = sf.get("playground")
    if pg is not None:
        for q in (getattr(pg, "geoms", None) or [pg]):
            minx, miny, maxx, maxy = q.bounds
            for fx, fy, rot in ((minx - 1.6, (miny + maxy) / 2, 0.0), (maxx + 1.6, (miny + maxy) / 2, 180.0)):
                if okg.contains(Point(fx, fy)) and box.contains(Point(fx, fy)):
                    yield "furniture/bench", fx, fy, ground(fx, fy) + .06, rot + r.uniform(-8, 8), .95
    # shrubs in the flowerbeds
    for (fx, fy), ok in zip(FLOWERS, fok):
        if not ok: continue
        for i in range(3):
            sx, sy = fx - 1.4 + i * 1.4, fy + r.uniform(-.15, .15)
            if box.contains(Point(sx, sy)):
                yield "trees/shrub" if r.random() < .5 else "trees/shrub_b", sx, sy, ground(fx, fy) + .30, r.uniform(0, 360), .4 + .12 * r.random()
