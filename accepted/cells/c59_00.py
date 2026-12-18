"""c59_00: the rail fringe by bul. Искърско шосе - station forecourt, the kiosk row,
the park north of the road. Worn paths people actually take, benches, bins, a postbox.
Geometry only on ground that is not already paved or driven on."""
import math
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- shared helpers (copied into every cell file on purpose) ----
_OFF = ("building", "cut", "carriageway", "tram_bed", "pavement", "path_paved",
        "path_unpaved", "cycleway", "steps", "parking", "water", "pitch",
        "playground", "flowerbed")
_DZ = (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
       ("path_unpaved", .02), ("grass", .06), ("wood", .06), ("yard", .06),
       ("industrial", .05), ("bare", .04), ("parking", .0), ("playground", .06),
       ("flowerbed", .06), ("pitch", .06))


def _blocked(sf):
    parts = [sf[k] for k in _OFF if k in sf]
    return unary_union(parts) if parts else None


def _lay(m, g, cb, mat, dz, step, color=None):
    """Lay a surface on the ground, clipped to the cell and off roads and buildings."""
    if g is None or g.is_empty:
        return
    g = g.intersection(cb)
    if g.is_empty or g.area < .5:
        return
    m.drape(mat, g, dz, step, color)


def _path(m, sf, cb, pts, wd, dz, step, color=None):
    g = LineString(pts).buffer(wd)
    if _blocked(sf) is not None:
        g = g.difference(_blocked(sf))
    _lay(m, g, cb, "soil", dz, step, color)


def _apron(m, sf, cb, bid, wd, mat, dz, step, color=None):
    b = D.by_id[bid]
    g = Polygon(b.ring).buffer(wd, join_style=2)
    if _blocked(sf) is not None:
        g = g.difference(_blocked(sf))
    _lay(m, g, cb, mat, dz, step, color)


def _z(x, y, sf):
    p = Point(x, y)
    for cls, dz in _DZ:
        g = sf.get(cls)
        if g is not None and g.contains(p):
            return ground(x, y) + dz
    return ground(x, y) + .06


def _spot(x, y):
    """Nudge a prop out of a traffic lane."""
    if R.in_lane(x, y):
        x, y = R.push_out(x, y, .6)
    return x, y


# ---- the cell ----
def build(cell, m, lod):
    sf = surfaces(cell)
    cb = cell_box(cell)
    step = 3 if lod == 0 else 8
    r = rng(cell, "paths")

    # worn paths: crossing -> kiosk row -> post office, bus stop -> park, shops -> station
    _path(m, sf, cb, [(10090, -1498), (10086, -1490), (10080, -1482), (10077, -1477)], 1.1, .09, step)
    _path(m, sf, cb, [(10077, -1477), (10070, -1475), (10064, -1474)], 1.0, .09, step)
    _path(m, sf, cb, [(10077, -1477), (10079, -1471), (10080, -1467)], .9, .09, step)
    _path(m, sf, cb, [(10104, -1498), (10108, -1492), (10114, -1486)], 1.1, .09, step)
    _path(m, sf, cb, [(10114, -1486), (10122, -1480), (10130, -1474)], 1.0, .09, step)
    # long walk east along the park edge to the station forecourt
    _path(m, sf, cb, [(10086, -1470), (10100, -1464), (10120, -1458), (10140, -1452),
                      (10160, -1448), (10172, -1446)], 1.2, .09, step)
    _path(m, sf, cb, [(10172, -1446), (10180, -1450), (10190, -1452), (10200, -1452)], 1.2, .09, step)
    # restaurant and the transport shed back to the forecourt
    _path(m, sf, cb, [(10144, -1424), (10150, -1430), (10160, -1436), (10172, -1446)], 1.0, .09, step)

    # station forecourt: worn concrete slab along the south face
    _apron(m, sf, cb, "w96096954", 5.5, "paving", .10, step)
    # the kiosk row and the post office get a small paved front
    for bid in ("w744252194", "w744252195", "w744252196", "m3004918573", "w167326360", "w385182994"):
        _apron(m, sf, cb, bid, 3.2, "paving", .10, step)
    # gravel yards where lorries stand: the industrial shed and the transport hut
    _apron(m, sf, cb, "w167326524", 4.0, "gravel", .07, step)
    _apron(m, sf, cb, "w408720294", 3.0, "gravel", .07, step)
    _apron(m, sf, cb, "w408720290", 2.5, "gravel", .07, step)


def place(cell):
    sf = surfaces(cell)
    cb = cell_box(cell)
    bld = sf.get("building")
    for name, x, y, rot in (
            # park: benches under the chestnuts, bin at the entrance
            ("furniture/bench", 10116, -1479, 90),
            ("furniture/bench", 10132, -1466, 200),
            ("furniture/bin_steel", 10126, -1476, 0),
            # station forecourt
            ("furniture/bench", 10176, -1452, 270),
            ("furniture/bench", 10188, -1449, 270),
            ("furniture/bin_steel", 10173, -1449, 0),
            ("furniture/info_board", 10169, -1447, 270),
            # bus stop and crossing
            ("furniture/bin_steel", 10106, -1496, 0),
            ("furniture/bin_steel", 10092, -1496, 0),
            # kiosk row, post office
            ("furniture/bin_steel", 10074, -1481, 0),
            ("furniture/postbox", 10080, -1478, 90),
            ("furniture/bike_rack", 10068, -1483, 0),
            # working yards
            ("furniture/container", 10004, -1409, 0),
            ("furniture/container_green", 10148, -1419, 20),
            ("furniture/trashbag", 10006, -1408, 0),
    ):
        x, y = _spot(x, y)
        if not cb.contains(Point(x, y)):
            continue
        if bld is not None and bld.contains(Point(x, y)):
            continue
        yield name, x, y, _z(x, y, sf), rot, 1.0