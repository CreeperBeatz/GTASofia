"""c43_10: south end of the old Stara Slartitska village (1936-1956 houses by the cobbled
lane), the new Temenuga flats and shop kiosks along the southern street, two surface car
parks, the bl.47B tower and Tsiklama 8. Hand details: gravel aprons from house doors,
kiosk fronts and garage rows to the nearest pavement, a worn lane through the village
yards, benches and bins by the shop pavement, the little playground and the car parks."""
import math
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
import ks.roads as R

CELL = "c43_10"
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
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    if hard is not None and not hard.is_empty:
        g = g.difference(hard)
    if g.is_empty or g.area < 0.5:
        return
    m.drape(mat, g, dz, step, color)


def _road_front(b):
    """Midpoint of the edge of b that faces a road (smallest road_dist), and its normal."""
    best, bm, bn = 1e9, None, None
    for e in b.get("edges") or []:
        if not e.get("road"):
            continue
        i = e["i"]
        ring = b["ring"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        d = e.get("road_dist") or 0
        if d < best:
            best, bm, bn = d, (mx, my), tuple(e.get("normal") or (0, -1))
    return bm, bn


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    hard = _prep(_uni(sf, HARD))
    walk = _prep(_uni(sf, WALK))
    blds = sf.get("building")
    by_id = {b["id"]: b for b in D.buildings if b["cell"] == cell}
    r = rng(CELL, "paths")

    # ---- gravel aprons: house doors, kiosk fronts, garage and restaurant to the pavement
    apron_ids = ["w412848350", "w1184595939", "w412848353", "w251621438",   # village houses
                 "w251623388", "w251623393", "w251623386", "w251623384", "w251623381",  # kiosks
                 "w251621432", "w166204458", "m2695720496",                 # garage, restaurant, hut
                 "w166205615", "w287669526"]                                # the two towers
    for bid in apron_ids:
        b = by_id.get(bid)
        if b is None:
            continue
        fm, fn = _road_front(b)
        if fm is None:
            continue
        p = Point(fm)
        if walk.is_empty:
            continue
        q = nearest_points(walk, p)[1]
        d = p.distance(q)
        if d > 30 or d < 0.5:
            continue
        _path(m, hard, [fm, (q.x, q.y)], 1.4, "gravel", 0.09, "#dcd8d0")

    # ---- worn lane through the village yards, parallel to Stara Slartitska
    for pts, w in (
        (((6961, 556), (6948, 560), (6934, 566), (6926, 572)), 1.3),
        (((6926, 572), (6920, 578), (6912, 583)), 1.3),
        (((6946, 562), (6952, 572), (6958, 582)), 1.2),      # yards down to the lane end
        (((6848, 514), (6852, 522), (6856, 530)), 1.2),      # 1956 house to its stop
    ):
        _path(m, hard, pts, w, "gravel", 0.09, "#d8d4cc")

    # ---- continuous worn strip in front of the kiosk row (west side of the south street)
    _path(m, hard, ((6852, 416), (6852, 436), (6853, 452)), 1.8, "gravel", 0.09, "#d8d4cc")

    # ---- car parks: gravel drives from the roadside to the head of each lot + a bin
    for pts in (
        ((6923, 449), (6923, 456), (6922, 462)),
        ((6827, 438), (6827, 446), (6828, 452)),
    ):
        _path(m, hard, pts, 3.0, "gravel", 0.06, "#e0dcd2")

    # ---- paved apron on the shop pavement by the market row (east side)
    _path(m, hard, ((6975, 430), (6982, 436), (6989, 442)), 2.0, "paving", 0.13, "#b6b2aa")


def place(cell):
    sf = surfaces(cell)
    r = rng(CELL, "props")
    box = cell_box(cell)
    bld = _prep(sf.get("building"))
    road = _prep(_uni(sf, ("carriageway", "parking", "tram_bed")))

    def free(x, y, gap=0.5):
        if not box.contains(Point(x, y)):
            return False
        if bld is not None and not bld.is_empty and bld.contains(Point(x, y)):
            return False
        if not road.is_empty and road.contains(Point(x, y)):
            return False
        return not R.in_lane(x, y, gap)

    out = []
    # benches and bins on the shop pavement (east row)
    for bx, by, rot in ((6977, 431, 200), (6984, 441, 200), (6990, 430, 260)):
        if free(bx, by, 0.7):
            out.append(("furniture/bench", bx, by, _z(sf, bx, by), rot, 1.0))
    for bx, by in ((6979, 436), (6988, 447)):
        if free(bx, by, 0.7):
            out.append(("furniture/bin_steel", bx, by, _z(sf, bx, by), r.uniform(0, 360), 1.0))
    # bin and bench by the kiosk strip
    for nm, bx, by, rot in (("furniture/bin_steel", 6854, 430, 0), ("furniture/bench", 6855, 442, 180)):
        if free(bx, by, 0.7):
            out.append((nm, bx, by, _z(sf, bx, by), rot, 1.0))
    # benches and a bin between the two tower blocks
    for nm, bx, by, rot in (("furniture/bench", 6858, 486, 90), ("furniture/bench", 6864, 492, 270),
                            ("furniture/bin_steel", 6861, 489, 0)):
        if free(bx, by, 0.7):
            out.append((nm, bx, by, _z(sf, bx, by), rot, 1.0))
    # the little playground at the north end: one bench facing it, one bin
    for nm, bx, by, rot in (("furniture/bench", 6914, 594, 90), ("furniture/bin_steel", 6918, 596, 0)):
        if free(bx, by, 0.7):
            out.append((nm, bx, by, _z(sf, bx, by), rot, 1.0))
    # park lamp at each car park head
    for lx, ly in ((6922, 461), (6828, 451)):
        if free(lx, ly, 0.6):
            out.append(("lights/lamp_park", lx, ly, ground(lx, ly) + 0.06, 0.0, 1.0))
    return out
