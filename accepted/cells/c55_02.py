"""c55_02 — the Искърско шосе square: metro lifts, a paved plaza, a court link.

The junction wedge at the east of the cell is mapped bare ground beside the bus
stop and the kiosk: it gets the paving the rest of the district has (the granite
kerbs the carriageway module already draws along the bare edge do the edging).
The two mapped elevator points that stand clear of the carriageway get glass
metro-lift shafts with the door turned away from the road, and the dirt gap
between the parking and the mapped footpath by the trees gets a short paved
link. Place: the cell's only benches (none are mapped) and two bins.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points

from ks import D, ground, surfaces, cell_box

# ---- sizes (m) ----------------------------------------------------------------
PLAZA_DZ = 0.13          # same level as every other pavement in the district
PATH_W = 2.0             # courtyard link width
LIFT_H = 3.0             # glass height above the plinth
PLINTH = 0.22            # concrete plinth height
POST = 0.09              # corner post width
DRIVE = set("motorway trunk primary secondary tertiary unclassified residential living_street service motorway_link trunk_link secondary_link tertiary_link busway road".split())
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}


def _g(sf, k):
    q = sf.get(k)
    return q if q is not None and not q.is_empty else None


def _cls(sf, x, y):
    """surface class at a point (hard surfaces first, like the furniture module)"""
    pt = Point(x, y)
    for k in ("building", "cut", "carriageway", "tram_bed", "water"):
        q = _g(sf, k)
        if q is not None and q.covers(pt):
            return k
    for k, q in sf.items():
        if q is not None and not q.is_empty and q.covers(pt):
            return k
    return None


def _plaza(cell, m, lod):
    """Pave the bare wedge at the junction; the road kerbs already edge it."""
    sf = surfaces(cell)
    p = _g(sf, "bare")
    if p is None:
        return
    cut = shapely.union_all([q for q in (_g(sf, k) for k in
        ("building", "cut", "carriageway", "tram_bed", "pavement", "path_paved",
         "parking", "cycleway", "steps", "path_unpaved", "yard", "wood", "grass", "water")) if q is not None])
    p = p.difference(cut).intersection(cell_box(cell))
    if p.is_empty:
        return
    m.drape("paving_slab", p, PLAZA_DZ, 2 if not lod else 6)


def _lifts(cell, m, lod):
    """Glass metro-lift shafts at the two elevator points clear of the road."""
    sf = surfaces(cell)
    for x, y in ((9301.4, -1057.5), (9317.4, -1012.1)):
        z0 = float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)
        best = None
        for r in D.roads:
            if r.get("kind") not in DRIVE or r.get("bridge") or r.get("tunnel") or len(r["pts"]) < 2:
                continue
            L = LineString(r["pts"])
            q = nearest_points(Point(x, y), L)[1]
            dd = (q.x - x) ** 2 + (q.y - y) ** 2
            if best is None or dd < best[0]:
                best = (dd, q)
        if best is None:
            continue
        q = best[1]
        u = np.array([x - q.x, y - q.y])
        u = u / max(float(np.hypot(*u)), 1e-9)          # door faces away from the road
        n = np.array([-u[1], u[0]])
        ang = math.degrees(math.atan2(u[1], u[0]))
        P = lambda su, sn, zz: (x + u[0] * su + n[0] * sn, y + u[1] * su + n[1] * sn, zz)
        m.box("concrete", P(0, 0, z0 + PLINTH / 2), (2.34, 2.34, PLINTH), rot=ang, color="#a8a49a")
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.box("metal_dark", P(sx * 1.06, sy * 1.06, z0 + PLINTH + LIFT_H / 2),
                      (POST, POST, LIFT_H), rot=ang, color="#4a4f52")
        m.box("glass", P(0, 0, z0 + PLINTH + LIFT_H / 2 - 0.07), (2.0, 2.0, LIFT_H - 0.15), rot=ang)
        m.box("metal", P(0, 0, z0 + PLINTH + LIFT_H + 0.06), (2.5, 2.5, 0.12), rot=ang, color="#7e8386")
        for sy in (-1, 1):                               # door jambs + header on the +u face
            m.box("metal_dark", P(1.06, sy * 0.5, z0 + PLINTH + (LIFT_H - 0.2) / 2),
                  (0.05, 0.06, LIFT_H - 0.2), rot=ang, color="#4a4f52")
        m.box("metal_dark", P(1.06, 0, z0 + PLINTH + LIFT_H - 0.15), (0.05, 1.06, 0.07), rot=ang, color="#4a4f52")


def _courtpath(cell, m, lod):
    """A short paved link from the parking through the trees to the mapped footpath."""
    sf = surfaces(cell)
    cut = shapely.union_all([q for q in (_g(sf, k) for k in
        ("building", "cut", "carriageway", "tram_bed", "pavement", "path_paved",
         "parking", "cycleway", "steps", "water")) if q is not None])
    line = LineString([(9361.5, -1028.0), (9348.5, -1028.0)])
    p = line.buffer(PATH_W / 2, cap_style=2).intersection(cell_box(cell)).difference(cut)
    if p.is_empty or p.area < 2:
        return
    m.drape("paving", p, PLAZA_DZ, 2 if not lod else 6)


def build(cell, m, lod):
    _plaza(cell, m, lod)
    _lifts(cell, m, lod)
    _courtpath(cell, m, lod)


def place(cell):
    # no benches are mapped in this cell: the plaza verge, the court and the stops
    # get the only seats; the bins serve the bus stop and the parking by the link.
    yield "furniture/bench_iron", 9378.0, -1047.0, ground(9378.0, -1047.0) + 0.06, 180.0, 1.0
    yield "furniture/bench", 9350.0, -1032.0, ground(9350.0, -1032.0) + 0.06, 270.0, 1.0
    yield "furniture/bin_steel", 9371.0, -1076.0, ground(9371.0, -1076.0), 0.0, 1.0
    yield "furniture/bin_steel", 9360.0, -1026.0, ground(9360.0, -1026.0), 90.0, 1.0