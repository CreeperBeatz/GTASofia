"""c04_37: the last village houses at the south-west gate of the Bakena
fabrika memorial park, between "Brlya Stanislavovi" and the railway.
Whitewashed single-storey houses with gabled roofs (see gen/overrides/c04_37.json),
yards, and the park's path grid creeping in at the north-east. This cell adds
what the photo shows: worn dirt tracks from doors to the road, and a couple of
steel bins where the houses meet the street. No invented fences.
Standalone file: helpers are copied, not imported from other gen/cells."""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import unary_union, nearest_points
from ks import D, Mesh, ground, rng, surfaces, cell_box
from ks import roads as RO
from ks.build import arch_of

SOIL_DZ = .09           # above the grass drape so the worn dirt shows
WALK = 1.6              # worn track width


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
    """Worn dirt tracks from each house door to the nearest car road."""
    if cell != "c04_37":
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
        S = nearest_points(Point(T.x, T.y), poly)[1]
        mid = ((S.x + T.x) / 2 + r.uniform(-2.5, 2.5), (S.y + T.y) / 2 + r.uniform(-2.5, 2.5))
        strip = LineString([(S.x, S.y), mid, (T.x, T.y)]).buffer(WALK / 2, cap_style=2, quad_segs=4)
        strip = strip.difference(poly.buffer(.2)).intersection(ground_ok)
        if not strip.is_empty and strip.area >= 6:
            if not lod:
                m.drape("soil", strip, SOIL_DZ, 4)
            continue
        # no usable strip (the pavement is in the way): a worn pad at the door wall
        nx, ny = S.x - c.x, S.y - c.y
        dd = math.hypot(nx, ny) or 1
        q = (S.x + nx / dd * 1.5, S.y + ny / dd * 1.5)
        pad = Point(*q).buffer(r.uniform(1.4, 2.0), 12).difference(poly.buffer(.2)).intersection(ground_ok)
        if pad.is_empty or pad.area < 3:
            continue
        if not lod:
            m.drape("soil", pad, SOIL_DZ, 4)


def place(cell):
    """Steel bins at the street corners of the biggest house groups.
    Nothing in a lane, nothing inside a building."""
    if cell != "c04_37":
        return
    sf = _sur(cell)
    lane = _lane(cell)
    blds = unary_union([b.poly() for b in D.buildings
                        if b.poly().intersects(shapely.box(*_bxy(cell)).buffer(30))])
    shapely.prepare(blds)
    r = rng("c04_37", "bins")
    spots = []
    for b in D.buildings:
        if b["cell"] != cell or arch_of(b) != "house":
            continue
        poly = shapely.Polygon(b["ring"], b.get("holes") or [])
        c = poly.centroid
        # a bin at the yard corner nearest the road, 1.2 m off the wall
        best, bd = None, 1e18
        for ln in _road_targets(cell):
            q = nearest_points(Point(c.x, c.y), ln)[1]
            d = math.dist((c.x, c.y), (q.x, q.y))
            if d < bd:
                bd, best = d, (q.x, q.y)
        if best is None or bd > 40:
            continue
        p = poly.exterior.interpolate(shapely.line_locate_point(
            poly.exterior, nearest_points(Point(best[0], best[1]), poly.exterior)[1]))
        nx, ny = p.x - c.x, p.y - c.y
        d = math.hypot(nx, ny) or 1
        q = (p.x + nx / d * 1.2, p.y + ny / d * 1.2)
        pt = Point(*q)
        if lane.contains(pt) or blds.contains(pt):
            continue
        if not any(sf.get(k) is not None and shapely.covers(sf[k], pt)
                   for k in ("grass", "yard", "bare")):
            continue
        if any(math.dist(q, s) < 25 for s in spots):
            continue
        spots.append(q)
        yield "furniture/bin_steel", q[0], q[1], ground(*q) + .06, r.uniform(0, 360), 1.0


def _lane(cell):
    near = shapely.box(*_bxy(cell)).buffer(30)
    gs = [RO.line(rd).buffer(rd["width"] / 2 - .1, cap_style=2)
          for rd in RO.drivable() if not rd.get("tunnel") and not rd.get("bridge")
          and RO.line(rd).intersects(near)]
    return unary_union(gs) if gs else shapely.Point(1e7, 1e7)