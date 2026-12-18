"""Hand-made details for c08_05 (school, Han Pagany 1-7А, Pirinski prohod houses, blk. 224):
worn dirt paths from the stairwells to the car park and the school pitches, benches by the
school gate, clothes lines in the Han Pagany court, small garden beds by the old houses.
Everything is placed from the map data; sizes in constants below."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks.mesh import Mesh

PATH_W = 1.6
PATH_DZ = .09
POLE_H = 2.3
WIRE_SAG = .14
CLOTH_H, CLOTH_W = .85, .7
CLOTH = ["#a8443e", "#4a6f8e", "#d8d3c8", "#88a068", "#c9a13b", "#7d6b8e", "#b0664a"]
BED_L, BED_W, BED_H = 3.0, 1.2, .3

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "wood": .06, "playground": .06, "pitch": .06,
       "flowerbed": .06, "parking": .0, "bare": .0}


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
        return [p for p in shapely.get_parts(shapely.get_parts(self.sf.get(kind)))
                if p.geom_type == "Polygon" and p.area > 4]


def _entrance_pt(b, kinds=("main", "staircase", "yes", None)):
    for e in b.entrances:
        if e.get("kind") in kinds:
            i = e["edge"] % len(b.ring); j = (i + 1) % len(b.ring)
            p, q = np.asarray(b.ring[i], float), np.asarray(b.ring[j], float)
            L = float(np.hypot(*(q - p))) or 1
            t = (e.get("at", 0) % L) / L
            return float(p[0] + (q[0] - p[0]) * t), float(p[1] + (q[1] - p[1]) * t)
    c = Polygon(b.ring).centroid
    return float(c.x), float(c.y)


def worn_paths(m, k, segs, r, lod):
    g = unary_union([LineString([a, b]).buffer(w / 2, cap_style=1) for a, b, w in segs])
    g = g.difference(k.hs.buffer(.5)).difference(k.lane.buffer(.3)).intersection(k.cb)
    parts = [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 5]
    if not parts:
        return
    m.drape("soil", unary_union(parts), PATH_DZ, 8 if lod else 4, color=r.choice(["#8a7a62", "#93826a", "#7e7057"]))


def clothesline(m, k, x, y, ang, r, lod=0):
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    L = 5.0 + r.uniform(-.5, .9); z = float(ground(x, y)) + .04
    for i in range(5):
        if not k.free(x + ca * L * i / 4, y + sa * L * i / 4, .4):
            return
    for s in (0.0, L):
        px, py = x + ca * s, y + sa * s
        m.tube("metal_dark", [(px, py, z), (px, py, z + POLE_H)], .03, 6)
    for k in range(3):
        h = POLE_H - .18 * k; n = 6; wire = []
        for i in range(n + 1):
            t = i / n
            wire.append((x + ca * L * t, y + sa * L * t, z + h - WIRE_SAG * (1 - .45 * k) * math.sin(math.pi * t)))
        m.tube("metal_dark", wire, .009, 4, caps=False)
    if lod == 0:
        for t0 in r.sample([.08, .3, .52, .74], r.randrange(2, 5)):
            t1 = min(t0 + CLOTH_W / L, .96); hh = POLE_H - (.18 if r.random() < .5 else 0)
            p0 = (x + ca * L * t0, y + sa * L * t0, z + hh - WIRE_SAG * math.sin(math.pi * t0))
            p1 = (x + ca * L * t1, y + sa * L * t1, z + hh - WIRE_SAG * math.sin(math.pi * t1))
            m.quad("fabric", (p0[0], p0[1], p0[2]), (p1[0], p1[1], p1[2]),
                   (p1[0], p1[1], p1[2] - CLOTH_H), (p0[0], p0[1], p0[2] - CLOTH_H),
                   color=r.choice(CLOTH))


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
        for i in range(7):
            u = r.uniform(-BED_L / 2 + .3, BED_L / 2 - .3); v = r.uniform(-BED_W / 2 + .25, BED_W / 2 - .25)
            g = r.choice(["#5f7a45", "#6d8a4f", "#556b3c"])
            a, b, c, d = P(u - .14, v - .14), P(u + .14, v - .14), P(u + .14, v + .14), P(u - .14, v + .14)
            m.quad("leaf", (*a, z + BED_H + .02), (*b, z + BED_H + .02), (*c, z + BED_H + .02), (*d, z + BED_H + .02), color=g, uv=UV)


# ---------------------------------------------------------------- build / place
HAN = ["w1321969591", "w1321969590", "w1321969589", "w445988231"]
SCHOOLS = ["w166218888"]
SLAB224 = ["w166218553"]
HOUSES = ["w313318144", "w313318126", "w313318113", "w313318140", "w258963423"]


def build(cell, m, lod):
    k = Kit(cell)
    r = rng(cell, "details")
    parks, pitches = [], []
    for a in D.in_cell("areas", cell):
        p = Polygon(a["ring"])
        if a["kind"] == "amenity=parking" and p.area > 30:
            parks.append(p)
        elif a["kind"] == "leisure=pitch":
            pitches.append(p)

    # ---- worn paths: stairwells and the school door to the car park and the pitches
    segs = []
    for bid in SLAB224 + HAN:
        b = D.by_id.get(bid)
        if b is None:
            continue
        ex, ey = _entrance_pt(b)
        targets = parks + pitches
        best = min(targets, key=lambda p: Point(ex, ey).distance(p.centroid), default=None)
        if best is None:
            continue
        c = best.centroid
        if math.hypot(c.x - ex, c.y - ey) < 110:
            segs.append(((ex, ey), (c.x, c.y), PATH_W))
    b = D.by_id.get("w166218888")
    if b is not None:
        ex, ey = _entrance_pt(b, kinds=("main", "yes"))
        best = min(parks + pitches, key=lambda p: Point(ex, ey).distance(p.centroid), default=None)
        if best is not None:
            c = best.centroid
            if math.hypot(c.x - ex, c.y - ey) < 110:
                segs.append(((ex, ey), (c.x, c.y), PATH_W * 1.3))
    if segs:
        worn_paths(m, k, segs, r, lod)

    if lod == 0:
        # ---- clothes lines in the Han Pagany court
        for bid in ("w1321969591", "w1321969590"):
            b = D.by_id.get(bid)
            if b is None:
                continue
            c = Polygon(b.ring).centroid
            for dx, dy in ((7, 5), (-6, -5)):
                x, y = c.x + dx, c.y + dy
                if k.free(x, y, 2.0):
                    clothesline(m, k, x, y, r.uniform(0, 180), r, lod)
        # ---- garden beds by the old houses on Pirinski prohod and Dekoordanov
        for bid in HOUSES:
            b = D.by_id.get(bid)
            if b is None:
                continue
            yards = [q for q in shapely.get_parts(shapely.intersection(k.sf.get("yard") or Point(1e9, 1e9),
                                                                      Polygon(b.ring).buffer(16)))
                     if q.geom_type == "Polygon" and q.area > 20]
            if not yards:
                continue
            q = max(yards, key=lambda q: q.area)
            x, y = q.representative_point().x, q.representative_point().y
            if k.free(x, y, 2.2):
                garden_bed(m, x, y, r.uniform(0, 180), r, k.cb, lod)


def place(cell):
    k = Kit(cell)
    r = rng(cell, "place")
    # ---- benches by the school gate
    b = D.by_id.get("w166218888")
    if b is not None:
        ex, ey = _entrance_pt(b, kinds=("main", "yes"))
        for s in (-6, 6):
            x, y = ex + s, ey + 3
            if k.free(x, y, 1.5):
                yield "furniture/bench", x, y, k.z(x, y), math.degrees(math.atan2(ey - y, ex - x)), 1.0
    # ---- one bench by the car park people actually use
    for a in D.in_cell("areas", cell):
        if a["kind"] != "amenity=parking":
            continue
        p = Polygon(a["ring"]); c = p.centroid
        for i in range(2):
            ang = math.radians(20 + i * 180 + r.uniform(-20, 20))
            x, y = c.x + math.cos(ang) * 12, c.y + math.sin(ang) * 12
            if k.free(x, y, 1.5):
                yield "furniture/bench", x, y, k.z(x, y), math.degrees(ang) + 90, 1.0