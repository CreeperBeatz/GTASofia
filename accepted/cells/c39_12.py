"""c39_12 — Едисон / Манастирска / Чар / Лудвиг ван Бетховен, Geo Milev North.

Low-rise 1950s-2000s quarter: brick and plaster blocks, 2000s flats with balconies,
small houses, a leafy park with a mapped playground in the south-east and a big
paved pedestrian area in the middle.

What the shared modules leave empty here, this file fills:
  build()  the south-east park playground (mapped as an amenity=playground POINT, so
           no ground surface and no equipment: areas/furniture only look at records),
           a worn sand patch and kerb around it, and a small paved square under the
           mapped drinking fountain when it stands on grass.
  place()  the playground set (small: swing, slide, spring rider - the two mapped
           lamp posts stand inside the play area, so the set works around them),
           park benches facing the park centre, two picnic tables, a bin at the
           playground edge and two benches by the fountain.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, roads, cell_box

# ---------------------------------------------------------------- local helpers
# (cells stand alone: these small helpers are copied into every cell file)
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "flowerbed": .06, "pitch": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


class _Site:
    """surface lookup + free-spot check for one cell"""
    def __init__(self, cell):
        self.sf = surfaces(cell)
        self.blds = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None

    def ok(self, x, y, margin=.3):
        """stands out of the traffic lanes, out of the buildings, on dry land"""
        if roads.in_lane(x, y, margin): return False
        pt = Point(x, y)
        if any(b.buffer(margin).contains(pt) for b in self.blds): return False
        return self.cls(x, y) not in _BLOCK


def _blob(cx, cy, r, n, rr, wob=.2):
    """an irregular near-circular patch, like the real worn ones"""
    return Polygon([(cx + r * rr.uniform(1 - wob, 1 + wob * .6) * math.cos(2 * math.pi * k / n),
                     cy + r * rr.uniform(1 - wob, 1 + wob * .6) * math.sin(2 * math.pi * k / n))
                    for k in range(n)])


# mapped facts of this cell
PARK = (6136.0, 818.0)          # centre of the south-east park (w1467790297)
PLAY = (6128.5, 821.5)          # the mapped playground point sits at (6131, 819);
                                # the bed is pulled a little north-west so the two
                                # mapped lamp posts (6133,821 / 6128,814) stay clear
FOUNT = (6157.0, 968.0)         # mapped drinking_water
SAND_DZ = .09                   # the bed lies 3 cm over the grass (never coplanar)
KERB_H = .18


def build(cell, m, lod):
    box = cell_box(cell)
    r = rng(cell, "cells")

    # ---- the park playground: sand bed + kerb, lod 1 gets the bed only
    bed = _blob(PLAY[0], PLAY[1], 5.3, 11, r, wob=.14).intersection(box)
    if not bed.is_empty:
        m.drape("sand", bed, SAND_DZ, 4, "#d9dfdc")
        if lod == 0:
            m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, KERB_H), (-.05, KERB_H)],
                    list(bed.exterior.coords), closed=True,
                    z=lambda xs, ys: ground(xs, ys), caps=False)
            worn = _blob(PLAY[0] + r.uniform(-.5, .5), PLAY[1] + r.uniform(-.5, .5),
                         2.1, 8, r, wob=.3).intersection(bed)
            if worn.area > 8:
                m.drape("sand", worn, SAND_DZ + .025, 4, "#ced6d3")

    # ---- small paved square under the drinking fountain (only when it is on grass:
    #      a square over an existing pavement would read as a second surface)
    S = _Site(cell)
    if S.cls(*FOUNT) not in ("pavement", "path_paved", "cycleway"):
        sq = _blob(FOUNT[0], FOUNT[1], 2.8, 12, rng(cell, "sq"), wob=.08).intersection(box)
        if not sq.is_empty:
            m.drape("paving_slab", sq, .10, 2)


def place(cell):
    S = _Site(cell)
    r = rng(cell, "place")

    def face(x, y, tx, ty):
        return math.degrees(math.atan2(ty - y, tx - x))

    def add(name, x, y, rot, dz=None, scale=1.0):
        if not S.ok(x, y, .3): return None
        z = float(ground(x, y)) + (_DZ.get(S.cls(x, y), 0.0) if dz is None else dz)
        return (name, x, y, z, rot, scale)

    out = []

    # ---- playground set on the sand bed, arranged around the two lamp posts
    for nm, x, y, rot in (("furniture/swing", 6126.2, 823.6, 65),
                          ("furniture/slide", 6130.2, 823.0, 195),
                          ("furniture/spring_rider", 6125.8, 819.2, 210)):
        q = add(nm, x, y, rot, dz=SAND_DZ + .02)
        if q: out.append(q)

    # ---- park life: benches facing the centre, picnic tables, a bin at the bed
    q = add("furniture/bin_steel", 6133.8, 825.8, r.uniform(0, 360))
    if q: out.append(q)
    for x, y in ((6118.0, 832.0), (6152.0, 845.0), (6134.5, 817.0)):
        nm = "furniture/bench_iron" if r.random() < .5 else "furniture/bench"
        q = add(nm, x, y, face(x, y, *PARK), scale=r.uniform(.95, 1.05))
        if q: out.append(q)
    for x, y in ((6116.0, 793.0), (6156.0, 833.0)):
        q = add("furniture/picnic_table", x, y, r.uniform(0, 180))
        if q: out.append(q)

    # ---- drinking fountain: two benches facing it
    for x, y in ((6155.2, 966.0), (6158.9, 969.7)):
        nm = "furniture/bench_iron" if r.random() < .5 else "furniture/bench"
        q = add(nm, x, y, face(x, y, *FOUNT), dz=.10)
        if q: out.append(q)

    for q in out:
        yield q