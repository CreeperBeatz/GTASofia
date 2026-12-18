"""Hand-made details for c09_00: the Bulgaria Mall dome complex on its retail plaza,
the warehouse and shed rows on Тодор Каблешков / Златните мостове, and the two 1986
brick blocks (бл. 12Е/13Е) with the pool shop. Gravel and worn paths between the sheds,
a paved strip and bike racks by the mall entrances, benches, bins and small trees by
the brick blocks. Everything is placed from the map data; sizes in constants below."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks.mesh import Mesh

PATH_W = 1.6          # worn path between the sheds, m
PATH_DZ = .08
PLAZA_W = 2.6         # paved strip by the mall, m
PLAZA_DZ = .12
BED_L, BED_W, BED_H = 2.4, 1.0, .28
TREE_SPACING = 13.0

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "wood": .06, "industrial": .04,
       "parking": .0, "bare": .0}

MALL = "w175928322"
BLK13 = "w313389171"   # brick 5 floors, бл. 13Е
BLK12 = "w166218014"   # brick 4 floors 1986, бл. 12Е, Aquaval shop
KIOSK = "w1223546098"  # Ям ям
SHEDS = ["w863357981", "w863357976", "w299125020", "w1559953672", "w405940681", "w405940683", "w863357982", "w863357977"]


class Kit:
    def __init__(self, cell):
        self.cell, self.sf = cell, surfaces(cell)
        self.cb = cell_box(cell).buffer(-.6)
        near = cell_box(cell).buffer(35)
        hs = [b.poly() for b in D.buildings if b.poly().intersects(near)]
        self.hs = unary_union(hs) if hs else Point(1e9, 1e9)
        lane = self.sf.get("carriageway")
        self.lane = lane if lane is not None else Point(1e9, 1e9)
        self.blocked = unary_union([g for g in (lane,) if g is not None and not g.is_empty] + [self.hs])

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


def _entrance_pt(b, kinds=("main", "yes", "shop", None)):
    for e in b.entrances:
        if e.get("kind") in kinds:
            i = e["edge"] % len(b.ring); j = (i + 1) % len(b.ring)
            p, q = np.asarray(b.ring[i], float)[:2], np.asarray(b.ring[j], float)[:2]
            L = float(np.hypot(*(q - p))) or 1
            t = (e.get("at", 0) % L) / L
            return float(p[0] + (q[0] - p[0]) * t), float(p[1] + (q[1] - p[1]) * t)
    c = Polygon(b.ring).centroid
    return float(c.x), float(c.y)


def paths(m, k, segs, mat, dz, colors, lod, clip_lane=True):
    g = unary_union([LineString([a, b]).buffer(w / 2, cap_style=1) for a, b, w in segs])
    g = g.difference(k.hs.buffer(.4))
    if clip_lane:
        g = g.difference(k.lane.buffer(.3))
    g = g.intersection(k.cb)
    parts = [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 4]
    if not parts:
        return
    m.drape(mat, unary_union(parts), dz, 4 if lod == 0 else 8, color=colors[0])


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


def build(cell, m, lod):
    k = Kit(cell)
    r = rng(cell, "details")

    # ---- worn gravel paths between the shed doors and out to the roads
    segs = []
    shed_pts = []
    for bid in SHEDS:
        b = D.by_id.get(bid)
        if b is None:
            continue
        ex, ey = _entrance_pt(b)
        if k.free(ex, ey, 1.0):
            shed_pts.append((ex, ey))
    # link each shed door to its nearest neighbour door if close
    for i, (x0, y0) in enumerate(shed_pts):
        for j, (x1, y1) in enumerate(shed_pts):
            if i < j and 8 < math.hypot(x1 - x0, y1 - y0) < 70:
                segs.append(((x0, y0), (x1, y1), PATH_W))
    if segs:
        paths(m, k, segs, "gravel", PATH_DZ, ["#a2937c", "#98896f"], lod)

    # ---- paved strip in front of the mall's main face (its longest street wall)
    b = D.by_id.get(MALL)
    if b is not None:
        ring = np.asarray(b.ring, float)
        n = len(ring)
        lens = [float(np.hypot(*(ring[(i + 1) % n] - ring[i])[:2])) for i in range(n)]
        i = int(np.argmax(lens)); j = (i + 1) % n
        p, q = ring[i][:2], ring[j][:2]
        L = lens[i]
        c = np.asarray(Polygon(b.ring).centroid.coords[0])
        mid = (p + q) / 2
        ux, uy = (q - p) / L
        nx, ny = uy, -ux
        if float(np.hypot(*(mid + np.array([nx, ny]) - c))) < float(np.hypot(*(mid - np.array([nx, ny]) - c))):
            nx, ny = -nx, -ny
        # paved strip parallel to the wall, 2.5 m out from it
        a = (p[0] + nx * 2.5, p[1] + ny * 2.5)
        bpt = (q[0] + nx * 2.5, q[1] + ny * 2.5)
        seg = [(a, bpt, PLAZA_W)]
        paths(m, k, seg, "paving", PLAZA_DZ, ["#b6b1a4"], lod, clip_lane=False)

    if lod == 0:
        # ---- beds by the brick blocks' entrances (бл. 12Е/13Е courts)
        for bid in (BLK13, BLK12):
            b = D.by_id.get(bid)
            if b is None:
                continue
            ex, ey = _entrance_pt(b)
            for s in (-5.0, 5.0):
                x, y = ex + s * .9, ey + s * .45
                if k.free(x, y, 2.0) and k.cls(x, y) in ("grass", "yard", "bare", None):
                    garden_bed(m, x, y, r.uniform(0, 180), r, k.cb, lod)


def place(cell):
    k = Kit(cell)
    r = rng(cell, "place")

    # ---- bike racks and bins at the mall entrances
    b = D.by_id.get(MALL)
    if b is not None:
        for e in (b.entrances or [])[:3]:
            i = e["edge"] % len(b.ring); j = (i + 1) % len(b.ring)
            p, q = np.asarray(b.ring[i], float)[:2], np.asarray(b.ring[j], float)[:2]
            L = float(np.hypot(*(q - p))) or 1
            t = (e.get("at", 0) % L) / L
            ex, ey = float(p[0] + (q[0] - p[0]) * t), float(p[1] + (q[1] - p[1]) * t)
            for s in (-2.5, 2.5):
                x, y = ex + s, ey + 2.0
                if k.free(x, y, 1.5):
                    yield "furniture/bike_rack", x, y, k.z(x, y), r.uniform(0, 180), 1.0
            x, y = ex + 4.5, ey + 2.0
            if k.free(x, y, 1.2):
                yield "furniture/bin_steel", x, y, k.z(x, y), 0.0, 1.0

    # ---- bin by the Ям ям kiosk
    b = D.by_id.get(KIOSK)
    if b is not None:
        c = Polygon(b.ring).centroid
        for dx, dy in ((2.5, 1.5), (-2.5, 1.5)):
            x, y = c.x + dx, c.y + dy
            if k.free(x, y, 1.2):
                yield "furniture/bin_steel", x, y, k.z(x, y), 0.0, 1.0
                break

    # ---- benches in the brick blocks' court, facing each other across a bed
    b13 = D.by_id.get(BLK13)
    b12 = D.by_id.get(BLK12)
    if b13 is not None and b12 is not None:
        c1 = np.asarray(Polygon(b13.ring).centroid.coords[0])
        c2 = np.asarray(Polygon(b12.ring).centroid.coords[0])
        mid = (c1 + c2) / 2
        x, y = float(mid[0]), float(mid[1])
        if k.free(x, y, 2.0):
            ang = math.degrees(math.atan2(c1[1] - c2[1], c1[0] - c2[0]))
            yield "furniture/bench_iron", x + 3.0, y, k.z(x, y), ang + 90, 1.0
            yield "furniture/bench_iron", x - 3.0, y, k.z(x, y), ang - 90, 1.0
            if k.free(x, y + 3.0, 1.2):
                yield "furniture/bin_steel", x, y + 3.0, k.z(x, y), 0.0, 1.0

    # ---- small trees along the streets by the blocks and the mall plaza
    lane = k.sf.get("carriageway")
    if lane is not None and not lane.is_empty:
        for poly in shapely.get_parts(lane):
            if poly.geom_type != "Polygon" or poly.area < 1200:
                continue
            coords = list(poly.exterior.coords)
            seg = max(zip(coords[:-1], coords[1:]), key=lambda e: math.dist(*e))
            (x0, y0), (x1, y1) = seg
            L = math.dist((x0, y0), (x1, y1)) or 1
            ux, uy = (x1 - x0) / L, (y1 - y0) / L
            for t in np.arange(.15, .9, TREE_SPACING / L):
                for side in (8.5, -8.5):
                    x, y = x0 + ux * L * t - uy * side, y0 + uy * L * t + ux * side
                    if k.cls(x, y) in ("grass", "pavement") and k.free(x, y, 2.5):
                        yield "trees/lime" if r.random() < .5 else "trees/ash", x, y, k.z(x, y), r.uniform(0, 360), r.uniform(.85, 1.1)