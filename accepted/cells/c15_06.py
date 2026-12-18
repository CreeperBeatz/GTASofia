"""c15_06 - zh.k. Lyulin-adjacent Strelbishte edge: towers bl. 9 / bl. 1, panel bl. 5, the "Ред Епъл" office,
the kindergarten (wedge building) and the garage row.  Courtyard aprons and planters at the stairwells,
a clipped hedge around the kindergarten yard, sand pads with swing + slide at the two mapped playground
points, benches and bike racks by the tower doors.  Nothing invented on the roads."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

TOWERS = ("w45544447", "w166217854", "w166219079")
KINDER = "w1478689250"
PLAY_POINTS = ((1394.19, -201.47), (1390.18, -259.49))

_DZ = (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("grass", .06),
       ("yard", .06), ("wood", .06), ("path_unpaved", .02), ("parking", .0))

BOX = None


def _box():
    global BOX
    if BOX is None: BOX = cell_box("c15_06")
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
    """(apron polys, planter centres) off the traffic lanes, inside the cell."""
    sf = surfaces("c15_06")
    box = _box()
    blocked = [sf[k] for k in ("building", "carriageway", "tram_bed", "water", "path_paved", "pavement")
               if sf.get(k) is not None and not sf[k].is_empty]
    for q in blocked: shapely.prepare(q)
    aprons, planters = [], []
    for bid in TOWERS:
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


def _hedge_line():
    """Clipped hedge around the kindergarten yard, open to the north (street side)."""
    sf = surfaces("c15_06")
    yard = sf.get("yard")
    if yard is None: return []
    parts = [q for q in (getattr(yard, "geoms", None) or [yard]) if q.area > 200]
    if not parts: return []
    y = max(parts, key=lambda q: q.area)
    bufs = getattr(y.buffer(-.7), "geoms", None) or [y.buffer(-.7)]
    out, run = [], []
    for g in bufs:
        if g.area <= 30: continue
        for x, yy in list(g.exterior.coords)[:-1]:
            if yy > -206.5:                           # gap towards the street / parking
                if len(run) > 2: out.append(run)
                run = []
            else:
                run.append((x, yy))
        if len(run) > 2: out.append(run); run = []
    return out


APRONS, PLANTERS, HEDGE = None, None, None


def _ensure():
    global APRONS, PLANTERS, HEDGE
    if APRONS is None:
        APRONS, PLANTERS = _layout()
        HEDGE = _hedge_line()
    return APRONS, PLANTERS, HEDGE


def build(cell, m, lod):
    if lod > 1: return
    aprons, planters, hedge = _ensure()
    if lod == 0:
        for g in aprons:
            m.drape("paving_slab", g, .10, 2.0)
        for cx, cy, ang in planters:
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            hw, hd = .9, .45
            ring = [(cx + a * ca - t * sa, cy + a * sa + t * ca) for a, t in ((hw, -hd), (-hw, -hd), (-hw, hd), (hw, hd))]
            z = ground(cx, cy)
            m.prism("concrete", ring, z, z + .45, top=False, color="#a9a49a")
            m.polygon("soil", ring, z=z + .40)
        r = rng("c15_06", "hedge")
        for line in hedge:                            # kindergarten yard hedge
            P = [(x, y) for x, y in line]
            z = [ground(x, y) for x, y in P]
            kit.hedge(m, P, z, 1.15, 0, r, half=.30)
    else:
        for g in aprons:
            m.drape("paving_slab", g, .10, 6.0)
    # sand pads at the two mapped playground points (no playground surface in the map data)
    for x, y in PLAY_POINTS:
        c = Point(x, y).buffer(3.4, 16).intersection(_box())
        if not c.is_empty: m.drape("sand", c, .07, 3.0)


def place(cell):
    aprons, planters, hedge = _ensure()
    r = rng("c15_06", "props")
    sf = surfaces(cell)
    box = _box().buffer(-1.2)
    good = [sf[k] for k in ("grass", "yard", "path_paved", "pavement") if sf.get(k) is not None and not sf[k].is_empty]
    okg = shapely.union_all(good) if good else Polygon(); shapely.prepare(okg)
    for cx, cy, ang in planters:
        yield "trees/shrub" if r.random() < .5 else "trees/shrub_b", cx, cy, ground(cx, cy) + .42, r.uniform(0, 360), .5
    n = 0
    for bid in TOWERS:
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
    for bid in ("w45544447", "w166217854"):
        b = _b(bid); e = (b.entrances or [None])[0]
        if not e: continue
        (x, y), (ux, uy), (nx, ny) = _frame(b, e["edge"], e["at"] + 3.2)
        bx, by = x + nx * 2.2, y + ny * 2.2
        if R.in_lane(bx, by, .5) or not okg.contains(Point(bx, by)) or not box.contains(Point(bx, by)): continue
        yield "furniture/bike_rack", bx, by, ground(bx, by) + _dz_at(sf, bx, by), 90 - math.degrees(math.atan2(ny, nx)), 1.0
    # kindergarten yard: a bench or two on the grass inside the hedge
    kb = _b(KINDER)
    for f in (.3, .7):
        me = kb.main_edge()
        (x, y), (ux, uy), (nx, ny) = _frame(kb, me["i"], me["len"] * f)
        bx, by = x - nx * 3.0, y - ny * 3.0            # inside the yard side
        if not okg.contains(Point(bx, by)) or not box.contains(Point(bx, by)): continue
        yield "furniture/bench", bx, by, ground(bx, by) + .06, 90 - math.degrees(math.atan2(ny, nx)), .95
    # playground sets on the sand pads: swing + slide, chute pointing into the pad
    for (x, y) in PLAY_POINTS:
        if not box.contains(Point(x, y)): continue
        z = ground(x, y) + .06
        yield "furniture/swing", x - 1.2, y, z, r.uniform(0, 360), .82
        yield "furniture/slide", x + 1.4, y + .4, z, r.uniform(0, 360), .82
        yield "furniture/bench", x - .4, y + 3.0, z, r.uniform(0, 360), .9
    # shrubs in front of the garage row
    gr = rng("c15_06", "garage")
    for i in range(6):
        x = 1331.0 + i * 3.4; y = -280.5 + gr.uniform(-.4, .4)
        if not okg.contains(Point(x, y)) or not box.contains(Point(x, y)): continue
        if R.in_lane(x, y, .4): continue
        yield "trees/shrub" if gr.random() < .5 else "trees/shrub_b", x, y, ground(x, y) + .06, gr.uniform(0, 360), .45 + .15 * gr.random()
