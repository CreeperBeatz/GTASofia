"""c44_08 — blk. 67 / 67А / 76 / 77 slab estate (Hristo Smirnenski South).

The cell is four 1980s panel slabs around a grass courtyard lattice with a small pond and
scrub to the west. What the mapped ground leaves blank is the footfall: worn dirt paths
between the entrances, the playground at the west edge (a mapped point with no area) and
the picnic corner. build() lays the worn paths and the playground surfacing; place() puts
the playground set, a bench by the picnic table and bins at the two busiest corners.
"""
import math
import shapely
from shapely.ops import nearest_points
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PLAY = (7014.6, 138.0)           # mapped playground point (no leisure area -> no auto furniture);
                                 # the mapped footway crosses it, so the set sits west of that
PICNIC = (7016.34, 102.4)        # mapped picnic_table point (furniture places the table)

# worn paths: (a, b, width). Courtyard links between slabs and the shop, entrance spurs.
PATHS = [
    ((7046.0, 132.0), (7046.0, 95.0), 2.2),     # blk.67 south face down to the convenience shop
    ((7046.0, 92.0), (7047.5, 60.0), 2.0),      # shop down to blk.67А
    ((7049.0, 55.0), (7060.0, 52.0), 1.8),      # blk.67А east side towards the service lane
    ((7086.0, 74.0), (7090.0, 60.0), 2.0),      # blk.76 south face to the residential street
    ((7125.0, 38.0), (7132.0, 36.0), 2.0),      # blk.77 to the service lane
    (PLAY, (PICNIC[0] - 1.0, PICNIC[1] + 2.0), 1.6),   # playground to the picnic corner
    ((7017.5, 104.0), (7030.0, 110.0), 1.6),    # picnic corner towards the slab row
]


def _edge_out(b, off):
    """(point, outward normal) of the building edge with the nearest road, pushed `off` out."""
    e = min(b["edges"], key=lambda e: e.get("road_dist") if e.get("road_dist") is not None else 99)
    ring = b["ring"]; i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1.0
    nx, ny = dy / L, -dx / L
    return ((p[0] + q[0]) / 2 + nx * off, (p[1] + q[1]) / 2 + ny * off), (nx, ny)


def _spur(b, width):
    """Worn path from the road-side entrance out to the mapped road."""
    (x, y), (nx, ny) = _edge_out(b, 1.2)
    best, bd = None, 1e18
    for r in D.in_cell("roads", "c44_08"):
        g = LineString(r["pts"])
        q = nearest_points(Point(x, y), g)[1]
        if (q.x - x) ** 2 + (q.y - y) ** 2 < bd: bd, best = (q.x - x) ** 2 + (q.y - y) ** 2, (q.x, q.y)
    if best and bd < 3600:
        return [(x, y), best, width]
    return None


def build(cell, m, lod):
    bx = cell_box(cell)
    sf = surfaces(cell)
    hard = [sf.get(k) for k in ("carriageway", "tram_bed", "water") if sf.get(k) is not None]
    hard = shapely.union_all(hard) if hard else None
    step = 2.0 if lod == 0 else 4.0
    for a, b, w in PATHS:
        g = LineString([a, b]).buffer(w / 2, cap_style=2, join_style=2).intersection(bx)
        if hard is not None: g = g.difference(hard.buffer(0.15))
        if g.is_empty: continue
        m.drape("soil", g, 0.10, step)
    for bid in ("w225069173", "w225069120", "w225069179", "w503828158", "w286878573", "w166204467", "w305855191"):
        b = D.by_id.get(bid)
        if b is None: continue
        s = _spur(b, 2.0)
        if s:
            g = LineString(s[:2]).buffer(s[2] / 2, cap_style=2, join_style=2).intersection(bx)
            if hard is not None: g = g.difference(hard.buffer(0.15))
            if not g.is_empty: m.drape("soil", g, 0.10, step)
    # playground surfacing: a worn sand circle under the set
    g = Point(*PLAY).buffer(7.0, resolution=12).intersection(bx)
    if hard is not None: g = g.difference(hard.buffer(0.15))
    if not g.is_empty: m.drape("sand", g, 0.10, step)


def place(cell):
    z = float(ground(*PLAY)) + 0.10
    r = rng("c44_08", "play")
    yield "furniture/swing", PLAY[0] - 2.6, PLAY[1] + 0.8, z, r.uniform(80, 100), 1.0
    yield "furniture/slide", PLAY[0] + 1.2, PLAY[1] - 1.4, z, r.uniform(-35, -15), 1.0
    yield "furniture/climbing_frame", PLAY[0] - 1.0, PLAY[1] - 3.8, z, r.uniform(170, 190), 1.0
    yield "furniture/seesaw", PLAY[0] + 1.4, PLAY[1] + 3.4, z, r.uniform(20, 40), 1.0
    zb = float(ground(PICNIC[0] + 2.0, PICNIC[1] - 2.0)) + 0.06
    yield "furniture/bench", PICNIC[0] + 2.0, PICNIC[1] - 2.0, zb, -15.0, 1.0
    yield "furniture/bin_steel", PICNIC[0] + 1.2, PICNIC[1] - 3.0, zb, 0.0, 1.0
    zs = float(ground(7046.0, 93.5)) + 0.06
    yield "furniture/bin_steel", 7046.0, 93.5, zs, 0.0, 1.0
    yield "furniture/bench", 7044.8, 97.0, zs, 90.0, 1.0