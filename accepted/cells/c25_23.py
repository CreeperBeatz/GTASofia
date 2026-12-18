"""c25_23 - Centar / Oborishte north-west: hand-made details the shared modules leave empty.

The 29. SU "Kuzman Shapkarev" school (west edge) gets the things a Sofia school yard really has:
a paved forecourt at the east entrance with a flag pole and two flower beds, a worn path across
the south yard to the gate, a sand pit with swing and slide, a row of bollards keeping cars off
the forecourt. Benches and bins at the bus stop on Rakovski, one in the garage co-op court, two on
the river bank under the trees. Everything stands on ground(x, y); nothing in a traffic lane or
inside a building.
"""
import math
from ks import D, ground, rng, surfaces
from shapely.geometry import Point, LineString, box as sbox

SCHOOL = "w166929884"
FORE = (3256.5, 3099.0, 3271.2, 3108.8)          # paved strip at the school's east entrance,
                                                 # between the school wall, the house at w385177262
                                                 # (its south wall y=3108.95) and the footway at x=3271.4
BEDS = [(3257.0, 3104.9, 3260.6, 3108.5), (3268.4, 3104.9, 3271.0, 3108.5)]  # flanking the flag pole
FLAG = (3264.7, 3106.6)
SAND = (3231.0, 3074.0, 3241.0, 3082.0)          # sand pit in the south school yard
PATHS = [((3208.0, 3087.0), (3242.0, 3074.0)),   # worn paths people actually take
         ((3325.0, 3138.5), (3365.0, 3148.0))]   # between the Panagurishte and Timok blocks
BOLL = (3273.0, 3105.0, 3126.0)                  # bollard row: x, y0, y1 (gap at the entry path)
BANK = [(3322.0, 3021.5), (3342.0, 3021.5)]      # benches on the river bank, facing the water
STOP = (3283.4, 3136.4)                          # the mapped bus stop, on the pavement east of Rakovski


def _cls(sf, x, y):
    for k in ("pavement", "path_paved", "cycleway", "steps", "path_unpaved", "grass", "wood",
              "playground", "pitch", "flowerbed", "parking", "bare", "yard"):
        g = sf.get(k)
        if g is not None and g.covers(Point(x, y)): return k
    return None


def _clip(g, cell):
    """subtract every building footprint so nothing drapes into a house"""
    out = g
    for b in D.in_cell("buildings", cell):
        out = out.difference(b.poly().buffer(0.1))
    return out


def build(cell, m, lod):
    if lod > 0: return                                    # lod 1: far away, the yard reads as grass
    sf = surfaces(cell)
    r = rng(cell, "yard")
    # ---- school forecourt: square slabs, 14 cm above the yard it replaces (covers the mapped
    #      footway strip at y 3101-3103.7; the rest of it stays as mapped)
    m.drape("paving_slab", sbox(*FORE), .14, 3.0)
    # ---- worn paths: gravel just above the grass patches the terrain draws (dz .06)
    for a, b in PATHS:
        g = _clip(LineString([a, b]).buffer(1.1, cap_style=2), cell)
        if not g.is_empty: m.drape("gravel", g, .085, 2.0)
    # ---- sand pit with a low timber edge in the south school yard
    m.drape("sand", sbox(*SAND), .09, 3.0)
    # ---- two flower beds by the entrance: brick edge, soil inside
    for x0, y0, x1, y1 in BEDS:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        gz = float(ground(cx, cy))
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        hole = [(x0 + .16, y0 + .16), (x1 - .16, y0 + .16), (x1 - .16, y1 - .16), (x0 + .16, y1 - .16)]
        m.prism("brick", ring, gz - .05, gz + .34, [hole])
        m.drape("soil", sbox(x0 + .16, y0 + .16, x1 - .16, y1 - .16), .12, 1.0)
    # ---- flag pole on a concrete pad in the middle of the forecourt
    fx, fy = FLAG
    gz = float(ground(fx, fy))
    m.prism("concrete", [(fx - .7, fy - .7), (fx + .7, fy - .7), (fx + .7, fy + .7), (fx - .7, fy + .7)], gz - .05, gz + .16)
    m.tube("metal_dark", [(fx, fy, gz + .16), (fx, fy, gz + 5.6)], .055, 6, "#9aa0a2")
    m.box("metal", (fx, fy, gz + 5.66), (.16, .05, .16), color="#c8cbcc")
    # ---- gravel pads under the two river-bank benches
    for x, y in BANK:
        m.drape("gravel", sbox(x - 1.1, y - .8, x + 1.1, y + .8), .10, 1.5)


