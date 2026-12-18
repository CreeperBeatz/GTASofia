"""c-1_02 (Ovcha Kupel South 2, the Pavlovo side): Tsar Boris III boulevard, the
shopping row, the church park and the kindergarten playground.

What this cell adds on top of the shared modules:
  * a sand box in the corner of the kindergarten playground (the surface is there,
    the equipment is props);
  * the playground equipment itself and a few racks/bins the map data has no points
    for: bike racks on the wide pavement by the shops, bins by the two tram stops
    and in the church park.
Every point is filtered against the traffic lanes, the building footprints and the
cell box, so nothing stands in the way of a car.
"""
import shapely
from shapely.geometry import Point
from ks import D, ground, surfaces, cell_box
from ks import roads as RO

SANDBOX = 4.5         # m, side of the sand box in the playground corner
SANDBOX_DZ = 0.09     # sand lies on the playground surface (.06)


class _G:
    """cell ground helpers: is a spot free, and what z does it stand on"""
    def __init__(self, cell):
        self.sf = surfaces(cell)
        self.cb = cell_box(cell)
        self.hs = shapely.union_all([b.poly() for b in D.buildings
                                     if b.poly().intersects(self.cb.buffer(6))] or [shapely.Point(1e9, 1e9)])
        shapely.prepare(self.hs)
        self.inner = self.cb.buffer(-2.0)

    def free(self, x, y):
        p = Point(x, y)
        return self.inner.contains(p) and not RO.in_lane(x, y, .3) and not self.hs.contains(p)

    def z(self, x, y):
        p = Point(x, y)
        for k in ("pavement", "path_paved", "cycleway", "steps"):
            g = self.sf.get(k)
            if g is not None and g.covers(p): return ground(x, y) + .13
        for k in ("grass", "wood", "playground", "flowerbed", "pitch"):
            g = self.sf.get(k)
            if g is not None and g.covers(p): return ground(x, y) + .06
        return ground(x, y)


def build(cell, m, lod):
    if lod > 0: return
    g = surfaces(cell).get("playground")
    if g is None or g.is_empty: return
    x0, y0, x1, y1 = g.bounds
    sand = shapely.box(x0 + .8, y0 + .8, x0 + .8 + SANDBOX, y0 + .8 + SANDBOX).intersection(g)
    if sand.is_empty or sand.area < 2: return
    m.drape("sand", sand, SANDBOX_DZ, 2)


# playground gear in the kindergarten yard, bike racks on the shop pavement,
# bins by the tram stops and in the church park: name, x, y, rot
PLACE = [("slide", -1926.5, -1055.0, 200), ("swing", -1921.5, -1054.5, 20),
         ("climbing_frame", -1925.5, -1050.5, 140), ("seesaw", -1919.5, -1058.5, 60),
         ("spring_rider", -1918.5, -1050.0, 250),
         ("bike_rack", -1807.5, -1090.0, 90), ("bike_rack", -1815.5, -1093.0, 90),
         ("bin_steel", -1861.5, -1079.0, 0), ("bin_steel", -1896.5, -1102.5, 0),
         ("bin_steel", -1866.5, -1015.0, 0), ("bin_steel", -1872.5, -1008.5, 0)]


def place(cell):
    G = _G(cell)
    for name, x, y, rot in PLACE:
        if RO.in_lane(x, y, .3):                           # a spot at the lane edge is pushed clear, not dropped
            q = RO.push_out(x, y, .6)
            if q is None or math.dist(q, (x, y)) > 4: continue
            x, y = q
        if G.free(x, y): yield "furniture/" + name, x, y, G.z(x, y), rot, 1.0