"""c03_37: two houses at the foot of the railway, between the wood and the
"Brlya Stanislavovi" road. What these plots have in common: a worn dirt track
from the door to the road, and low shrubs along the house walls. Nothing else:
the wood edge, the rail embankment and the footway belong to other modules.
Standalone file: helpers are copied, not imported from other gen/cells."""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import unary_union, nearest_points
from ks import D, Mesh, ground, rng, surfaces, cell_box
from ks import roads as RO
from ks.build import arch_of

SOIL_DZ = .09           # above the grass drape so the worn dirt shows
WALK = 1.7              # worn track width


def _bxy(cell):
    return D.cells[cell]["bounds"]


def _sur(cell):
    bx = cell_box(cell)
    return {k: g.intersection(bx) if g is not None else None for k, g in surfaces(cell).items()}


def _road_targets(cell):
    """Car roads worth walking to: no rail, no footway, at least 4 m wide."""
    out = []
    for rd in D.roads:
        if rd.get("kind") not in ("residential", "service", "unclassified", "living_street"):
            continue
        if rd.get("width", 0) < 4:
            continue
        ln = RO.line(rd)
        if ln.intersects(shapely.box(*_bxy(cell))):
            out.append(ln)
    return out


def build(cell, m, lod):
    if cell != "c03_37":
        return
    sf = _sur(cell)
    ground_ok = unary_union([sf[k] for k in ("grass", "yard", "bare", "wood")
                             if sf.get(k) is not None and not sf[k].is_empty])
    targets = _road_targets(cell)
    if not targets:
        return
    for b in D.buildings:
        if b["cell"] != cell or arch_of(b) != "house":
            continue
        r = rng(b["id"], "track")
        poly = shapely.Polygon(b["ring"], b.get("holes") or [])
        c = poly.centroid
        # nearest car road
        best, bd = None, 1e18
        for ln in targets:
            q = nearest_points(Point(c.x, c.y), ln)[1]
            d = math.dist((c.x, c.y), (q.x, q.y))
            if d < bd:
                bd, best = d, ln
        if best is None or bd > 60:
            continue
        t = shapely.line_locate_point(best, nearest_points(Point(c.x, c.y), best)[1])
        T = shapely.line_interpolate_point(best, t)
        S = nearest_points(Point(T.x, T.y), poly)[1]        # building wall point facing the road
        mid = ((S.x + T.x) / 2 + r.uniform(-2.5, 2.5), (S.y + T.y) / 2 + r.uniform(-2.5, 2.5))
        strip = LineString([(S.x, S.y), mid, (T.x, T.y)]).buffer(WALK / 2, cap_style=2, quad_segs=4)
        strip = strip.difference(poly.buffer(.2)).intersection(ground_ok)
        if not strip.is_empty and strip.area >= 6:
            if not lod:
                m.drape("soil", strip, SOIL_DZ, 4)
            continue
        # no usable strip (pavement or the rail cut in the way): a worn pad at the door wall
        nx, ny = S.x - c.x, S.y - c.y
        dd = math.hypot(nx, ny) or 1
        q = (S.x + nx / dd * 1.5, S.y + ny / dd * 1.5)
        pad = Point(*q).buffer(r.uniform(1.4, 2.0), 12).difference(poly.buffer(.2)).intersection(ground_ok)
        if pad.is_empty or pad.area < 3:
            continue
        if not lod:
            m.drape("soil", pad, SOIL_DZ, 4)


def place(cell):
    """A few low shrubs along the house walls, away from the tracks and lanes."""
    if cell != "c03_37":
        return
    sf = _sur(cell)
    lane = _lane(cell)
    r = rng("c03_37", "shrubs")
    for b in D.buildings:
        if b["cell"] != cell:
            continue
        poly = shapely.Polygon(b["ring"], b.get("holes") or [])
        c = poly.centroid
        n = 2
        ring = poly.exterior
        for i in range(n):
            p = ring.interpolate((i + .35) * ring.length / n)
            nx, ny = p.x - c.x, p.y - c.y
            d = math.hypot(nx, ny) or 1
            q = (p.x + nx / d * 1.4, p.y + ny / d * 1.4)
            pt = Point(*q)
            if lane.contains(pt):
                continue
            if not any(sf.get(k) is not None and shapely.covers(sf[k], pt)
                       for k in ("grass", "yard", "bare", "wood")):
                continue
            yield "trees/shrub" if r.random() < .5 else "trees/shrub_b", \
                q[0], q[1], ground(*q) + .06, r.uniform(0, 360), .7 + .4 * r.random()


def _lane(cell):
    near = shapely.box(*_bxy(cell)).buffer(30)
    gs = [RO.line(rd).buffer(rd["width"] / 2 - .1, cap_style=2)
          for rd in RO.drivable() if not rd.get("tunnel") and not rd.get("bridge")
          and RO.line(rd).intersects(near)]
    return unary_union(gs) if gs else shapely.Point(1e7, 1e7)