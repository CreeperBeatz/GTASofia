"""c16_06: the south end of the Ivan Vazov estate, between bul. "Bela Cherkva" and Южен парк:
six rotated panel blocks (4, 6, 9, 10, 11, 14), the old house of Bela Cherkva 16 (police
reception), and the courtyard between blocks 11 and 14. What the ground modules do not know:
worn gravel desire-lines through the yards, a small paved court with benches between blocks
11 and 14, and bike racks at the entrances of blocks 6 and 11. Standalone: nothing is
imported from other cell files."""
import math
import numpy as np
from shapely.geometry import Point, LineString
from ks import Mesh, ground, rng, surfaces, cell_box

# ---- sizes (m)
PATH_W = 1.1          # half-width of a worn desire-line
COURT_R = 2.6         # radius of the paved court between blocks 11 and 14
COURT = (1540.0, -269.0)


def _z(cell, x, y):
    """Prop height above terrain: pavement level on paved ground, a little above yard/grass."""
    g = surfaces(cell)
    for k in ("pavement", "path_paved", "cycleway"):
        q = g.get(k)
        if q is not None and q.contains(Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y) + 0.06


def _track(p0, p1):
    """A worn desire-line as a shapely strip along p0..p1."""
    return LineString([p0, p1]).buffer(PATH_W, cap_style=2, join_style=2)


def build(cell, m, lod):
    if lod > 1:
        return
    step = 4 if lod == 0 else 8

    # ---- worn gravel desire-lines across the yards --------------------------------
    tracks = [
        # diagonal from the Bubotinov street up to the service road behind blocks 4 and 9
        _track((1432, -232), (1442, -225)),
        _track((1442, -225), (1456, -216)),
        # along the south side of block 10, down to the seats by its south-east corner
        _track((1446, -239), (1496, -254)),
        _track((1496, -254), (1504, -262)),
        # from the Bela Cherkva pavement north into the court between blocks 11 and 14
        _track((1540, -276), (1538, -264)),
        _track((1538, -264), (1536, -252)),
    ]
    for t in tracks:
        m.drape("gravel", t, 0.02, step)

    # ---- paved court with the two benches, between blocks 11 and 14 ----------------
    ring = [(COURT[0] + COURT_R * math.cos(a), COURT[1] + COURT_R * math.sin(a))
            for a in np.arange(0, 2 * math.pi, math.pi / 8)]
    m.drape("paving_slab", LineString(ring + [ring[0]]).buffer(0.3, join_style=2), 0.13, step)


def place(cell):
    out = []
    z = lambda x, y: _z(cell, x, y)
    # two iron benches on the court between blocks 11 and 14, plus a bin
    out.append(("furniture/bench_iron", 1536.0, -272.0, z(1536.0, -272.0), 30, 0.95))
    out.append(("furniture/bench_iron", 1544.0, -266.0, z(1544.0, -266.0), 210, 0.95))
    out.append(("furniture/bin_steel", 1541.0, -271.0, z(1541.0, -271.0), 0, 1))
    # bench by the west entrance of block 14
    out.append(("furniture/bench_iron", 1531.0, -248.0, z(1531.0, -248.0), 180, 0.95))
    # bike racks at the entrances of blocks 11 and 6
    out.append(("furniture/bike_rack", 1517.0, -253.8, z(1517.0, -253.8), 90, 1))
    out.append(("furniture/bike_rack", 1436.0, -239.0, z(1436.0, -239.0), 15, 1))
    # bench near the bus stop on the east side of Bela Cherkva
    out.append(("furniture/bench_iron", 1594.0, -275.5, z(1594.0, -275.5), 180, 0.95))
    return out