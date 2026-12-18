"""c15_05 - zh.k. Strelbishte bl. 87 / 88 / 103 and bl. 56 (Zlatishki prohod / Traianova vrata / Kosovo pole).
The panel estate courtyards: paved aprons at the stairwell entrances, low concrete planters with shrubs
by the walkways, benches and bike racks near the doors. Nothing invented on the roads."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

BOX = None


def _box():
    global BOX
    if BOX is None: BOX = cell_box("c15_05")
    return BOX

PANELS = ("w166219276", "w166219277", "w166217911", "w405560842")

_DZ = (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("grass", .06),
       ("yard", .06), ("wood", .06), ("path_unpaved", .02), ("parking", .0))


def _b(i): return D.by_id[i]


def _frame(b, e_i, at):
    """point on edge e_i at metres `at`, plus along / outward unit vectors"""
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
    """(apron polys, planter centres) - deterministic, everything checked off the traffic lanes."""
    sf = surfaces("c15_05")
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
            if g.is_empty or g.area < 1.0: continue
            if any(q.intersects(g) for q in blocked): continue
            for part in getattr(g, "geoms", None) or [g]: aprons.append(part)
        me = b.main_edge()
        for f in (.22, .78):
            (x, y), (ux, uy), (nx, ny) = _frame(b, me["i"], me["len"] * f)
            cx, cy = x + nx * 1.9, y + ny * 1.9
            if R.in_lane(cx, cy, .3) or any(q.intersects(Point(cx, cy)) for q in blocked): continue
            g = _rect(cx, cy, ux, uy, nx, ny, 1.8, -.45, .45)
            if not box.buffer(-.05).contains(g): continue          # keep the whole planter inside the cell
            if any(q.intersects(g) for q in blocked): continue
            planters.append((cx, cy, math.degrees(math.atan2(uy, ux))))
    return aprons, planters


APRONS, PLANTERS = None, None


def _ensure():
    global APRONS, PLANTERS
    if APRONS is None: APRONS, PLANTERS = _layout()
    return APRONS, PLANTERS


def build(cell, m, lod):
    if lod > 0: return
    aprons, planters = _ensure()
    for g in aprons:
        m.drape("paving_slab", g, .10, 2.0)
    for cx, cy, ang in planters:
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        hw, hd = .9, .45
        ring = [(cx + a * ca - t * sa, cy + a * sa + t * ca) for a, t in ((hw, -hd), (-hw, -hd), (-hw, hd), (hw, hd))]
        z = ground(cx, cy)
        m.prism("concrete", ring, z, z + .45, top=False, color="#a9a49a")
        m.polygon("soil", ring, z=z + .40)


def place(cell):
    aprons, planters = _ensure()
    r = rng("c15_05", "props")
    sf = surfaces(cell)
    box = _box().buffer(-1.0)
    for cx, cy, ang in planters:                       # shrubs in the planters
        yield "trees/shrub" if r.random() < .5 else "trees/shrub_b", cx, cy, ground(cx, cy) + .42, r.uniform(0, 360), .5
    # benches and bike racks a few metres from the stairwell doors, on the grass or pavement
    good = [sf[k] for k in ("grass", "yard", "path_paved", "pavement") if sf.get(k) is not None and not sf[k].is_empty]
    okg = shapely.union_all(good) if good else Polygon(); shapely.prepare(okg)
    n = 0
    for bid in PANELS:
        b = _b(bid)
        for e in (b.entrances or [])[:2]:
            (x, y), (ux, uy), (nx, ny) = _frame(b, e["edge"], e["at"])
            for side in (1, -1):
                bx, by = x + ux * side * 4.5 + nx * 2.6, y + uy * side * 4.5 + ny * 2.6
                if n >= 8: break
                if R.in_lane(bx, by, .5) or not okg.contains(Point(bx, by)) or not box.contains(Point(bx, by)): continue
                if any(abs(bx - px) < 2.2 and abs(by - py) < 2.2 for px, py, _ in planters): continue
                rot = 90 - math.degrees(math.atan2(ny, nx)) + r.uniform(-6, 6)
                yield r.choice(["furniture/bench", "furniture/bench_iron"]), bx, by, ground(bx, by) + _dz_at(sf, bx, by), rot, .95 + .1 * r.random()
                n += 1
    # bike racks at the two biggest entrances
    for bid in ("w166219277", "w166217911"):
        b = _b(bid); e = (b.entrances or [None])[0]
        if not e: continue
        (x, y), (ux, uy), (nx, ny) = _frame(b, e["edge"], e["at"] + 3.0)
        bx, by = x + nx * 2.2, y + ny * 2.2
        if R.in_lane(bx, by, .5) or not okg.contains(Point(bx, by)) or not box.contains(Point(bx, by)): continue
        yield "furniture/bike_rack", bx, by, ground(bx, by) + _dz_at(sf, bx, by), 90 - math.degrees(math.atan2(ny, nx)), 1.0
