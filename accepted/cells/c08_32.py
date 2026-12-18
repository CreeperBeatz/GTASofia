"""Cell c08_32: the warehouse row along the service road - one long light-panel hall, a
garage block and three small workshops, all with their doors to the road. Concrete truck
aprons with wheel ruts and oil stains, a gravel track linking the doors to the car park,
a line of bollards keeping the parked cars off the door aprons, and the first street
lamps of the row."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

CLIP = shapely.box(-201.8, 4798.2, 1.8, 5001.8)     # cell box + 1.8 m

# loading aprons: (p, q, nx, ny, depth, end extension, oil stains)
APRONS = [
    ((-122.4, 4886.6), (-127.1, 4949.4), 1.00, 0.07, 2.6, 1.2, 5),   # w166920467, big hall east face, along the road
    ((-104.2, 4902.0), (-103.3, 4877.3), -1.00, -0.04, 2.4, 0.8, 3), # m1990224890 garage, west doors
    ((-104.7, 4960.4), (-103.3, 4943.0), -1.00, -0.08, 2.4, 0.8, 2), # w465168789, west face
    ((-78.9, 4970.2), (-78.2, 4951.5), -1.00, -0.03, 2.4, 0.8, 2),   # w465168788, west face
    ((2.0, 4991.4), (-8.2, 5000.4), 0.66, 0.75, 2.6, 0.8, 2),        # w465168787 office, NE face
    ((-144.8, 4814.6), (-128.2, 4809.0), -0.32, -0.95, 2.4, 0.8, 2), # m1986624818, south face
]

# truck ruts along the hall apron
RUTS = [((-122.4, 4886.6), (-127.1, 4949.4), 1.00, 0.07, (1.2, 2.0))]

# worn tracks: polyline, width, material, tint, dz
PATHS = [
    ([(-116.0, 4880.0), (-112.0, 4900.0), (-109.0, 4925.0), (-107.0, 4948.0), (-103.0, 4966.0)],
     2.5, "gravel", "#c3b9a3", 0.10),                                   # the track between road and door row
    ([(-107.0, 4950.0), (-95.0, 4955.0), (-81.0, 4960.5)], 2.0, "gravel", "#c9bfa9", 0.10),   # to w465168788
    ([(-103.0, 4966.0), (-95.0, 4974.0), (-82.0, 4980.0), (-62.0, 4984.0)], 2.2, "gravel", "#bfb5a0", 0.10),  # north to the car park
    ([(-30.0, 4985.0), (-20.0, 4990.0), (-13.0, 4994.0)], 2.0, "gravel", "#c9bfa9", 0.10),    # car park -> office door
]

DIRT = [((-95.0, 4872.0), 2.0), ((-88.0, 4930.0), 2.5), ((-110.0, 4915.0), 3.0), ((-60.0, 4960.0), 2.0)]

STAIN = ("#8f8b83", "#b6b2aa", "#7d7a72")
DIRT_TINT = "#a89c86"


def _apron(m, p, q, nx, ny, d1, ext, stains, r):
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    a = (p[0] - ux * ext, p[1] - uy * ext)
    b = (q[0] + ux * ext, q[1] + uy * ext)
    quad = shapely.Polygon([(a[0] + nx * .3, a[1] + ny * .3), (b[0] + nx * .3, b[1] + ny * .3),
                            (b[0] + nx * d1, b[1] + ny * d1), (a[0] + nx * d1, a[1] + ny * d1)])
    g = quad.intersection(CLIP)
    if g.is_empty or g.area < 1:
        return
    m.drape("concrete", g, 0.12, 8, "#a9a59d")
    if r is None:
        return
    x0, y0, x1, y1 = g.bounds
    for _ in range(stains):
        cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
        s = r.uniform(.35, .95)
        poly = shapely.box(cx - s, cy - s * .7, cx + s, cy + s * .7).intersection(g)
        if poly.is_empty or poly.area < .3:
            continue
        m.drape("concrete", poly, 0.14, 2, r.choice(STAIN))


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 14))):
        p = line.interpolate(r.random() * line.length)
        s, a = r.uniform(.9, 2.2), r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-.5, -.4), (.5, -.5), (.5, .45), (-.45, .5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < .4:
            continue
        m.drape(mat, poly, dz + .02, 2, r.choice(("#b2aea4", "#a8a49a", "#d0ccc2")))


def _rut(m, p, q, nx, ny, offs):
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    for off in offs:
        pts = [(p[0] + ux * L * .04 + nx * off, p[1] + uy * L * .04 + ny * off),
               (p[0] + ux * L * .96 + nx * off, p[1] + uy * L * .96 + ny * off)]
        m.drape("gravel", LineString(pts).buffer(.28, cap_style=1), 0.145, 3, "#8a867e")


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    fine = lod == 0
    step = 4 if fine else 12
    for p, q, nx, ny, d1, ext, stains in APRONS:
        _apron(m, p, q, nx, ny, d1, ext, stains if fine else 0, r if fine else None)
    for pts, w, mat, tint, dz in PATHS:
        _ribbon(m, pts, w, mat, tint, dz, step, r, fine)
    if fine:
        for p, q, nx, ny, offs in RUTS:
            _rut(m, p, q, nx, ny, offs)
        for (cx, cy), rad in DIRT:
            g = shapely.Point(cx, cy).buffer(rad, resolution=8).intersection(CLIP)
            if not g.is_empty:
                m.drape("gravel", g, 0.08, 4, DIRT_TINT)


def _dz(cell, x, y):
    """Prop base height: 0.13 on pavement / paved paths, 0.06 on grass and yard, else a little
    above the flat industrial / parking ground."""
    from ks.data import surfaces
    pt = shapely.Point(x, y)
    for k, g in surfaces(cell).items():
        if not g.is_empty and g.covers(pt):
            if k in ("pavement", "path_paved", "cycleway", "steps"):
                return .13
            if k in ("grass", "yard", "wood", "flowerbed", "playground"):
                return .06
            return .03
    return .03


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        # lamps along the service road and at the bend of the diagonal road
        ("lights/lamp_conc", -115.8, 4890.0, 180),
        ("lights/lamp_conc", -118.8, 4930.0, 180),
        ("lights/lamp_conc", -121.8, 4965.0, 180),
        ("lights/lamp_conc", -47.5, 4888.0, 39),
        # container cluster south of the garage block
        ("furniture/container", -97.0, 4872.5, 250),
        ("furniture/container", -93.0, 4871.8, 250),
        ("furniture/trashbag", -95.0, 4870.5, 0),
        ("furniture/trashbag", -91.5, 4873.0, 0),
        ("furniture/container", -52.0, 4978.0, 20),       # by the office, west of it
        # bins by the workshop doors
        ("furniture/bin_steel", -106.0, 4941.0, 0),
        ("furniture/bin_steel", -81.5, 4969.0, 0),
        ("furniture/trashbag", -105.5, 4943.5, 0),
        ("furniture/trashbag", -82.0, 4966.5, 0),
        ("furniture/hydrant", -115.0, 4955.0, 0),
        # bollards along the car park edge, keeping cars off the door aprons
        ("furniture/bollard", -116.0, 4975.8, 0),
        ("furniture/bollard", -108.0, 4975.8, 0),
        ("furniture/bollard", -100.0, 4975.8, 0),
        ("furniture/bollard", -92.0, 4975.8, 0),
        ("furniture/bollard", -84.0, 4975.8, 0),
        ("furniture/bollard", -76.0, 4975.8, 0),
        ("furniture/bollard", -68.0, 4975.8, 0),
        ("furniture/bollard", -60.0, 4975.8, 0),
        ("furniture/bollard", -52.0, 4975.8, 0),
    ):
        yield n, x, y, ground(x, y) + _dz(cell, x, y), rot + r.uniform(-4, 4), 1.0