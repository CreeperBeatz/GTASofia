"""c01_-5: the National History Museum forecourt (Buxton South slope).

Photo w175928323_1/_2/_5: wide paved forecourt north of the museum, a worn dirt
crossing where everyone walks instead of the paving, a row of memorial steles on
the grass to the west, benches and park lamps missing from the map data, small
flower beds flanking the entrance axis.

build(): worn-path ribbons + kerbed flower beds on the forecourt.
place(): benches, park lamps, bins around the entrance (none exist in D.points).
"""
import math
from shapely.geometry import box, LineString, Point

from ks import ground, rng, surfaces
from ks import roads as R

# --- named sizes -------------------------------------------------------------
PATH_W = 2.6                 # worn dirt crossing, m
PATH_DZ = 0.15               # sits above the 0.13 paving
BED_L, BED_W = 9.0, 2.2      # flower bed length / width
KERB_H = 0.14
PAV = 0.13                   # pavement dz used by the paths module


def _z(x, y, dz):
    return ground(x, y) + dz


def build(cell, m, lod):
    r = rng(cell, "forecourt")
    sf = surfaces(cell)
    # keep everything on the paved forecourt: clip ribbons/beds to path_paved
    paved = sf.get("path_paved")
    if paved is None:
        return

    # ---- worn dirt crossing (the band in front of the museum that everyone
    # walks across instead of the paving; north of it the park grass starts)
    lines = [
        [(-1452.0, -2451.0), (-1455.0, -2443.0), (-1452.0, -2433.0)],
        [(-1450.0, -2451.0), (-1440.0, -2443.0), (-1426.0, -2435.0)],
        [(-1470.0, -2444.0), (-1452.0, -2442.0), (-1432.0, -2443.0), (-1416.0, -2440.0)],
        [(-1455.0, -2443.0), (-1446.0, -2438.0), (-1440.0, -2432.0)],
    ]
    for pts in lines:
        ls = LineString(pts)
        if paved:
            ls = ls.intersection(paved.buffer(0.4))
        geoms = list(ls.geoms) if ls.geom_type == "MultiLineString" else [ls]
        for g in geoms:
            # the service roads cross the forecourt: keep the dirt out of their lane
            parts = R.clear(list(g.coords), margin=.4)
            for q in parts:
                g2 = LineString(q)
                if g2.length < 3.0:
                    continue
                m.ribbon("gravel", list(g2.coords), PATH_W, lambda x, y: _z(x, y, PATH_DZ), color="#b3a68e")

    # ---- kerbed flower beds flanking the entrance axis
    beds = [(-1462.0, -2445.0), (-1440.0, -2447.0)]
    for bx, by in beds:
        x0, y0, x1, y1 = bx - BED_L / 2, by - BED_W / 2, bx + BED_L / 2, by + BED_W / 2
        if any(R.in_lane(x, y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1), (bx, by))):
            continue                                  # on the service road: no bed here
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        z0 = _z(bx, by, PATH_DZ)
        if lod == 0:
            m.prism("soil", ring, z0 - 0.02, z0 + 0.10, top=True, color="#8a7a63")
            # low evergreen tufts inside: two crossed leaf cards each
            for k in range(5):
                cx = x0 + 1.0 + k * (BED_L - 2.0) / 4.0
                cy = y0 + BED_W / 2 + r.uniform(-0.3, 0.3)
                h = r.uniform(0.4, 0.7); w = r.uniform(0.5, 0.8); a = r.uniform(0, math.pi)
                for rot in (a, a + math.pi / 2):
                    dx, dy = math.cos(rot) * w / 2, math.sin(rot) * w / 2
                    zt = z0 + 0.08
                    m.quad("hedge", (cx - dx, cy - dy, zt), (cx + dx, cy + dy, zt),
                           (cx + dx, cy + dy, zt + h), (cx - dx, cy - dy, zt + h),
                           uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
            # kerb ring
            m.sweep("kerb", [(-0.07, 0.0), (0.07, 0.0), (0.07, KERB_H), (-0.07, KERB_H)],
                    ring, z=z0, closed=True, color="#b6b2a6")
        else:
            m.prism("soil", ring, z0 - 0.02, z0 + 0.10, top=True, color="#8a7a63")


def place(cell):
    r = rng(cell, "forecourt-props")
    pav = 0.13
    def ok(x, y):
        return not R.in_lane(x, y)
    # benches on the paved band in front of the museum, facing it
    benches = [(-1477.0, -2443.0, -90.0), (-1449.0, -2438.0, -90.0), (-1419.0, -2442.0, -90.0),
               (-1474.0, -2452.0, -90.0), (-1431.0, -2452.0, -90.0)]
    for x, y, rot in benches:
        if ok(x, y):
            yield "furniture/bench", x, y, ground(x, y) + pav, rot, 1.0
    # park lamps along the forecourt (map has none; the real square has them)
    lamps = [(-1484.0, -2452.0, 0), (-1456.0, -2433.0, 90), (-1420.0, -2437.0, 90), (-1414.0, -2452.0, 180)]
    for x, y, rot in lamps:
        if ok(x, y):
            yield "lights/lamp_park", x, y, ground(x, y) + pav, rot, 1.0
    # bins by the entrance
    for x, y in [(-1447.0, -2450.0), (-1455.0, -2450.5)]:
        if ok(x, y):
            yield "furniture/bin_steel", x, y, ground(x, y) + pav, r.uniform(0, 360), 1.0