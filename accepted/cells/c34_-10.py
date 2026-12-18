"""c34_-10: the south half of the NSA sports grounds - tennis and beach-volleyball
courts, the big circular fountain in its plaza, the Vasil Levski monument on its
paved circle, the two-storey sport hall and the four-storey retail block at the east
edge. Added: the fountain basin itself (the ground modules leave the pool empty),
paved monument and plaza circles, worn paths between everything, flag poles by the
sport hall and a paved apron in front of the shops."""
import math

import numpy as np
import shapely
from ks import D, ground, rng, surfaces

# --------------------------------------------------------------- helpers
# Cell files stand alone: these helpers are copied into each file, never imported.

def _rot_rect(cx, cy, w, d, rot):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [(cx + u * c - v * s, cy + u * s + v * c) for u, v in
            ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]


def _rect_area(cx, cy, w, d, rot):
    return shapely.geometry.Polygon(_rot_rect(cx, cy, w, d, rot))


def _circle_area(cx, cy, r, n=24):
    return shapely.geometry.Polygon(
        [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)])


def _path(m, pts, width, dz=.08, mat="gravel", color="#c9baa0"):
    # dz .08: above the grass drape (+.06), below the pads and plaza paving (+.12 and up);
    # tan tint so the worn path reads as dirt, not concrete
    m.ribbon(mat, pts, width, lambda xs, ys: ground(xs, ys) + dz, color=color)


def _pad(m, cx, cy, w, d, rot=0.0, dz=.13, mat="paving_slab", color=None):
    m.drape(mat, _rect_area(cx, cy, w, d, rot), dz, 2, color)


def _disc(m, mat, cx, cy, r, dz, color=None, n=24):
    ring = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    m.polygon(mat, ring, lambda xs, ys: ground(xs, ys) + dz, color=color)


def _ring_wall(m, mat, cx, cy, r_out, r_in, z0, z1, color=None, n=26):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    outer = [(cx + r_out * math.cos(a), cy + r_out * math.sin(a)) for a in t]
    inner = [(cx + r_in * math.cos(a), cy + r_in * math.sin(a)) for a in t]
    m.prism(mat, outer, z0, z1, holes=[inner], color=color)


def _flagpole(m, x, y, h=9.0):
    zg = ground(x, y)
    m.tube("metal", [(x, y, zg - .05), (x, y, zg + h)], .055, sides=6, color="#b9bcc0")
    zf = zg + h - .15
    for i, col in enumerate(("#e8e6e0", "#4a7a52", "#a84438")):     # white, green, red
        z0 = zf - (i + 1) * .30
        m.quad("fabric", (x, y, z0), (x + 1.5, y, z0), (x + 1.5, y, z0 + .30), (x, y, z0 + .30), col)


def _plaza_areas(cell):
    """The untagged plaza polygons around the fountain (west, east and north pieces),
    clipped to the cell box - the west piece reaches into the neighbouring cell."""
    out = []
    cb = shapely.box(*D.cells[cell]["bounds"])
    for a in D.in_cell("areas", cell):
        t = a.get("tags") or {}
        if any(k in t for k in ("sport", "landuse", "amenity", "leisure", "highway", "name", "surface")):
            continue
        g = a.get("geometry") or a.get("poly") or a.get("ring")
        if not g or len(g) < 4:
            continue
        poly = shapely.geometry.Polygon([(p[0], p[1]) for p in g])
        if not poly.intersects(cb):
            continue
        poly = poly.intersection(cb)
        if poly.is_empty or poly.geom_type != "Polygon":
            continue
        cx, cy = poly.centroid.x, poly.centroid.y
        if 4995 < cx < 5050 and -3482 < cy < -3420 and 80 < poly.area < 1500:
            out.append(poly)
    return out


# --------------------------------------------------------------- the cell
# Fountain plaza: the mapped areas leave a circular gap ~15 m across centred at
# (5027.0,-3464.5); the pool is built here as a raised concrete basin.
# Monument "Паметник на Васил Левски" at (5046.0,-3505.0) - the statue prop is placed
# automatically; its paved circle, kerb ring and benches are added here.
# Sport hall w170128783 ring west corner (5067.2,-3593.1); retail w170124627 is L-shaped
# with its shop front on the WEST wall at x~5168, y -3421..-3442; the service road runs
# north-south at x 5146.4, so the shops face a yard strip between road and wall.
# Beach-volley sand (5082..5110,-3479..-3435) and the tennis courts get their nets
# from the ground "areas" module.

FX, FY = 5027.0, -3464.5          # fountain centre
MX, MY = 5046.0, -3505.0          # monument

