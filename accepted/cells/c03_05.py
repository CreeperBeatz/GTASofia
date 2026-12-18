"""c03_05 - the Tsar Boris III boulevard: 1970-80s tower row on the SE side,
panel blocks and low commercial behind, garages and sheds at the back.

build(): paved courtyard paths from the back (quiet) sides of the big blocks,
         so the interiors are not bare dirt; lod1 stays empty.
place(): benches and bins the data does not carry - courtyard seating between
         the towers, bins at the street-side shop entrances, bike racks.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, roads, surfaces

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "pitch": .06, "parking": .00}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

# blocks that get a courtyard path on their back side
_BLOCKS = ("w166218853", "w1324641160", "w1324641158", "w1324482121",
           "w363225548", "w1198476044", "w363225522", "w310184331", "w1342970614")
# buildings whose street-side entrances get bins / bike racks
_FRONT = ("w1324482121", "w1324641158", "w363225523", "w310184331", "w166215061")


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
    ring = [tuple(p) for p in b["ring"]]
    if ring[0] != ring[-1]: ring = ring + [ring[0]]
    poly = Polygon(ring)
    cx, cy = poly.centroid.x, poly.centroid.y
    rdist = {e["i"]: e.get("road_dist", 99) for e in b.get("edges") or ()}
    party = {e["i"]: e.get("party", 0.0) for e in b.get("edges") or ()}
    out = []
    for i in range(len(ring) - 1):
        p, q = ring[i], ring[i + 1]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        if L < 1.2: continue
        nx, ny = dy / L, -dx / L
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        if (mx - cx) * nx + (my - cy) * ny < 0: nx, ny = -nx, -ny
        out.append((p, (dx / L, dy / L), (nx, ny), L, rdist.get(i, 99.0), party.get(i, 0.0)))
    return out, (cx, cy)


def build(cell, m, lod):
    if lod > 0: return
    S = _S(cell)
    bx = D.cells[cell]["bounds"]
    box = shapely.box(bx[0] + 2.5, bx[1] + 2.5, bx[2] - 2.5, bx[3] - 2.5)
    for bid in _BLOCKS:
        b = D.by_id.get(bid)
        if not b: continue
        edges, _ = _edges(b)
        for p, d, n, L, rd, pt in edges:
            if rd < 12 or pt > .5: continue             # quiet back side only
            w = min(L * .7, 16.0)
            c1 = (p[0] + d[0] * (L - w) / 2 + n[0] * .4, p[1] + d[1] * (L - w) / 2 + n[1] * .4)
            c2 = (c1[0] + n[0] * 11, c1[1] + n[1] * 11)
            c3 = (c2[0] + d[0] * w, c2[1] + d[1] * w)
            c4 = (c1[0] + d[0] * w, c1[1] + d[1] * w)
            pts = (c1, c2, c3, c4)
            if not all(S.ok(x, y) for x, y in pts): continue
            g = Polygon(pts).intersection(box)
            if g.is_empty or g.area < 8: continue
            m.drape("paving_slab", g, dz=.05, step=4.0)


def place(cell):
    S = _S(cell)
    out = []

    def ring_pts(bid, off, kinds, n, tag, back=False, rot_to_centre=True):
        b = D.by_id.get(bid)
        if not b: return
        edges, cen = _edges(b)
        got = 0
        for p, d, nn, L, rd, pt in edges:
            if got >= n: return
            if back and (rd < 12 or pt > .5): continue
            if not back and rd > 30: continue
            for t in (L * .35, L * .65):
                if got >= n: break
                x = p[0] + d[0] * t + nn[0] * off
                y = p[1] + d[1] * t + nn[1] * off
                if not S.ok(x, y, kinds): continue
                z = float(ground(x, y)) + _DZ.get(S.cls(x, y), 0.0)
                rot = math.degrees(math.atan2(cen[1] - y, cen[0] - x)) if rot_to_centre else rng(x, y, "seat").uniform(0, 360)
                out.append((tag, x, y, z, rot, 1.0))
                got += 1

    # courtyard seating behind the towers
    for bid in ("w1324641160", "w1324641158", "w1324482121", "w166218853", "w363225548", "w1198476044"):
        ring_pts(bid, 4.0, ("grass", "yard", "pavement", "parking"), 1, "furniture/bench_iron", back=True)
    ring_pts("w310184331", 4.0, ("grass", "yard", "pavement"), 1, "furniture/bench_iron", back=True)
    ring_pts("w1342970614", 4.0, ("grass", "yard", "pavement"), 1, "furniture/bench_iron", back=True)
    # bins at the street-side entrances
    for bid in _FRONT:
        ring_pts(bid, 1.6, ("pavement", "grass", "yard"), 1, "furniture/bin_steel")
    ring_pts("w1324482121", 2.6, ("pavement",), 2, "furniture/bike_rack", rot_to_centre=False)
    yield from out