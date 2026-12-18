"""c03_06 - Park Slavia with the two 1950-60s brick blocks, two kindergartens,
the school (DVODLRG Sv. Ivan Rilchi) and the football pitch.

build(): short paved links from the kindergarten / block entrances to the
         pavement, where the map has none.
place(): park furniture the data does not carry: benches scattered in the park
         and by the kindergartens, bins, a drinking fountain by the playground,
         an info board at the park gate, bike racks at the school.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, roads, surfaces

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "pitch": .06, "parking": .00}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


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


def _areas(cell, kind):
    return [a for a in D.in_cell("areas", cell) if a["kind"] == kind]


def build(cell, m, lod):
    if lod > 0: return
    S = _S(cell)
    bx = D.cells[cell]["bounds"]
    box = shapely.box(bx[0] + 2.5, bx[1] + 2.5, bx[2] - 2.5, bx[3] - 2.5)
    for bid in ("w117070889", "w117065731", "w117070886", "w117070893"):
        b = D.by_id.get(bid)
        if not b: continue
        edges, _ = _edges(b)
        for p, d, n, L, rd, pt in edges:
            if rd > 30 or pt > .5 or L < 6: continue    # street side, own wall
            w = min(3.0, L * .5)
            c1 = (p[0] + d[0] * (L - w) / 2 + n[0] * .4, p[1] + d[1] * (L - w) / 2 + n[1] * .4)
            c2 = (c1[0] + n[0] * 7, c1[1] + n[1] * 7)
            c3 = (c2[0] + d[0] * w, c2[1] + d[1] * w)
            c4 = (c1[0] + d[0] * w, c1[1] + d[1] * w)
            mid = ((c1[0] + c3[0]) / 2, (c1[1] + c3[1]) / 2)
            if S.cls(*mid) not in ("grass", "yard", "wood"): continue
            if not all(S.ok(x, y) for x, y in (c1, c2, c3, c4)): continue
            g = Polygon((c1, c2, c3, c4)).intersection(box)
            if g.is_empty or g.area < 4: continue
            m.drape("paving_slab", g, dz=.05, step=3.0)


def place(cell):
    S = _S(cell)
    out = []
    r = rng(cell, "c03_06")

    def zrot(x, y, rot=None):
        return float(ground(x, y)) + _DZ.get(S.cls(x, y), 0.0), (rot if rot is not None else r.uniform(0, 360))

    # ---- benches scattered through Park Slavia, well apart
    parks = _areas(cell, "leisure=park")
    if parks:
        poly = Polygon(parks[0]["ring"], parks[0].get("holes") or ())
        inner = poly.buffer(-8)
        x0, y0, x1, y1 = inner.bounds
        cand, step = [], max(6.0, min(14.0, (x1 - x0) / 12))
        yy = y0 + step / 2
        while yy <= y1:
            xx = x0 + step / 2
            while xx <= x1:
                if inner.contains(Point(xx, yy)) and S.ok(xx, yy, ("grass", "wood")):
                    cand.append((xx, yy))
                xx += step
            yy += step
        r.shuffle(cand)
        got = []
        for x, y in cand:
            if len(got) >= 5: break
            if any(math.dist((x, y), g) < 28 for g in got): continue
            got.append((x, y))
            z, rot = zrot(x, y, r.uniform(0, 360))
            out.append(("furniture/bench", x, y, z, rot, 1.0))
            out.append(("furniture/bin_steel", x + 2.0, y + 1.2,
                        float(ground(x + 2, y + 1.2)) + _DZ.get(S.cls(x + 2, y + 1.2), 0.0), r.uniform(0, 360), 1.0))

    # ---- playground: drinking fountain a few metres off
    for p in D.points.get("playground", ()):
        if p.get("cell") != cell: continue
        x, y = p["x"] + 6.0, p["y"] + 4.0
        if S.ok(x, y, ("grass", "playground", "yard")):
            z, rot = zrot(x, y)
            out.append(("furniture/drinking_fountain", x, y, z, rot, 1.0))

    # ---- kindergartens: bench + bin at the entrance side
    for bid in ("w117070889", "w117065731"):
        b = D.by_id.get(bid)
        if not b: continue
        edges, cen = _edges(b)
        got = 0
        for p, d, n, L, rd, pt in edges:
            if got >= 2: break
            if rd > 30 or pt > .5: continue
            for t in (L * .4, L * .6):
                if got >= 2: break
                x = p[0] + d[0] * t + n[0] * 2.2
                y = p[1] + d[1] * t + n[1] * 2.2
                if not S.ok(x, y, ("pavement", "grass", "yard")): continue
                z, rot = zrot(x, y, math.degrees(math.atan2(cen[1] - y, cen[0] - x)))
                out.append(("furniture/bench_iron" if got == 0 else "furniture/bin_steel", x, y, z, rot, 1.0))
                got += 1

    # ---- school: bike racks by the gate
    for a in _areas(cell, "amenity=school"):
        poly = Polygon(a["ring"], a.get("holes") or ())
        x, y = poly.exterior.interpolate(.25, normalized=True).coords[0]
        if S.ok(x, y, ("pavement", "grass", "yard")):
            z, rot = zrot(x, y, r.uniform(0, 360))
            out.append(("furniture/bike_rack", x, y, z, rot, 1.0))

    yield from out