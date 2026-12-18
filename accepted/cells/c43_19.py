"""c43_19 — school + co-op blocks + the Slatinska reka bridge end of Suhata reka.
Buildings: OУ "Васил Левски" (124) with its front lawn to ul. Batunya, brick co-op blocks
bl. 1-11, panel bl. 108, a factory by the river. What the generic modules leave empty:
  - the school front lawn: flag pole, worn paths from the pavement to the gate and the
    entrance, benches by the facade, bike racks, a drinking fountain,
  - the bridge approach by the river: a bench and a bin at the bus stop on ул. Бесарабия,
    a river-facing bench on the west bank.
All sizes in metres; deterministic."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m) ------------------------------------------------------------------
POLE_H = 11.0           # flag pole
FLAG_W, FLAG_H = 2.4, 0.86        # Bulgarian tricolor, hanging slightly from the truck
PATH_W = 1.3            # worn school path
FLAG_XY = (6818.0, 2221.0)        # on the front lawn, in line with the entrance axis
SCHOOL_S = Polygon(D.by_id["w166204893"].ring)

BLOCKERS = ("building", "carriageway", "tram_bed", "water", "cycleway")


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and g.contains(p):
            return k
    return None


def _free(sf, x, y):
    if R.in_lane(x, y):
        return False
    return _cls(sf, x, y) in ("grass", "yard", "pavement", "path_paved", "path_unpaved", "parking", "bare")


def _flag(m, x, y):
    """steel flag pole with the tricolor at the top, flag reaching out to the east"""
    z = float(ground(x, y))
    m.tube("metal", [(x, y, z - 0.1), (x, y, z + POLE_H)], np.linspace(0.10, 0.055, 2), sides=8)
    m.revolve("metal", [(0.0, 0.0), (0.09, 0.0), (0.12, 0.10), (0.0, 0.22)], (x, y, z + POLE_H - 0.05), sides=8)
    zt = z + POLE_H - 0.30
    # three equal bands, white / green / red top to bottom; the free end dips a little
    for k, col in enumerate(("#e8e6e0", "#3f7a4d", "#d0402e")):
        za, zb = zt - (k + 1) * FLAG_H / 3, zt - k * FLAG_H / 3
        dip = 0.05 * k
        m.quad("fabric", (x + 0.05, y, za), (x + 0.05 + FLAG_W, y + 0.12, za - dip),
               (x + 0.05 + FLAG_W, y + 0.12, zb - dip), (x + 0.05, y, zb), color=col)


def build(cell, m, lod):
    if lod > 0:
        return                      # the lawn details read only up close
    sf = surfaces(cell)
    r = rng(cell, "cell")
    bx = D.cells[cell]["bounds"]
    inside = shapely.box(bx[0] - 1, bx[1] - 1, bx[2] + 1, bx[3] + 1)
    zpath = lambda xs, ys: ground(xs, ys) + 0.09

    # ---- school front lawn: worn paths ------------------------------------------
    # from the pavement along Batunya up to the pole, then on to the school wall
    # (gravel, not soil: the soil texture renders much darker than sunlit grass)
    fx, fy = FLAG_XY
    m.ribbon("gravel", [(fx, 2209.3), (fx, fy - 0.6)], PATH_W, zpath)
    m.ribbon("gravel", [(fx, fy + 0.6), (fx, 2235.6)], PATH_W, zpath)
    # flag pole itself (lod 0 only; from far it is a thin line anyway)
    _flag(m, fx, fy)

    # ---- a few worn shortcuts across the lawn where people actually walk --------
    for (p, q) in (((6806.0, 2210.0), (6807.5, 2234.0)), ((6832.0, 2210.0), (6830.0, 2234.0))):
        if _free(sf, *p) and _free(sf, *q):
            m.ribbon("gravel", [p, q], 0.9, zpath)


def place(cell):
    sf = surfaces(cell)
    z = lambda x, y: float(ground(x, y)) + (0.13 if _cls(sf, x, y) == "pavement" else 0.0)
    out = []
    # school front: benches facing the lawn, bikes, water
    for name, x, y, rot in (
        ("furniture/bench", 6806.0, 2233.6, -90),
        ("furniture/bench", 6830.0, 2233.6, -90),
        ("furniture/bike_rack", 6837.0, 2232.0, 0),
        ("furniture/bike_rack", 6839.2, 2232.0, 0),
        ("furniture/drinking_fountain", 6802.5, 2234.6, 180),
        ("furniture/info_board", 6812.0, 2222.5, 180),
    ):
        if _free(sf, x, y) and not SCHOOL_S.buffer(-0.3).covers(Point(x, y)):
            out.append((name, x, y, round(z(x, y), 2), rot, 1.0))
    # bus stop on ул. Бесарабия by the bridge: a bench and a bin out of the wind
    for name, x, y, rot in (
        ("furniture/bench", 6929.5, 2340.5, 180),
        ("furniture/bin_steel", 6932.0, 2338.6, 0),
    ):
        if _free(sf, x, y):
            out.append((name, x, y, round(z(x, y), 2), rot, 1.0))
    # river-facing bench on the west bank near the bridge
    for name, x, y, rot in (("furniture/bench", 6876.5, 2341.0, 0),):
        if _free(sf, x, y):
            out.append((name, x, y, round(z(x, y), 2), rot, 1.0))
    yield from out