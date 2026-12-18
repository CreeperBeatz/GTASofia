"""Hand-made details for c08_00 (Ралевица 92-98 + бул. България corner): the 9-floor tower
and the 2008 modern blocks around a small shared court, the glass office at the corner,
the old house with the car repair, the fast-food pavilion on the boulevard.
Paved walks through the court, benches and bins, garden beds by the house, a few trees.
Everything is placed from the map data; sizes in constants below."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks.mesh import Mesh

WALK_W = 1.8          # paved court walk width, m
WALK_DZ = .11
BED_L, BED_W, BED_H = 2.6, 1.1, .3
TREE_SPACING = 13.0

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "wood": .06, "playground": .06,
       "parking": .0, "bare": .0}

TOWER = "w313495372"   # Ралевица 94, 9 floors
MOD8 = "w313495389"    # Ралевица 98, 8 floors
MOD4 = "w313495368"    # Ралевица 98, 4 floors
HOUSE = "w270631094"   # Ралевица 92, 1999 house + car repair
FAST = "w313495530"    # fast food on бул. България 86
OFFICE = "w313495385"  # glass office at the corner


class Kit:
    def __init__(self, cell):
        self.cell, self.sf = cell, surfaces(cell)
        self.cb = cell_box(cell).buffer(-.6)
        near = cell_box(cell).buffer(35)
        hs = [b.poly() for b in D.buildings if b.poly().intersects(near)]
        self.hs = unary_union(hs) if hs else Point(1e9, 1e9)
        lane = self.sf.get("carriageway")
        parts = [g for g in (lane,) if g is not None and not g.is_empty]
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


def _entrance_pt(b, kinds=("main", "staircase", "yes", "shop", None)):
    for e in b.entrances:
        if e.get("kind") in kinds:
            i = e["edge"] % len(b.ring); j = (i + 1) % len(b.ring)
            p, q = np.asarray(b.ring[i], float)[:2], np.asarray(b.ring[j], float)[:2]
            L = float(np.hypot(*(q - p))) or 1
            t = (e.get("at", 0) % L) / L
            return float(p[0] + (q[0] - p[0]) * t), float(p[1] + (q[1] - p[1]) * t)
    c = Polygon(b.ring).centroid
    return float(c.x), float(c.y)


def paved_walks(m, k, segs, r, lod):
    """Concrete-slab walks, like the 2000s courtyards actually got."""
    g = unary_union([LineString([a, b]).buffer(w / 2, cap_style=1) for a, b, w in segs])
    g = g.difference(k.hs.buffer(.4)).intersection(k.cb)
    parts = [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 4]
    if not parts:
        return
    m.drape("paving_slab", unary_union(parts), WALK_DZ, 4 if lod == 0 else 8, color=r.choice(["#b9b4a8", "#c2bcb0", "#aca89c"]))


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


def build(cell, m, lod):
    k = Kit(cell)
    r = rng(cell, "details")

    # ---- paved court walks: tower door to the modern blocks and out to Ралевица
    segs = []
    tw = D.by_id.get(TOWER)
    m8 = D.by_id.get(MOD8)
    m4 = D.by_id.get(MOD4)
    if tw is not None:
        tx, ty = _entrance_pt(tw)
        for b in (m8, m4):
            if b is None:
                continue
            bx, by = _entrance_pt(b)
            if math.hypot(bx - tx, by - ty) < 60:
                segs.append(((tx, ty), (bx, by), WALK_W))
        # out to the pavement on Ралевица
        _c = Polygon(tw.ring).centroid
        tx0, ty0 = float(_c.x), float(_c.y)
        segs.append(((tx, ty), (tx0 - 14, ty0 - 6), WALK_W * .9))
    if segs:
        paved_walks(m, k, segs, r, lod)

    if lod == 0:
        # ---- garden beds by the old house on Ралевица 92
        b = D.by_id.get(HOUSE)
        if b is not None:
            yards = [q for q in shapely.get_parts(shapely.intersection(k.sf.get("yard") or Point(1e9, 1e9),
                                                                      Polygon(b.ring).buffer(16)))
                     if q.geom_type == "Polygon" and q.area > 20]
            if yards:
                q = max(yards, key=lambda q: q.area)
                x, y = q.representative_point().x, q.representative_point().y
                if k.free(x, y, 2.2):
                    garden_bed(m, x, y, r.uniform(0, 180), r, k.cb, lod)
                    garden_bed(m, x - 4.5, y + 2.5, r.uniform(0, 180), r, k.cb, lod)
        # ---- a bed in the court between the tower and the 8-floor block
        if tw is not None and m8 is not None:
            tx, ty = _entrance_pt(tw)
            bx, by = _entrance_pt(m8)
            x, y = (tx + bx) / 2, (ty + by) / 2
            if k.free(x, y, 2.2) and k.cls(x, y) in ("grass", "yard", "bare", None):
                garden_bed(m, x, y, math.atan2(by - ty, bx - tx), r, k.cb, lod)


def place(cell):
    k = Kit(cell)
    r = rng(cell, "place")

    # ---- benches and bins in the court, by the tower door
    tw = D.by_id.get(TOWER)
    if tw is not None:
        tx, ty = _entrance_pt(tw)
        for s in (-4.0, 4.0):
            x, y = tx + s * .82, ty - s * .57     # along the Ралевица facade direction
            if k.free(x, y, 1.5):
                yield "furniture/bench_iron", x, y, k.z(x, y), math.degrees(math.atan2(ty - y, tx - x)), 1.0
        x, y = tx + 2.5, ty - 2.5
        if k.free(x, y, 1.2):
            yield "furniture/bin_steel", x, y, k.z(x, y), 0.0, 1.0

    # ---- bins and a bench by the fast-food pavilion on the boulevard
    b = D.by_id.get(FAST)
    if b is not None:
        ex, ey = _entrance_pt(b, kinds=("main", "yes", "shop", None))
        for s in (2.5, -2.5):
            x, y = ex + s, ey + 2.0
            if k.free(x, y, 1.5):
                yield "furniture/bin_steel", x, y, k.z(x, y), 0.0, 1.0
        x, y = ex + 5.0, ey + 2.5
        if k.free(x, y, 1.5):
            yield "furniture/bench", x, y, k.z(x, y), math.degrees(math.atan2(ey - y, ex - x)), 1.0

    # ---- bike racks at the office corner entrance
    b = D.by_id.get(OFFICE)
    if b is not None:
        ex, ey = _entrance_pt(b, kinds=("main", "yes", None))
        x, y = ex + 3.0, ey + 1.5
        if k.free(x, y, 1.5):
            yield "furniture/bike_rack", x, y, k.z(x, y), r.uniform(0, 180), 1.0

    # ---- small trees in the court and along the grass edges
    lane = k.sf.get("carriageway")
    if lane is not None and not lane.is_empty:
        for poly in shapely.get_parts(lane):
            if poly.geom_type != "Polygon" or poly.area < 1500:
                continue
            coords = list(poly.exterior.coords)
            seg = max(zip(coords[:-1], coords[1:]), key=lambda e: math.dist(*e))
            (x0, y0), (x1, y1) = seg
            L = math.dist((x0, y0), (x1, y1)) or 1
            ux, uy = (x1 - x0) / L, (y1 - y0) / L
            for t in np.arange(.15, .9, TREE_SPACING / L):
                for side in (9.0, -9.0):
                    x, y = x0 + ux * L * t - uy * side, y0 + uy * L * t + ux * side
                    if k.cls(x, y) in ("grass", "pavement") and k.free(x, y, 2.5):
                        yield "trees/maple" if r.random() < .5 else "trees/lime_b", x, y, k.z(x, y), r.uniform(0, 360), r.uniform(.85, 1.1)