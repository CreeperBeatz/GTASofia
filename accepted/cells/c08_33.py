"""Cell c08_33 (SE edge of Moderno predgradie): the service-yard half of the district -
low warehouses and sheds around a truck court, two old village houses at the west, a
dirt track from the service road to the house doors and to the big shed, concrete
loading aprons on every door wall, oil stains on the aprons, a container cluster by
the big hall and the first street lamps the yard ever had (the map has none here)."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

CLIP = shapely.box(-201.8, 4998.2, 1.8, 5201.8)     # cell box + 1.8 m, everything is clipped to this

# loading aprons: (door-wall end p, end q, outward normal nx/ny, depth d1, end extension, oil stains)
APRONS = [
    ((-17.5, 5143.1), (-56.1, 5178.9), 0.68, 0.73, 3.2, 1.2, 4),    # w166926570, big hall NE face
    ((-148.8, 5117.9), (-152.8, 5177.1), 1.00, 0.07, 3.0, 1.0, 4),  # w166924007, east face along the road
    ((-28.6, 5171.6), (7.8, 5137.7), -0.68, -0.73, 3.0, 1.0, 3),    # w166924172, SW face (clipped at the cell edge)
    ((-46.0, 5188.8), (-34.6, 5178.1), -0.68, -0.73, 2.5, 0.8, 2),  # w166922078, SW face
    ((-44.1, 5147.8), (-67.0, 5168.9), 0.68, 0.74, 3.0, 1.0, 3),    # m1994025154, NE face
    ((-89.4, 5179.5), (-97.9, 5186.9), 0.65, 0.76, 2.5, 0.8, 2),    # w1046623125, NE face
    ((-163.3, 5194.0), (-170.5, 5200.8), 0.69, 0.72, 2.2, 0.6, 1),  # m1982625190, NW corner
    ((-2.8, 5001.8), (7.2, 5010.2), 0.65, -0.76, 3.0, 1.0, 3),      # m1996525050, SE face by the road
]

# worn tracks: polyline, width, material, tint, dz above terrain
PATHS = [
    ([(-125.0, 5014.0), (-105.0, 5021.0), (-88.0, 5027.0), (-76.0, 5033.0)], 2.2, "gravel", "#c3b9a3", 0.10),
    ([(-96.0, 5024.0), (-96.0, 5031.8)], 1.6, "gravel", "#c9bfa9", 0.10),        # to the 1998 house door
    ([(-110.0, 5020.0), (-110.0, 5026.0)], 1.6, "gravel", "#c9bfa9", 0.10),      # to the 1930 house door
    ([(-15.0, 5108.0), (-14.0, 5120.0), (-14.5, 5132.0), (-16.2, 5141.0)], 2.0, "gravel", "#c3b9a3", 0.10),  # parking -> hall apron
    ([(-126.0, 5055.0), (-128.0, 5080.0), (-130.0, 5105.0)], 2.0, "gravel", "#bfb5a0", 0.10),               # along the west service road
]

# worn dirt where feet and wheels have been, on the grass between parking and hall
DIRT = [((-55.0, 5075.0), 3.0), ((-35.0, 5090.0), 2.5), ((-65.0, 5050.0), 2.0), ((-90.0, 5046.0), 2.5)]

STAIN = ("#8f8b83", "#b6b2aa", "#7d7a72")          # oil-stain tints on concrete
DIRT_TINT = "#a89c86"


def _apron(m, p, q, nx, ny, d1, ext, stains, r):
    """A concrete loading apron hugging one door wall, offset outward, with oil stains."""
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
    """A worn track: the ribbon itself plus a few darker / lighter pours on top."""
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
        # the first lamps in the yard: along the west service road, by the hall, by the NW road
        ("lights/lamp_conc", -125.0, 5040.0, 180),
        ("lights/lamp_conc", -127.5, 5075.0, 180),
        ("lights/lamp_conc", -129.5, 5100.0, 180),
        ("lights/lamp_conc", -13.0, 5125.0, 180),
        ("lights/lamp_conc", -145.8, 5160.0, 180),
        # container cluster by the big hall's SW corner
        ("furniture/container", -108.2, 5112.5, 20),
        ("furniture/container", -104.9, 5111.0, 350),
        ("furniture/trashbag", -106.5, 5109.8, 0),
        ("furniture/trashbag", -107.6, 5114.5, 0),
        ("furniture/bin_steel", -109.0, 5114.8, 0),
        ("furniture/bin_steel", -16.0, 5157.0, 0),
        ("furniture/hydrant", -105.0, 5105.5, 0),
        ("furniture/bench", -15.0, 5155.5, 270),
        # bollards on the pavement between the hall and Velikden
        ("furniture/bollard", -20.3, 5147.9, 0),
        ("furniture/bollard", -28.0, 5155.0, 0),
        ("furniture/bollard", -35.7, 5162.2, 0),
    ):
        yield n, x, y, ground(x, y) + _dz(cell, x, y), rot + r.uniform(-5, 5), 1.0