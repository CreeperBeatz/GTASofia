"""c29_24 - light industry off the market road: sheds, garages, one office.

Single-storey workshops and garage rows fill the middle of the cell, a 4-storey
office (Concordia Bulgaria) stands at the south-east corner, two small houses
and a kiosk sit by the bus stop. Between the sheds the ground is worn to soil
by trucks and feet.

What this file adds (the generic modules leave it empty):
  - worn soil tracks through the workshop yard: one north-south between the
    sheds, one along their south faces, one to the kiosk and the car-repair yard;
  - an oil-drum and scrap cluster by the car-repair shed's west wall;
  - a clothes line in the small house yard by the bus stop;
  - a bench and bin at the "София Мел АД" stop, waste containers behind the
    repair shops and a few shrubs by the office (place()).
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

SOIL = "#a9c0d6"          # cool tint: keeps the soil texture dusty grey, not orange
STEP = 4.0
DRY = ("yard", "industrial", "bare", "grass")


def _free(cell):
    sf = surfaces(cell)
    keep = [sf[k] for k in DRY if sf.get(k) is not None]
    return unary_union(keep) if keep else None


def _path(m, pts, w, free, dz=0.11):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(free)
    if g.is_empty: return
    m.drape("soil", g, dz, STEP, SOIL)


def _drum(m, x, y, z, r, color):
    m.tube("metal", [(x, y, z), (x, y, z + .88)], .29, 10, color)
    m.tube("metal_dark", [(x, y, z + .3), (x, y, z + .34)], .305, 10, None)
    m.tube("metal_dark", [(x, y, z + .56), (x, y, z + .6)], .305, 10, None)


def build(cell, m, lod):
    if lod > 0: return
    x0, y0, x1, y1 = cell_box(cell).bounds
    cellg = sbox(x0, y0, x1, y1)
    sf = surfaces(cell)
    free = _free(cell)
    if free is None: return
    free = free.intersection(cellg)
    r = rng(cell, "yard")

    # ---- worn tracks through the workshop yard
    _path(m, [(4084, 3264), (4084, 3300), (4086, 3344)], 2.2, free)      # north-south between the sheds
    _path(m, [(4032, 3290), (4090, 3291), (4128, 3293)], 1.8, free)      # along the sheds' south faces
    _path(m, [(4120, 3293), (4126, 3320), (4127, 3352)], 1.6, free)      # east gap towards the north sheds
    _path(m, [(4142, 3278), (4142, 3286)], 1.4, free)                    # pavement to the kiosk door
    _path(m, [(4180, 3300), (4179, 3330), (4180, 3356)], 2.0, free)      # car-repair yard track
    _path(m, [(4060, 3262), (4058, 3276)], 1.6, free)                    # from the street into the yard

    # ---- oil drums and scrap on the open strip in front of the repair row
    for i, (dx, dy) in enumerate(((0.0, 0.0), (.62, .18), (-.18, .66), (.5, .82), (1.15, .5))):
        x, y = 4175.6 + dx, 3287.9 + dy
        if R.in_lane(x, y, .8): continue
        c = r.choice(("#7a4a30", "#5d666e", "#6d5a3a", "#803f2e"))
        _drum(m, x, y, ground(x, y), r, c)
    # a couple of scrapped tyres lying by the drums
    for i in range(2):
        x, y = 4180.4 + i * .7, 3289.4 + i * .5
        if R.in_lane(x, y, .8): continue
        m.tube("rubber", [(x, y, ground(x, y)), (x, y, ground(x, y) + .16)], .34, 10, "#26282a")

    # ---- clothes line in the small house yard by the bus stop
    (px, py), (qx, qy) = (4156.0, 3243.6), (4161.5, 3244.6)
    if not R.in_lane(px, py) and not R.in_lane(qx, qy):
        z0, z1 = ground(px, py), ground(qx, qy)
        m.tube("metal", [(px, py, z0), (px, py, z0 + 2.1)], 0.03, 5)
        m.tube("metal", [(qx, qy, z1), (qx, qy, z1 + 2.1)], 0.03, 5)
        m.tube("metal_dark", [(px, py, z0 + 2.05), (qx, qy, z1 + 2.05)], 0.008, 4)
        for t in (0.34, 0.66):
            x = px + (qx - px) * t; y = py + (qy - py) * t; z = z0 + (z1 - z0) * t + 2.0
            c = r.choice(("#b9b4a4", "#8f9aa6", "#a6786a", "#c9c2b0"))
            m.quad("fabric", (x - .28, y, z), (x + .28, y, z), (x + .26, y, z - .62), (x - .26, y, z - .62), color=c)


def place(cell):
    sf = surfaces(cell)
    built = sf.get("building")

    def ok(x, y, kinds=("yard", "grass", "pavement", "path_paved", "industrial", "bare")):
        if built is not None and shapely.covers(built, Point(x, y)): return False
        if R.in_lane(x, y, .4): return False
        p = Point(x, y)
        return any(sf.get(k) is not None and shapely.covers(sf[k], p) for k in kinds)

    def z(x, y):
        p = Point(x, y)
        for k in ("pavement", "path_paved", "cycleway"):
            if sf.get(k) is not None and shapely.covers(sf[k], p): return ground(x, y) + .13
        return ground(x, y) + .06

    out = []
    # ---- bus stop "София Мел АД": bench and bin beside the shelter
    for (x, y, rot) in ((4122.5, 3272.5, 200), (4115.5, 3272.0, 160)):
        if ok(x, y, kinds=("pavement",)): out.append(("furniture/bench_iron", x, y, z(x, y), rot + rng(x, y, "br").uniform(-5, 5), 1.0))
    if ok(4124.0, 3271.0, kinds=("pavement",)): out.append(("furniture/bin_steel", 4124.0, 3271.0, z(4124.0, 3271.0), 210, 1.0))
    # ---- waste containers behind the repair / retail row (east end)
    for i, (x, y, a) in enumerate(((4194.0, 3283.5, 95), (4195.6, 3285.0, 95))):
        if ok(x, y, kinds=("industrial", "yard", "bare")):
            out.append(("furniture/container" if i else "furniture/container_green", x, y, z(x, y), a, 1.0))
    # ---- litter bags by the drum cluster
    for (x, y) in ((4174.4, 3290.4), (4181.6, 3287.4)):
        if ok(x, y, kinds=DRY): out.append(("furniture/trashbag", x, y, z(x, y), rng(x, y, "tb").uniform(0, 360), rng(x, y, "ts").uniform(.85, 1.1)))
    # ---- a few shrubs softening the office corner and the kiosk
    for (x, y) in ((4170.0, 3246.5), (4176.0, 3247.5), (4136.5, 3284.0), (4148.5, 3284.5)):
        if ok(x, y, kinds=("grass", "yard", "bare")):
            out.append(("trees/shrub", x, y, z(x, y), rng(x, y, "sh").uniform(0, 360), rng(x, y, "sh2").uniform(.8, 1.3)))
    yield from out