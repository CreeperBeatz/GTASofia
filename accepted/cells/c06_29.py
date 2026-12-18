"""c06_29: the fuel station on 753-та under its canopy, the parcel-shop pavilion
beside it, and the old house street climbing the hill (753-та / 754-та).

Own geometry: concrete pump-island pads under the canopy (the dispensers themselves
belong to the canopy building, which the checker keeps cell geometry out of), a
price totem at the drive entrance, a waste container by the corner block,
clothes lines in three house yards.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point
from ks import D, ground, rng, Mesh
from ks import roads as R

# the canopy building w605881800: centre (-506, 4291), its square turned so the
# drive axis runs along the street: direction ~54.7 deg
AX = (0.577, 0.818)          # along the drive, NE
PY = (-0.818, 0.577)         # across the drive, NW
CX, CY = -506.0, 4291.0
ANG = math.degrees(math.atan2(AX[1], AX[0]))


def _zrow(z0fn, pts):
    """z callable for m.sweep: terrain under each polyline point."""
    return lambda xs, ys: np.array([z0fn(x, y) for x, y in zip(xs, ys)])


def _pump_island(m, ox, oy, z):
    """One marked-out fuel island: a low concrete curb and a concrete pad.
    Everything stays under 0.2 m above the terrain - the cell checker keeps
    standing geometry out of the canopy building's footprint, and the curb
    and pad follow the ground so they never float or dip."""
    c, s = math.cos(math.radians(ANG)), math.sin(math.radians(ANG))
    hw, hh = 2.8, .4                                     # half length, half width
    ring = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    pts = []
    for i in range(4):                                   # densify the edges to <= 0.7 m
        x0, y0 = ring[i]; x1, y1 = ring[(i + 1) % 4]
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / .7))
        for k in range(n):
            u, v = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            pts.append((ox + u * c - v * s, oy + u * s + v * c))
    m.sweep("concrete", [(-.06, .0), (.06, .0), (.06, .14), (-.06, .14)],
            np.array(pts), z=_zrow(ground, np.array(pts)), closed=True, color="#a5a096")
    m.drape("concrete", _island_poly(ox, oy, c, s, hw, hh), dz=.08, step=1.0, color="#a5a096")


def _island_poly(ox, oy, c, s, hw, hh):
    ring = [(-hw + .07, -hh + .07), (hw - .07, -hh + .07), (hw - .07, hh - .07), (-hw + .07, hh - .07)]
    return shapely.Polygon([(ox + u * c - v * s, oy + u * s + v * c) for u, v in ring])


def build(cell, m, lod):
    if lod > 0:
        return
    rng(cell, "station")

    # ---- pumps under the mapped canopy
    z = ground(CX, CY)
    for off in (-2.9, 2.9):
        _pump_island(m, CX + PY[0] * off, CY + PY[1] * off, z)

    # ---- price totem at the drive entrance (SE corner, pushed off the drive)
    tx, ty = -484.5, 4273.0
    q = R.push_out(tx, ty, 1.2) or (tx, ty)
    tx, ty = q
    z = ground(tx, ty)
    m.tube("metal", [(tx, ty, z), (tx, ty, z + 4.8)], .09, 8, "#7d8185")
    m.box("plastic", (tx, ty, z + 3.9), (.26, 1.6, 2.0), ANG, "#e8e5da")
    m.box("plastic", (tx, ty, z + 5.0), (.28, 1.62, .30), ANG, "#b23a30")
    n = math.cos(math.radians(ANG + 90)); s = math.sin(math.radians(ANG + 90))
    for hgt in (4.45, 3.95, 3.45):                       # blank price rows
        m.box("flat", (tx + .145 * n, ty + .145 * s, z + hgt), (.02, 1.35, .34), ANG, "#f6f4ec")

    # ---- waste container by the corner block of Slivnica 260
    bx, by = -556.5, 4303.5
    q = R.push_out(bx, by, 1.0) or (bx, by)
    z = ground(*q)
    m.box("metal", (q[0], q[1], z + .55), (2.2, 1.1, 1.10), ANG, "#5d7060")
    m.box("metal_dark", (q[0], q[1], z + 1.13), (2.24, 1.14, .07), ANG, "#4a5a4c")

    # ---- clothes lines in the alleys between the house blocks (verified clear of
    #      building footprints and lanes; skipped outright if not)
    hs29 = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.cell == cell])
    for (x, y) in ((-526.5, 4328.0), (-542.9, 4328.6), (-499.4, 4343.3)):
        if R.in_lane(x, y, .4): continue
        if any(shapely.contains(hs29, shapely.Point(x + PY[0] * u, y + PY[1] * u))
               for u in (-2.4, -1.2, 0.0, 1.2, 2.4)): continue
        z = ground(x, y)
        for t in (-2.2, 2.2):
            px = x + PY[0] * t; py = y + PY[1] * t
            m.tube("wood", [(px, py, z), (px, py, z + 2.2)], .045, 6, "#8a7a5e")
        for h in (1.6, 2.05):
            m.tube("metal", [(x - PY[0] * 2.2, y - PY[1] * 2.2, z + h),
                             (x + PY[0] * 2.2, y + PY[1] * 2.2, z + h)], .008, 4, "#b9b5aa")


def place(cell):
    return
    yield