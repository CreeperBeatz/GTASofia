"""c59_-8 - the Koflex Frigo logistics warehouse (former Druzhba industry) and its
paved forecourt, plus the row of old workers' houses and yard sheds at the south end.

The forecourt gets truck ruts, a transformer hut and bins by the door; the houses get a
concrete apron, a clothes line and a bench; a worn track links the sheds to the dirt road.
"""
import math
import shapely
from shapely.geometry import Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R


def _worn(m, pts, w, mat="gravel", dz=0.03, color="#c9c5bb"):
    m.ribbon(mat, pts, w, lambda xs, ys: ground(xs, ys) + dz, color)


def _patch(m, ring, mat, dz, color):
    m.drape(mat, Polygon(ring), dz, 2.0, color)


def _rut(m, pts, w=2.6):
    """Dark worn wheel ruts of trucks on the old concrete apron.
    Ruts sit at +0.10/+0.12, clear of the grass (+0.06) and the building aprons (+0.08)."""
    m.ribbon("asphalt_old", pts, w, lambda xs, ys: ground(xs, ys) + 0.10, "#c9c9c7")
    m.ribbon("asphalt_old", pts, w * 0.42, lambda xs, ys: ground(xs, ys) + 0.12, "#b4b4b2")


def _stain(m, r, x, y, rad, color):
    """A flat, slightly irregular oil/dirt stain on the apron (drape at +0.10)."""
    pts = []
    for i in range(7):
        a = i / 7 * 2 * math.pi
        rr = rad * r.uniform(.7, 1.25)
        pts.append((x + math.cos(a) * rr * 1.4, y + math.sin(a) * rr))
    m.drape("gravel", Polygon(pts), 0.10, 1.5, color)


def _hut(m, x, y, rot=-90.0):
    """Small concrete transformer hut (KTP) with a steel door; rot sets the door direction."""
    z = ground(x, y)
    w, d, h = 2.4, 1.8, 2.3
    m.box("concrete", (x, y, z + h / 2), (w, d, h), rot=rot, color="#a9a59a")
    a = math.radians(rot)
    dx, dy = math.sin(a), -math.cos(a)                      # outward normal of the door face
    px, py = math.cos(a), math.sin(a)                       # direction along the door face
    cx, cy = x + dx * (d / 2 + .02), y + dy * (d / 2 + .02)
    m.quad("metal_dark",
           (cx - px * .45, cy - py * .45, z + .05),
           (cx + px * .45, cy + py * .45, z + .05),
           (cx + px * .45, cy + py * .45, z + 1.85),
           (cx - px * .45, cy - py * .45, z + 1.85), color="#5d6266")
    m.box("concrete", (x, y, z + h + .09), (w + .3, d + .3, .18), rot=rot, color="#8f8c84")


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "stains")
    # ------------- warehouse forecourt: truck ruts -------------
    # The service road zig-zags along the Koflex wall; the trucks wear two parallel
    # ruts in the industrial strip on either side of it, and the loading court where
    # the strip widens out east of the road, in front of the building's north arm.
    _rut(m, [(10019, -3192), (10023, -3182), (10026, -3174), (10029, -3166), (10033, -3158),
             (10036, -3150), (10040, -3142), (10043, -3134), (10046, -3127)])
    _rut(m, [(10028, -3192), (10031, -3182), (10034, -3174), (10038, -3166), (10042, -3158),
             (10046, -3150), (10050, -3142), (10052, -3138), (10057, -3133), (10063, -3127),
             (10069, -3122)])
    if lod == 0:
        # a worn gravel footpath across the court, from the road to the hut
        _worn(m, [(10046, -3128), (10052, -3130), (10058, -3131), (10061.5, -3128)], 1.4, "gravel", 0.10, "#b5b1a5")
        # transformer hut in the court, door to the service road
        _hut(m, 10064.0, -3127.0)
        # oil and dirt stains where trucks stood and leaked (clear of the ruts)
        for (sx, sy, sr, sc) in ((10036, -3160, 1.6, "#918d84"), (10043, -3150, 1.3, "#9b968b"),
                                 (10055, -3124, 2.0, "#8f8b82"), (10066, -3130, 1.6, "#98938a")):
            _stain(m, r, sx, sy, sr, sc)

    # ------------- the houses and sheds at the south end -------------
    if lod == 0:
        # concrete apron in front of the long house (door side to the service road)
        _patch(m, [(10060, -3100.5), (10080, -3100.5), (10080, -3097.5), (10060, -3097.5)],
               "concrete", 0.10, "#a5a29a")
        # worn track from the apron past the sheds to the dirt road
        _worn(m, [(10062, -3097), (10056, -3094), (10050, -3090), (10046, -3082)], 1.5, "gravel", 0.09, "#c6c2b6")


def place(cell):
    g = ground
    # bench by the house, in the grass west of it
    yield "furniture/bench_iron", 10054.0, -3097.0, g(10054.0, -3097.0) + 0.07, 115, 1.0
    # bins by the house apron and by the warehouse corner
    yield "furniture/bin_steel", 10061.0, -3099.0, g(10061.0, -3099.0) + 0.10, 0, 1.0
    yield "furniture/container", 10104.0, -3132.0, g(10104.0, -3132.0) + 0.10, 15, 1.0
    yield "furniture/container_green", 10071.0, -3125.0, g(10071.0, -3125.0) + 0.10, 20, 1.0