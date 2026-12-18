"""c19_03 — south side of Южен парк / upper Лозенец.

The 1964-66 panel row (бл. 63/64/65) with its big open yards, the 1999-2000s blocks
along Джеймс Баучер and Голо бърдо with their street-facing shops, Billa on
Сердикийски събор and the small retail of Люботрън. The shared ground modules paint
the mapped surfaces and the yard mottle; this file adds only what no module paints:
concrete landing slabs at the mapped staircase doors, worn desire-lines from the
block entrances towards the mapped pavements, and the benches, bins and bike racks
that the map data has no points for (this cell has no bench mapped at all)."""
import math

import shapely
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import nearest_points

from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- ground classes / heights (same numbers as props/furniture.py) ----------------
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06}
_STAND = ("pavement", "path_paved", "path_unpaved", "yard", "grass")   # where a prop may stand
_BUILT = ("building", "cut", "carriageway", "tram_bed", "water", "steps", "parking",
          "playground", "pitch", "flowerbed", "industrial")            # already paved / built on
_WALK = ("pavement", "path_paved", "path_unpaved")                     # desire-line targets
_SEATS = ("yard", "grass", "wood", "path_unpaved")                     # what a bench looks at

# caps for this cell: enough to serve the block entrances and the shop front, no more
CAP = {"furniture/bench": 3, "furniture/bench_iron": 3, "furniture/bin_steel": 2, "furniture/bike_rack": 2}


def _cov(g, pt):
    """prepared covers() - surfaces are reused across calls, cache the prep on the geometry"""
    p = getattr(g, "_cellprep", None)
    if p is None:
        p = shapely.prepared.prep(g)
        try:
            g._cellprep = p
        except AttributeError:
            pass
    return p.covers(pt)


def _cls_at(sf, x, y):
    """the standing surface class under a point, or None"""
    pt = Point(x, y)
    for k in _STAND:
        g = sf.get(k)
        if g is not None and _cov(g, pt):
            return k
    return None


def _face(x, y, sf, roads_here):
    """rotation (deg) a seat at (x, y) should have: towards the nearest open ground,
    else towards the nearest road"""
    best, bd = None, 1e18
    for k in _SEATS:
        g = sf.get(k)
        if g is None:
            continue
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd, best = d, (q.x, q.y)
    if best is not None and bd < 3600:
        return math.degrees(math.atan2(best[1] - y, best[0] - x))
    if roads_here is not None and not roads_here.is_empty:
        q = nearest_points(Point(x, y), roads_here)[1]
        if q[1] is not None:
            return math.degrees(math.atan2(q[1].y - y, q[1].x - x))
    return 0.0


def _edge_point(b, i, at):
    """a point on building edge i at distance `at` along it, plus the outward normal"""
    ring, edges = b["ring"], b["edges"]
    P0, P1 = ring[i], ring[(i + 1) % len(ring)]
    L = math.dist(P0, P1)
    if L < 2.5:
        return None
    at = min(max(float(at), .8), L - .8)
    ux, uy = (P1[0] - P0[0]) / L, (P1[1] - P0[1]) / L
    nx, ny = edges[i]["normal"]
    return P0[0] + ux * at, P0[1] + uy * at, nx, ny


def _anchors(b):
    """(x, y, nx, ny, door) per mapped entrance and per shop POI; a big building
    without any of those gets its main street edge as a plain anchor"""
    out = []
    for en in (b["entrances"] or []):
        i = en.get("edge")
        if i is None or i >= len(b["edges"]):
            continue
        e = _edge_point(b, i, en.get("at", 0))
        if e:
            out.append((*e, True))
    for poi in (b["pois"] or []):
        i = poi.get("edge")
        if i is None or i >= len(b["edges"]):
            continue
        e = _edge_point(b, i, poi.get("at", 0))
        if e:
            out.append((*e, False))
    if not out and (b["area"] or 0) >= 150 and b["kind"] != "ruins":
        e0 = b.main_edge()
        e = _edge_point(b, e0["i"], e0["len"] / 2)
        if e:
            out.append((*e, False))
    return out


def build(cell, m, lod):
    sf = surfaces(cell)
    cb = cell_box(cell)
    bx = cb.bounds
    step = 4 if not lod else 8
    built = shapely.union_all([g for k, g in sf.items() if k in _BUILT and g is not None]) \
        if sf else shapely.GeometryCollection()
    walks = shapely.union_all([g for k in _WALK for g in [sf.get(k)] if g is not None]) \
        if sf else shapely.GeometryCollection()
    bldgs = D.in_cell("buildings", cell)
    polys = [Polygon(b["ring"], b["holes"]) for b in bldgs]
    aprons = shapely.union_all([p.buffer(.75, join_style=2) for p in polys]) if polys else shapely.GeometryCollection()

    for b, p in zip(bldgs, polys):
        if p.area < 80:
            continue                                          # sheds, kiosks: no courtyard
        for ex, ey, nx, ny, door in _anchors(b):
            ox, oy = ex + nx * 1.5, ey + ny * 1.5
            if built.covers(Point(ox, oy)) or walks.covers(Point(ox, oy)):
                continue                                      # the wall already opens onto pavement
            if door:
                # ---- concrete landing slab, 3.4 x 2.6 m, 2.5 cm above the terrain ----
                ux, uy = -ny, nx                              # tangent along the wall
                rect = Polygon([(ex + nx * .25 - ux * 1.7, ey + ny * .25 - uy * 1.7),
                                (ex + nx * .25 + ux * 1.7, ey + ny * .25 + uy * 1.7),
                                (ex + nx * 2.85 + ux * 1.7, ey + ny * 2.85 + uy * 1.7),
                                (ex + nx * 2.85 - ux * 1.7, ey + ny * 2.85 - uy * 1.7)])
                rect = rect.intersection(cb).difference(built)
                if rect.area > 4:
                    m.drape("paving_slab", rect, .105, 2, "#d9d7d1")
            # ---- worn desire-line towards the nearest mapped walk ----
            if walks.is_empty:
                continue
            q = nearest_points(Point(ex, ey), walks)
            if q[1] is None:
                continue
            d = math.dist((ex, ey), (q[1].x, q[1].y))
            if not (5.0 < d < 55.0):
                continue
            off = 3.8 if door else 2.6                        # start clear of the slab
            sx, sy = ex + nx * off, ey + ny * off
            line = LineString([(sx, sy), (q[1].x, q[1].y)])
            band = line.buffer(1.0, cap_style=2).intersection(cb) \
                .difference(built).difference(walks).difference(aprons)
            if band.area > 8:
                m.drape("soil", band, .085, step, "#a2b8cb")  # cool tint: dusty grey-worn earth


