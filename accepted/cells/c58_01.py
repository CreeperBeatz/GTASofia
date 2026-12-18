"""c58_01: the Искърско шосе warehouse strip - big 60s-70s halls on working plots.
The ground here is gravel hardstand and bare earth, not lawns: build() lays the
working gravel around the halls, a paved front for the row of shops and a few
worn wheel tracks where the lorries turned; place() puts the working street
furniture - skips, bins, one bench at the shops. No lawns, no flower beds."""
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

    # working gravel aprons around the halls and sheds, in tinted patches
    for bid, wd in (("w421887883", 9.0), ("w1502397947", 6.0),
                    ("w408746062", 6.0), ("w167326663", 5.0),
                    ("w167326758", 4.0)):
        _patched(m, clean(D.by_id[bid].poly().buffer(wd, join_style=2)), cb, .07, step, r, GRAVEL_TINTS)
    # paved front for the row of shops, and a gravel parking pad by the shed
    _lay(m, clean(D.by_id["w408720284"].poly().buffer(3.5, join_style=2)), cb, "paving", .10, step)
    _patched(m, clean(box(9818, -1316, 9836, -1302)), cb, .07, step, r, GRAVEL_TINTS)

    # worn wheel tracks where the lorries turned (south of the old siding fan)
    _path(m, sf, cb, [(9966, -1343), (9944, -1350), (9924, -1360), (9912, -1368)], 2.6, .09, step, r.choice(SOIL_TINTS))
    _path(m, sf, cb, [(9945, -1393), (9932, -1382), (9920, -1374)], 2.6, .09, step, r.choice(SOIL_TINTS))
    _path(m, sf, cb, [(9876, -1374), (9880, -1360), (9882, -1346), (9880, -1332)], 2.4, .09, step, r.choice(SOIL_TINTS))
    _path(m, sf, cb, [(9842, -1297), (9834, -1302), (9824, -1310), (9814, -1318)], 2.2, .09, step, r.choice(SOIL_TINTS))
    # the footpath from the shops along the site edge
    _path(m, sf, cb, [(9810, -1322), (9822, -1326), (9836, -1330), (9850, -1334)], 1.2, .09, step, r.choice(SOIL_TINTS))


def place(cell):
    sf = surfaces(cell)
    cb = cell_box(cell)
    bld = sf.get("building")
    for name, x, y, rot in (
            # one bench and a bin where the shops are - the only place to wait
            ("furniture/bench", 9813, -1328, 300),
            ("furniture/bin_steel", 9816, -1322, 0),
            ("furniture/bike_rack", 9808, -1331, 0),
            # skips and bins at the loading areas
            ("furniture/container", 9853, -1357, 20),
            ("furniture/trashbag", 9856, -1356, 0),
            ("furniture/container_green", 9948, -1348, 0),
            ("furniture/trashbag", 9951, -1346, 0),
            ("furniture/container", 9953, -1215, 100),
            ("furniture/bin_steel", 9832, -1300, 0),
            ("furniture/trashbag", 9835, -1298, 0),
            # clutter at the hall doors
            ("furniture/bin_steel", 9927, -1331, 0),
            ("furniture/trashbag", 9933, -1336, 0),
    ):
        x, y = _spot(x, y)
        if not cb.contains(Point(x, y)):
            continue
        if bld is not None and bld.contains(Point(x, y)):
            continue
        yield name, x, y, _z(x, y, sf), rot, 1.0