"""c12_27 – the Sveta Troitsa panel rows: the three amenity=playground points (the shared
furniture module only fills playground AREAS, so their sets stand here), worn paths from
the sets to the paths, the Gato Negro terrace and the CBA supermarket front.

Standalone: helpers copied here, no imports from other cell files.
"""
import math
from shapely.geometry import Point, LineString
from ks import rng, ground, surfaces
from ks import roads as RO

WOOD = "#8a6a42"
SOIL_DZ = 0.08
SB_W, SB_H = 2.6, 0.30        # sandbox: outer width, frame height
_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "playground": .06, "pitch": .04}
_OK = ("grass", "yard", "pavement", "path_paved", "path_unpaved", "playground", "pitch")


def _spot(cell, x, y):
    if RO.in_lane(x, y):
        return None
    for c in _OK:
        g = surfaces(cell).get(c)
        if g is not None and g.contains(Point(x, y)):
            return x, y, float(ground(x, y)) + _DZ.get(c, .05)
    return None


def _path(m, pts, w=0.9):
    m.drape("soil", LineString(pts).buffer(w, resolution=6), SOIL_DZ, step=2.0)


def _blob(m, x, y, r=1.1):
    m.drape("soil", Point(x, y).buffer(r, resolution=8), SOIL_DZ, step=2.0)


def _sandbox(m, x, y, z, rot=0.0):
    """wooden frame box with sand inside - the equipment the map has no area for"""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    h = SB_W / 2
    P = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in ((-h, -h), (h, -h), (h, h), (-h, h))]
    for i in range(4):
        p, q = P[i], P[(i + 1) % 4]
        m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + SB_H / 2 - 0.02),
              (math.dist(p, q), 0.07, SB_H), rot=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))
    inner = [(x + u * ca * 0.88 - v * sa * 0.88, y + u * sa * 0.88 + v * ca * 0.88) for u, v in ((-h, -h), (h, -h), (h, h), (-h, h))]
    m.polygon("sand", inner, z + 0.10)
    return m


def build(cell, m, lod):
    if lod >= 2:
        return m
    # ---- worn paths: playground sets towards the benches and the pavement
    _path(m, [(760.0, 3982.0), (764.0, 3984.0), (767.0, 3986.0)])       # set 1 to the bench
    _path(m, [(701.0, 3840.0), (704.0, 3837.0), (706.0, 3834.5)])       # set 2 to the bench point
    _path(m, [(618.0, 3882.0), (622.0, 3880.5), (625.0, 3880.0)])       # set 3 from the bench
    # ---- bare soil under the equipment and around the terrace tables
    for x, y in ((767.0, 3986.0), (701.0, 3840.0), (625.0, 3880.0),
                 (760.0, 3982.0), (612.0, 3884.0), (774.0, 3990.0), (642.0, 3850.0)):
        _blob(m, x, y, 1.5)
    for x, y in ((690.0, 3802.0), (695.0, 3801.0)):
        _blob(m, x, y, 1.3)
    for x, y in ((730.0, 3833.0), (737.0, 3832.0), (745.0, 3833.0)):
        _blob(m, x, y, 0.8)
    if lod < 1:
        # ---- sand boxes at the two bigger point playgrounds
        _sandbox(m, 770.0, 3988.5, ground(770.0, 3988.5) + 0.06, rot=12.0)
        _sandbox(m, 628.0, 3877.0, ground(628.0, 3877.0) + 0.06, rot=-20.0)
    return m


def place(cell):
    r = rng(cell, "c12_27furniture")
    # ---- the three amenity=playground points get their own sets
    # 1) (767, 3986) yard: full set with slide away from the buildings
    for nm, x, y, rot in (("furniture/swing", 764.5, 3987.5, 30.0),
                          ("furniture/slide", 764.0, 3983.0, 160.0),
                          ("furniture/seesaw", 767.5, 3982.5, 90.0),
                          ("furniture/spring_rider", 769.5, 3985.5, 140.0)):
        s = _spot(cell, x, y)
        if s:
            yield nm, s[0], s[1], s[2], rot + r.uniform(-8, 8), 1.0
    # 2) (701, 3840) grass: swing + slide
    for nm, x, y, rot in (("furniture/swing", 699.5, 3841.0, 100.0),
                          ("furniture/slide", 703.0, 3838.5, 285.0)):
        s = _spot(cell, x, y)
        if s:
            yield nm, s[0], s[1], s[2], rot + r.uniform(-8, 8), 0.9
    # 3) (625, 3880) grass: climbing frame + swing
    for nm, x, y, rot in (("furniture/climbing_frame", 623.5, 3878.5, 60.0),
                          ("furniture/swing", 627.0, 3881.0, 240.0),
                          ("furniture/spring_rider", 622.0, 3881.5, 20.0)):
        s = _spot(cell, x, y)
        if s:
            yield nm, s[0], s[1], s[2], rot + r.uniform(-8, 8), 0.9
    # ---- benches by the playgrounds and the pitch
    for x, y, rot in ((612.0, 3884.0, 345.0), (774.0, 3990.0, 210.0), (760.0, 3982.0, 30.0), (642.0, 3850.0, 90.0)):
        s = _spot(cell, x, y)
        if s:
            yield "furniture/bench", s[0], s[1], s[2], rot + r.uniform(-5, 5), 1.0
    # ---- Gato Negro terrace in the yard south of the cafe
    for x, y in ((690.0, 3802.0), (695.0, 3801.0)):
        s = _spot(cell, x, y)
        if s:
            yield "furniture/picnic_table", s[0], s[1], s[2], r.uniform(0, 180), 1.0
    # ---- bins on the grass strip in front of the CBA
    for x, y in ((730.0, 3833.0), (737.0, 3832.0), (745.0, 3833.0)):
        s = _spot(cell, x, y)
        if s:
            yield "furniture/bin_steel", s[0], s[1], s[2], r.uniform(0, 360), 1.0