"""Cell c40_08 — the tram corridor through the quarter, the dance academy college campus
on the south, бл.245/247/43/262Б/263 and the retail row by the supermarket.

Hand-made details (lod 0 only):
  - a worn slab link joining the college's entrance steps and the two paved courts
    along its north side (the gap between mapped paving pieces), and a gravel
    touch-up over the mapped unpaved path inside the campus;
  - worn slabs from the pavement to the supermarket doors across the forecourt;
  place(): benches and bins at both tram stops ("НУ за танцово изкуство"), bins by the
    supermarket and the playground, bike racks at the college entrance.
Sizes in metres, everything follows the terrain.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

WORN = ("#d8d4cc", "#c8c4bc", "#bcb8b0")   # paving_slab tints, same family as the paths module
GRAVEL = ("#dcd8d0", "#c8c4bc", "#b8b4ac")


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _worn(cell, m, legs, half_w=0.8, mat="paving_slab", dz=0.13, tints=None):
    """Worn path along polylines; anything landing on road / building is cut away."""
    sf = surfaces(cell)
    cuts = [g for g in (sf.get("carriageway"), sf.get("building"), sf.get("tram_bed"), sf.get("water")) if g is not None and not g.is_empty]
    r = rng(cell, "worn")
    tints = tints or (GRAVEL if mat == "gravel" else WORN)
    for line in legs:
        P = [np.array(p, float) for p in line]
        for i in range(len(P) - 1):
            d = P[i + 1] - P[i]; Ln = float(np.linalg.norm(d))
            if Ln < 1.0: continue
            n = np.array([-d[1], d[0]]) / Ln * half_w
            poly = Polygon([tuple(P[i] + n), tuple(P[i + 1] + n), tuple(P[i + 1] - n), tuple(P[i] - n)])
            for g in cuts:
                if not poly.intersects(g): continue
                poly = poly.difference(g.buffer(0.15))
            if poly.is_empty: continue
            for q in _polys(poly):
                if q.area < 2.0: continue
                m.drape(mat, q, dz, 2, r.choice(tints))


def build(cell, m, lod):
    if lod: return
    # college north side: join steps (6326,79) with the courts (6348,70) and (6295,70)
    _worn(cell, m, [[(6345, 70), (6336, 74), (6327, 78), (6312, 74), (6298, 71)]])
    # campus south: touch up the mapped unpaved path with worn gravel slabs
    _worn(cell, m, [[(6280, 24), (6290, 22), (6300, 24), (6310, 27)]], half_w=0.9, mat="gravel", dz=0.02)
    # supermarket doors from the pavement (6283,159) across the forecourt
    _worn(cell, m, [[(6288, 150), (6292, 152), (6297, 152), (6303, 149)]], half_w=1.0)


def _surf_at(sf, x, y):
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return k
    return None


def place(cell):
    """Tram-stop furniture, supermarket bin, college bike racks, playground bench."""
    sf = surfaces(cell)
    blds = [Polygon(b["ring"]).buffer(0.4) for b in D.in_cell("buildings", cell)]
    def ok(x, y, allow):
        if R.in_lane(x, y, 0.2): return False
        if any(p.contains(Point(x, y)) for p in blds): return False
        return _surf_at(sf, x, y) in allow
    out = []
    items = [
        # tram stop "НУ за танцово изкуство", platform by (6333,99)
        ("furniture/bench", 6330.0, 97.0, 160), ("furniture/bin_steel", 6336.0, 98.0, 0),
        # tram stop by (6296,117)
        ("furniture/bench", 6293.0, 115.0, 160), ("furniture/bin_steel", 6299.0, 116.0, 0),
        # supermarket doors
        ("furniture/bin_steel", 6300.0, 148.0, 0), ("furniture/bench", 6296.0, 147.0, 180),
        # college entrance court
        ("furniture/bike_rack", 6346.0, 68.0, 60), ("furniture/bike_rack", 6347.5, 68.8, 60),
        ("furniture/bench", 6341.0, 66.0, 250),
        # playground by (6283,86)
        ("furniture/bench", 6288.0, 84.0, 90), ("furniture/bin_steel", 6289.5, 85.5, 0),
    ]
    for name, x, y, rot in items:
        if not ok(x, y, ("pavement", "yard", "grass", "path_paved", "path_unpaved", "steps")): continue
        z = ground(x, y) + (0.13 if _surf_at(sf, x, y) in ("pavement", "path_paved", "steps") else 0.0)
        out.append((name, x, y, z, rot, 1.0))
    return out