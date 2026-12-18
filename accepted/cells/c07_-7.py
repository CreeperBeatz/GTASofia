"""c07_-7 - wooded slope above the ring road: one house, a farm track crossing
the north edge, nothing else in the data.  What a real place here has but the
data does not: a soil spur from the house door down to the track, two wheel
ruts worn into the track by tractors, a woodpile against the east wall of the
house and a worn soil apron at the door.  The track itself is draped by the
shared paths module (dz 0.02), so everything flat here sits above that.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng

# ------------------------------------------------------------------ sizes (m)
SPUR_W = 1.3            # soil spur house -> track
SPUR_DZ = 0.04          # 2 cm over the track drape, 4 cm over the ground
APRON_R = 1.6
APRON_DZ = 0.02
RUT_W = 0.35            # tractor wheel ruts
RUT_DZ = 0.07           # 5 cm over the track drape, 3 cm over the spur
RUT_OFF = 0.7           # rut centres each side of the track centre line
LOG_R = 0.14            # firewood logs
LOG_L = 1.35
LOG_COL = "#7b6a52"
SPUR_PTS = ((-224.0, -2888.5), (-224.0, -2920.0), (-232.0, -2950.0),
            (-238.0, -2972.0), (-242.4, -2979.9))
PILE = (-207.2, -2887.0)


def _track_pts(cell):
    """The farm track clipped to this cell (the rut ribbons must stay inside)."""
    tr = next(r for r in D.roads if r["id"] == "w208687741")
    g = LineString(tr["pts"]).intersection(sbox(*D.cells[cell]["bounds"]).buffer(1.0))
    if g.geom_type != "LineString":
        g = max((q for q in g.geoms if q.geom_type == "LineString"), key=lambda q: q.length)
    return list(g.coords)


def _ruts(pts):
    """The two wheel lines of a track: centre line offset sideways by RUT_OFF,
    normals averaged at the corners."""
    out = []
    for sgn in (1, -1):
        P = []
        for i, (x, y) in enumerate(pts):
            a = pts[max(0, i - 1)]; b = pts[min(len(pts) - 1, i + 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy) or 1.0
            P.append((x - sgn * dy / L * RUT_OFF, y + sgn * dx / L * RUT_OFF))
        out.append(P)
    return out


def build(cell, m, lod):
    g = lambda xs, ys: ground(xs, ys)
    # ---- soil spur from the house door down to the track
    m.ribbon("soil", list(SPUR_PTS), SPUR_W, z=lambda xs, ys: g(xs, ys) + SPUR_DZ)
    m.drape("soil", Point(SPUR_PTS[0]).buffer(APRON_R, 10), dz=APRON_DZ, step=2.0)

    # ---- wheel ruts along the track
    for P in _ruts(_track_pts(cell)):
        m.ribbon("soil", P, RUT_W, z=lambda xs, ys: g(xs, ys) + RUT_DZ)

    if lod:
        return
    # ---- woodpile against the east wall: three courses of logs
    x0, y0 = PILE
    z0 = ground(x0, y0)
    for k, offs in enumerate(((-0.42, -0.14, 0.14, 0.42), (-0.28, 0.0, 0.28), (-0.14, 0.14), (0.0,))):
        for dy in offs:
            z = z0 + LOG_R + 2 * LOG_R * k
            m.tube("bark", [(x0 - LOG_L / 2, y0 + dy, z), (x0 + LOG_L / 2, y0 + dy, z)],
                   LOG_R, sides=6, color=LOG_COL)