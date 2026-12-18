"""c27_28 - the park forest north of the complex: gravel pads under the
drinking fountain and the artwork, a yard around the keeper's hut, and the few
benches the map does not carry but a park needs."""
import math
from shapely.geometry import Polygon, LineString, box as sbox
from shapely.ops import unary_union
from ks import ground, rng
from ks import roads as RO

GRAVEL = "#c9c3b6"
STONE = "#a9a294"

HUT = [(3795.98, 4187.81), (3792.15, 4190.48), (3788.12, 4184.75), (3791.95, 4182.08)]
FOUNT = (3762.9, 4106.9)
ART = (3792.4, 4167.2)


def _box(cell):
    from ks.data import D
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return sbox(x0 - 2, y0 - 2, x1 + 2, y1 + 2)


def _circle(cx, cy, r, n=20):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def build(cell, m, lod):
    if cell != "c27_28":
        return
    r = rng(cell, "park")
    clip = _box(cell)

    # ---- gravel pad at the drinking fountain
    pad = Polygon(_circle(*FOUNT, 1.8)).intersection(clip)
    m.drape("gravel", pad, .03, 2, GRAVEL)

    # ---- the artwork: gravel clearing with a low stone kerb ring
    clear = Polygon(_circle(*ART, 2.2)).intersection(clip)
    m.drape("gravel", clear, .03, 2, GRAVEL)
    if lod == 0:
        g = ground(*ART)
        m.prism("stone", _circle(*ART, 1.5, 20), g - .1, g + .28, [_circle(*ART, 1.25, 20)], color=STONE)

    # ---- yard around the keeper's hut at the aleia entrance
    yard = Polygon(HUT).buffer(1.6).difference(Polygon(HUT).buffer(.15)).intersection(clip)
    if not yard.is_empty:
        m.drape("gravel", yard, .03, 2, GRAVEL)


def place(cell):
    if cell != "c27_28":
        return
    spots = [("furniture/bench", 3760.9, 4105.2, 40),
             ("furniture/bench", 3789.6, 4165.0, 45),
             ("furniture/bench_iron", 3785.0, 4180.0, 235),
             ("furniture/bin_steel", 3764.8, 4108.6, 0)]
    for n, x, y, rot in spots:
        if RO.in_lane(x, y, .3):
            q = RO.push_out(x, y, .6)
            if q is None:
                continue
            x, y = q
        yield n, x, y, ground(x, y), rot, 1.0