"""Hand-made details for c09_01 (бул. България 45-55): the metal shopping row (Billa & co),
the 10-floor Арт баня tower complex, the clinic/Jumbo block and 47Е.
Worn dirt paths from the shop doors across the yards to the big car parks, benches and bins
along the shop row, a tram stop shelter on the boulevard, bike racks by the clinic,
a few trees in the grass strips. Everything is placed from the map data; sizes below."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks.mesh import Mesh

PATH_W = 1.5          # worn dirt path width, m
PATH_DZ = .09
BENCH_L = 1.8
BED_L, BED_W, BED_H = 2.4, 1.0, .28
TREE_SPACING = 14.0

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "wood": .06, "playground": .06,
       "parking": .0, "bare": .0, "tram_bed": .0}


class Kit:
    def __init__(self, cell):
        self.cell, self.sf = cell, surfaces(cell)
        self.cb = cell_box(cell).buffer(-.6)
        near = cell_box(cell).buffer(35)
        hs = [b.poly() for b in D.buildings if b.poly().intersects(near)]
        self.hs = unary_union(hs) if hs else Point(1e9, 1e9)
        lane = self.sf.get("carriageway")
        wat = self.sf.get("water")
        parts = [g for g in (lane, wat) if g is not None and not g.is_empty]
        self.lane = lane if lane is not None else Point(1e9, 1e9)
        self.tram = self.sf.get("tram_bed") or Point(1e9, 1e9)
        self.blocked = unary_union(parts + [self.hs])

    def free(self, x, y, m=1.2):
        if self.blocked.buffer(m).covers(Point(x, y)):
            return False
        x0, y0, x1, y1 = cell_box(self.cell).bounds
        return x0 < x < x1 and y0 < y < y1

    def cls(self, x, y):
        p = Point(x, y)
        for k, g in self.sf.items():
            if g is not None and shapely.covers(g, p):
                return k
        return None

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y), 0.0)

    def areas(self, kind):
        g = self.sf.get(kind)
        return [p for p in shapely.get_parts(shapely.get_parts(g))
                if p.geom_type == "Polygon" and p.area > 4] if g is not None and not g.is_empty else []


def _entrance_pt(b, kinds=("main", "staircase", "yes", "shop", None)):
    best = None
    for e in b.entrances:
        if e.get("kind") in kinds:
            i = e["edge"] % len(b.ring); j = (i + 1) % len(b.ring)
            p, q = np.asarray(b.ring[i], float)[:2], np.asarray(b.ring[j], float)[:2]
            L = float(np.hypot(*(q - p))) or 1
            t = (e.get("at", 0) % L) / L
            best = (float(p[0] + (q[0] - p[0]) * t), float(p[1] + (q[1] - p[1]) * t))
            break
    if best is None:
        c = Polygon(b.ring).centroid
        best = (float(c.x), float(c.y))
    return best


def worn_paths(m, k, segs, r, lod):
    g = unary_union([LineString([a, b]).buffer(w / 2, cap_style=1) for a, b, w in segs])
    g = g.difference(k.hs.buffer(.5)).difference(k.lane.buffer(.3)).intersection(k.cb)
    parts = [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 5]
    if not parts:
        return
    m.drape("soil", unary_union(parts), PATH_DZ, 4 if lod == 0 else 8, color=r.choice(["#8a7a62", "#93826a", "#7e7057"]))


def garden_bed(m, x, y, ang, r, cb, lod=0):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    z = float(ground(x, y)) + .05
    P = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
    w = r.choice(["#8d8578", "#9a938a", "#7d6b52"])
    corners = [P(u, v) for u, v in ((-BED_L / 2, -BED_W / 2), (BED_L / 2, -BED_W / 2),
                                     (BED_L / 2, BED_W / 2), (-BED_L / 2, BED_W / 2))]
    if not all(cb.covers(Point(*p)) for p in corners):
        return
    for (u0, v0, u1, v1) in ((-BED_L / 2, -BED_W / 2, BED_L / 2, -BED_W / 2), (BED_L / 2, -BED_W / 2, BED_L / 2, BED_W / 2),
                             (BED_L / 2, BED_W / 2, -BED_L / 2, BED_W / 2), (-BED_L / 2, BED_W / 2, -BED_L / 2, -BED_W / 2)):
        a, b = P(u0, v0), P(u1, v1)
        m.quad("wood", (*a, z), (*b, z), (*b, z + BED_H), (*a, z + BED_H), color=w)
    m.polygon("soil", [P(-BED_L / 2 + .06, -BED_W / 2 + .06), P(BED_L / 2 - .06, -BED_W / 2 + .06),
                       P(BED_L / 2 - .06, BED_W / 2 - .06), P(-BED_L / 2 + .06, BED_W / 2 - .06)], z + BED_H - .07, color="#5d4a35")
    if lod == 0:
        UV = [(0, 0), (1, 0), (1, 1), (0, 1)]
        for i in range(6):
            u = r.uniform(-BED_L / 2 + .3, BED_L / 2 - .3); v = r.uniform(-BED_W / 2 + .25, BED_W / 2 - .25)
            g = r.choice(["#5f7a45", "#6d8a4f", "#556b3c"])
            a, b, c, d = P(u - .14, v - .14), P(u + .14, v - .14), P(u + .14, v + .14), P(u - .14, v + .14)
            m.quad("leaf", (*a, z + BED_H + .02), (*b, z + BED_H + .02), (*c, z + BED_H + .02), (*d, z + BED_H + .02), color=g, uv=UV)


# entrance anchors: (building, target kinds)
ROW = "w203333240"          # metal shopping row, Billa
TOWER = "w1359269736"       # Арт баня 10-floor complex
CLINIC = "w1359268638"      # multipurpose: clinic + Jumbo
BLD47 = "w313385706"        # 47Е, 8 floors with cafes


def build(cell, m, lod):
    k = Kit(cell)
    r = rng(cell, "details")
    parks = []
    for a in D.in_cell("areas", cell):
        if a["kind"] == "amenity=parking":
            p = Polygon(a["ring"])
            if p.area > 300:
                parks.append(p)

    # ---- worn paths: the shop and clinic doors to the car parks people actually use
    segs = []
    anchors = [(ROW, parks[:1] + parks[2:]), (TOWER, parks), (CLINIC, parks), (BLD47, parks[1:] or parks)]
    for bid, targets in anchors:
        b = D.by_id.get(bid)
        if b is None or not targets:
            continue
        ex, ey = _entrance_pt(b)
        best = min(targets, key=lambda p: Point(ex, ey).distance(p.centroid), default=None)
        if best is None:
            continue
        c = best.centroid
        if math.hypot(c.x - ex, c.y - ey) < 130:
            segs.append(((ex, ey), (c.x, c.y), PATH_W * (1.4 if bid in (ROW, CLINIC) else 1.0)))
    if segs:
        worn_paths(m, k, segs, r, lod)

    if lod == 0:
        # ---- small beds and trees in the grass strip west of the shopping row
        for a in D.in_cell("areas", cell):
            if a["kind"] != "landuse=grass":
                continue
            p = Polygon(a["ring"])
            if p.area < 100:
                continue
            c = p.centroid
            for dx, dy in ((0, 0), (6, -4), (-5, 5)):
                x, y = c.x + dx, c.y + dy
                if k.free(x, y, 2.0) and k.cls(x, y) in ("grass", None):
                    garden_bed(m, x, y, r.uniform(0, 180), r, k.cb, lod)


def place(cell):
    k = Kit(cell)
    r = rng(cell, "place")

    # ---- benches and bins along the shopping row front (its long service side)
    b = D.by_id.get(ROW)
    if b is not None:
        ring = np.asarray(b.ring, float)
        n = len(ring)
        # longest wall = the shopfront with Billa & co (edge 2 in the data, but find it by length)
        lens = [float(np.hypot(*(ring[(i + 1) % n] - ring[i])[:2])) for i in range(n)]
        i = int(np.argmax(lens)); j = (i + 1) % n
        p, q = ring[i][:2], ring[j][:2]
        L = lens[i]
        ux, uy = (q - p) / L
        nx, ny = uy, -ux           # outward normal: pick the side away from the centroid
        c = np.asarray(Polygon(b.ring).centroid.coords[0])
        mid = (p + q) / 2
        if float(np.hypot(*(mid + np.array([nx, ny]) - c))) < float(np.hypot(*(mid - np.array([nx, ny]) - c))):
            nx, ny = -nx, -ny
        for t in np.arange(6, L - 4, 11.0):
            x, y = p[0] + ux * t + nx * 1.6, p[1] + uy * t + ny * 1.6
            if k.free(x, y, 1.2):
                ang = math.degrees(math.atan2(-nx, -ny))
                yield "furniture/bench", x, y, k.z(x, y), ang, 1.0
                if r.random() < .6:
                    yield "furniture/bin_steel", x + ux * 2.2, y + uy * 2.2, k.z(x, y), ang, 1.0

    # ---- bike racks by the clinic door
    b = D.by_id.get(CLINIC)
    if b is not None:
        ex, ey = _entrance_pt(b)
        for s in (-3.0, 3.0):
            x, y = ex + s, ey + 2.5
            if k.free(x, y, 1.5):
                yield "furniture/bike_rack", x, y, k.z(x, y), r.uniform(0, 180), 1.0
        x, y = ex + 5.5, ey + 2.0
        if k.free(x, y, 1.2):
            yield "furniture/bin_steel", x, y, k.z(x, y), 0.0, 1.0

    # ---- bins at the tower entrance
    b = D.by_id.get(TOWER)
    if b is not None:
        ex, ey = _entrance_pt(b)
        x, y = ex + 3.0, ey + 2.0
        if k.free(x, y, 1.2):
            yield "furniture/bin_steel", x, y, k.z(x, y), 0.0, 1.0

    # ---- tram stop on the boulevard: shelter + sign on the pavement beside the tram bed
    tb = k.tram
    if tb is not None and not tb.is_empty:
        for poly in shapely.get_parts(tb):
            if poly.geom_type != "Polygon" or poly.area < 60:
                continue
            # walk along the longest edge of the tram bed, put shelter on the pavement side
            coords = list(poly.exterior.coords)
            seg = max(zip(coords[:-1], coords[1:]), key=lambda e: math.dist(*e))
            (x0, y0), (x1, y1) = seg
            L = math.dist((x0, y0), (x1, y1)) or 1
            ux, uy = (x1 - x0) / L, (y1 - y0) / L
            for t in (.25, .75):
                for side in (3.5, -3.5):
                    x, y = x0 + ux * L * t - uy * side, y0 + uy * L * t + ux * side
                    if k.cls(x, y) == "pavement" and k.free(x, y, 2.0):
                        ang = math.degrees(math.atan2(-uy, ux))
                        yield "furniture/shelter", x, y, k.z(x, y), ang + 90, 1.0
                        yield "furniture/bus_sign", x + ux * 3.0, y + uy * 3.0, k.z(x, y), ang, 1.0
                        break

    # ---- a few street trees on the pavement edge of the boulevard side
    lane = k.sf.get("carriageway")
    if lane is not None and not lane.is_empty:
        for poly in shapely.get_parts(lane):
            if poly.geom_type != "Polygon" or poly.area < 2000:
                continue
            coords = list(poly.exterior.coords)
            seg = max(zip(coords[:-1], coords[1:]), key=lambda e: math.dist(*e))
            (x0, y0), (x1, y1) = seg
            L = math.dist((x0, y0), (x1, y1)) or 1
            ux, uy = (x1 - x0) / L, (y1 - y0) / L
            for t in np.arange(.1, .95, TREE_SPACING / L):
                for side in (8.0, -8.0):
                    x, y = x0 + ux * L * t - uy * side, y0 + uy * L * t + ux * side
                    if k.cls(x, y) in ("grass", "pavement") and k.free(x, y, 2.5):
                        yield "trees/plane" if r.random() < .5 else "trees/lime", x, y, k.z(x, y), r.uniform(0, 360), r.uniform(.9, 1.15)