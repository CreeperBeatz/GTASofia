"""Cell c09_33: the grass belt south of Velikden - workshops and garages around a concrete
court, one low retail block on the corner with its own apron and bollards, a mown footpath
loop through the grass to the 1923 house, and the lamps Velikden still lacks between the
two the map already has."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

CLIP = shapely.box(-1.8, 4998.2, 201.8, 5201.8)        # cell box + 1.8 m
CLIP_E = shapely.box(1.85, 4998.2, 201.8, 5201.8)      # the seam where c08_33's piece of the m1996525050 apron ends

# loading aprons: (p, q, nx, ny, depth, end extension, oil stains, clip)
APRONS = [
    ((60.6, 5107.1), (90.7, 5139.1), 0.73, -0.68, 2.8, 1.0, 3, CLIP),      # w166920874 retail, SE face
    ((21.9, 5043.4), (30.1, 5034.6), -0.73, -0.68, 2.8, 0.8, 3, CLIP),     # w166922868 garage, SW doors
    ((29.9, 5099.0), (19.7, 5108.4), 0.68, 0.73, 2.8, 0.8, 2, CLIP),       # w166926651, NE face by Velikden
    ((94.8, 5049.6), (133.1, 5009.9), -0.72, -0.69, 3.2, 1.2, 4, CLIP),    # w166920299, big hall SW face
    ((-5.9, 5197.5), (26.4, 5167.4), -0.68, -0.73, 2.8, 1.0, 2, CLIP),     # w166921244, SW face
    ((-2.8, 5001.8), (7.2, 5010.2), 0.65, -0.76, 3.0, 1.0, 1, CLIP_E),     # m1996525050 (c08_33 building): the piece east of the seam
]

# truck ruts: (p, q, nx, ny, offsets) - thin dark lines along an apron
RUTS = [
    ((94.8, 5049.6), (133.1, 5009.9), -0.72, -0.69, (1.3, 2.1)),           # w166920299
]

# worn tracks: polyline, width, material, tint, dz
PATHS = [
    ([(75.6, 5123.0), (78.0, 5120.7), (81.0, 5118.2)], 2.2, "paving_slab", "#c6c2b8", 0.15),   # retail door -> Velikden
    ([(26.0, 5033.0), (20.0, 5020.0), (14.0, 5008.0), (10.0, 5003.0)], 2.5, "gravel", "#c3b9a3", 0.10),  # garage -> south road
    ([(118.0, 5090.0), (140.0, 5092.0), (160.0, 5097.0), (176.5, 5101.0)], 2.2, "gravel", "#c3b9a3", 0.10),  # court -> 1923 house
    ([(172.0, 5093.0), (180.0, 5094.0), (188.0, 5112.0), (185.0, 5135.0), (172.0, 5152.0),
      (150.0, 5158.0), (133.0, 5148.0), (128.0, 5128.0), (138.0, 5108.0), (155.0, 5096.0), (172.0, 5093.0)],
     1.8, "gravel", "#bfb5a0", 0.10),                                        # the mown loop through the grass
]

DIRT = [((120.0, 5088.0), 3.0), ((145.0, 5090.0), 2.5), ((24.0, 5030.0), 2.0), ((160.0, 5145.0), 2.0)]

STAIN = ("#8f8b83", "#b6b2aa", "#7d7a72")
DIRT_TINT = "#a89c86"


def _apron(m, p, q, nx, ny, d1, ext, stains, clip, r):
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    a = (p[0] - ux * ext, p[1] - uy * ext)
    b = (q[0] + ux * ext, q[1] + uy * ext)
    quad = shapely.Polygon([(a[0] + nx * .3, a[1] + ny * .3), (b[0] + nx * .3, b[1] + ny * .3),
                            (b[0] + nx * d1, b[1] + ny * d1), (a[0] + nx * d1, a[1] + ny * d1)])
    g = quad.intersection(clip)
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
    """Thin darker wheel-rut lines along an apron."""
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
    for p, q, nx, ny, d1, ext, stains, clip in APRONS:
        _apron(m, p, q, nx, ny, d1, ext, stains if fine else 0, clip, r if fine else None)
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
    above the flat industrial ground."""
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
        # lamps along Velikden (the map has two, both far east)
        ("lights/lamp_conc", 84.5, 5109.5, 137),
        ("lights/lamp_conc", 33.0, 5111.8, 228),
        ("lights/lamp_conc", 3.1, 5138.6, 227),
        # containers and bags around the workshop court
        ("furniture/container", 95.5, 5087.5, 0),
        ("furniture/container", 100.0, 5087.0, 0),
        ("furniture/container", 104.5, 5088.5, 90),
        ("furniture/container_green", 109.0, 5087.0, 90),
        ("furniture/trashbag", 97.5, 5085.5, 0),
        ("furniture/trashbag", 102.0, 5086.0, 0),
        ("furniture/bin_steel", 112.0, 5090.0, 0),
        ("furniture/hydrant", 88.0, 5050.0, 0),
        # the grass loop: a bench and a bin where the path bends
        ("furniture/bench", 168.0, 5148.0, 200),
        ("furniture/bench", 140.0, 5152.0, 160),
        ("furniture/bin_steel", 150.0, 5155.0, 0),
        ("furniture/bench_iron", 172.0, 5100.5, 90),      # at the end of the path, by the 1923 house
        # bollards shielding the retail apron
        ("furniture/bollard", 66.6, 5109.4, 0),
        ("furniture/bollard", 74.5, 5117.6, 0),
        ("furniture/bollard", 82.4, 5125.8, 0),
        ("furniture/bollard", 90.3, 5134.0, 0),
    ):
        yield n, x, y, ground(x, y) + _dz(cell, x, y), rot + r.uniform(-5, 5), 1.0