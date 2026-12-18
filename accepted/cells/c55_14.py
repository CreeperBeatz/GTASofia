"""c55_14 - Sofia Airport Terminal 1 landside forecourt.

The terminal itself is gen/landmarks/w89155443.py. This file only adds the ground
detail of the forecourt: a paved slab band along the facade, the monument plinth
paving, worn desire-lines from the parking to the entrances, one flagpole with the
tricolour, and a few bollards at the plaza edge.

Sizes in metres; z from ground(). Everything stays inside the cell box 9200..9400 / 1200..1400.
"""
import math
import shapely
from ks import Mesh, ground, rng, surfaces

X0, X1 = 9200.0, 9400.0
Y0, Y1 = 1200.0, 1400.0

TER_SZ = 26.0            # width of the paved band in front of the facade
PLAZA_DZ = 0.145         # 1.5 cm above the paths module PAVE_Z (0.13): no coplanar flicker
MON = (9315.1, 1260.8)   # Konstantin Tsiolkovsky monument point
FLAG = (9326.3, 1265.7)  # mapped flagpole
FLAG_H = 11.0


def _clip(g):
    """Keep a shape inside the cell box."""
    return g.intersection(shapely.box(X0 + 2, Y0 + 2, X1 - 2, Y1 - 2))


def _paving(m, g, dz=PLAZA_DZ, color=None, step=6.0):
    g = _clip(g)
    if g.is_empty or g.area < 1: return
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if p.area > 2: m.drape("paving_slab", p, dz, step, color)


def _band_along(m, line, width, dz):
    """Paved band of `width` either side of a polyline (the facade line)."""
    g = shapely.LineString(line).buffer(width / 2, cap_style=2, join_style=2)
    _paving(m, g, dz)


def _flagpole(m, x, y, h, stripes, rot=200.0):
    """Ground pole with a hanging tricolour: pole tube + three stripe quads."""
    g = ground(x, y)
    m.tube("metal", [(x, y, g - 0.2), (x, y, g + h)], 0.09, 8, "#b9bcbe")
    m.tube("metal", [(x, y, g + h - 0.1), (x, y, g + h + 0.25)], 0.13, 8, "#8d9094")
    a = math.radians(rot)
    dx, dy = math.cos(a), math.sin(a)          # flag flies to this bearing
    nx, ny = -dy, dx
    fw, fh = 2.6, 0.55                         # flag length, stripe height
    z0 = g + h - 0.55
    for i, col in enumerate(stripes):
        za = z0 - (i + 1) * fh
        zb = z0 - i * fh
        p0 = (x + dx * 0.12, y + dy * 0.12, zb)
        p1 = (x + dx * fw, y + dy * fw, zb - 0.10)
        p2 = (x + dx * fw, y + dy * fw, za - 0.10)
        p3 = (x + dx * 0.12, y + dy * 0.12, za)
        m.quad("fabric", p0, p1, p2, p3, color=col)


def build(cell, m, lod):
    S = surfaces(cell)
    road = S.get("carriageway") or shapely.GeometryCollection()
    parked = S.get("parking") or shapely.GeometryCollection()
    bld = S.get("building") or shapely.GeometryCollection()
    wood = S.get("wood") or shapely.GeometryCollection()
    keep = shapely.union_all([road, parked, bld, wood])          # already built elsewhere

    # ---- paved band along the landside facade (curb line from the landmark doc)
    facade = [(9296, 1312), (9316, 1306), (9337, 1296), (9360, 1293), (9398, 1292)]
    band = shapely.LineString(facade).buffer(TER_SZ / 2, cap_style=2, join_style=2)
    band = band.union(shapely.box(9380, 1268, 9398, 1296))          # bus-stop apron
    _paving(m, band.difference(keep))

    # ---- monument plinth paving + a paved cross-path to the flag
    #      (the monument island lies inside the parking polygon: pave over it, dz above the bays)
    hard = shapely.union_all([bld, wood])
    mono = shapely.Point(MON).buffer(7.5, resolution=8)
    _paving(m, mono.difference(hard), PLAZA_DZ + 0.01)
    _paving(m, shapely.LineString([MON, FLAG, (9345, 1272)]).buffer(1.6, cap_style=2).difference(hard), PLAZA_DZ)

    # ---- worn desire-lines: parking -> terminal entrances (unpaved, slightly above grass)
    for line in ([(9310, 1240), (9316, 1256), (9322, 1272), (9330, 1290)],
                 [(9352, 1238), (9352, 1258), (9350, 1276), (9348, 1296)],
                 [(9388, 1250), (9386, 1268), (9384, 1288)]):
        g = _clip(shapely.LineString(line).buffer(1.0, cap_style=1).difference(keep))
        if not g.is_empty:
            for p in (g.geoms if hasattr(g, "geoms") else [g]):
                if p.area > 2: m.drape("gravel", p, 0.10, 4)   # 2 cm clear of the yard patches

    if lod >= 1: return                                       # far: only the silhouette things
    _flagpole(m, FLAG[0], FLAG[1], FLAG_H, ("#f4f2ec", "#2f7d4e", "#d0342c"), rot=205.0)


def place(cell):
    # the monument: a bronze figure on its plinth, facing the terminal
    yield "furniture/statue", MON[0], MON[1], ground(*MON) + 0.14, 205.0, 1.0