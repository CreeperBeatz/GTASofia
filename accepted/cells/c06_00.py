"""Courtyards, park and garage yards of c06_00 (кв. Манастирски ливади: streets Мур,
Пирин, Цветан Ангелов, Синанишко езеро). Hand-made details the data modules miss:
a gravel loop and benches in the small park by Мур, worn dirt footpaths across the
couryards between the 2000s blocks, gravel aprons around the old garage rows and
playground equipment at the park's playground point."""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, cell_box, surfaces
from ks import roads as RO

# --- named sizes (m)
PATH_W = 1.6          # worn footpath width
LOOP_W = 2.2          # park gravel loop width
APRON_R = 6.0         # garage yard apron radius
PLOT = (5.5, 3.6)     # community-garden plot size (used by c07, kept here for the small gardens)
DZ_PATH, DZ_APRON = 0.09, 0.08
STEP = 2.0            # drape follows the terrain's own 2 m posts

_B = None
_CUT = None


def _cuts(cell):
    """What footpaths must not cross: traffic lanes, carriageways, parking and buildings."""
    global _B, _CUT
    if _CUT is not None and _CUT[0] == cell:
        return _CUT[1]
    _B = cell_box(cell)
    near = _B.buffer(30)
    lanes = [RO.line(r).buffer(r["width"] / 2 + .25, cap_style=2) for r in RO.drivable()
             if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    try:
        sf = surfaces(cell)
    except Exception:
        sf = {}
    hard = [sf[k] for k in ("carriageway", "parking", "tram_bed", "water", "cut") if k in sf]
    hard += [b.poly() for b in D.buildings if b.poly().intersects(near)]
    g = shapely.union_all(lanes + hard) if lanes or hard else shapely.Point(1e7, 1e7)
    _CUT = (cell, g)
    return g


def _strip(m, mat, pts, width, dz, cell, cap=2):
    """A worn path: buffer the polyline, cut away roads and buildings, drape on terrain."""
    g = LineString(pts).buffer(width / 2, cap_style=cap, join_style=2).intersection(_B).difference(_cuts(cell))
    if g.is_empty or g.area < .5:
        return
    m.drape(mat, g, dz, STEP)


def _area(m, mat, g, dz, cell):
    g = g.intersection(_B).difference(_cuts(cell))
    if g.is_empty or g.area < .5:
        return
    m.drape(mat, g, dz, STEP)


def build(cell, m, lod):
    global STEP
    STEP = 2.0 if lod == 0 else 4.0        # lod1 keeps the same paths with fewer triangles
    r = rng(cell, "cells")
    cut = _cuts(cell)

    # ---- the park by Мур: gravel loop, playground spur
    park = next((shapely.Polygon(a["ring"]) for a in D.in_cell("areas", cell)
                 if a["kind"] == "leisure=park"), None)
    if park is not None:
        park = park.intersection(_B)
        px, py = park.centroid.coords[0]
        loop = LineString([(px - 14, py - 8), (px + 12, py - 9), (px + 15, py + 2),
                           (px + 6, py + 9), (px - 12, py + 8), (px - 16, py), (px - 14, py - 8)])
        _area(m, "gravel", loop.buffer(LOOP_W / 2, join_style=2).intersection(park), DZ_PATH, cell)
        _strip(m, "gravel", [(px + 2, py - 8.5), (px - 3, py - 12)], PATH_W, DZ_PATH, cell)   # spur to the playground point

    # ---- worn footpaths across the couryards between the 2000s blocks
    for pts in (
        [(-516, -1550), (-500, -1551), (-486, -1550), (-476, -1551)],      # between the two 5fl blocks north
        [(-510, -1508), (-498, -1500), (-488, -1496), (-470, -1492), (-450, -1490)],   # Мур side path south
        [(-540, -1520), (-530, -1512), (-520, -1508), (-510, -1508)],      # from the village edge into the court
        [(-462, -1512), (-452, -1506), (-440, -1500), (-430, -1494)],      # east court between the 4fl blocks
        [(-420, -1478), (-416, -1468), (-416, -1458), (-420, -1448)],      # along the 56 m block by Цветан Ангелов
        [(-546, -1470), (-540, -1460), (-536, -1448), (-534, -1436)],      # south-west court
        [(-452, -1432), (-446, -1424), (-440, -1416), (-432, -1410)],      # toward Пирин 50
        [(-568, -1546), (-566, -1536), (-562, -1528), (-566, -1518)],      # village lane by the garages
    ):
        _strip(m, "soil", pts, PATH_W, DZ_PATH, cell)

    # ---- gravel aprons around the garage rows (old village, west edge; and the south garages)
    for bid, rad in (("w313435465", 7.0), ("w313435467", 5.5), ("w313435468", 5.0),
                     ("w1460306976", 6.0), ("w1460306975", 4.5)):
        b = D.by_id.get(bid)
        if b is not None:
            g = b.poly().buffer(rad, join_style=2).intersection(_B).difference(
                shapely.union_all([q.poly() for q in D.buildings if q is not b and q.poly().intersects(_B.buffer(30))]))
            if not g.is_empty and g.area > 1:
                m.drape("gravel", g, DZ_APRON, STEP)

    # ---- worn dirt in front of the industrial hall by the south garages
    b = D.by_id.get("w166217567")
    if b is not None:
        _area(m, "soil", b.poly().buffer(5.0, join_style=2), DZ_APRON, cell)


def place(cell):
    r = rng(cell, "place")
    z = lambda x, y, dz=0.0: ground(x, y) + dz
    park = next((shapely.Polygon(a["ring"]) for a in D.in_cell("areas", cell)
                 if a["kind"] == "leisure=park"), None)
    if park is not None:
        px, py = park.centroid.coords[0]
        # playground equipment at the park's playground point (-494.57, -1594.77)
        gx, gy = -494.57, -1594.77
        for name, dx, dy, rot in (("furniture/slide", -3.2, 1.5, 115), ("furniture/swing", 3.4, 2.2, 200),
                                  ("furniture/climbing_frame", 0.5, -3.6, 20), ("furniture/spring_rider", -4.6, -3.0, 300),
                                  ("furniture/seesaw", 4.8, -2.4, 65)):
            x, y = gx + dx, gy + dy
            if park.contains(Point(x, y)) and not RO.in_lane(x, y, .3):
                yield name, x, y, z(x, y, .06), rot + r.uniform(-6, 6), 1.0
        # benches and bins along the loop
        for x, y, rot in ((px - 13, py + 3, 90), (px - 2, py + 8.4, 180), (px + 12.6, py - 3.5, 0), (px - 4, py - 8.2, 0)):
            if not RO.in_lane(x, y, .3):
                yield "furniture/bench_iron", x, y, z(x, y, .03), rot, 1.0
        yield "furniture/bin_steel", px + 1.0, py - 8.0, z(px + 1, py - 8, .03), 0, 1.0
        yield "lights/lamp_park", px - 15.5, py - 4.0, z(px - 15.5, py - 4), 0, 1.0
    # bike racks at the two busiest entrances
    for x, y, rot in ((-416, -1478, 0), (-423, -1432, 90), (-466, -1500, 30)):
        if not RO.in_lane(x, y, .3):
            yield "furniture/bike_rack", x, y, z(x, y), rot, 1.0