"""c31_19 (Centre / Oborishte SE): street-and-court details east of поручик Пачев.

What the map data leaves bare and this file adds:
  * a gravel service strip along the back of the 117 m garage row (its mapped
    yard between the garage and the Тракия blocks);
  * play equipment in the two kindergarten courts -- ДГ №195 „Братя Мормареви“
    on Победа and the small one on Тракия 54 -- and bins by their gates;
  * bins and a bike rack at the entrance of МБАЛ „Св. Богородица“ on Победа,
    and bins on the Рънсиман pavement in front of the garages.

Nothing is placed inside a traffic lane or inside a building; every spot is
checked against the mapped surfaces and ks.roads.in_lane before use.
"""
import math
import shapely
from shapely.geometry import box as sbox, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

GARAGE_BACK = (4436.0, 2346.6, 4549.0, 2350.2)     # mapped yard behind the garage row
GRAVEL_Z = 0.08                                    # 2 cm over the yard drape, no flicker
KG195 = (4542.0, 2334.0, 4551.0, 2352.0)           # court west of ДГ №195 (mapped yard)
KG54 = (4583.0, 2364.0, 4594.0, 2373.0)            # grass court south of the Тракия 54 KG
HOSP = (4535.5, 2349.0, 4538.5, 2378.0)            # strip east of the hospital, on Победа
ZD = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "path_unpaved": 0.02,
      "grass": 0.06, "yard": 0.06, "wood": 0.06, "playground": 0.06, "pitch": 0.06,
      "flowerbed": 0.06, "carriageway": 0.0, "parking": 0.0}


def _z(x, y, sf):
    for k, dz in ZD.items():
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return ground(x, y) + dz
    return ground(x, y)


def _clear(sf, x, y, rad, kinds=("pavement", "yard", "grass")):
    """Standing spot: mapped surface of the wanted kinds, and out of any traffic lane."""
    if R.in_lane(x, y, rad):
        return False
    return any(sf.get(k) is not None and sf[k].contains(Point(x, y)) for k in kinds)


def build(cell, m, lod):
    if lod:
        return
    sf = surfaces(cell)
    yard = sf.get("yard")
    if yard is None:
        return
    g = shapely.make_valid(sbox(*GARAGE_BACK)).intersection(yard)
    if g.area > 8:
        m.drape("gravel", g, GRAVEL_Z, 4)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "cells")

    # bins on the Рънсиман pavement in front of the garage row
    x = 4442.0
    while x < 4548.0:
        for y in [2322.0 + i * 0.35 for i in range(46)]:       # walk north from the road
            if _clear(sf, x, y, 0.35):
                yield "furniture/bin_steel", x, y, _z(x, y, sf), r.uniform(0, 360), 1.0
                break
        x += 34.0 + r.uniform(-4, 4)

    # ДГ №195 „Братя Мормареви“: small court play corner + bin at the gate
    for nm, x, y, rot in (("furniture/swing", 4542.5, 2346.5, 0),
                          ("furniture/slide", 4546.0, 2349.0, 180),
                          ("furniture/spring_rider", 4547.5, 2344.0, 30)):
        if _clear(sf, x, y, 0.8):
            yield nm, x, y, _z(x, y, sf), rot + r.uniform(-8, 8), 1.0
    for y in (2336.5, 2350.0):
        if _clear(sf, 4550.8, y, 0.35):
            yield "furniture/bin_steel", 4550.8, y, _z(4550.8, y, sf), 0, 1.0

    # the small kindergarten on тракия 54: one swing and a bin on the grass court
    if _clear(sf, 4587.0, 2369.0, 0.8):
        yield "furniture/swing", 4587.0, 2369.0, _z(4587.0, 2369.0, sf), r.uniform(-8, 8), 1.0
    if _clear(sf, 4590.5, 2370.5, 0.8):
        yield "furniture/spring_rider", 4590.5, 2370.5, _z(4590.5, 2370.5, sf), 20.0 + r.uniform(-8, 8), 1.0
    if _clear(sf, 4584.5, 2372.0, 0.35):
        yield "furniture/bin_steel", 4584.5, 2372.0, _z(4584.5, 2372.0, sf), 0, 1.0

    # МБАЛ „Св. Богородица“: bins and a bike rack by the Победа entrance
    for y in (2352.0, 2362.0, 2372.0):
        x = 4536.3
        if _clear(sf, x, y, 0.3):
            yield "furniture/bin_steel", x, y, _z(x, y, sf), r.uniform(0, 360), 1.0
    if _clear(sf, 4537.0, 2357.0, 0.4):
        yield "furniture/bike_rack", 4537.0, 2357.0, _z(4537.0, 2357.0, sf), r.uniform(0, 180), 1.0