def place(cell):
    sf = surfaces(cell)
    cb = cell_box(cell)
    bx = cb.bounds
    r = rng(cell, "cell-props")
    bldgs = D.in_cell("buildings", cell)

    # ---- anchors: every entrance, every shop POI, main edges, plus the playgrounds ----
    anchors = [(x, y) for b in bldgs for x, y, _, _, _ in _anchors(b)]
    for a in D.in_cell("areas", cell):
        if a.get("kind") == "leisure=playground":
            anchors.append(Polygon(a["ring"]).centroid.coords[0])

    # ---- points already placed by props/furniture: keep clear of them ----
    mapped = [(p["x"], p["y"]) for kind in ("bench", "waste_basket", "waste_disposal",
              "bicycle_parking", "bus_stop", "shelter", "recycling", "picnic_table")
              for p in D.points.get(kind, ()) if p.get("cell") == cell]

    rr = D.in_cell("roads", cell)
    roads_here = shapely.union_all([LineString(rd["pts"]) for rd in rr
                                    if len(rd.get("pts") or []) > 1]) if rr else None
    houses = shapely.union_all([Polygon(b["ring"], b["holes"]).buffer(-.2) for b in bldgs]) \
        if bldgs else shapely.Point(1e9, 1e9)
    shapely.prepare(houses)

    taken = list(mapped)
    used = {k: 0 for k in CAP}

    def free(x, y, gap):
        if R.in_lane(x, y, .4):
            return False
        if houses.contains(Point(x, y)):
            return False
        return all(math.dist((x, y), t) > gap for t in taken)

    def offer(name, x, y, gap):
        """a prop tuple at (x, y) if it passes every filter, else False"""
        if used.get(name, 0) >= CAP.get(name, 0):
            return False
        c = _cls_at(sf, x, y)
        if c is None or not free(x, y, gap):
            return False
        z = float(ground(x, y)) + _DZ[c]
        rot = _face(x, y, sf, roads_here) + r.uniform(-6, 6)
        taken.append((x, y))
        used[name] += 1
        return (name, round(x, 2), round(y, 2), round(z, 2), round(rot, 1), round(r.uniform(.92, 1.08), 3))

    # ---- candidate standing spots around every anchor, scanned once ----
    order = list(anchors)
    r.shuffle(order)
    cands = {}
    for ai, (ax, ay) in enumerate(order):
        x0, y0 = max(ax - 30, bx[0]), max(ay - 30, bx[1])
        x1, y1 = min(ax + 30, bx[2]), min(ay + 30, bx[3])
        lst = []
        yy = y0
        while yy <= y1:
            xx = x0
            while xx <= x1:
                c = _cls_at(sf, xx, yy)
                if c is not None:
                    d = math.dist((xx, yy), (ax, ay))
                    if 4.0 <= d <= 26.0:
                        lst.append((d + r.uniform(0, 3.0), xx, yy))
                xx += 2.0
            yy += 2.0
        lst.sort()
        cands[ai] = [t[1:] for t in lst[:10]]

    out = []
    for kind in ("seat", "bin", "rack"):
        for ai, (ax, ay) in enumerate(order):
            for xx, yy in cands[ai]:
                if kind == "seat":
                    got = offer("furniture/bench" if r.random() < .6 else "furniture/bench_iron", xx, yy, gap=16.0)
                    if got:
                        out.append(got)
                    break
                if kind == "bin":
                    got = offer("furniture/bin_steel", xx, yy, gap=10.0)
                    if got:
                        out.append(got)
                    break
                # bike rack: perpendicular to the nearest road
                if used.get("furniture/bike_rack", 0) >= CAP["furniture/bike_rack"]:
                    break
                if roads_here is None or roads_here.is_empty or R.in_lane(xx, yy, .4) or houses.contains(Point(xx, yy)):
                    continue
                if any(math.dist((xx, yy), t) < 9.0 for t in taken):
                    continue
                q = nearest_points(Point(xx, yy), roads_here)[1]
                if q is None:
                    continue
                rot = math.degrees(math.atan2(yy - q.y, xx - q.x)) + 90
                c = _cls_at(sf, xx, yy)
                if c is None:
                    continue
                z = float(ground(xx, yy)) + _DZ[c]
                out.append(("furniture/bike_rack", round(xx, 2), round(yy, 2), round(z, 2), round(rot, 1), 1.0))
                taken.append((xx, yy))
                used["furniture/bike_rack"] += 1
                break
    for o in out:
        yield o