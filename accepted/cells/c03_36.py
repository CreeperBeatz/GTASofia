"""c03_36 - streets and courtyards of the old village core (Moderno predgradie NW).

What the generic modules leave empty here:
  * concrete door slabs (двор) in front of every house door, on the yard side of the fence
  * the little paved forecourt of the old church on Братя Станиславови, with benches
  * garden greenhouses, clothes lines with laundry, gravel driveways in front of garages
Everything is draped on the terrain (nothing floats, nothing in a traffic lane).
lod 1 and 2: nothing (the props and the buildings carry the distance view).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box
from ks import D, ground, rng, surfaces
from ks import roads as R

MARGIN = 2.2                    # keep geometry this far inside the cell box
SLAB_DZ = .11                   # door slabs: just over the yard surface (0.06), under the pavement (0.13)
PAV_DZ = .12                    # church forecourt paving
GRAVEL_DZ = .08

SLAB = "#b7b3a9"                # worn concrete slabs, one tint only
SLAB2 = "#aca89e"
PAVING = None                   # paving material already has its colour
GRAVEL = None
WOOD = "#a08a68"
GLASS = "#d9e4de"
CLOTH = ["#d8d4c8", "#9db2c0", "#c08a7a", "#b9c4a8", "#c9b98a", "#8f9aa8"]
METAL_D = "#666c72"


def _out_normal(p, q):
    """Outward normal of a CCW ring edge p->q."""
    d = np.array([q[0] - p[0], q[1] - p[1]], dtype=float)
    L = math.hypot(*d)
    if L < 1e-9: return np.array([0.0, -1.0])
    return np.array([d[1], -d[0]]) / L


def _mid(p, q):
    return np.array([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2])


def _rect(a, b, c, d):
    return Polygon([(a[0], a[1]), (b[0], b[1]), (c[0], c[1]), (d[0], d[1])])


def _frame(b, out=0.0):
    """(mid, along unit, outward normal, edge length) of the main edge, pushed `out` m outwards."""
    e = b.main_edge()
    R_ = b.ring
    p, q = R_[e["i"]], R_[(e["i"] + 1) % len(R_)]
    n = _out_normal(p, q)
    u = np.array([q[0] - p[0], q[1] - p[1]], dtype=float)
    u = u / (math.hypot(*u) or 1)
    return _mid(p, q) + n * out, u, n, e["len"], e


def _free(poly, cellpoly, hs, lane):
    """True if a small polygon sits inside the cell, out of buildings and out of a traffic lane."""
    if not cellpoly.contains(poly): return False
    c = poly.centroid
    if hs.contains(c) or lane.contains(c): return False
    if any(g.intersects(poly) for g in (hs, lane)): return False
    return True


def build(cell, m, lod):
    if lod > 0: return                                   # close-up detail only
    from shapely.ops import unary_union
    sf = surfaces(cell)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    cellpoly = box(x0 + MARGIN, y0 + MARGIN, x1 - MARGIN, y1 - MARGIN)
    yard = sf.get("yard")
    cars = sf.get("carriageway")
    hs = unary_union([b.poly() for b in D.in_cell("buildings", cell)])
    lane = unary_union([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                        for r in R.drivable() if not r["tunnel"] and not r["bridge"]])
    shapely.prepare(hs); shapely.prepare(lane)
    forbidden = unary_union([g for g in (hs, lane, cars.buffer(.4)) if g is not None])
    r = rng(cell, "courtyards")

    # ---- door slabs of the houses and the public building, on the yard side
    for b in D.in_cell("buildings", cell):
        if b.kind == "garage" or b.kind == "garages": continue
        if (b.levels or 1) > 2 and b.area > 140: continue        # the two blocks: no door slab needed
        mid, u, n, L, e = _frame(b, 1.05)
        if e.get("party", 0) > .5 or L < 3.5: continue
        w = min(2.6, L * .6)
        poly = _rect(mid - u * w / 2, mid + u * w / 2,
                     mid + u * w / 2 + n * 1.9, mid - u * w / 2 + n * 1.9)
        if not _free(poly, cellpoly, hs, lane): continue
        if yard is not None and yard.intersection(poly).area < poly.area * .5: continue
        m.drape("paving_slab", poly, SLAB_DZ, 1.0, color=SLAB if r.random() < .6 else SLAB2)

    # ---- the old church: paved forecourt towards the street, kerbed by the pavement itself
    ch = D.by_id["w519431604"]
    mid, u, n, L, e = _frame(ch, 0.0)
    court = _rect(mid - u * 6.5, mid + u * 6.5, mid + u * 6.5 + n * 8.5, mid - u * 6.5 + n * 8.5)
    court = court.intersection(unary_union([g for g in (yard,) if g is not None])).difference(forbidden)
    court = shapely.MultiPolygon([g for g in shapely.get_parts(court) if g.geom_type == "Polygon" and g.area > 4]) \
        if not court.is_empty else court
    if not court.is_empty:
        m.drape("paving", court, PAV_DZ, 2.0)

    # ---- gravel driveways in front of the garages (door side = edge away from the street)
    for b in D.in_cell("buildings", cell):
        if b.kind not in ("garage", "garages"): continue
        best = None
        for e2 in b.edges:
            if e2.get("party", 0) > .5: continue
            rd = e2.get("road_dist", 99)
            if best is None or rd > best[1]: best = (e2["i"], rd)
        if best is None: continue
        i2 = best[0]
        p, q = b.ring[i2], b.ring[(i2 + 1) % len(b.ring)]
        n2 = _out_normal(p, q); u2 = _out_normal(q, p) * -1
        mid2 = _mid(p, q)
        poly = _rect(mid2 - u2 * 1.6 + n2 * .1, mid2 + u2 * 1.6 + n2 * .1,
                     mid2 + u2 * 1.6 + n2 * 3.6, mid2 - u2 * 1.6 + n2 * 3.6)
        if not _free(poly, cellpoly, hs, lane): continue
        if yard is not None and yard.intersection(poly).area < poly.area * .4: continue
        m.drape("gravel", poly, GRAVEL_DZ, 1.0)

    # ---- garden greenhouses and clothes lines: spots in the front yards, near but not on the houses
    houses = [b for b in D.in_cell("buildings", cell) if b.kind in ("house", "yes") and (b.levels or 1) == 1]
    spots = []
    if yard is not None:
        for b in houses:
            g = yard.intersection(b.poly().buffer(8))
            if g.is_empty: continue
            for q in shapely.get_parts(g):
                if q.geom_type != "Polygon" or not (25 < q.area < 220): continue
                c = q.centroid
                p = Point(c.x, c.y)
                if not cellpoly.contains(p): continue
                if hs.intersects(p.buffer(2.9)) or lane.intersects(p.buffer(1.2)): continue
                spots.append((c.x, c.y, q.area))
    r.shuffle(spots)
    n_green = n_line = 0
    for cx, cy, area in spots:
        rot = r.choice([0, 90])
        a = math.radians(rot)
        ux, uy = math.cos(a), math.sin(a)
        vx, vy = -uy, ux
        # keep the whole footprint of the thing off the buildings
        if hs.intersects(Point(cx, cy).buffer(2.9)): continue
        if area > 100 and r.random() < .75 and n_green < 6:
            n_green += 1
            _greenhouse(m, cx, cy, ux, uy, vx, vy)
        elif n_line < 6:
            n_line += 1
            _clothesline(m, cx, cy, ux, uy, vx, vy, r)


def _greenhouse(m, cx, cy, ux, uy, vx, vy):
    """A small garden greenhouse: plank base 0.5 m, glazed gable roof to 2.0 m, 3.2 x 2.2 m."""
    z = ground(cx, cy)
    W, Dp, H0, H1 = 3.2, 2.2, .5, 2.0          # length along u, depth, eaves, ridge
    P = lambda a, b2, zz: (cx + ux * a + vx * b2, cy + uy * a + vy * b2, z + zz)
    # base skirt (planks)
    for (a0, b0, a1, b1) in ((-W / 2, -Dp / 2, W / 2, -Dp / 2), (W / 2, -Dp / 2, W / 2, Dp / 2),
                             (W / 2, Dp / 2, -W / 2, Dp / 2), (-W / 2, Dp / 2, -W / 2, -Dp / 2)):
        m.quad("wood", P(a0, b0, 0), P(a1, b1, 0), P(a1, b1, H0), P(a0, b0, H0), WOOD)
    # glazed roof: two slopes + two gable ends
    for s in (-1, 1):
        m.quad("glass", P(-W / 2, s * Dp / 2, H0), P(W / 2, s * Dp / 2, H0), P(W / 2, 0, H1), P(-W / 2, 0, H1), GLASS)
    for s in (-1, 1):
        m.tri("glass", [P(s * W / 2, -Dp / 2, H0), P(s * W / 2, Dp / 2, H0), P(s * W / 2, 0, H1)], None, GLASS)
    # ridge pole and two roof bows
    m.tube("metal_dark", [P(-W / 2, 0, H1), P(W / 2, 0, H1)], .03, 4, METAL_D)
    for a in (-W / 2, 0, W / 2):
        pts = [P(a, -Dp / 2, H0), P(a, -Dp / 4, (H0 + H1) / 2 + .06), P(a, 0, H1 + .03),
               P(a, Dp / 4, (H0 + H1) / 2 + .06), P(a, Dp / 2, H0)]
        m.tube("metal_dark", pts, .025, 4, METAL_D)


def _clothesline(m, cx, cy, ux, uy, vx, vy, r):
    """Two steel poles and a wire with a few pieces of laundry."""
    z = ground(cx, cy)
    L = 5.0
    for s in (-1, 1):
        x, y = cx + ux * s * L / 2, cy + uy * s * L / 2
        m.tube("metal_dark", [(x, y, ground(x, y) - .05), (x, y, z + 2.2)], .028, 5, METAL_D)
    za, zb = z + 2.15, z + 2.15
    m.tube("metal", [(cx - ux * L / 2, cy - uy * L / 2, za), (cx, cy, za - .12), (cx + ux * L / 2, cy + uy * L / 2, zb)], .007, 3)
    for k in range(r.randint(3, 5)):
        t = -.38 + k * .19 + r.uniform(-.02, .02)
        x, y = cx + ux * t * L, cy + uy * t * L
        zz = za - .12 * (1 - abs(t) * 2) - .05
        h = r.uniform(.75, 1.0); w = r.uniform(.55, .8)
        col = r.choice(CLOTH)
        ax, ay = x + vx * w / 2, y + vy * w / 2
        bx, by = x - vx * w / 2, y - vy * w / 2
        m.quad("fabric", (ax, ay, zz), (bx, by, zz), (bx, by, zz - h), (ax, ay, zz - h), col)
        m.quad("fabric", (bx, by, zz), (ax, ay, zz), (ax, ay, zz - h), (bx, by, zz - h), col)


def place(cell):
    """Benches on the church forecourt, bins and a post box where people actually stop."""
    ch = D.by_id["w519431604"]
    mid, u, n, L, e = _frame(ch, 0.0)
    for s in (-1, 1):
        x = mid[0] + u[0] * s * 3.2 + n[0] * 5.0
        y = mid[1] + u[1] * s * 3.2 + n[1] * 5.0
        if R.in_lane(x, y): x, y = R.push_out(x, y)
        ang = math.degrees(math.atan2(-n[1], -n[0]))           # bench faces the church
        yield "furniture/bench", x, y, ground(x, y), ang, 1.0
    # post box by the church corner, on the pavement side
    x, y = mid[0] + u[0] * 7.5 + n[0] * 2.5, mid[1] + u[1] * 7.5 + n[1] * 2.5
    if not R.in_lane(x, y):
        yield "furniture/postbox", x, y, ground(x, y), math.degrees(math.atan2(n[1], n[0])), 1.0
    # waste bins on the pavement where the houses cluster (off the carriageway, off the walls)
    for (x, y, a) in ((-1144.5, 5604.2, 200), (-1104.0, 5707.4, 20), (-1024.7, 5685.4, 160)):
        if R.in_lane(x, y): x, y = R.push_out(x, y)
        yield "furniture/bin_steel", x, y, ground(x, y), a, 1.0