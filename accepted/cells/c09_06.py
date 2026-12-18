"""Hand-made details for c09_06 (bul. Гоце Делчев 42-55, blk. 9/12/12А/14/15А, tower 78):
worn paths from the stairwells and the tower door to the car parks people use, benches by the
tower entrance, clothes lines behind the garages on Ворино. Sizes in constants below."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks.mesh import Mesh

PATH_W = 1.6
PATH_DZ = .09
POLE_H = 2.3
WIRE_SAG = .14
CLOTH_H, CLOTH_W = .85, .7
CLOTH = ["#a8443e", "#4a6f8e", "#d8d3c8", "#88a068", "#c9a13b", "#7d6b8e", "#b0664a"]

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


def _entrance_pts(b):
    out = []
    for e in b.entrances:
        i = e["edge"] % len(b.ring); j = (i + 1) % len(b.ring)
        p, q = np.asarray(b.ring[i], float), np.asarray(b.ring[j], float)
        L = float(np.hypot(*(q - p))) or 1
        t = (e.get("at", 0) % L) / L
        out.append((float(p[0] + (q[0] - p[0]) * t), float(p[1] + (q[1] - p[1]) * t)))
    if not out:
        c = Polygon(b.ring).centroid
        out = [(float(c.x), float(c.y))]
    return out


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


# ---------------------------------------------------------------- build / place
SLABS = ["w166219283", "w166218021", "w166218134", "w166218016", "w166218180", "w166219248"]
GARAGES = ["w1576076535", "w1580179706"]


def build(cell, m, lod):
    k = Kit(cell)
    r = rng(cell, "details")
    parks = []
    for a in D.in_cell("areas", cell):
        if a["kind"] == "amenity=parking":
            p = Polygon(a["ring"])
            if p.area > 30:
                parks.append(p)

    # ---- worn paths: stairwells and the tower door to the car parks
    segs = []
    for bid in SLABS:
        b = D.by_id.get(bid)
        if b is None:
            continue
        for ex, ey in _entrance_pts(b)[:6]:
            best = min(parks, key=lambda p: Point(ex, ey).distance(p.centroid), default=None)
            if best is None:
                continue
            c = best.centroid
            if math.hypot(c.x - ex, c.y - ey) < 90:
                segs.append(((ex, ey), (c.x, c.y), PATH_W))
    if segs:
        worn_paths(m, k, segs, r, lod)

    if lod == 0:
        # ---- clothes lines in the garage courts on Ворино
        for bid in GARAGES:
            b = D.by_id.get(bid)
            if b is None:
                continue
            c = Polygon(b.ring).centroid
            for dx, dy in ((6, 4), (-5, 6)):
                x, y = c.x + dx, c.y + dy
                if k.free(x, y, 2.0):
                    clothesline(m, k, x, y, r.uniform(0, 180), r, lod)


def place(cell):
    k = Kit(cell)
    r = rng(cell, "place")
    b = D.by_id.get("w166219248")                 # the tower: benches by its door
    if b is not None:
        ex, ey = _entrance_pts(b)[0]
        for s in (-7, 7):
            x, y = ex + s, ey - 4
            if k.free(x, y, 1.5):
                yield "furniture/bench", x, y, k.z(x, y), math.degrees(math.atan2(ey - y, ex - x)), 1.0
    # ---- one bench each on the boulevard side of blk. 9 and GD 50
    for bid in ("w166219283", "w1424729021"):
        b = D.by_id.get(bid)
        if b is None:
            continue
        ex, ey = _entrance_pts(b)[0]
        x, y = ex - 4, ey + 4
        if k.free(x, y, 1.5):
            yield "furniture/bench", x, y, k.z(x, y), r.uniform(0, 360), 1.0