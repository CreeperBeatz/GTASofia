"""c43_-24 — the apartment row continues (w791850516–518), big houses, the soccer pitch, the fitness
corner, the big parking and the bare construction lot to the east. What the cell adds: gravel walks
from the parking to the pitch and the fitness corner, paved walks from the row and the houses to the
pavement, street trees, and the construction waste spot (container + bags) at the edge of the bare lot.
lod1: nothing."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

WALK_DZ = .13         # pavement height
GRAVEL_DZ = .03       # worn gravel / dirt paths
TREE_STEP = 14.0      # m between street trees
TREE_OFF = 5.2        # m from the road centre line
SPECIES = ("lime", "lime_b", "maple", "chestnut")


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
    park = sf.get("parking")
    # ---- gravel walks: parking -> pitch, parking -> fitness/playground corner
    if park is not None and park.area > 200:
        pp = park.representative_point()
        for key in ("pitch", "playground"):
            g = sf.get(key)
            if g is None or g.area < 40: continue
            bnd = g.boundary
            q = bnd.interpolate(bnd.project(pp))
            if math.dist((pp.x, pp.y), (q.x, q.y)) > 90: continue
            link = LineString([(pp.x, pp.y), (q.x, q.y)]).buffer(1.15, cap_style=2, join_style=2)
            link = link.difference(road.buffer(.25)).difference(foot).difference(g).intersection(bx)
            if not link.is_empty and link.area > 4:
                m.drape("gravel", link, GRAVEL_DZ, 2)
    # ---- paved walks from the doors of the row and the big houses to the pavement
    for b in D.in_cell("buildings", cell):
        r = rng(b["id"], "walk")
        f = _front(b)
        if not f: continue
        e, p0, v, n = f
        if e["road_dist"] > 24: continue
        q = _proj(Point(*p0), lns)
        if q is None: continue
        pav = sf.get("pavement")
        if pav is None or pav.is_empty: continue
        tgt = pav.boundary.interpolate(pav.boundary.project(Point(*p0)))
        if math.dist((tgt.x, tgt.y), p0) > 26: continue
        walk = LineString([p0, (tgt.x, tgt.y)]).buffer(.9, cap_style=2)
        pad = walk.difference(road.buffer(.2)).difference(foot).intersection(bx)
        if not pad.is_empty and pad.area > 3:
            m.drape("paving_slab", pad, WALK_DZ, 2, r.choice(("#f4f1ea", "#eae6dd", "#e2ded4")))


def place(cell):
    """Street trees along the residential curve, a bench and a bin by the pitch, and the waste spot
    at the edge of the bare construction lot."""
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
    # ---- street trees on the free strip between pavement and plots
    n_done = 0
    for ln in lns:
        if n_done >= 5: break
        L = ln.length
        if L < 25: continue
        k = max(1, int(L // TREE_STEP))
        for j in range(k):
            if n_done >= 5: break
            r = rng(round(ln.coords[0][0]), round(ln.coords[-1][1]), "row%d" % j)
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
    # ---- bench and bin where the pitch walk lands
    pitch = sf.get("pitch")
    if park is not None and pitch is not None and pitch.area > 40:
        r = rng("pitch", "walk")
        pp = park.representative_point()
        bnd = pitch.boundary
        q = bnd.interpolate(bnd.project(pp))
        mx, my = (pp.x + q.x) / 2, (pp.y + q.y) / 2
        x, y = mx + r.uniform(-2, 2), my + r.uniform(-2, 2)
        if not bad.contains(Point(x, y)) and not foot.contains(Point(x, y)) and not R.in_lane(x, y, .4):
            yield "furniture/bench", x, y, ground(x, y) + .03, r.uniform(0, 360), 1.0
            yield "furniture/bin_steel", x + 1.6, y + .8, ground(x + 1.6, y + .8) + .03, 0, 1.0
    # ---- construction waste at the edge of the bare lot
    bare = sf.get("bare")
    if bare is not None and bare.area > 500:
        r = rng("bare", "waste")
        q = _proj(bare.representative_point(), lns)
        if q is not None:
            bnd = bare.boundary
            pts = [bnd.interpolate(s) for s in [bnd.length * i / 60 for i in range(60)]]
            bp = min(pts, key=lambda p: math.dist((p.x, p.y), (q.x, q.y)))
            cx, cy = bare.centroid.x, bare.centroid.y
            dx, dy = cx - bp.x, cy - bp.y
            L = math.hypot(dx, dy) or 1.0
            x, y = bp.x + dx / L * 3.0, bp.y + dy / L * 3.0
            if not R.in_lane(x, y, .5) and not foot.contains(Point(x, y)):
                ang = math.degrees(math.atan2(cy - bp.y, cx - bp.x)) + 90
                yield "furniture/container", x, y, ground(x, y), ang, 1.0
                for _ in range(2):
                    xx, yy = x + r.uniform(-2.2, 2.2), y + r.uniform(-2.2, 2.2)
                    if R.in_lane(xx, yy, .5) or foot.contains(Point(xx, yy)): continue
                    yield "furniture/trashbag", xx, yy, ground(xx, yy), r.uniform(0, 360), r.uniform(.8, 1.1)