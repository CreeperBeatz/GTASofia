"""c42_-24 — Business Park Sofia (Coca-Cola HBC, office with Бонитас, RS Motors) and the old co-op
apartment row along the residential street. What the cell adds: paved walks and entrance aprons from
the pavement to the doors, a worn gravel link from the parking to the offices, street trees between
the pavement and the plots, and the small street furniture (bollards, bike racks, bins) the data
does not map. lod1: nothing."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

WALK_DZ = .13         # pavement height
GRAVEL_DZ = .03       # worn dirt link
TREE_STEP = 13.0      # m between street trees
TREE_OFF = 5.2        # m from the road centre line
SPECIES = ("lime", "lime_b", "plane", "maple")


def _box(cell):
    return sbox(*D.cells[cell]["bounds"])


def _roads(cell, pad=45):
    bx = D.cells[cell]["bounds"]
    area = sbox(bx[0] - pad, bx[1] - pad, bx[2] + pad, bx[3] + pad)
    return [R.line(r) for r in R.drivable() if R.line(r).intersects(area)]


def _proj(p, lns):
    best = None
    for ln in lns:
        q = ln.interpolate(ln.project(p))
        d = (q.x - p.x) ** 2 + (q.y - p.y) ** 2
        if best is None or d < best[0]: best = (d, q)
    return best[1] if best else None


def _front(b):
    """(edge record, midpoint, along-edge unit vector, outward normal) of the most road-facing free edge."""
    es = [e for e in b["edges"] if e.get("road") and (e.get("party") or 0) < .5]
    if not es: return None
    e = min(es, key=lambda e: e["road_dist"])
    ring, i = b["ring"], e["i"]
    p0 = ((ring[i][0] + ring[(i + 1) % len(ring)][0]) / 2, (ring[i][1] + ring[(i + 1) % len(ring)][1]) / 2)
    L = e["len"] or 1.0
    v = ((ring[(i + 1) % len(ring)][0] - ring[i][0]) / L, (ring[(i + 1) % len(ring)][1] - ring[i][1]) / L)
    return e, p0, v, e["normal"]


def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    bx = _box(cell)
    road = sf.get("carriageway")
    foot = shapely.union_all([b.poly() for b in D.buildings if b["cell"] == cell])
    shapely.prepare(foot)
    lns = _roads(cell)
    offices = ("w221936387", "w221936397", "w1261999693")
    for b in D.in_cell("buildings", cell):
        r = rng(b["id"], "walk")
        f = _front(b)
        if not f: continue
        e, p0, v, n = f
        if e["road_dist"] > 24: continue
        q = _proj(Point(*p0), lns)
        if q is None: continue
        pav = sf.get("pavement")
        # walk from the door to the pavement edge
        tgt = None
        if pav is not None and not pav.is_empty:
            tgt = pav.boundary.interpolate(pav.boundary.project(Point(*p0)))
        if tgt is None or math.dist((tgt.x, tgt.y), p0) > 26:
            continue
        walk = LineString([p0, (tgt.x, tgt.y)]).buffer(.9, cap_style=2)
        if b["id"] in offices:
            # entrance apron: a wider paved court in front of the door
            d = min(e["road_dist"] * .5, 6.0)
            c = (p0[0] + n[0] * d, p0[1] + n[1] * d)
            hw, hd = min(6.0, (e["len"] or 8) * .55), 2.3
            apron = Polygon([(c[0] + v[0] * hw + n[0] * hd, c[1] + v[1] * hw + n[1] * hd),
                             (c[0] + v[0] * hw - n[0] * hd, c[1] + v[1] * hw - n[1] * hd),
                             (c[0] - v[0] * hw - n[0] * hd, c[1] - v[1] * hw - n[1] * hd),
                             (c[0] - v[0] * hw + n[0] * hd, c[1] - v[1] * hw + n[1] * hd)])
            walk = shapely.union_all([walk, apron])
        pad = walk.difference(road.buffer(.2)).difference(foot).intersection(bx)
        if not pad.is_empty and pad.area > 3:
            m.drape("paving_slab", pad, WALK_DZ, 2, r.choice(("#f4f1ea", "#eae6dd", "#e2ded4")))
        # worn gravel link from the car park to the office doors
        if b["id"] in offices:
            park = sf.get("parking")
            if park is not None and park.area > 200:
                pp = park.representative_point()
                if math.dist((pp.x, pp.y), p0) < 55:
                    link = LineString([(pp.x, pp.y), p0]).buffer(1.05, cap_style=2)
                    link = link.difference(road.buffer(.25)).difference(foot).difference(pad.buffer(.05)).intersection(bx)
                    if not link.is_empty and link.area > 4:
                        m.drape("gravel", link, GRAVEL_DZ, 2)


def place(cell):
    """Street trees and the unmapped furniture: bollards at the office aprons, bike racks, bins."""
    sf = surfaces(cell)
    bx = _box(cell)
    road = sf.get("carriageway")
    pav = sf.get("pavement")
    park = sf.get("parking")
    bad = shapely.union_all([g for g in (road, pav, park, sf.get("building"), sf.get("water")) if g is not None and not g.is_empty])
    shapely.prepare(bad)
    foot = shapely.union_all([b.poly() for b in D.buildings if b["cell"] == cell])
    shapely.prepare(foot)
    lns = _roads(cell)
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]
    # ---- street trees on the strip between pavement and plots
    n_done = 0
    for ln in lns:
        if n_done >= 6: break
        L = ln.length
        if L < 25: continue
        k = max(1, int(L // TREE_STEP))
        for j in range(k):
            if n_done >= 6: break
            r = rng(round(ln.coords[0][0]), round(ln.coords[0][1]), "row%d" % j)
            p = ln.interpolate((j + .5) * L / k)
            p2 = ln.interpolate((j + .5) * L / k + 1.0)
            tx, ty = p2.x - p.x, p2.y - p.y
            tl = math.hypot(tx, ty) or 1.0
            for sgn in (1, -1):
                x = p.x - ty / tl * TREE_OFF * sgn
                y = p.y + tx / tl * TREE_OFF * sgn
                if not bx.buffer(1).contains(Point(x, y)): continue
                if bad.contains(Point(x, y)) or foot.buffer(.5).contains(Point(x, y)): continue
                if any(math.dist((x, y), t) < 7.5 for t in trees): continue
                if R.in_lane(x, y, .4): continue
                n_done += 1
                yield "trees/" + r.choice(SPECIES), x, y, ground(x, y), r.uniform(0, 360), r.uniform(.9, 1.15)
    # ---- bollards, bike racks, bins at the offices and the row
    def front_of(bid):
        b = D.by_id.get(bid)
        return _front(b) if b is not None else None
    for bid in ("w221936387", "w221936397"):
        f = front_of(bid)
        if not f: continue
        b = D.by_id[bid]
        r = rng(bid, "street")
        e, p0, v, n = f
        d = min(e["road_dist"] * .5, 6.0)
        # bollard line across the outer edge of the apron
        c = (p0[0] + n[0] * (d + 2.1), p0[1] + n[1] * (d + 2.1))
        for k in (-1.5, 0.0, 1.5):
            x, y = c[0] + v[0] * k, c[1] + v[1] * k
            if not R.in_lane(x, y, .4) and not foot.contains(Point(x, y)):
                yield "furniture/bollard", x, y, ground(x, y), 0, 1.0
        # bike rack beside the entrance
        x, y = p0[0] + n[0] * (d - .5) + v[0] * 3.2, p0[1] + n[1] * (d - .5) + v[1] * 3.2
        if not R.in_lane(x, y, .4) and not foot.contains(Point(x, y)):
            yield "furniture/bike_rack", x, y, ground(x, y), math.degrees(math.atan2(n[1], n[0])), 1.0
    # ---- bins where the row meets the pavement
    for bid in ("w791850508", "w791850513"):
        f = front_of(bid)
        if not f: continue
        e, p0, v, n = f
        q = _proj(Point(*p0), lns)
        if q is None: continue
        x, y = p0[0] + (q.x - p0[0]) * .55 + n[0] * 1.6, p0[1] + (q.y - p0[1]) * .55 + n[1] * 1.6
        if R.in_lane(x, y, .4) or foot.contains(Point(x, y)): continue
        yield "furniture/bin_steel", x, y, ground(x, y), rng(bid, "bin").uniform(0, 360), 1.0
    # ---- RS Motors: a container and a bin by the workshop
    f = front_of("w1261999693")
    if f:
        b = D.by_id["w1261999693"]
        e, p0, v, n = f
        x, y = p0[0] + v[0] * (e["len"] * .3) + n[0] * 2.2, p0[1] + v[1] * (e["len"] * .3) + n[1] * 2.2
        if not R.in_lane(x, y, .5) and not foot.contains(Point(x, y)):
            yield "furniture/container_green", x, y, ground(x, y), math.degrees(math.atan2(n[1], n[0])) + 90, 1.0