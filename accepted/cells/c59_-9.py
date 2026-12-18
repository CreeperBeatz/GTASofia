"""c59_-9 - the last lots of bul. Prof. Tsvetan Lazarov before the scrub: two old
one-storey houses with their little yards, the yard road that climbs between them to the
Koflex gate, and the bare industrial ground west of the warehouse.

The houses get concrete landings, a clothes line and bins; the yard road gets a worn
verge; the bare ground gets two short truck ruts. The scrub itself is left to the trees.
"""
import math
import shapely
from shapely.geometry import Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R


def _worn(m, pts, w, mat="gravel", dz=0.09, color="#c9c5bb"):
    """A worn desire-line: flat strip lying on the terrain."""
    m.ribbon(mat, pts, w, lambda xs, ys: ground(xs, ys) + dz, color)


def _patch(m, ring, mat, dz, color):
    m.drape(mat, Polygon(ring), dz, 2.0, color)


def _clothesline(m, a, b, h=2.1, r=None):
    """Two steel poles with a slightly sagging line between them (a, b = x, y),
    and a few faded bits of laundry hanging on it."""
    for p in (a, b):
        z = ground(*p)
        m.tube("metal", [(p[0], p[1], z), (p[0], p[1], z + h)], 0.03, color="#7d8288")
    za, zb = ground(*a) + h - 0.06, ground(*b) + h - 0.06
    A = (a[0], a[1], za)
    B = (b[0], b[1], zb)
    M = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 - 0.12)
    m.tube("metal", [A, M, B], 0.02, sides=4, color="#9aa0a4")
    dx, dy = B[0] - A[0], B[1] - A[1]
    L = math.hypot(dx, dy) or 1.0
    dx, dy = dx / L * 0.22, dy / L * 0.22
    for t, col in ((0.30, "#c9c5bd"), (0.52, "#93a7ba"), (0.78, "#b0766a")):
        u = 1 - t
        px = u * u * A[0] + 2 * u * t * M[0] + t * t * B[0]
        py = u * u * A[1] + 2 * u * t * M[1] + t * t * B[1]
        pz = u * u * A[2] + 2 * u * t * M[2] + t * t * B[2]
        w = (r.uniform(.8, 1.15) if r else 1.0)
        m.quad("metal", (px - dx, py - dy, pz), (px + dx, py + dy, pz),
               (px + dx, py + dy, pz - .62 * w), (px - dx, py - dy, pz - .62 * w), color=col)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "details")

    # ---------------- house 1 (10020.8, -3237.5), long wall facing SW ----------------
    # concrete landing along the SW wall, then a worn path down to the pavement
    _patch(m, [(10014.0, -3235.7), (10023.2, -3244.1), (10021.2, -3246.3), (10012.0, -3237.9)],
           "concrete", 0.10, "#a8a49b")
    _worn(m, [(10016.5, -3243.5), (10017.0, -3247.0), (10018.5, -3250.5)], 1.5, "gravel", 0.09, "#c4c0b6")
    if lod == 0:
        # the yard is on the NW side of the rotated house, next to its short back wall
        _clothesline(m, (10013.4, -3232.6), (10015.9, -3230.2), r=r)

    # ---------------- house 2 (10078.1, -3235.1), apron on the yard-road side --------
    _patch(m, [(10076.6, -3230.6), (10082.2, -3232.7), (10083.1, -3230.4), (10077.5, -3228.3)],
           "concrete", 0.10, "#a6a29a")
    if lod == 0:
        # short dirt spur south of the house, and a track east into the bare ground
        _worn(m, [(10078.0, -3239.6), (10077.0, -3242.0), (10076.0, -3244.0)], 1.4, "gravel", 0.09, "#c6c2b6")
        _worn(m, [(10083.0, -3230.0), (10088.0, -3228.6), (10092.0, -3227.5)], 1.8, "gravel", 0.09, "#c2beb2")

    # ---------------- the bare industrial ground west of the Koflex wall -------------
    if lod == 0:
        # two short truck ruts, darker where the wheels have cut through
        pts = [(10042, -3244), (10048, -3247), (10053, -3250)]
        m.ribbon("gravel", pts, 2.4, lambda xs, ys: ground(xs, ys) + 0.10, "#a29c8f")
        m.ribbon("gravel", pts, 1.0, lambda xs, ys: ground(xs, ys) + 0.12, "#918b7e")
        pts2 = [(10046, -3241), (10051, -3243), (10056, -3247)]
        m.ribbon("gravel", pts2, 2.2, lambda xs, ys: ground(xs, ys) + 0.10, "#a29c8f")


def place(cell):
    g = ground
    # house 1: bench in the yard, bins by the landing
    yield "furniture/bench_iron", 10020.5, -3247.0, g(10020.5, -3247.0) + 0.08, 55, 1.0
    yield "furniture/bin_steel", 10017.5, -3241.0, g(10017.5, -3241.0) + 0.10, 0, 1.0
    # house 2: one bin on the apron
    yield "furniture/bin_steel", 10077.5, -3229.8, g(10077.5, -3229.8) + 0.10, 0, 1.0
    # a bag of rubbish by the path where the pavement begins
    yield "furniture/trashbag", 10018.9, -3249.6, g(10018.9, -3249.6) + 0.09, 40, 1.0