"""c34_23: Hadzhi Dimitar, north band - the two parks, the church and the last courts.

The west park (north of bl.116) is an empty lawn on the map even though the data
names the Хаджи Димитър statue standing in it: this file drapes the park paths and
the paved plaza the statue needs (furniture.place puts the figure itself there),
adds flowerbeds and benches, gives the east park a loop around the chitalishte,
paves the church forecourt, the Чичибургер terrace and the court between bl.120
and bl.119 with its mapped playground.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = 0.10          # yard .04, grass .06, pavement .13 -> desire lines sit on top
PLAZA_DZ = 0.11
SAND_DZ = 0.09
EXCL = ("pavement", "path_paved", "path_unpaved", "carriageway", "parking",
        "building", "water", "cycleway", "steps", "tram_bed")


def _excl(cell):
    s = surfaces(cell)
    gs = [s[k] for k in EXCL if s.get(k) is not None]
    return shapely.union_all(gs) if gs else Polygon()


def _clip(cell, g):
    return g.intersection(cell_box(cell)).difference(_excl(cell))


def _paths(m, cell, segs, width=2.2, dz=PATH_DZ, step=4):
    g = shapely.union_all([LineString(p).buffer(width / 2, cap_style="round") for p in segs])
    g = _clip(cell, g)
    if not g.is_empty and g.area > 1:
        m.drape("paving_slab", g, dz, step)


def _disc(m, cell, x, y, r, mat="paving_slab", dz=PLAZA_DZ, step=4):
    g = _clip(cell, Point(x, y).buffer(r, resolution=16))
    if not g.is_empty and g.area > 1:
        m.drape(mat, g, dz, step)


def _sandbox(m, x, y, w=7.0, d=5.0, rot=0):
    """Sand mat with a low timber edge, so it reads as a playground from afar."""
    r = math.radians(rot)
    ca, sa = math.cos(r), math.sin(r)
    ring = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
            ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    m.drape("sand", Polygon(ring), SAND_DZ, 4)
    t, h = .12, .16
    for (ux, uy, lx, ly) in ((0, -d / 2, w + t, t), (0, d / 2, w + t, t),
                             (-w / 2, 0, t, d + t), (w / 2, 0, t, d + t)):
        cx, cy = x + ux * ca - uy * sa, y + ux * sa + uy * ca
        z = float(ground(cx, cy))
        m.box("wood", (cx, cy, z + h / 2 - .02), (lx, ly, h), rot, "#8a6f52")


def build(cell, m, lod):
    if cell != "c34_23":
        return
    step = 4 if lod == 0 else 16
    # ---- west park: main walk, statue plaza, spurs
    segP = [[(5004, 3180), (5092, 3180)],
            [(5063, 3178), (5063, 3187)],
            [(5030, 3178), (5030, 3199)],
            [(5078, 3178), (5078, 3196)]]
    # ---- east park: from the bus stop round the chitalishte
    segE = [[(5116, 3197), (5138, 3190), (5157, 3186)],
            [(5157, 3186), (5157, 3164), (5198, 3162)],
            [(5180, 3163), (5180, 3168)]]
    # ---- church forecourt walk
    segC = [[(5168, 3082), (5177, 3082)]]
    # ---- court between bl.120 and bl.119, with the mapped playground
    segW = [[(5028, 3051), (5070, 3051)],
            [(5040, 3034), (5040, 3062)],
            [(5058, 3036), (5058, 3060)]]
    _paths(m, cell, segP + segE + segC + segW, width=2.2, step=step)
    if lod == 0:
        _disc(m, cell, 5063, 3187, 5.5)                    # statue plaza
        _disc(m, cell, 5180, 3082, 4.5)                    # church forecourt
        _disc(m, cell, 5150.5, 3097, 3.2)                  # Chichiburger terrace apron
        # flowerbeds flanking the plaza (soil; shrubs planted in place())
        for fx, fy, fr in ((5051, 3191, 2.3), (5075, 3191, 2.0)):
            g = _clip(cell, Point(fx, fy).buffer(fr, resolution=12))
            if not g.is_empty:
                m.drape("soil", g, 0.085, 4)
        _sandbox(m, 5051, 3051, 8, 5.5, rot=3)


def place(cell):
    if cell != "c34_23":
        return
    box = cell_box(cell)

    def ok(x, y):
        return box.contains(Point(x, y)) and not R.in_lane(x, y, .4)

    # playground at the mapped POINT (5051, 3051)
    for nm, x, y, rot in (("swing", 5051, 3051, 15), ("slide", 5053.5, 3053, 195),
                          ("seesaw", 5048.5, 3049, 105)):
        if ok(x, y):
            yield "furniture/" + nm, x, y, float(ground(x, y)) + SAND_DZ, rot, 1.0
    # benches along the park walks (the statue itself is auto-placed by furniture)
    benches = [(5016, 3182.4, 270), (5032, 3182.4, 270), (5047, 3182.4, 270),
               (5080, 3182.4, 270), (5089, 3177, 90),
               (5138, 3187.6, 270), (5166, 3164.6, 90), (5190, 3164.6, 90),
               (5172.5, 3080, 0), (5052, 3042, 270), (5062, 3053.5, 90)]
    for i, (x, y, rot) in enumerate(benches):
        if not ok(x, y):
            continue
        nm = "furniture/bench" if i % 3 else "furniture/bench_iron"
        yield nm, x, y, float(ground(x, y)) + .11, rot, 1.0
    # bins, bike racks, picnic tables at the fast-food terrace
    for nm, x, y, rot, dz in (
            ("furniture/bin_steel", 5048.5, 3183.5, 0, .11),
            ("furniture/bin_steel", 5155, 3186, 0, .11),
            ("furniture/bike_rack", 5174, 3088, 90, .11),
            ("furniture/bike_rack", 5175.5, 3088, 90, .11),
            ("furniture/picnic_table", 5149.5, 3095.5, 20, .11),
            ("furniture/picnic_table", 5149.5, 3099.5, -15, .11),
            ("furniture/bench", 5152.5, 3097.5, 180, .11),
            ("furniture/bin_steel", 5140, 3188, 0, .11)):
        if ok(x, y):
            yield nm, x, y, float(ground(x, y)) + dz, rot, 1.0
    # shrubs in the two plaza flowerbeds
    for fx, fy, fr in ((5051, 3191, 2.3), (5075, 3191, 2.0)):
        r = rng(fx, fy, "bed")
        for k in range(5):
            a = r.uniform(0, 2 * math.pi); rr = fr * math.sqrt(r.random()) * .7
            x, y = fx + rr * math.cos(a), fy + rr * math.sin(a)
            if ok(x, y):
                yield "trees/shrub" if k % 2 else "trees/shrub_b", x, y, \
                    float(ground(x, y)) + .085, r.uniform(0, 360), .55 + .25 * r.random()