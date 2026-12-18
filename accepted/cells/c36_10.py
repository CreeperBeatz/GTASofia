"""c36_10 — the Universiada hall (w105079254) and its big yard.

What a real hall plaza looks like: slab paving laid in a ring around the building
(people walk right up to it), a few benches turned towards the hall, bins, and the
worn dirt shortcuts people have walked across the grass for thirty years.
Standalone file: only ks + shapely, no imports from other cells.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

HALL = "w105079254"          # Universiada hall, boomerang, бул. Шипченски проход 2
PLAZA_W = 9.0                # how far the slab paving reaches out from the walls
PLAZA_DZ = 0.10              # above the yard drape (0.06): no z-fighting, reads as a step up
SOIL_DZ = 0.09               # worn dirt, just above grass/yard


def _plaza(cell):
    """Slab-paving ring around the hall, inside this cell only."""
    sf = surfaces(cell)
    yard = sf.get("yard")
    if yard is None:
        return None
    hall = D.by_id[HALL].poly()
    ring = hall.buffer(PLAZA_W, join_style=2).difference(hall).intersection(yard)
    ring = ring.intersection(cell_box(cell).buffer(2.0))
    return None if ring.is_empty else ring


def _worn(cell):
    """Dirt shortcuts across the grass, kept off every paved surface."""
    sf = surfaces(cell)
    keep = unary_union([sf[c] for c in ("yard", "grass") if c in sf])
    drop_names = ("building", "cut", "carriageway", "tram_bed", "water", "pavement",
                  "path_paved", "path_unpaved", "parking", "playground", "steps", "cycleway")
    drop = unary_union([sf[c] for c in drop_names if c in sf])
    lines = [((5478, 460), (5466, 508), 1.3),          # plaza -> north, towards the tram
             ((5516, 456), (5534, 476), 1.1)]          # plaza -> north-east
    parts = [LineString([p, q]).buffer(w, cap_style=2).intersection(keep).difference(drop)
             for p, q, w in lines]
    g = unary_union([p for p in parts if not p.is_empty])
    return None if g.is_empty else g


def build(cell, m, lod):
    step = 8.0 if lod == 0 else 16.0
    plaza = _plaza(cell)
    if plaza is not None:
        m.drape("paving_slab", plaza, dz=PLAZA_DZ, step=step)
    if lod == 0:
        worn = _worn(cell)
        if worn is not None:
            m.drape("soil", worn, dz=SOIL_DZ, step=step)


def place(cell):
    """Benches facing the hall, bins and a bike rack on the plaza."""
    hall = D.by_id[HALL].poly()
    plaza = _plaza(cell)
    out = []
    if plaza is None:
        return out
    c = hall.centroid
    ext = list(hall.exterior.coords)[:-1]
    step = max(1, len(ext) // 30)

    def spot(i, off):
        x, y = ext[i % len(ext)]
        vx, vy = x - c.x, y - c.y
        L = math.hypot(vx, vy) or 1.0
        px, py = x + vx / L * off, y + vy / L * off
        if not plaza.contains(Point(px, py)) or R.in_lane(px, py, .6):
            return None
        if any(math.hypot(px - o[1], py - o[2]) < 9 for o in out):
            return None
        return px, py

    n = 0
    for i in range(0, len(ext), step):
        s = spot(i, 4.5)
        if s is None:
            continue
        rot = math.degrees(math.atan2(c.y - s[1], c.x - s[0]))
        out.append(("furniture/bench", s[0], s[1], ground(*s), rot + rng(s[0], "b").uniform(-6, 6), 1.0))
        n += 1
        if n >= 4:
            break
    bins = [g.exterior for g in getattr(plaza, "geoms", [plaza])]
    for ring in bins:
        pts = list(ring.coords)
        for f in (0.25, 0.6):
            x, y = LineString(pts).interpolate(f, normalized=True).coords[0]
            if R.in_lane(x, y, .6) or any(math.hypot(x - o[1], y - o[2]) < 7 for o in out):
                continue
            out.append(("furniture/bin_steel", x, y, ground(x, y), rng(x, "r").uniform(0, 180), 1.0))
            if len([o for o in out if o[0] != "furniture/bench"]) >= 2:
                break
        if len([o for o in out if o[0] != "furniture/bench"]) >= 2:
            break
    return out