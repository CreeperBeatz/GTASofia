"""c24_02 - Lozenets south edge: bul. Nikola Y. Vaptsarov, Atanas Dukov, Lyubotran.

Two hospital blocks ("MBA Tokuda" bus stops) behind a big parking, a playground
in the west, the service road to the south. The map data carries the gates
(ground.barriers draws them open) but none of the ground story, so this file
adds the desire lines and a little furniture:

  * worn dirt paths: from each bus stop to the nearest hospital block, and a
    diagonal across the parking from the entrance to the south bus stop,
  * two benches and a bike rack on the pavement by the bus stops, a bin by the
    east bus stop.

The parking gate itself stays where ground.barriers puts it; tall things may
not stand in the drive (lane buffer), so there is no booth here.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box

# ---- sizes (metres) -----------------------------------------------------------
WORN_HW = 1.2           # half width of a worn path (hospital = heavy foot traffic)
WORN_MAX = 130.0        # longer than this is not a desire line
WORN_DZ = ((("grass", "yard", "wood", "playground", "flowerbed", "pitch", "bare"), 0.09),
           (("path_unpaved",), 0.05),
           (("parking", "industrial"), 0.03))
WORN_COL = "#d6ccb9"    # dry dirt on grey textures

# ---- helpers (copied per cell file; gen/cells must stand alone) ---------------
def _unit(dx, dy):
    n = math.hypot(dx, dy) or 1.0
    return dx / n, dy / n


def _parts(g):
    if g is None or g.is_empty:
        return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _union(*gs):
    gs = [g for g in gs if g is not None and not g.is_empty]
    return shapely.union_all(gs) if gs else shapely.GeometryCollection()


def _clip(g, box):
    try:
        r = g.intersection(box)
    except Exception:
        return shapely.GeometryCollection()
    return r if not r.is_empty else shapely.GeometryCollection()


def _lanes(cell, box):
    """Traffic lane buffer exactly like ks.cli.check_details uses it."""
    from ks import roads as R
    near = box.buffer(30)
    ls = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in R.drivable()
          if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    return shapely.union_all(ls) if ls else shapely.Point(1e7, 1e7)


def _cls_dz(x, y, S):
    """Height of the surface a point stands on (same table as gen/props/furniture)."""
    for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                  ("path_unpaved", .02), ("grass", .06), ("yard", .06), ("wood", .06),
                  ("playground", .06), ("flowerbed", .06), ("pitch", .06)):
        g = S.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return dz
    return .0


def _spot(x, y, S, lane, kinds, radii=(0.0, 1.0, 1.6, 2.2, 3.0, 4.0, 5.5)):
    """First point near (x, y) that stands on one of the surface kinds and out of
    the traffic lane. Deterministic spiral."""
    for d in radii:
        cands = [Point(x, y)] if d == 0 else \
            [Point(x + d * math.cos(math.radians(a)), y + d * math.sin(math.radians(a)))
             for a in range(0, 360, 45)]
        for p in cands:
            if lane.contains(p):
                continue
            for k in kinds:
                g = S.get(k)
                if g is not None and not g.is_empty and g.contains(p):
                    return p.x, p.y, k
    return None


def _face_road(x, y):
    """Rotation (deg) looking at the nearest decent road - where a person at a
    bus stop or crossing would look."""
    from ks import roads as R
    best = None
    for r in R.drivable_near(x, y, 30):
        if (r.get("width") or 0) < 7:
            continue
        l = R.line(r)
        q = l.interpolate(l.project(Point(x, y)))
        d = math.hypot(q.x - x, q.y - y)
        if best is None or d < best[0]:
            best = (d, q)
    if best is None:
        return 0.0
    return math.degrees(math.atan2(best[1].y - y, best[1].x - x))


# ---- frame ----------------------------------------------------------------------
def build(cell, m, lod):
    if lod > 0:
        return                                      # near view only
    S = surfaces(cell)
    box = cell_box(cell)
    blocked = _union(S.get("pavement"), S.get("path_paved"), S.get("cycleway"),
                     S.get("steps"), S.get("carriageway"), S.get("tram_bed"),
                     S.get("water"), S.get("building"))
    bases = []
    for keys, dz in WORN_DZ:
        g = _clip(_union(*[S.get(k) for k in keys]).difference(blocked), box)
        if not g.is_empty and g.area > 0.5:
            bases.append((g, dz))

    # desire lines: bus stops -> nearest hospital block, entrance -> south stop
    pts = [p for p in D.points.get("bus_stop", []) if p.get("cell") == cell]
    pts += [p for p in D.points.get("parking_entrance", []) if p.get("cell") == cell][:1]
    polys = [(b["id"], b.poly()) for b in D.in_cell("buildings", cell)]
    segs = []
    for p in pts:
        a = Point(p["x"], p["y"])
        bid, poly = min(polys, key=lambda t: a.distance(t[1]))
        q = nearest_points(poly, a)[1]
        if a.distance(q) <= WORN_MAX:
            segs.append(LineString([(a.x, a.y), (q.x, q.y)]))
    strips = [[] for _ in bases]
    for s in segs:
        strip = s.buffer(WORN_HW, cap_style=2)
        for k, (base, dz) in enumerate(bases):
            g = strip.intersection(base)
            if not g.is_empty and g.area > 0.5:
                strips[k].append(g)
    for k, (base, dz) in enumerate(bases):
        if strips[k]:
            m.drape("soil", shapely.union_all(strips[k]), dz, 2, WORN_COL)


def place(cell):
    S = surfaces(cell)
    box = cell_box(cell)
    lanes = _lanes(cell, box)
    r = rng(cell, "place")

    # bench + bin by the east bus stop (3160.8, -1081.3), facing the boulevard
    s = _spot(3160.8, -1081.3, S, lanes, ("pavement", "path_paved", "grass"))
    if s:
        x, y, k = s
        rot = _face_road(x, y)
        yield "furniture/bench", x, y, ground(x, y) + _cls_dz(x, y, S), rot, 1.0
        ux, uy = math.cos(math.radians(rot + 90)), math.sin(math.radians(rot + 90))
        s2 = _spot(x + ux * 1.6, y + uy * 1.6, S, lanes, ("pavement", "path_paved"))
        if s2:
            yield "furniture/bin_steel", s2[0], s2[1], ground(s2[0], s2[1]) + _cls_dz(s2[0], s2[1], S), r.uniform(0, 360), 1.0

    # bench by the south bus stop (3127.7, -1132.8) - the stop itself sits in the
    # bus bay, so the bench goes to the pavement beside it
    s = _spot(3127.7, -1134.5, S, lanes, ("pavement", "path_paved", "grass"))
    if s:
        yield "furniture/bench", s[0], s[1], ground(s[0], s[1]) + _cls_dz(s[0], s[1], S), _face_road(s[0], s[1]), 1.0

    # bike rack at the north crossing (3104.7, -1099.8); the crossing itself is in
    # the lane buffer, so it stands on the pavement corner beside it
    s = _spot(3110.0, -1106.0, S, lanes, ("pavement", "path_paved"), radii=(0.0, 1.2, 2.0, 3.0))
    if s:
        yield "furniture/bike_rack", s[0], s[1], ground(s[0], s[1]) + _cls_dz(s[0], s[1], S), _face_road(s[0], s[1]), 1.0