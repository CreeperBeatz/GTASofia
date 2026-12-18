"""c56_10: a pond park squeezed between the ring-road noises and two construction sites.
The generic modules leave the park bare: a worn footpath along the pond banks, a couple of
benches turned to the water, bins, a picnic table by the fountain; on the building sites a
gravel lay-down with pipes and pallets and the odd container.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from ks import D, ground, rng, surfaces
from ks import roads as R

BLOCK = ("carriageway", "pavement", "building", "steps", "tram_bed", "cycleway")
WATER = "water"


def _sf(cell):
    return surfaces(cell)


def _clear(sf, x, y, pad=0.5, block=BLOCK):
    p = Point(x, y).buffer(pad, quad_segs=8) if pad > 0 else Point(x, y)
    for k in block:
        g = sf.get(k)
        if g is not None and g.intersects(p):
            return False
    return True


def _dry(sf, x, y, pad=0.6):
    """not in the water, not on a road, not in a building"""
    p = Point(x, y).buffer(pad, quad_segs=8)
    for k in ("water", "carriageway", "building", "pavement"):
        g = sf.get(k)
        if g is not None and g.intersects(p):
            return False
    return True


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    r = rng(cell, "park")

    # ---- worn footpath: from the parking edge by the fountain along the pond's
    #      south bank, up the east side; benches stand along it
    pts = [(9405, 452), (9410, 445), (9418, 440), (9426, 436), (9434, 430),
           (9440, 424), (9444, 416), (9442, 408), (9434, 406), (9424, 408)]
    good = [(x, y) for x, y in pts if _dry(sf, x, y, .5)]
    if len(good) > 2:
        m.ribbon("soil", good, 1.2, lambda xs, ys: ground(xs, ys) + 0.03, color="#a29174")
    # short branch to the fountain
    pts = [(9406, 446), (9406, 441), (9408, 436)]
    good = [(x, y) for x, y in pts if _dry(sf, x, y, .4)]
    if len(good) > 1:
        m.ribbon("soil", good, 1.0, lambda xs, ys: ground(xs, ys) + 0.03, color="#a29174")

    # ---- construction lay-down north of the big site: gravel pad, pipe stack, pallets
    pad = box(9444, 552, 9482, 588)
    for b in D.buildings:
        if b.cell == cell:
            pad = pad.difference(Polygon(b.ring).buffer(1.0))
    for rd in D.in_cell("roads", cell):
        pad = pad.difference(LineString(rd["pts"]).buffer(rd.get("width", 4) / 2 + .5))
    if not pad.is_empty and pad.area > 30:
        m.drape("gravel", pad, 0.02, step=4.0)
        ang = math.radians(-16.5)
        ca, sa = math.cos(ang), math.sin(ang)
        z = float(ground(9462, 566))
        for du, dz in ((-.36, .35), (.36, .35), (0, .96)):    # pipe stack: two below, one on top
            xx, yy = 9462 + du * ca, 566 + du * sa
            m.tube("concrete", [(xx - 2.5 * ca, yy - 2.5 * sa, z + dz),
                                (xx + 2.5 * ca, yy + 2.5 * sa, z + dz)], .35, 8, "#a9a59b")
        for px, py in ((9472, 560), (9474.5, 563.5)):        # two stacks of concrete blocks
            z0 = float(ground(px, py))
            m.box("concrete", (px, py, z0 + .225), (1.0, .8, .45), -16, "#b0aca2")
            m.box("concrete", (px, py, z0 + .675), (1.0, .8, .45), -16, "#a6a298")


def place(cell):
    sf = _sf(cell)
    r = rng(cell, "park2")

    # ---- benches turned to the water, bins at the path bends
    for nm, x, y, rot, sc in (
        ("furniture/bench_iron", 9449, 431, 180, 1.0),      # east bank, facing the pond
        ("furniture/bench", 9437, 405, 75, 1.0),            # south bank, facing the water
        ("furniture/bench_flat", 9420, 404, 80, 1.0),
        ("furniture/bin_steel", 9443, 424, 0, 1.0),
        ("furniture/bin_steel", 9424, 407, 0, 1.0),
        ("furniture/picnic_table", 9411, 438, 20, 1.0),
        ("furniture/bike_rack", 9415, 514, 90, 1.0),
    ):
        if _clear(sf, x, y, 0.5) and not R.in_lane(x, y, .2):
            yield nm, x, y, float(ground(x, y)) + .06, rot, sc

    # ---- building-site containers and bags on the lay-down
    for nm, x, y, rot in (("furniture/container", 9452, 572, -16),
                          ("furniture/container_green", 9459, 576, -16),
                          ("furniture/trashbag", 9456, 570, 40)):
        if _clear(sf, x, y, 0.8) and not R.in_lane(x, y, .3):
            yield nm, x, y, float(ground(x, y)) + .02, rot, r.uniform(.9, 1.05)