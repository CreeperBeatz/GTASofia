"""c00_26 - the courtyards of Lyulin 7: blocks 740-744, 702 (slip-form towers) and 734 (panel).

What lives here (from the street, not from the map):
  - worn paths from each block's door side to the service road the blocks face; the
    grass between is walked flat along them
  - benches for the tower entrances, a litter bin or two, all on the paved side
  - the courtyard stays mostly open grass with the auto-placed trees and lamps

Sizes are metres. Nothing here is allowed in a traffic lane or inside a building.
"""
import math
import shapely
import shapely.ops
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box

PATH_W = 2.4            # worn path width people actually make
PATH_DZ = 0.02          # unpaved path sits just above the terrain
SKIP = {"water", "building", "cut", "carriageway", "tram_bed"}   # never drape a path on these

TOWERS = {              # block -> (centre approx, path length cap)
    "w26650018": 30.0,  # бл. 702, long slab on Ганчо Георгиев
    "w26666120": 26.0,  # бл. 742
    "w26665947": 24.0,  # бл. 741
    "w26666457": 26.0,  # бл. 740
    "w317588472": 24.0, # бл. 743
    "w26650233": 24.0,  # бл. 744
    "w317588503": 30.0, # бл. 734, panel block
}


def _roads(cell):
    """drivable / service lines the blocks face"""
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in ("service", "residential", "footway") and len(r["pts"]) > 1:
            out.append((LineString(r["pts"]), r.get("width", 4.0), r["kind"]))
    return out


def _free(sf, poly):
    """cut surfaces a path must not sit on"""
    for k in SKIP:
        g = sf.get(k)
        if g is not None and not g.is_empty:
            poly = poly.difference(g)
    return poly


def build(cell, m, lod):
    """lod 0: worn paths + kerb chips. lod 1: nothing."""
    if lod > 0:
        return
    box = cell_box(cell)
    sf = surfaces(cell)
    roads = _roads(cell)
    for bid, cap in TOWERS.items():
        b = D.by_id.get(bid)
        if b is None:
            continue
        poly = Polygon(b.ring)
        r = rng(bid, "path")
        # nearest road and the two ends of the walk
        best = None
        for ln, w, kind in roads:
            q = shapely.ops.nearest_points(poly, ln)[1]
            d = poly.distance(ln)
            if best is None or d < best[0]:
                best = (d, q, ln, w, kind)
        if best is None:
            continue
        d, q, ln, w, kind = best
        if d > cap:
            continue
        p0 = shapely.ops.nearest_points(Point(q), poly)[1]          # at the facade
        p1 = Point(q)
        if kind == "footway":
            p1 = ln.interpolate(shapely.line_locate_point(ln, p1))
        else:
            p1 = ln.interpolate(shapely.line_locate_point(ln, p1) + w / 2 - 0.4)   # stop at the kerb
        line = LineString([p0, p1])
        g = line.buffer(PATH_W / 2, cap_style=2)
        g = _free(sf, g).intersection(box)
        if g.is_empty or (hasattr(g, "area") and g.area < 3):
            continue
        m.drape("gravel", g, PATH_DZ, 2.0)
        # a concrete slab landing right at the door
        if r.random() < 0.8:
            land = Point(p0).buffer(1.6).difference(sf.get("building") or Point(0, 0))
            land = _free(sf, land).intersection(box)
            if not land.is_empty and hasattr(land, "area") and land.area > 2:
                m.drape("paving_slab", land, 0.13, 2.0)


def place(cell):
    """benches and a bin at the tower doors, on the grass beside the paths"""
    box = cell_box(cell)
    sf = surfaces(cell)
    roads = _roads(cell)
    for bid in TOWERS:
        b = D.by_id.get(bid)
        if b is None:
            continue
        poly = Polygon(b.ring)
        r = rng(bid, "court")
        best = None
        for ln, w, kind in roads:
            q = shapely.ops.nearest_points(poly, ln)[1]
            if best is None or poly.distance(ln) < best[0]:
                best = (poly.distance(ln), q, ln)
        if best is None or best[0] > 40:
            continue
        d, q, ln = best
        # stand the bench 2 m off the path, looking at it
        p0 = shapely.ops.nearest_points(Point(q), poly)[1]
        mid = LineString([p0, Point(q)]).interpolate(0.55)
        ang = math.degrees(math.atan2(q.y - p0.y, q.x - p0.x)) + 90
        side = 1 if r.random() < 0.5 else -1
        bx = mid.x + side * math.cos(math.radians(ang)) * 2.2
        by = mid.y + side * math.sin(math.radians(ang)) * 2.2
        if not box.contains(Point(bx, by)):
            continue
        cls = None
        for k in ("building", "cut", "carriageway", "tram_bed", "water"):
            g = sf.get(k)
            if g is not None and shapely.covers(g, Point(bx, by)):
                cls = k
        if cls is not None:
            continue
        z = float(ground(bx, by)) + (0.13 if shapely.covers(sf.get("path_paved") or Point(0, 0), Point(bx, by)) else 0.06)
        yield "furniture/bench", bx, by, z, ang + 180 + r.uniform(-6, 6), 1.0
        if r.random() < 0.4:      # a litter bin next to some entrances
            xx, yy = bx + 1.4 * math.cos(math.radians(ang)), by + 1.4 * math.sin(math.radians(ang))
            if box.contains(Point(xx, yy)):
                yield "furniture/bin_steel", xx, yy, float(ground(xx, yy)) + 0.06, r.uniform(0, 360), 1.0