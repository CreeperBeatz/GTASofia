"""Courtyards and footpaths in c56_12 (Krasno Selo, Sofia, SW of the airport terminal).

Real things only: the worn desire lines people actually walk here -
  * the "Parking Airport Sofia" gates (9497.7,860.2 / 9484,873.2 / 9482.1,866.8)
    to the zebra crossing on buл "Продан Таракчиев" at (9547.4,861.8),
  * the dirt track through the gap between w264561703 and w265781431 into the
    courtyard, and the E-W yard track between the old blocks (y ~951-955),
  * the Anytime cafe terrace (Landmark w263314595, west facade): a slab deck,
    four table+parasol groups, planters and a low rail on the parking side.
The parking surface, bay lines and parked cars belong to ground/areas and
props/vehicles; this file adds only paths, terrace and the rest spots.

Materials: soil (worn paths), paving_slab (terrace deck), wood (tables),
metal (frames, rail), fabric (parasols), concrete (planters).
Heights: paths are draped at dz 0.16 so they stay visible on top of the
pavement (0.13) and read as slightly raised dirt on the grass (0.06).
"""
import math

import numpy as np
import shapely
from shapely.geometry import Point, LineString, box
from shapely.ops import unary_union

from ks import D, ground, rng, surfaces, roads

CELL = "c56_12"

PATH_DZ = 0.16          # above terrain: 3 cm over pavement (0.13), 10 cm over grass
DECK_DZ = 0.17          # terrace deck
FABRIC = ("#a1705f", "#b3ab9c", "#68777b")     # sun-faded parasol cloth (muted, not saturated)
WOOD_TABLE = "#a08b68"                          # café table top
WOOD_POLE = "#8d7c60"                           # parasol pole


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


