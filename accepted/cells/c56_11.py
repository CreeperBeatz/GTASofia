"""Workyard paths in c56_11 (Krasno Selo, Sofia): the service yard east of the
"Parking Airport Sofia" lot, the Unimasters warehouse (w263314596, west face
x ~9550) and the small sheds (m2951620746, w1419700072/73).

Real things only: the worn dirt track from the parking edge (9498.5,756) north
through the yard to the Unimasters west doors, a branch south to the electric
cabinet on its gravel pad at (9532,716) - crossing the service road at y ~730,
where the path simply stops at the kerb - pallet stacks by the warehouse, and
a bench + bin on the south pavement strip by the street lamps (y ~626).
The parking lot, its cars and the buildings are placed by other modules.

Materials: soil (tracks), gravel (cabinet pad), wood (pallets).
Heights: tracks draped at dz 0.16 so they read on top of yard/industrial (0.06)
and pavement (0.13) without fighting either.
"""
import math

import numpy as np
import shapely
from shapely.geometry import Point, LineString, box
from shapely.ops import unary_union

from ks import D, ground, rng, surfaces, roads

CELL = "c56_11"

PATH_DZ = 0.16          # above terrain: 3 cm over pavement (0.13), 10 cm over yard/grass
PAD_DZ = 0.09           # gravel pad under the cabinet (over grass 0.06 / bare 0.06)


# ---------------------------------------------------------------- helpers (copied per cell file)
def _keep(cell):
    """Everything a footpath must not cover: traffic lanes, parking, buildings, cut."""
    bx = box(*D.cells[cell]["bounds"]).buffer(30)
    lanes = [roads.line(r).buffer(r["width"] / 2 + .1, cap_style=2)
             for r in roads.drivable() if not r["tunnel"] and not r["bridge"] and roads.line(r).intersects(bx)]
    sf = surfaces(cell)
    parts = lanes + [sf[k] for k in ("carriageway", "parking", "building", "cut") if sf.get(k) is not None]
    return unary_union([p for p in parts if not p.is_empty])


def _path(m, pts, width, keep, mat="soil", dz=PATH_DZ, color=None):
    g = LineString(pts).buffer(width / 2, cap_style=1, join_style=1).difference(keep)
    if g.is_empty:
        return
    m.drape(mat, g, dz, 2.0, color)


def _fan(m, x, y, r, keep, mat="soil", dz=PATH_DZ, color=None):
    g = Point(x, y).buffer(r, resolution=10).difference(keep)
    if not g.is_empty:
        m.drape(mat, g, dz, 1.5, color)


def _z(x, y):
    return float(ground(x, y))


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    keep = _keep(cell)

    # --- main track: north of the parking fence -> through the yard -> Unimasters west doors ---
    # (the parking fence runs at y ~759 with no opening, so the track starts on its north side)
    _path(m, [(9502.0, 761.0), (9512.0, 756.0), (9518.0, 760.0), (9524.0, 764.0),
              (9528.0, 770.0), (9532.0, 774.0), (9536.0, 772.0), (9540.0, 766.0),
              (9544.0, 762.0), (9548.0, 757.0)], 1.4, keep)

    # --- branch south to the cabinet pad (crosses the service road at y ~730) ---
    _path(m, [(9524.0, 764.0), (9528.0, 752.0), (9531.0, 740.0), (9533.0, 730.0),
              (9533.0, 722.0), (9532.0, 717.0)], 1.0, keep)

    # --- gravel pad under the electric cabinet ---
    g = Point(9532.0, 716.0).buffer(2.4, resolution=12).difference(keep)
    if not g.is_empty:
        m.drape("gravel", g, PAD_DZ, 1.0, "#cfc9bd")

    if lod == 0:
        # worn fans: warehouse doors, cabinet, shed corner
        _fan(m, 9548.5, 754.0, 1.8, keep)
        _fan(m, 9532.0, 716.5, 1.2, keep)
        _fan(m, 9517.0, 745.0, 1.4, keep, color="#d5d2cc")

    # --- pallet stacks by the Unimasters west face (real yard clutter) ---
    r = rng(CELL, "pallets")
    for i, (x, y) in enumerate(((9545.5, 750.0), (9547.0, 753.5), (9545.0, 755.8))):
        h = 0.5 + 0.4 * r.random()
        m.box("wood", (x, y, _z(x, y) + 0.06 + h / 2), (1.2, 0.9, h), rot=r.uniform(-10, 10),
              color="#7d6b4e" if i % 2 else "#6f5f45")
    # two loose pallets lying flat
    for (x, y, rot) in ((9548.5, 750.5, 25.0), (9543.5, 753.0, -12.0)):
        m.box("wood", (x, y, _z(x, y) + 0.10), (1.2, 0.9, 0.08), rot=rot, color="#74634a")
    # worn dirt under the stacks
    _fan(m, 9546.0, 753.0, 2.4, keep, color="#d5d2cc")


def place(cell):
    """Bench + bins on the south pavement strip, electric cabinet on its pad."""
    out = []
    sf = surfaces(cell)

    def z_of(x, y):
        p = Point(x, y)
        for k, dz in (("pavement", .13), ("path_paved", .13), ("yard", .06), ("grass", .06),
                      ("industrial", .06), ("wood", .06), ("parking", .0), ("bare", .06)):
            g = sf.get(k)
            if g is not None and g.contains(p):
                return _z(x, y) + dz
        return _z(x, y) + .06

    # bench on the pavement strip by the street lamps (9560,626: pavement), facing the road
    out.append(("furniture/bench", 9560.0, 626.0, z_of(9560.0, 626.0), 270.0, 1.0))
    # bins: on the pavement next to the bench, and by the Unimasters doors
    out.append(("furniture/bin_steel", 9570.0, 626.0, z_of(9570.0, 626.0), 0.0, 1.0))
    out.append(("furniture/bin_steel", 9548.5, 755.5, z_of(9548.5, 755.5), 200.0, 1.0))
    # the electric cabinet on its gravel pad (9532,716: grass)
    out.append(("furniture/cabinet", 9532.0, 716.0, z_of(9532.0, 716.0) + 0.03, 180.0, 1.0))
    return out