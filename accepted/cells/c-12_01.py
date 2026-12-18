"""Cell c-12_01 (the institution yards, Gorna banya south): the four-storey
block gets a gravel forecourt strip along its south-west facade with a bench
and bins, the little diagonal shop a concrete apron on its south side, and two
worn dirt footways tie the forecourt to the service-road Y-junction and the
shop round to the block's north-east corner. Institutional and spare: no
clothes lines, nothing tall near a carriageway."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

YARD_Z = 0.14        # gravel / concrete pads above the yard
PATH_Z = 0.10        # worn dirt footway

# pads: kind, geometry builder key
PADS = [
    ("gravel", ("forecourt",)),    # strip along the 4fl south-west facade
    ("concrete", ("shop",)),       # apron along the shop south wall
]

# worn footways: polyline, width
PATHS = [
    # forecourt west end -> the service-road Y-junction
    ([(-4054.5, -1294.0), (-4058.0, -1296.5), (-4060.0, -1299.0)], 1.8),
    # shop apron -> across the yard -> the 4fl north-east facade
    ([(-4005.8, -1275.6), (-4011.0, -1281.5), (-4017.0, -1286.0),
      (-4022.5, -1289.5), (-4025.0, -1291.0)], 1.8),
]

DIRT_DARK = ("#b0a48e", "#a89c86", "#9c9078")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")
GRAVEL_DARK = ("#b4ab97", "#a89f8b")
CONC_DARK = ("#8f8b83", "#9d998f")


def _pad_geom(key):
    """The pad shapes, from the map footprints."""
    if key == ("forecourt",):
        return [LineString([(-4054.9, -1293.8), (-4023.2, -1317.9)])
                .buffer(3.5, cap_style=2, join_style=2)]
    if key == ("shop",):
        return [LineString([(-4009.3, -1273.3), (-3999.5, -1274.4)])
                .buffer(1.8, cap_style=2, join_style=2)]
    return []


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape("soil", g, dz, step, None)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape("soil", poly, dz + 0.02, 2, r.choice(patch_cols))


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w in PATHS:
        _ribbon(m, pts, w, PATH_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    for kind, key in PADS:
        for g in _pad_geom(key):
            m.drape(kind, g, YARD_Z, step, "#a9a59d" if kind == "concrete" else None)
            if fine:
                cols = CONC_DARK if kind == "concrete" else GRAVEL_DARK
                x0, y0, x1, y1 = g.bounds
                for _ in range(2):
                    cx = r.uniform(x0 + 0.4, x1 - 0.4)
                    cy = r.uniform(y0 + 0.4, y1 - 0.4)
                    s = r.uniform(0.4, 1.2)
                    poly = shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7).intersection(g)
                    if poly.is_empty or poly.area < 0.4:
                        continue
                    m.drape(kind, poly, YARD_Z + 0.02, 2, r.choice(cols))


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bin_steel", -4050.0, -1297.0, 0),       # forecourt, west end
        ("furniture/bench", -4045.3, -1304.2, 233),         # forecourt, faces the yard
        ("trees/shrub", -4045.0, -1300.0, 0),               # by the block wall
        ("trees/shrub", -4032.6, -1313.9, 0),               # forecourt, east end
        ("trees/shrub", -4023.8, -1290.2, 0),               # path end, north-east
        ("furniture/bench", -4006.8, -1275.2, 260),         # shop apron, faces the road
        ("furniture/bin_steel", -4001.0, -1275.5, 0),       # shop apron, east end
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.9 + 0.25 * r.random()