# ---------------------------------------------------------------- the Anytime cafe terrace
def _terrace(m, keep):
    """Deck, tables, parasols, planters and a rail along the west facade of the
    Landmark office (facade point (9502.16,842.62), outward normal (-0.948,0.32))."""
    C = np.array([9502.16, 842.62])
    n = np.array([-0.948, 0.32])            # outward (west) normal of the facade
    t = np.array([0.32, 0.948])             # along the facade
    P = lambda s: C + n * 2.5 + t * s       # deck centreline, s in metres

    # slab deck along the facade
    deck = LineString([P(-8.0), P(8.0)]).buffer(1.6, cap_style=2, join_style=1).difference(keep)
    if not deck.is_empty:
        m.drape("paving_slab", deck, DECK_DZ, 1.0, "#c8c3b6")

    for i, s in enumerate((-6.0, -2.0, 2.0, 6.0)):
        x, y = P(s)
        z0 = _z(x, y) + DECK_DZ
        # table: square top on a centre leg
        m.box("wood", (x, y, z0 + 0.72), (0.72, 0.72, 0.05), rot=15 * i, color=WOOD_TABLE)
        m.tube("metal_dark", [(x, y, z0), (x, y, z0 + 0.70)], 0.045, 6)
        # two chairs, one each side along the facade
        for ds in (-0.85, 0.85):
            cx, cy = x + t[0] * ds, y + t[1] * ds
            m.box("metal", (cx, cy, z0 + 0.44), (0.40, 0.40, 0.04), rot=15 * i)
            m.box("metal", (cx + t[0] * .18 * np.sign(ds), cy + t[1] * .18 * np.sign(ds), z0 + 0.62),
                  (0.05, 0.40, 0.36), rot=15 * i)
            m.tube("metal_dark", [(cx - .15, cy - .15, z0), (cx - .15, cy - .15, z0 + .42)], 0.018, 4)
            m.tube("metal_dark", [(cx + .15, cy + .15, z0), (cx + .15, cy + .15, z0 + .42)], 0.018, 4)
        # parasol: pole + closed 8-sided canopy, tilted a little per table
        rr = rng(CELL, "parasol", i)
        px, py = x + n[0] * 0.15, y + n[1] * 0.15
        m.tube("wood", [(px, py, z0), (px, py, z0 + 2.42)], 0.035, 6, WOOD_POLE)
        tilt = rr.uniform(-0.12, 0.12)
        prof = [(0.0, 2.66), (0.7, 2.44), (1.35, 2.20 + tilt), (1.32, 2.14 + tilt), (0.68, 2.38), (0.0, 2.60)]
        m.revolve("fabric", prof, (px, py, z0), 8, FABRIC[i % len(FABRIC)])

    # planters at both ends of the deck
    for s in (-9.2, 9.2):
        x, y = P(s)
        z0 = _z(x, y)
        m.box("concrete", (x, y, z0 + 0.30), (1.1, 1.1, 0.60), rot=8)
        m.box("soil", (x, y, z0 + 0.585), (0.94, 0.94, 0.05), rot=8)

    # low rail on the parking side of the deck
    rail = [P(s) - n * 1.55 for s in (-8.0, -4.0, 0.0, 4.0, 8.0)]
    zz = [(p[0], p[1], _z(*p) + DECK_DZ + 0.92) for p in rail]
    m.tube("metal", zz, 0.025, 6)
    for p in (rail[0], rail[2], rail[4]):
        m.tube("metal_dark", [(p[0], p[1], _z(*p) + DECK_DZ), (p[0], p[1], _z(*p) + DECK_DZ + 0.92)], 0.028, 6)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    keep = _keep(cell)

    # --- desire lines: parking gates to the zebra crossing (9547.4,861.8) ---
    # the boulevard is wide and curved; the worn dirt stops where people actually
    # step out: short stubs at each gate and a landing at the crossing
    _path(m, [(9498.0, 861.0), (9503.0, 865.5), (9508.0, 867.0), (9511.0, 867.0)], 1.0, keep)
    _path(m, [(9484.0, 872.5), (9490.0, 869.0), (9496.0, 864.5)], 0.9, keep)
    _path(m, [(9482.5, 867.0), (9488.0, 865.0), (9494.0, 862.0)], 0.9, keep)
    _path(m, [(9540.0, 872.0), (9546.0, 871.0), (9547.4, 871.5)], 1.2, keep)
    # gate (9497.7,860.2) south to the Anytime terrace
    _path(m, [(9497.7, 859.5), (9498.5, 855.0), (9499.5, 850.0), (9500.0, 846.5)], 1.0, keep)

    # --- the gap between w264561703 and w265781431 (x ~9576-9578) into the courtyard ---
    # (a road crosses the gap at y ~915; the path simply stops at its kerbs)
    _path(m, [(9576.8, 884.0), (9577.0, 900.0), (9576.0, 911.0)], 1.2, keep)
    _path(m, [(9575.0, 921.0), (9574.0, 930.0), (9570.0, 942.0), (9566.0, 950.0)], 1.2, keep)

    # --- E-W yard track between the old blocks, through the tree shade ---
    _path(m, [(9542.0, 951.0), (9548.0, 951.5), (9558.0, 952.0), (9566.0, 953.0), (9572.0, 955.0)],
          1.6, keep)

    # --- the Anytime cafe terrace (visible from the street, so lod 0 as well) ---
    _terrace(m, keep)
    # worn fans where people wait and step off: crossing, gates, courtyard, gap
    _fan(m, 9547.0, 871.0, 1.8, keep)
    _fan(m, 9499.0, 861.0, 1.6, keep)
    _fan(m, 9544.0, 952.5, 1.6, keep)
    _fan(m, 9576.5, 885.0, 1.5, keep)
    _fan(m, 9500.0, 847.0, 1.2, keep)
    if lod >= 1:
        # a couple of extra worn spots by the terrace and the courtyard trees
        _fan(m, 9548.5, 955.5, 1.3, keep, color="#d8d5d0")
        _fan(m, 9551.0, 951.8, 1.2, keep)


def place(cell):
    """Benches, bins and bike racks at real rest spots (probed: none in lanes or buildings)."""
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

    # benches under the roadside trees (north side of the boulevard) and in the court
    for x, y, rot in ((9554.5, 872.5, 270.0), (9575.8, 885.5, 180.0), (9543.5, 953.0, 0.0)):
        out.append(("furniture/bench", x, y, z_of(x, y), rot, 1.0))
    out.append(("furniture/bench_iron", 9560.0, 886.0, z_of(9560.0, 886.0), 180.0, 1.0))
    # litter bins: crossing, west gate, gap, courtyard
    for x, y in ((9549.0, 870.0), (9499.0, 862.6), (9576.0, 886.5), (9544.5, 952.8)):
        out.append(("furniture/bin_steel", x, y, z_of(x, y), rng(x, y, "bin").uniform(0, 360), 1.0))
    # bike racks at the Anytime entrance (west side of the landmark, on the yard)
    for x, y in ((9500.9, 843.0), (9501.8, 843.2)):
        out.append(("furniture/bike_rack", x, y, z_of(x, y), 90.0, 1.0))
    return out