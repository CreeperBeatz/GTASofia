"""c-14_07: the yard of the 53-th OU school with its three sports courts, the garage
coop court, and the village-edge houses on Lilia / Mak / Obsor.

Worn earth paths only where people actually walk: school porch -> courts, around the
soccer pitch, house gates to the pavements. A concrete apron at the school porch and a
gravel apron at the garage court. No tree points exist in this cell (satellite found
none), so the garden trees are planted here.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway", "pavement",
          "path_paved", "parking", "pitch")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": 0.0, "pitch": 0.0}


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    """surfaces + the polygon everything may stand on (yards, grass, bare ground, minus the roads/courts)."""
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("industrial",))
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _rb(a, b):
    """box from two corner points"""
    return sbox(a[0], a[1], b[0], b[1])


def _strip(pts, w):
    """a worn path of width w along the polyline"""
    return LineString(pts).buffer(w / 2, cap_style=2, join_style=2)


def build(cell, m, lod):
    if lod > 1: return
    sf, free = _site(cell)
    # ---- the school yard: porch -> courts, around the soccer pitch, to the NE wing
    paths = [
        [(-4510, -76), (-4504, -79), (-4500, -83)],        # porch to the basketball court
        [(-4500, -83), (-4492, -87), (-4484, -91)],        # along the south of the courts
        [(-4500, -83), (-4497, -73), (-4496, -64), (-4494, -55)],  # north between the courts
        [(-4494, -55), (-4486, -52), (-4478, -49)],        # east along the NE wing
        [(-4484, -91), (-4472, -88), (-4462, -80)],        # around the SE corner of the pitch
    ]
    for pts in paths:
        g = _strip(pts, 2.2).intersection(free)
        if not g.is_empty:
            m.drape("soil", g, dz=.09, step=2)
    # concrete apron in front of the school porch (edge 13, mid ~(-4512,-78))
    g = _rb((-4512, -81), (-4505, -74)).intersection(free)
    if not g.is_empty: m.drape("paving_slab", g, dz=.15, step=2)
    # ---- the garage coop court w176052491: gravel apron between the garages
    g = _rb((-4474, -132), (-4458, -122)).intersection(free)
    if not g.is_empty: m.drape("gravel", g, dz=.08, step=2)
    # ---- house gates on Lilia / the middle blocks: short worn paths to the pavement
    for pts in ([(-4535, -176), (-4534, -182)],
                [(-4555, -180), (-4553, -185)],
                [(-4573, -177), (-4572, -182)],
                [(-4552, -153), (-4551, -158)],
                [(-4585, -152), (-4577, -154)],           # bus stop "ul. Mak" to the houses
                [(-4496, -138), (-4495, -143)],
                [(-4439, -148), (-4438, -153)]):
        g = _strip(pts, 1.5).intersection(free)
        if not g.is_empty:
            m.drape("soil", g, dz=.09, step=2)


def place(cell):
    sf, free = _site(cell)
    r = rng(cell, "yards")
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        if c is None or c in ("building", "cut", "carriageway", "tram_bed", "water",
                              "cycleway", "pitch"): return False
        return c in want if want is not None else c in ("yard", "grass", "bare")
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # school: bike racks by the porch, park lamps in the yard corners
    for x, y, rot in [(-4506.5, -74.5, 0), (-4505.5, -82.5, 12)]:
        if ok(x, y, ("yard", "grass")):
            out.append(("furniture/bike_rack", x, y, z(x, y), rot, 1.0))
    for x, y in [(-4545, -70), (-4488, -99), (-4470, -46), (-4530, -104)]:
        if ok(x, y, ("yard", "grass")):
            out.append(("lights/lamp_park", x, y, z(x, y), r.uniform(0, 360), 1.0))
    # garden trees: no tree points exist here, so plant the private gardens
    trees = [("trees/lime", -4560, -168, .9), ("trees/maple", -4546, -163, .8),
             ("trees/lime_b", -4528, -162, .85), ("trees/fruit", -4562, -146, .9),
             ("trees/shrub", -4546, -155, .8), ("trees/lime", -4580, -141, .9),
             ("trees/shrub_b", -4585, -163, .9), ("trees/maple", -4460, -160, .8),
             ("trees/fruit", -4448, -150, .85), ("trees/lime", -4487, -141, .9),
             ("trees/shrub", -4510, -126, .7), ("trees/fruit", -4490, -117, .9),
             ("trees/maple", -4520, -110, .75), ("trees/lime_b", -4436, -174, .85),
             ("trees/shrub", -4455, -184, .7), ("trees/fruit", -4478, -172, .9),
             ("trees/shrub_b", -4500, -159, .8), ("trees/lime", -4512, -181, .9),
             ("trees/maple", -4420, -140, .8), ("trees/shrub", -4425, -121, .7),
             ("trees/fruit", -4590, -30, .9), ("trees/shrub", -4464, -34, .8),
             ("trees/lime", -4548, -8, .9), ("trees/maple", -4420, -8, .8),
             ("trees/shrub_b", -4447, -12, .8), ("trees/fruit", -4502, -18, .9)]
    for name, x, y, s in trees:
        if ok(x, y, ("yard", "grass", "bare")):
            out.append((name, x, y, z(x, y), r.uniform(0, 360), s))
    return out
