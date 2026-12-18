"""c42_11: the forest park above the sports ground: the Tennis club "15-40" clubhouse by
its fenced clay courts, a small football cage, a shooting range in the trees, the ranger's
house at the east edge and the park path running north-south. Hand details: the mapped
street lamps along the park road (no module draws them), a paved step to the clubhouse
door, worn gravel links between the courts, the main path and the shooting range,
benches and bins where the paths meet, a few park lamps."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
import ks.roads as R

CELL = "c42_11"
HARD = ("pavement", "path_paved", "carriageway", "parking", "building", "cut", "steps",
        "cycleway", "tram_bed", "water", "pitch", "playground")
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


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    hard = _prep(_uni(sf, HARD))

    # ---- paved step from the footway end to the clubhouse door (south face)
    _path(m, hard, ((6651, 758), (6652, 764), (6653, 768)), 2.0, "paving", 0.13, "#b6b2aa")
    # small paved forecourt in front of the door
    _path(m, hard, ((6650, 768), (6656, 768)), 2.4, "paving", 0.13, "#b6b2aa")

    # ---- worn gravel links through the grass
    for pts, w in (
        # courts / clubhouse out to the main north-south park path
        (((6662, 766), (6690, 760), (6716, 758), (6742, 760)), 1.3),
        # from the club gate down to the park road and west along it
        (((6649, 742), (6640, 738), (6628, 736)), 1.3),
        # the shooting range in the south-west wood
        (((6624, 736), (6624, 700), (6624, 660), (6624, 630)), 1.2),
        # ranger's house to the path branch
        (((6778, 692), (6778, 684), (6778, 678)), 1.2),
        # corner cut where the main path bends to the house branch
        (((6744, 700), (6760, 694), (6776, 682)), 1.2),
    ):
        _path(m, hard, pts, w, "gravel", 0.09, "#d8d4cc")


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
    # ---- the four mapped street lamps along the park road, arms over the carriageway
    svcs = [LineString([p[:2] for p in rd["pts"]]) for rd in D.in_cell("roads", cell)
            if rd["kind"] == "service" and (rd.get("tags") or {}).get("surface") == "asphalt"]
    for p in D.points.get("street_lamp", []):
        if p.get("cell") != CELL:
            continue
        x, y = p["x"], p["y"]
        rot = 0.0
        if svcs:
            ln = min(svcs, key=lambda l: l.distance(Point(x, y)))
            q = ln.interpolate(ln.project(Point(x, y)))
            if math.hypot(q.x - x, q.y - y) > 0.5:
                rot = math.degrees(math.atan2(q.y - y, q.x - x))
        if free(x, y, 0.4):
            out.append(("lights/lamp_steel", x, y, _z(sf, x, y), rot, 1.0))

    # ---- benches where people rest: by the courts, on the main path, at the branch
    for bx, by, rot in ((6650, 752, 30),      # by the club gate, looking at the courts
                        (6657, 764, 120),     # by the clubhouse door
                        (6743, 706, 250),     # main path, looking into the wood
                        (6748, 758, 10),      # at the east branch
                        (6735, 652, 180)):    # south bend of the main path
        if free(bx, by, 0.7):
            out.append(("furniture/bench", bx, by, _z(sf, bx, by), rot, 1.0))
    # bins at the gate, the club and the path junction
    for bx, by in ((6648, 741), (6655, 762), (6745, 694), (6742, 757)):
        if free(bx, by, 0.7):
            out.append(("furniture/bin_steel", bx, by, _z(sf, bx, by), r.uniform(0, 360), 1.0))
    # park lamps along the main path (the park had none inside)
    for lx, ly in ((6741, 720), (6742, 680), (6738, 640)):
        if free(lx, ly, 0.6):
            out.append(("lights/lamp_park", lx, ly, ground(lx, ly) + 0.06, 0.0, 1.0))
    return out