def build(cell, m, lod):
    # ---- fountain plaza paving (the mapped plaza pieces, on top of the grass)
    for poly in _plaza_areas(cell):
        m.drape("paving_slab", poly, .13, 2)
    # ---- the fountain: raised concrete basin, water, central pedestal
    g = ground(FX, FY)
    _ring_wall(m, "concrete", FX, FY, 7.55, 7.0, g - .05, g + .60, color="#b5b2aa")
    _disc(m, "water", FX, FY, 6.98, .40, color="#3a6076", n=26)
    m.prism("concrete", [(FX + .95 * math.cos(a), FY + .95 * math.sin(a))
                         for a in np.linspace(0, 2 * np.pi, 16, endpoint=False)],
            g - .05, g + 1.05, color="#b5b2aa")
    m.prism("concrete", [(FX + .55 * math.cos(a), FY + .55 * math.sin(a))
                         for a in np.linspace(0, 2 * np.pi, 14, endpoint=False)],
            g + 1.05, g + 1.40, color="#b0ada5")
    _disc(m, "water", FX, FY, .50, 1.36, color="#3a6076", n=14)
    # ---- monument circle: paving, kerb ring
    m.drape("paving_slab", _circle_area(MX, MY, 5.5), .13, 2)
    _ring_wall(m, "kerb", MX, MY, 5.75, 5.5, ground(MX, MY) - .05, ground(MX, MY) + .17,
               color="#c6c2b8")
    # ---- flag poles west of the sport hall
    for x, y in ((5064.0, -3596.0), (5066.0, -3599.0), (5068.5, -3601.5)):
        _flagpole(m, x, y)
    # ---- retail apron on the yard strip in front of the shop front, and worn paths
    _pad(m, 5158.5, -3431.5, 16.0, 9.0, rot=0, dz=.12)
    _path(m, [(5050.0, -3503.0), (5080.0, -3508.0), (5110.0, -3503.0), (5135.0, -3490.0),
              (5145.0, -3470.0), (5145.5, -3450.0), (5147.0, -3437.0), (5151.0, -3434.5)], 2.0)
    _path(m, [(5020.0, -3427.0), (5035.0, -3423.0), (5050.0, -3419.0), (5058.0, -3418.5)], 1.6)
    _path(m, [(5018.0, -3479.0), (5030.0, -3492.0), (5044.0, -3503.0)], 1.6)
    _path(m, [(5050.0, -3512.0), (5055.0, -3528.0), (5052.0, -3538.0)], 1.4)


def place(cell):
    r = rng(cell, "place")

    def gz(x, y, dz=.06):
        return ground(x, y) + dz

    # ---- fountain plaza: benches facing the water, bins, drinking fountain
    for x, y, rot in ((5035.0, -3458.9, 145), (5019.0, -3458.9, 35),
                      (5019.0, -3470.1, -35), (5035.0, -3470.1, 215)):
        yield "furniture/bench", x, y, gz(x, y, .13), rot, 1.0
    yield "furniture/bin_steel", 5036.8, -3467.8, gz(5036.8, -3467.8, .13), r.uniform(0, 360), 1.0
    yield "furniture/bin_steel", 5017.2, -3461.2, gz(5017.2, -3461.2, .13), r.uniform(0, 360), 1.0
    yield "furniture/drinking_fountain", 5036.5, -3456.5, gz(5036.5, -3456.5, .13), 90, 1.0
    # ---- monument circle: benches facing the statue, bins, bike racks, info board
    for x, y, rot in ((5049.3, -3502.2, 220), (5042.7, -3502.2, 140),
                      (5042.7, -3507.8, 40), (5049.3, -3507.8, 320)):
        yield "furniture/bench", x, y, gz(x, y, .13), rot, 1.0
    yield "furniture/info_board", 5041.3, -3501.5, gz(5041.3, -3501.5, .13), 175, 1.0
    yield "furniture/bin_steel", 5050.8, -3508.2, gz(5050.8, -3508.2), r.uniform(0, 360), 1.0
    yield "furniture/bin_steel", 5043.5, -3510.3, gz(5043.5, -3510.3), r.uniform(0, 360), 1.0
    for x, y in ((5049.8, -3510.5), (5050.6, -3509.9), (5051.4, -3509.3)):
        yield "furniture/bike_rack", x, y, gz(x, y), -50, 1.0
    for x, y in ((5000.5, -3445.0), (5001.3, -3444.4)):
        yield "furniture/bike_rack", x, y, gz(x, y, .13), 75, 1.0
    # ---- beach-volley court: shade benches and a shrub between them
    yield "furniture/bench", 5078.5, -3448.0, gz(5078.5, -3448.0), 0, 1.0
    yield "furniture/bench", 5078.5, -3462.0, gz(5078.5, -3462.0), 0, 1.0
    yield "trees/shrub", 5079.5, -3455.0, gz(5079.5, -3455.0), r.uniform(0, 360), .80
    # ---- retail front: bins, bike racks, shrubs on the apron by the shop front
    yield "furniture/bin_steel", 5164.5, -3429.0, gz(5164.5, -3429.0, .12), r.uniform(0, 360), 1.0
    for x, y in ((5162.0, -3432.5), (5162.8, -3432.1)):
        yield "furniture/bike_rack", x, y, gz(x, y, .12), 0, 1.0
    yield "trees/shrub", 5160.5, -3436.5, gz(5160.5, -3436.5), r.uniform(0, 360), .70
    yield "trees/shrub", 5164.0, -3424.5, gz(5164.0, -3424.5), r.uniform(0, 360), .70
    # ---- trees along the paths and at the court edges (the cell has no mapped trees)
    for name, x, y, s in (("trees/maple", 5075.0, -3506.0, .79), ("trees/lime", 5095.0, -3500.0, .80),
                          ("trees/maple", 5115.0, -3497.0, .72), ("trees/lime", 5135.0, -3480.0, .85),
                          ("trees/maple", 5143.5, -3462.0, .75), ("trees/lime", 5152.0, -3443.5, .82),
                          ("trees/lime", 5003.0, -3441.0, .90), ("trees/maple", 5004.5, -3431.0, .70),
                          ("trees/pine", 5055.0, -3590.0, .75), ("trees/pine", 5097.0, -3590.0, .65),
                          ("trees/maple", 5076.5, -3444.5, .65), ("trees/lime", 5076.0, -3471.0, .72),
                          ("trees/lime", 5165.0, -3427.5, .85), ("trees/maple", 5190.0, -3452.0, .70)):
        dz = .13 if (4995 < x < 5050 and -3482 < y < -3420) else .06
        yield name, x, y, gz(x, y, dz), r.uniform(0, 360), s