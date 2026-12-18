"""c59_01: the north end of the warehouse strip - a paved footway along the south,
then bare industrial ground with a few sheds, the 5-flats-and-shops corner by
кап. Симеон Петров and the book market. build() continues the worn footpaths off
the paved strip towards the doors and lays gravel work aprons; place() adds the
benches, bins and racks where people actually stop."""
import math
from shapely.geometry import LineString, Point, box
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
    g = D.by_id[bid].poly().buffer(wd, join_style=2)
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
GRAVEL_TINTS = ("#dedad2", "#c8c4bc", "#b4b0a8", "#d2cec6")
SOIL_TINTS = ("#b9a887", "#ae9d7b", "#c2b190")


def _patched(m, g, cb, dz, step, r, tints):
    """Lay an area in ~18 m patches, each with its own tint, so hardstand is not one flat sheet."""
    x0, y0, x1, y1 = g.bounds
    cx = math.floor(x0 / 18)
    while cx * 18 < x1:
        cy = math.floor(y0 / 18)
        while cy * 18 < y1:
            q = g.intersection(box(cx * 18, cy * 18, cx * 18 + 18, cy * 18 + 18))
            if not q.is_empty and q.area > 1:
                _lay(m, q, cb, "gravel" if tints is GRAVEL_TINTS else "soil", dz, step,
                     r.choice(tints))
            cy += 1
        cx += 1


def build(cell, m, lod):
    sf = surfaces(cell)
    cb = cell_box(cell)
    step = 3 if lod == 0 else 8
    blk = _blocked(sf)
    r = rng(cell, "hardstand")

    def clean(g):
        if blk is not None:
            g = g.difference(blk)
        return g

    # gravel work aprons around the sheds and warehouses, in tinted patches
    for bid, wd in (("w408720282", 6.0), ("w167326494", 6.0),
                    ("w408746056", 4.0), ("w408746058", 4.0),
                    ("w408746704", 3.5), ("w408746705", 3.5)):
        _patched(m, clean(D.by_id[bid].poly().buffer(wd, join_style=2)), cb, .07, step, r, GRAVEL_TINTS)
    # paved front for the book market corner
    _lay(m, clean(D.by_id["w408732810"].poly().buffer(4.0, join_style=2)), cb, "paving", .10, step)

    # worn footpaths continuing the paved strip towards the doors
    _path(m, sf, cb, [(10082, -1356), (10072, -1360), (10062, -1364), (10056, -1366)], 1.2, .09, step, r.choice(SOIL_TINTS))
    _path(m, sf, cb, [(10100, -1356), (10108, -1348), (10116, -1342), (10126, -1338)], 1.2, .09, step, r.choice(SOIL_TINTS))
    _path(m, sf, cb, [(10150, -1356), (10158, -1346), (10164, -1338), (10168, -1332)], 1.2, .09, step, r.choice(SOIL_TINTS))
    _path(m, sf, cb, [(10180, -1356), (10188, -1344), (10194, -1334), (10196, -1326)], 1.2, .09, step, r.choice(SOIL_TINTS))
    # one long walk north from the strip past the warehouse to the sheds
    _path(m, sf, cb, [(10090, -1356), (10092, -1340), (10094, -1320), (10096, -1300), (10096, -1288)], 1.4, .09, step, r.choice(SOIL_TINTS))
    _path(m, sf, cb, [(10096, -1288), (10086, -1282), (10074, -1278), (10066, -1276)], 1.2, .09, step, r.choice(SOIL_TINTS))
    # and along the north edge between the sheds
    _path(m, sf, cb, [(10020, -1256), (10036, -1262), (10050, -1270), (10060, -1275)], 1.2, .09, step, r.choice(SOIL_TINTS))


def place(cell):
    sf = surfaces(cell)
    cb = cell_box(cell)
    bld = sf.get("building")
    for name, x, y, rot in (
            # the commercial corner by кап. Симеон Петров: benches, bin, racks
            ("furniture/bench", 10163, -1330, 200),
            ("furniture/bench", 10169, -1326, 250),
            ("furniture/bin_steel", 10166, -1329, 0),
            ("furniture/bike_rack", 10190, -1336, 0),
            ("furniture/info_board", 10195, -1334, 270),
            # benches on the paved strip, where the walk begins
            ("furniture/bench", 10086, -1362, 180),
            ("furniture/bin_steel", 10090, -1360, 0),
            # working doors: containers and bags
            ("furniture/container", 10090, -1297, 10),
            ("furniture/trashbag", 10093, -1296, 0),
            ("furniture/container_green", 10060, -1362, 30),
            ("furniture/bin_steel", 10049, -1357, 0),
            ("furniture/trashbag", 10128, -1336, 0),
            # the long blank wall of the hall gets its working clutter
            ("furniture/bin_steel", 10030, -1366, 0),
            ("furniture/trashbag", 10033, -1365, 0),
            ("furniture/container", 10020, -1363, 80),
    ):
        x, y = _spot(x, y)
        if not cb.contains(Point(x, y)):
            continue
        if bld is not None and bld.contains(Point(x, y)):
            continue
        yield name, x, y, _z(x, y, sf), rot, 1.0