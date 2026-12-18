"""c43_11: the 1980 EPKS estate along Slartitska (blocks 19, 20, 21, 22, 46, 46A) with big
grass courts between the slabs, three playgrounds and a strip of shops on Kamchiya.
Hand details: worn footpaths from every mapped staircase door to the nearest pavement or
road edge, unofficial dirt shortcuts across the lawns, benches and bins by the playgrounds
and where the staircases meet the path, a lamp at the north car park."""
import math
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
import ks.roads as R

CELL = "c43_11"
HARD = ("pavement", "path_paved", "carriageway", "parking", "building", "cut", "steps",
        "cycleway", "tram_bed", "water", "pitch", "playground")
WALK = ("pavement", "path_paved")
DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
      "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
      "pitch": 0.06, "parking": 0.0, "carriageway": 0.0, "yard": 0.06}


def _uni(sf, keys):
    g = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(g) if g else shapely.Polygon()


def _prep(g):
    if g is not None and not g.is_empty:
        shapely.prepare(g)
    return g


def _cls(sf, x, y):
    for k in ("pavement", "path_paved", "path_unpaved", "playground", "pitch", "parking",
              "carriageway", "wood", "grass", "yard", "building", "water"):
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.contains(g, Point(x, y)):
            return k
    return "yard"


def _z(sf, x, y):
    return ground(x, y) + DZ.get(_cls(sf, x, y), 0.06)


def _path(m, hard, pts, w, mat, dz, color=None, step=2.0):
    """A worn or paved strip following pts, cut away from everything already hard."""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    if hard is not None and not hard.is_empty:
        g = g.difference(hard)
    if g.is_empty or g.area < 0.5:
        return
    m.drape(mat, g, dz, step, color)


def _doors(cell):
    """(id, door point, outward normal) of every mapped staircase door inside the cell."""
    box = cell_box(cell)
    out = []
    for b in D.buildings:
        if b["cell"] != cell:
            continue
        E = {e["i"]: e for e in b.get("edges") or []}
        ring = b["ring"]
        for e in b.get("entrances") or []:
            i = e["edge"]
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q) or 1.0
            t = min(1.0, max(0.0, e.get("at", L / 2) / L))
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            if not box.contains(Point(x, y)):
                continue
            n = E.get(i, {}).get("normal") or [0, -1]
            out.append((b["id"], (x, y), (n[0], n[1])))
    return out


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    hard = _prep(_uni(sf, HARD))
    walk = _uni(sf, WALK)
    blds = sf.get("building")
    shapely.prepare(walk) if not walk.is_empty else None
    r = rng(CELL, "paths")

    # ---- footpaths from every staircase door to the nearest pavement (or road edge)
    road_edges = []
    for rd in D.in_cell("roads", cell):
        if rd["kind"] in ("carriageway", "residential", "service", "tertiary", "primary", "footway", "path"):
            road_edges.append(LineString([p[:2] for p in rd["pts"]]))
    road_union = _prep(shapely.union_all(road_edges)) if road_edges else None

    for bid, (x, y), (nx, ny) in _doors(cell):
        p = Point(x, y)
        best, bp = 1e9, None
        if not walk.is_empty:
            q = nearest_points(walk, p)[1]
            best, bp = p.distance(q), q
        if best > 45 or bp is None:
            continue
        # a straight line through another building is not a path people walk
        line = LineString([(x, y), (bp.x, bp.y)])
        if blds is not None and not blds.is_empty and line.intersects(blds.buffer(-0.3)):
            continue
        _path(m, hard, [(x, y), (bp.x, bp.y)], 1.5, "gravel", 0.09, "#dcd8d0")

    # ---- worn shortcuts across the lawns (where the mapped path ends short)
    for pts, w in (
        (((6913, 612), (6930, 613), (6950, 615)), 1.4),          # south playground -> paved path
        (((6958, 742), (6966, 758), (6974, 778)), 1.4),          # east playground -> north pavement
        (((6811, 768), (6811, 776), (6811, 782)), 1.6),          # west playground -> its path
        (((6878, 692), (6884, 700), (6890, 712)), 1.3),          # bl.20 north doors -> lane crossing
        (((6939, 786), (6950, 790), (6960, 792)), 1.3),          # bl.21 north door -> pavement
        (((6830, 660), (6842, 664), (6856, 668)), 1.3),          # between 46A and 19, to the pavement
    ):
        _path(m, hard, pts, w, "gravel", 0.09, "#d8d4cc")

    # ---- a paved apron where the four staircases of bl.20 meet the lane
    _path(m, hard, ((6877, 700), (6877, 764)), 2.2, "paving", 0.13, "#b6b2aa")
    _path(m, hard, ((6877, 731), (6884, 731)), 2.2, "paving", 0.13, "#b6b2aa")


def place(cell):
    sf = surfaces(cell)
    r = rng(CELL, "props")
    box = cell_box(cell)
    bld = sf.get("building")
    _prep(bld)
    road = _uni(sf, ("carriageway", "parking", "tram_bed"))
    _prep(road)

    def free(x, y, gap=0.5):
        if not box.contains(Point(x, y)):
            return False
        if bld is not None and not bld.is_empty and bld.contains(Point(x, y)):
            return False
        if not road.is_empty and road.contains(Point(x, y)):
            return False
        return not R.in_lane(x, y, gap)

    out = []
    # ---- benches and bins around the three playgrounds, facing the equipment
    plays = [(6913, 606), (6958, 736), (6811, 763)]
    for (px, py) in plays:
        for ang in (200, 340):
            bx = px + math.cos(math.radians(ang)) * 9
            by = py + math.sin(math.radians(ang)) * 9
            if free(bx, by):
                rot = math.degrees(math.atan2(py - by, px - bx))
                out.append(("furniture/bench", bx, by, _z(sf, bx, by), rot, 1.0))
        bx, by = px + 6.5, py - 6.0
        if free(bx, by):
            out.append(("furniture/bin_steel", bx, by, _z(sf, bx, by), r.uniform(0, 360), 1.0))

    # ---- two benches by the bl.20 staircases where people meet neighbours
    nbench = 0
    for bid, (x, y), (nx, ny) in _doors(cell):
        if bid != "w166205083" or nbench >= 2:
            continue
        bx, by = x + nx * 2.6 + ny * 3.0, y + ny * 2.6 - nx * 3.0
        if free(bx, by, 0.8):
            out.append(("furniture/bench", bx, by, _z(sf, bx, by),
                        math.degrees(math.atan2(-ny, -nx)) + 90, 1.0))
            nbench += 1
    # two bins where the bl.20 doors gather
    for bx, by in ((6881, 706), (6881, 752)):
        if free(bx, by, 0.8):
            out.append(("furniture/bin_steel", bx, by, _z(sf, bx, by), r.uniform(0, 360), 1.0))
    # bin by bl.19 middle door and by the Kamchiya shop
    for bx, by in ((6919, 646), (6945, 663)):
        if free(bx, by, 0.8):
            out.append(("furniture/bin_steel", bx, by, _z(sf, bx, by), r.uniform(0, 360), 1.0))

    # ---- one park lamp at the north car park head
    for lx, ly in ((6809, 786), (6820, 787)):
        if free(lx, ly, 0.6):
            out.append(("lights/lamp_park", lx, ly, ground(lx, ly) + 0.06, 0.0, 1.0))
    return out
