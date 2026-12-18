"""c44_07 — blk. 74/75 towers, Krivina street and the Sputnik edge.

A mix of 1990s slab-and-tower blocks, one brick block and the ДГ №154 kindergarten, with a
fenced construction site on the south edge and the Slatinska reka brook crossing the west.
The mapped ground leaves the courtyards as blank grass: build() weaves worn paths between
the entrances and the footway, surfaces the mapped playground point at the east edge, and
place() sets the playground equipment and benches where people actually stand.
"""
import math
import shapely
from shapely.ops import nearest_points
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PLAY = (7154.47, -52.3)          # mapped playground point, east edge near the footway

# worn paths: courtyard links between the blocks and spurs to the footway
PATHS = [
    ((7091.0, -17.0), (7084.0, -40.0), 2.0),    # blk.75 south face down to the residential street
    ((7132.0, -44.0), (7136.0, -52.0), 1.6),    # tower south face to the small yard
    ((7128.0, -104.0), (7104.0, -99.0), 1.8),   # Krivina 33 to the two-storey row
    ((7025.0, -138.0), (7013.0, -106.0), 1.8),  # Sputnik 21 down past the warehouse
    ((7152.0, -50.0), (7172.0, -31.0), 1.8),    # playground to the footway
]
SPURS = ("w225072650", "w225072638", "w166204024", "w413190387", "w166205895", "w166205894")


def _edge_out(b, off):
    e = min(b["edges"], key=lambda e: e.get("road_dist") if e.get("road_dist") is not None else 99)
    ring = b["ring"]; i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1.0
    nx, ny = dy / L, -dx / L
    return ((p[0] + q[0]) / 2 + nx * off, (p[1] + q[1]) / 2 + ny * off), (nx, ny)


def build(cell, m, lod):
    bx = cell_box(cell)
    sf = surfaces(cell)
    hard = [sf.get(k) for k in ("carriageway", "tram_bed", "water") if sf.get(k) is not None]
    hard = shapely.union_all(hard) if hard else None
    step = 2.0 if lod == 0 else 4.0

    def lay(a, b, w):
        g = LineString([a, b]).buffer(w / 2, cap_style=2, join_style=2).intersection(bx)
        if hard is not None: g = g.difference(hard.buffer(0.15))
        if not g.is_empty: m.drape("soil", g, 0.10, step)

    for a, b, w in PATHS: lay(a, b, w)
    for bid in SPURS:
        b = D.by_id.get(bid)
        if b is None: continue
        (x, y), _ = _edge_out(b, 1.2)
        best, bd = None, 1e18
        for r in D.in_cell("roads", "c44_07"):
            g = LineString(r["pts"])
            q = nearest_points(Point(x, y), g)[1]
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < bd: bd, best = d, (q.x, q.y)
        if best and bd < 3600: lay((x, y), best, 2.0)
    g = Point(*PLAY).buffer(8.0, resolution=12).intersection(bx)
    if hard is not None: g = g.difference(hard.buffer(0.15))
    if not g.is_empty: m.drape("sand", g, 0.10, step)


def place(cell):
    z = float(ground(*PLAY)) + 0.10
    r = rng("c44_07", "play")
    yield "furniture/swing", PLAY[0] - 3.0, PLAY[1] + 1.2, z, r.uniform(70, 95), 1.0
    yield "furniture/slide", PLAY[0] + 2.8, PLAY[1] - 0.8, z, r.uniform(-40, -10), 1.0
    yield "furniture/climbing_frame", PLAY[0] - 0.4, PLAY[1] - 4.2, z, r.uniform(160, 200), 1.0
    zb = float(ground(7170.0, -33.0)) + 0.06
    yield "furniture/bench", 7170.0, -33.0, zb, -55.0, 1.0
    yield "furniture/bin_steel", 7169.0, -31.5, zb, 0.0, 1.0
    zk = float(ground(7184.0, -28.0)) + 0.06
    yield "furniture/bench", 7184.0, -28.0, zk, 100.0, 1.0