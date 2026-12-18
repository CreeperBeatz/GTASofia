"""c17_10 - hospital east + memorial court, the "Снежанка и седемте джуджета" artwork,
park paths between the hospital and the бул. България tram cutting, wood picnic corner."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box

MEMORIAL = (1665.6, 558.1)           # war memorial, on the apron between the pavilions
ARTWORK = (1661.3, 520.9)            # sculpture, skipped by furniture (no artwork_type tag)
PATHS = [                            # worn shortcuts through the park
    [(1663, 512), (1668, 500), (1676, 492), (1690, 488)],
    [(1700, 470), (1706, 480), (1712, 489)],
    [(1652, 528), (1660, 522), (1666, 514)],
]
PAD = [Point(*ARTWORK).buffer(2.3)]           # gravel disc under the sculpture
COURT = [Point(*MEMORIAL).buffer(5.5)]        # paved court around the memorial
BENCHES = [(1697.0, 490.0, -115.0), (1712.0, 492.0, -100.0), (1730.0, 492.0, -110.0),
           (1668.0, 556.0, 140.0), (1661.0, 552.0, 40.0)]      # park + memorial court
PICNIC = (1767.0, 570.0, 25.0)
RACK = (1656.0, 517.0, 0.0)


def _guards(cell):
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    from ks import roads as RO
    lanes = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
             if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    lane = shapely.union_all(lanes or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.cell == cell and b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
    return lane, hs


def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "park")
    step = 2.0 if lod == 0 else 4.0
    lane, hs = _guards(cell)

    # gravel disc under the sculpture (grass .06 -> .04 above it)
    for disc in PAD:
        q = disc.intersection(sf.get("grass") or shapely.Polygon()).difference(lane.union(hs))
        if not q.is_empty and q.area > 1: m.drape("gravel", q, .10, step)

    # worn soil paths across the park grass and the yard
    for pts in PATHS:
        poly = LineString(pts).buffer(.85 if lod == 0 else .7, cap_style=2, join_style=2)
        for k, dz in (("grass", .08), ("yard", .02), ("wood", .08)):
            g = sf.get(k)
            if g is None or g.is_empty: continue
            q = poly.intersection(g).difference(lane.union(hs))
            if not q.is_empty and q.area > .5: m.drape("soil", q, dz, step)

    # paved court around the memorial: parking 0.00 / yard 0.00 / path_paved .13 -> .05 slab
    for disc in COURT:
        q = disc.intersection(shapely.union_all([sf[k] for k in ("parking", "yard", "path_paved", "grass")
                                                if sf.get(k) is not None and not sf[k].is_empty]))
        q = q.difference(lane).difference(hs)
        if not q.is_empty and q.area > 2:
            m.drape("paving_slab", q, .05, step)


def place(cell):
    lane, hs = _guards(cell)
    sf = surfaces(cell)
    BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
    DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": 0.0,
          "wood": .06, "path_unpaved": .02, "parking": 0.0, "building": .08}

    def cls(x, y):
        for k, g in sf.items():
            if g is not None and not g.is_empty and g.covers(Point(x, y)): return k
        return None

    def ok(x, y):
        p = Point(x, y)
        return not lane.contains(p) and not hs.contains(p) and cls(x, y) not in BLOCK

    # the memorial and the artwork: neither gets a statue from furniture.place()
    # (the memorial stands on the "building" apron between pavilions - only the real
    #  footprints matter here, so the statue check skips the BLOCK test)
    for (x, y, rot, sc) in [(MEMORIAL[0], MEMORIAL[1], 20.0, 1.0), (*ARTWORK, 155.0, .9)]:
        p = Point(x, y)
        if lane.contains(p) or hs.contains(p): continue
        yield "furniture/statue", x, y, ground(x, y) + DZ.get(cls(x, y), 0.0), rot, sc
    for x, y, rot in BENCHES:
        if not ok(x, y): continue
        yield "furniture/bench", x, y, ground(x, y) + DZ.get(cls(x, y), 0.0), rot, .95 + .1 * rng(x, y, "b").random()
    x, y, rot = PICNIC
    if ok(x, y): yield "furniture/picnic_table", x, y, ground(x, y) + .06, rot, 1.0
    x, y, rot = RACK
    if ok(x, y): yield "furniture/bike_rack", x, y, ground(x, y) + DZ.get(cls(x, y), 0.0), rot, 1.0