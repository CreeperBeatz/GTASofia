"""c58_11: the garage yard south of Prod. Tarakchiev: rows of carports, a small warehouse,
a kiosk by the bus stops, a power line crossing the lot. Details: worn gravel under and
between the carports where cars turn, a footpath from the bus shelter to the kiosk, bins
and a bench at the stops.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from ks import D, ground, rng, surfaces
from ks import roads as R

BLOCK = ("carriageway", "pavement", "building", "steps", "tram_bed", "cycleway")


def _sf(cell):
    return surfaces(cell)


def _clear(sf, x, y, pad=0.5, block=BLOCK):
    p = Point(x, y).buffer(pad, quad_segs=8) if pad > 0 else Point(x, y)
    for k in block:
        g = sf.get(k)
        if g is not None and g.intersects(p):
            return False
    return True


def _yard(cell, m, x0, y0, x1, y1, r):
    """worn gravel yard around a carport row: pad minus buildings and driving lanes"""
    pad = box(x0, y0, x1, y1)
    for b in D.buildings:
        if b.cell == cell:
            pad = pad.difference(Polygon(b.ring).buffer(0.8))
    for rd in D.in_cell("roads", cell):
        if rd["kind"] in ("carriageway", "service", "tertiary", "primary", "residential"):
            pad = pad.difference(LineString(rd["pts"]).buffer(rd.get("width", 4) / 2 + .4))
    if not pad.is_empty and pad.area > 20:
        m.drape("gravel", pad, 0.02, step=4.0)


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    r = rng(cell, "yard")

    # ---- worn gravel under the two carport rows and around the kiosk
    _yard(cell, m, 9870, 788, 9893, 800, r)          # north carport row
    _yard(cell, m, 9872, 754, 9888, 770, r)          # kiosk + carport by the footway
    _yard(cell, m, 9799, 730, 9821, 762, r)          # warehouse + carport at the west end

    # ---- worn path from the bus shelter east towards the kiosk footway
    pts = [(9843, 764), (9849, 762), (9855, 761), (9860, 762)]
    good = [(x, y) for x, y in pts if _clear(sf, x, y, .4, ("building", "carriageway", "pavement", "steps"))]
    if len(good) > 1:
        m.ribbon("soil", good, 1.1, lambda xs, ys: ground(xs, ys) + 0.03, color="#a29174")


def place(cell):
    sf = _sf(cell)
    r = rng(cell, "stops")

    # ---- bins and a bench at the two bus stops; the shelters come from the generic module
    for p in D.points.get("bus_stop", ()):
        if p.get("cell") != "c58_11":
            continue
        x, y = p["x"], p["y"]
        bx, by = x + 2.2, y + 1.2
        if _clear(sf, bx, by, 0.4) and not R.in_lane(bx, by, .2):
            yield "furniture/bin_steel", bx, by, float(ground(bx, by)) + .05, r.uniform(0, 360), 1.0
        sx, sy = x - 1.5, y + 1.8
        if _clear(sf, sx, sy, 0.5) and not R.in_lane(sx, sy, .2):
            yield "furniture/bench_iron", sx, sy, float(ground(sx, sy)) + .05, 90.0, 1.0

    # ---- a bin and a bike rack by the kiosk door side
    for nm, x, y, rot in (("furniture/bin_steel", 9878, 756, 0),
                          ("furniture/bike_rack", 9882, 755, 90),
                          ("furniture/bin_steel", 9812, 745, 0)):
        if _clear(sf, x, y, 0.4) and not R.in_lane(x, y, .2):
            yield nm, x, y, float(ground(x, y)) + .05, rot, 1.0