def place(cell):
    sf = surfaces(cell)
    gz = lambda x, y, k: float(ground(x, y)) + {"pavement": .13, "path_paved": .13, "cycleway": .13,
                                                "path_unpaved": .02, "grass": .06, "yard": .06,
                                                "playground": .06, "flowerbed": .06, "parking": .0,
                                                "bare": .0}.get(k, .06)
    def z(x, y):
        return gz(x, y, _cls(sf, x, y) or "grass")
    zf = lambda x, y: float(ground(x, y)) + .14          # top of the forecourt paving
    # a bench on the forecourt facing the entry path, a bin by the school door
    yield "furniture/bench_iron", 3262.0, 3107.0, zf(3262.0, 3107.0), 180.0, 1.0
    yield "furniture/bin_steel", 3257.6, 3101.9, zf(3257.6, 3101.9), r_rot(cell, "bin0"), 1.0
    # bike rack and bins at the school gate
    yield "furniture/bike_rack", 3259.5, 3126.5, z(3259.5, 3126.5), 90.0, 1.0
    yield "furniture/bin_steel", 3260.5, 3124.0, z(3260.5, 3124.0), r_rot(cell, "bin1"), 1.0
    # shrubs in the two flower beds, standing on the soil
    for bi, (x0, y0, x1, y1) in enumerate(BEDS):
        rr = rng(cell, "bed", bi)
        for k in range(4):
            x = x0 + .5 + (x1 - x0 - 1.0) * (k + rr.random() * .6) / 3.5
            y = (y0 + y1) / 2 + rr.uniform(-.15, .15)
            yield "trees/" + ("shrub" if rr.random() < .6 else "shrub_b"), x, y, float(ground(x, y)) + .12, rr.uniform(0, 360), .8 + .4 * rr.random()
    # bollards keeping cars off the forecourt and the footway
    y = BOLL[1]
    while y <= BOLL[2]:
        yield "furniture/bollard", BOLL[0], y, z(BOLL[0], y), 0.0, 1.0
        y += 2.2
    # bus stop on Rakovski: bench and a bin on the pavement, facing the road
    yield "furniture/bench_iron", STOP[0], STOP[1], z(*STOP), 270.0, 1.0
    yield "furniture/bin_steel", STOP[0] - .4, STOP[1] + 2.6, z(STOP[0] - .4, STOP[1] + 2.6), r_rot(cell, "bin3"), 1.0
    # school yard: swing, slide and a table round the sand pit
    yield "furniture/swing", 3233.0, 3078.0, z(3233.0, 3078.0), 20.0, 1.0
    yield "furniture/slide", 3238.0, 3079.5, z(3238.0, 3079.5), 200.0, 1.0
    yield "furniture/picnic_table", 3225.5, 3080.0, z(3225.5, 3080.0), 65.0, 1.0
    # garage co-op court: a bin by the lane between the rows
    yield "furniture/bin_steel", 3380.0, 3160.0, z(3380.0, 3160.0), r_rot(cell, "bin4"), 1.0
    # river bank under the trees
    for i, (x, y) in enumerate(BANK):
        yield "furniture/bench", x, y, z(x, y), 270.0, 1.0


def r_rot(cell, key):
    return rng(cell, key).uniform(0, 360)