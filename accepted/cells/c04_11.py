"""c04_11 - the wood above the depot, the Житница ravine bridge and the
allotment gardens north of it.

What this cell file draws:
  - worn dirt footpaths: bus stop -> through the grass -> into the wood,
    the track to the two village houses, stubs from the garden gate
  - soil beds and dry-grass patches inside the fenced garden plots
  - gravel pads at the two waste-disposal points and at the construction site
  - a site fence along the construction plot's street side
  - place(): benches by the bus stop and on the wood path, a bin, containers

Everything is draped on ground(x, y); paths stand 0.09 above the grass the
areas module lays at 0.06."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng
from ks import roads as RO

CELL = "c04_11"
PATH_DZ = .09
BED_DZ = .10

# worn footways: from the bus stop (-876, 627) west through the grass into the
# wood, then north along its edge; and the spur up to the two houses
PATHS = [
    [(-874, 628), (-884, 632), (-897, 636), (-910, 641), (-924, 646), (-938, 650),
     (-952, 654), (-966, 660), (-977, 668), (-984, 680), (-986, 694), (-981, 708), (-972, 720)],
    [(-872, 630), (-866, 641), (-860, 652), (-855, 663), (-850, 672), (-847, 676)],
    [(-938, 650), (-944, 662), (-948, 676), (-946, 690)],
]
GARDENS = [(-884, 762, -838, 806)]          # fenced plot block, gate at (-871, 788)

def _path(m, pts, wd, dz, mat, color=None, step=2.5):
    g = LineString(pts).buffer(wd, cap_style=2, join_style=1)
    m.drape(mat, g, dz, step, color)

def build(cell, m, lod):
    r = rng(CELL, "park")
    step = 2.5 if lod == 0 else 5.
    # --- worn footpaths through grass and wood
    for pts in PATHS:
        _path(m, pts, .8, PATH_DZ, "soil", step=step)
    # the wood-floor continuation reads as needles, not dirt
    _path(m, [(-977, 668), (-984, 680), (-986, 694), (-981, 708), (-972, 720)], .95, PATH_DZ + .005, "leaves_ground", step=step)
    # --- gravel pads at the waste points
    for p in D.points.get("waste_disposal", []):
        x, y = p["x"], p["y"]
        if not (D.cells[CELL]["bounds"][0] <= x <= D.cells[CELL]["bounds"][2] and D.cells[CELL]["bounds"][1] <= y <= D.cells[CELL]["bounds"][3]): continue
        m.drape("gravel", Polygon([(x - 2.6, y - 1.8), (x + 2.6, y - 1.8), (x + 2.6, y + 1.8), (x - 2.6, y + 1.8)]), .09, 2.)
    # --- garden plots: soil beds in rows, dry grass between
    gx0, gy0, gx1, gy1 = GARDENS[0]
    beds = []
    for gy in np.arange(gy0 + 6, gy1 - 4, 7.5):
        for gx in np.arange(gx0 + 5, gx1 - 4, 6.5):
            x = gx + r.uniform(-1.2, 1.2); y = gy + r.uniform(-1., 1.)
            if math.dist((x, y), (-871, 788)) < 6: continue          # keep the gate clear
            if r.random() < .25: continue
            w = r.uniform(1.4, 2.); L = r.uniform(4.5, 7.)
            ang = r.uniform(-14, 14)
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            ring = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
                    [(-L / 2, -w / 2), (L / 2, -w / 2), (L / 2, w / 2), (-L / 2, w / 2)]]
            m.drape("soil", Polygon(ring), BED_DZ, 1.5, r.choice(["#6e5c46", "#75634c", "#665442"]))
            beds.append(ring)
            if lod == 0 and r.random() < .6:                          # a couple of rows per bed
                for k in (-.25, .25):
                    p0 = (x - L / 2 * ca + k * w * sa, y - L / 2 * sa - k * w * ca)
                    p1 = (x + L / 2 * ca + k * w * sa, y + L / 2 * sa - k * w * ca)
                    _path(m, [p0, p1], .12, BED_DZ + .02, "grass_dry", step=1.)
    # paths from the gate into the plots
    for pts in ([(-871, 788), (-860, 790), (-846, 792)], [(-871, 788), (-881, 786), (-884, 778)],
                [(-871, 788), (-869, 776), (-866, 766)]):
        _path(m, pts, .7, PATH_DZ, "soil", step=step)
    if lod: return
    # --- construction site (w1307201361, half of it west of the cell edge)
    b = D.by_id["w1307201361"]
    ring = shapely.Polygon(b["ring"])
    box = shapely.box(*D.cells[CELL]["bounds"])
    pad = ring.buffer(7.).intersection(box)
    m.drape("gravel", pad, .085, 3.)
    # site fence: posts + mesh along the two street-facing sides inside the cell
    fence = [((-1000, 640.5), (-983, 644.)), ((-983, 644.), (-979.5, 652.))]
    for (p, q) in fence:
        L = math.dist(p, q); n = max(2, int(L / 2.5))
        prev = None
        for i in range(n + 1):
            t = i / n
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            z = ground(x, y)
            m.tube("metal", [(x, y, z), (x, y, z + 1.9)], .04, 5, "#6a6d66")
            if prev:
                m.quad("flat", (*prev, prev[2] + 1.75), (*prev, prev[2] + .25), (x, y, z + .25), (x, y, z + 1.75),
                       color="#8f9498")
            prev = (x, y, z)

def place(cell):
    yield "furniture/bench_iron", -877., 632., ground(-877., 632.), 118., 1.0
    yield "furniture/bench_iron", -881.5, 625.5, ground(-881.5, 625.5), 128., 1.0
    yield "furniture/bench", -901., 638., ground(-901., 638.), 250., 1.0
    yield "furniture/bin_steel", -873.6, 627.6, ground(-873.6, 627.6), 0., 1.0
    yield "furniture/container", -957.5, 646.5, ground(-957.5, 646.5), 8., 1.0
    yield "furniture/container_green", -987., 641.5, ground(-987., 641.5), 12., 1.0