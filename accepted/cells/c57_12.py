"""Yard tracks in c57_12 (Krasno Selo, Sofia): the FIB TRADE warehouses west of the
scrub, and the dirt track people actually walk from the zebra crossing on
Мария Атанасова (9727.2,809.3) north through the scrub to the houses
(w361089705 / w270619880) and east to the warehouse yard.

Real things only: worn soil tracks with two darker tyre ruts, gravel fans at
the ends, one waste container and pallets in the warehouse yard (yard clutter,
no invented structures), benches and a bin on the paved path at the crossing.
The scrub trees, the parking and the parked cars are placed by other modules.

Materials: soil (tracks), gravel (fans), wood (pallets), metal (container).
Heights: tracks draped at dz 0.16 so they read on top of grass (0.06) and
path_paved (0.13) without fighting either.
"""
import math

import numpy as np
import shapely
from shapely.geometry import Point, LineString, box
from shapely.ops import unary_union

from ks import D, ground, rng, surfaces, roads

CELL = "c57_12"

PATH_DZ = 0.16          # above terrain: 3 cm over path_paved (0.13), 10 cm over grass
RUT = "#a9a49c"         # slightly darker tint: the two wheel ruts of every cart/tractor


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


def _rut(m, pts, keep, off=0.45):
    """One wheel rut: a thin darker soil strip offset to the side of the track."""
    line = LineString(pts)
    g = line.buffer(off + 0.18, cap_style=1, join_style=1).difference(
        line.buffer(off - 0.18, cap_style=1, join_style=1)).difference(keep)
    if not g.is_empty:
        m.drape("soil", g, PATH_DZ + 0.005, 2.0, RUT)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    keep = _keep(cell)

    # --- main track: crossing (9726.5,816 pavement) north through the scrub ---
    main = [(9726.5, 816.0), (9728.5, 822.0), (9731.0, 832.0), (9740.0, 845.0),
            (9752.0, 858.0), (9762.0, 870.0), (9770.0, 880.0), (9778.0, 890.0)]
    _path(m, main, 1.8, keep)
    _rut(m, main, keep, 0.45)
    _rut(m, main, keep, -0.45)

    # --- north branch to the houses (w361089705 / w270619880 frontage) ---
    _path(m, [(9770.0, 880.0), (9772.0, 900.0), (9768.0, 920.0), (9760.0, 932.0)], 1.4, keep)

    # --- west branch to the warehouse yard between w265781428 and w464771984 ---
    _path(m, [(9740.0, 845.0), (9720.0, 850.0), (9700.0, 852.0), (9680.0, 858.0), (9668.0, 866.0)],
          1.6, keep)

    # gravel/soil fans where the track ends in a gate or a gathering spot
    _fan(m, 9726.5, 816.5, 1.5, keep)                           # crossing north
    _fan(m, 9760.0, 932.0, 2.0, keep)                           # houses
    _fan(m, 9668.0, 866.0, 2.2, keep)                           # warehouse yard
    # --- yard clutter at the warehouses: pallet stacks (kept clear of the walls) ---
    r = rng(CELL, "pallets")
    for i, (x, y) in enumerate(((9668.5, 862.5), (9670.5, 864.0), (9668.0, 866.0), (9670.0, 867.0))):
        h = 0.55 + 0.35 * r.random()
        m.box("wood", (x, y, _z(x, y) + 0.06 + h / 2), (1.2, 1.0, h), rot=r.uniform(-8, 8),
              color="#7d6b4e" if i % 2 else "#6f5f45")
    # a couple of loose pallets lying flat
    for (x, y, rot) in ((9672.5, 862.0, 20.0), (9666.5, 868.5, -15.0)):
        m.box("wood", (x, y, _z(x, y) + 0.10), (1.2, 1.0, 0.08), rot=rot, color="#74634a")
    # worn spots under the pallets and at the container
    _fan(m, 9669.5, 864.5, 2.6, keep, color="#d5d2cc")

    # tyre ruts of the west branch too
    _rut(m, [(9740.0, 845.0), (9720.0, 850.0), (9700.0, 852.0), (9680.0, 858.0), (9668.0, 866.0)],
         keep, 0.4)


def place(cell):
    """Benches and a bin on the paved path by the crossing; container + bags in the yard."""
    out = []
    sf = surfaces(cell)

    def z_of(x, y):
        p = Point(x, y)
        for k, dz in (("pavement", .13), ("path_paved", .13), ("yard", .06), ("grass", .06),
                      ("industrial", .06), ("wood", .06), ("parking", .0)):
            g = sf.get(k)
            if g is not None and g.contains(p):
                return _z(x, y) + dz
        return _z(x, y) + .06

    # two benches + a bin on the paved strip at Maria Atanasova (9790,812: path_paved)
    for x, y in ((9790.0, 812.0), (9791.5, 812.0)):
        out.append(("furniture/bench", x, y, z_of(x, y), 180.0, 1.0))
    out.append(("furniture/bin_steel", 9789.0, 813.5, z_of(9789.0, 813.5), 40.0, 1.0))
    # one waste container and bags in the warehouse yard (no OSM point here; real clutter)
    out.append(("furniture/container", 9674.5, 872.0, z_of(9674.5, 872.0), 100.0, 1.0))
    for x, y, rot in ((9676.5, 871.0, 30.0), (9675.8, 874.5, 120.0)):
        out.append(("furniture/trashbag", x, y, z_of(x, y), rot, 1.0))
    return out