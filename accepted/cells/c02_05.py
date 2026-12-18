"""c02_05 - the small commercial strip on Ovtchar Koupel blvd + forest edge.

build(): concrete planters with hedges along the shop frontages (nothing the
         ground/props modules already draw).
place(): the few bins / benches / boards the map data does not carry: bins by
         the market and vet/cafe entrances, a bench by the ticket kiosk, bike
         racks, an info board where the forest path meets the pavement.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, roads, surfaces

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "pitch": .06, "parking": .00}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

# shop buildings that get planters / bins in front
_SHOPS = ("w96882790", "w498885512", "w1250881292", "w498882429", "w742332373")


class _S:
    def __init__(self, cell):
        self.sf = surfaces(cell)

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in self.sf.items():
            if g is not None and shapely.covers(g, pt): return k
        return None

    def ok(self, x, y, kinds=None):
        c = self.cls(x, y)
        if c in _BLOCK or roads.in_lane(x, y, .3): return False
        return kinds is None or c is None or c in kinds


def _edges(b):
    """ring edges as (p, q, mid, outward normal, length); ring is CCW"""
    ring = [tuple(p) for p in b["ring"]]
    if ring[0] != ring[-1]: ring = ring + [ring[0]]
    poly = Polygon(ring)
    cx, cy = poly.centroid.x, poly.centroid.y
    rdist = {e["i"]: e.get("road_dist", 99) for e in b.get("edges") or ()}
    out = []
    for i in range(len(ring) - 1):
        p, q = ring[i], ring[i + 1]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        if L < 1.2: continue
        nx, ny = dy / L, -dx / L
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        if (mx - cx) * nx + (my - cy) * ny < 0: nx, ny = -nx, -ny
        out.append((p, q, (dx / L, dy / L), (nx, ny), L, rdist.get(i, 99.0)))
    return out, (cx, cy)


def _planter(m, S, x, y, rot):
    """concrete box 1.1 x 0.55 x 0.5 with a clipped shrub inside; base on the surface"""
    z = float(ground(x, y)) + _DZ.get(S.cls(x, y), 0.0)
    m.box("concrete", (x, y, z + .25), (1.1, .55, .5), rot, bottom=False)
    m.box("plaster", (x, y, z + .58), (.92, .4, .22), rot, color="#4e5c36", bottom=False)


def build(cell, m, lod):
    if lod > 0: return                                  # lod1: keep the budget
    S = _S(cell)
    for bid in _SHOPS:
        b = D.by_id.get(bid)
        if not b: continue
        edges, _ = _edges(b)
        for p, q, d, n, L, rd in edges:
            if rd > 26: continue                        # only street-side walls
            t, k = 2.0, 0
            while t < L - 2.0 and k < 4:
                x = p[0] + d[0] * t + n[0] * 1.7
                y = p[1] + d[1] * t + n[1] * 1.7
                if S.ok(x, y, ("pavement", "grass", "yard", "parking")):
                    _planter(m, S, x, y, math.degrees(math.atan2(d[1], d[0])))
                    k += 1
                t += 5.5


def place(cell):
    S = _S(cell)
    out = []

    def around(bid, off, kinds, n, tag, rot_to_centre=True):
        """n spots around a building, `off` m outside its walls, facing it"""
        b = D.by_id.get(bid)
        if not b: return
        edges, cen = _edges(b)
        got = 0
        for p, q, d, nn, L, rd in edges:
            for t in (L * .3, L * .7):
                if got >= n: return
                x = p[0] + d[0] * t + nn[0] * off
                y = p[1] + d[1] * t + nn[1] * off
                if not S.ok(x, y, kinds): continue
                z = float(ground(x, y)) + _DZ.get(S.cls(x, y), 0.0)
                rot = math.degrees(math.atan2(cen[1] - y, cen[0] - x)) if rot_to_centre else 0.0
                out.append((tag, x, y, z, rot, 1.0))
                got += 1

    around("w96882790", 1.6, ("pavement", "grass", "yard"), 2, "furniture/bin_steel")
    around("w96882790", 4.5, ("pavement", "path_paved", "yard"), 2, "furniture/bench_iron")
    around("w498885512", 1.6, ("pavement", "grass", "yard"), 2, "furniture/bin_steel")
    around("w1250881291", 3.0, ("pavement", "grass", "yard"), 1, "furniture/bench_iron")   # by the kiosk
    around("w96882796", 2.2, ("pavement", "grass", "yard"), 1, "furniture/info_board")
    around("w498885512", 2.6, ("pavement",), 2, "furniture/bike_rack", False)
    around("w742332373", 1.6, ("pavement",), 1, "furniture/bin_steel")
    yield from out