"""c36_18 - the big junction: tram bridge, school, impound car park, the fuel station on
Гълъбец, a car wash and the 8-floor Гълъбец 5 with shops at the street. Detail: the fuel
forecourt (islands with pumps, a plain price pylon - no brand), planters with flowers on
the shop pavement of Гълъбец 5, a couple of benches and bins there."""
import math
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c36_18"

FLOWERS = ("#a86a72", "#c2a25a", "#9a6a92", "#c07850", "#b8b06a")     # dusty, not neon


# ---------------------------------------------------------------- helpers (copied, standalone)
def clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: a coloured flower clump."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        a, b = (x - dx, y - dy, z), (x + dx, y + dy, z)
        c, d = (x + dx, y + dy, z + h), (x - dx, y - dy, z + h)
        m.quad("plastic", a, b, c, d, color=color)
        m.quad("plastic", a, d, c, b, color=color)


def planter(m, x, y, w, h, rot, lod, r):
    """A low kerbed flower bed standing on the pavement (kerb 18 cm above it)."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    ring = [(x + ca * u - sa * v, y + sa * u + ca * v)
            for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    poly = Polygon(ring).intersection(cell_box(CELL))
    if poly.is_empty: return
    m.drape("soil", poly, .20, 4)
    m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, .18), (-.05, .18)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys) + .10, caps=False)   # base sinks into the pavement
    if lod: return
    inner = poly.buffer(-.25)
    x0, y0, x1, y1 = inner.bounds
    if x1 <= x0 or y1 <= y0: return
    for _ in range(max(10, int(w * h * 4))):
        cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
        if not inner.contains(Point(cx, cy)): continue
        clump(m, cx, cy, ground(cx, cy) + .20, r.uniform(.22, .42), r.uniform(.14, .26), r.choice(FLOWERS))


def pylon(m, x, y, rot=0.0):
    """A plain price pylon at the forecourt entry: grey column, dark head. No text, no brand."""
    z = ground(x, y) + .05
    m.box("concrete", (x, y, z + .10), (1.3, .55, .20), rot, color="#9a958c")
    m.box("metal", (x, y, z + .20 + 1.85), (.95, .38, 3.7), rot, color="#b9bdbe")
    m.box("metal_dark", (x, y, z + .20 + 3.7 + .10), (1.05, .44, .20), rot, color="#4a4d50")
    m.box("sign", (x, y, z + 2.6), (1.0, .46, .8), rot, color="#6a6f72")     # blank dark panel


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    r = rng(CELL, "detail")

    # --- the fuel station (w246149577): a plain price pylon by the entry. The canopy
    #     footprint belongs to the building, so no pumps may stand under it here.
    if lod == 0:
        pylon(m, 5538.0, 2094.0, rot=90.0)

    # --- planters on the shop pavement of Гълъбец 5 (w299101355, shops face the street)
    for x in (5403.0, 5412.0, 5421.0):
        planter(m, x, 2008.6, 5.5, 1.4, 0.0, lod, r)


def place(cell):
    sf = surfaces(cell)

    def z_of(x, y, pave=False):
        z = ground(x, y)
        if pave:
            for c, g in sf.items():
                if g is not None and not g.is_empty and c in ("pavement", "path_paved") and g.contains(Point(x, y)):
                    return z + .13
        return z

    # benches and a bin on the shop front of Гълъбец 5
    for name, x, y, rot in (("furniture/bench", 5407.5, 2008.8, -90.0),
                            ("furniture/bench_iron", 5416.5, 2008.8, -90.0),
                            ("furniture/bin_steel", 5425.5, 2008.4, 0.0)):
        yield name, x, y, z_of(x, y, pave=True), rot, 1.0