"""Hand-made details for c08_06 (Красно село blk. 2А-11 quarter):
worn dirt paths from every stairwell to the yards the people actually use, a café terrace,
clothes lines between the slabs, sandboxes and two small fenced garden beds by the old houses.
Everything is placed from the map data; sizes in constants below."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks.mesh import Mesh

# ---- sizes (m) -----------------------------------------------------------------
PATH_W = 1.6          # worn path width
PATH_DZ = .09         # above the terrain: clear of grass (.06) and yard, below pavement (.13)
TER_DZ = .15          # terrace paving above everything around it
POLE_H = 2.3          # clothes-line poles
WIRE_SAG = .14
CLOTH_H, CLOTH_W = .85, .7
CLOTH = ["#a8443e", "#4a6f8e", "#d8d3c8", "#88a068", "#c9a13b", "#7d6b8e", "#b0664a"]
SAND_BOX = 2.6        # sandbox side
BED_L, BED_W, BED_H = 3.0, 1.2, .3      # wooden garden bed

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "wood": .06, "playground": .06, "pitch": .06,
       "flowerbed": .06, "parking": .0, "bare": .0}


class Kit:
    """What build/place must avoid: every building nearby, the drivable ground and water."""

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
        """True when a point with a metre of room is neither in a building, on a road nor in water."""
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


def _entrance_pt(b, kinds=("staircase", "main", "yes", None)):
    """A staircase-door position on the facade (x, y), else the ring centroid."""
    for e in b.entrances:
        if e.get("kind") in kinds:
            i = e["edge"] % len(b.ring); j = (i + 1) % len(b.ring)
            p, q = np.asarray(b.ring[i], float), np.asarray(b.ring[j], float)
            t = min(max(e.get("at", 0), 0), 1e9)
            L = float(np.hypot(*(q - p))) or 1
            t = (t % L) / L
            return float(p[0] + (q[0] - p[0]) * t), float(p[1] + (q[1] - p[1]) * t)
    c = Polygon(b.ring).centroid
    return float(c.x), float(c.y)


def worn_paths(m, k, segs, r, lod):
    """Dirt paths people wore into the grass: one drape, edges eaten by the obstacles."""
    g = unary_union([LineString([a, b]).buffer(w / 2, cap_style=1) for a, b, w in segs])
    g = g.difference(k.hs.buffer(.5)).difference(k.lane.buffer(.3)).intersection(k.cb)
    parts = [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 5]
    if not parts:
        return
    g = unary_union(parts)
    tint = r.choice(["#8a7a62", "#93826a", "#7e7057"])
    m.drape("soil", g, PATH_DZ, 8 if lod else 4, color=tint)


def clothesline(m, k, x, y, ang, r, lod=0):
    """Two steel poles, three sagging wires, a few sun-faded sheets."""
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    L = 5.0 + r.uniform(-.5, .9); z = float(ground(x, y)) + .04
    for i in range(5):                       # the whole line, not just the ends, must stay clear
        if not k.free(x + ca * L * i / 4, y + sa * L * i / 4, .4):
            return
    for s in (0.0, L):
        px, py = x + ca * s, y + sa * s
        m.tube("metal_dark", [(px, py, z), (px, py, z + POLE_H)], .03, 6)
    for k in range(3):
        h = POLE_H - .18 * k; n = 6; wire = []
        for i in range(n + 1):
            t = i / n
            sag = WIRE_SAG * (1 - .45 * k) * math.sin(math.pi * t)
            wire.append((x + ca * L * t, y + sa * L * t, z + h - sag))
        m.tube("metal_dark", wire, .009, 4, caps=False)
    if lod == 0:
        for t0 in r.sample([.08, .3, .52, .74], r.randrange(2, 5)):
            t1 = min(t0 + CLOTH_W / L, .96); hh = POLE_H - (.18 if r.random() < .5 else 0)
            p0 = (x + ca * L * t0, y + sa * L * t0, z + hh - WIRE_SAG * math.sin(math.pi * t0))
            p1 = (x + ca * L * t1, y + sa * L * t1, z + hh - WIRE_SAG * math.sin(math.pi * t1))
            m.quad("fabric", (p0[0], p0[1], p0[2]), (p1[0], p1[1], p1[2]),
                   (p1[0], p1[1], p1[2] - CLOTH_H), (p0[0], p0[1], p0[2] - CLOTH_H),
                   color=r.choice(CLOTH))


def sand_box(m, x, y, rot, r, cb):
    """A kid's sandbox: four boards and sand, boards weathered grey."""
    s, t, h = SAND_BOX, .07, .34
    z = float(ground(x, y)) + .06
    w = r.choice(["#9a938a", "#8d8578", "#a49c90"])
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
    corners = [P(u, v) for u, v in ((-s / 2, -s / 2), (s / 2, -s / 2), (s / 2, s / 2), (-s / 2, s / 2))]
    if not all(cb.covers(Point(*p)) for p in corners):
        return
    for (u0, v0, u1, v1) in ((-s / 2, -s / 2, s / 2, -s / 2), (s / 2, -s / 2, s / 2, s / 2),
                             (s / 2, s / 2, -s / 2, s / 2), (-s / 2, s / 2, -s / 2, -s / 2)):
        a, b = P(u0, v0), P(u1, v1)
        m.quad("wood", (*a, z), (*b, z), (*b, z + h), (*a, z + h), color=w)
        m.quad("wood", (*a, z), (*b, z), (*P(u1 * .82, v1 * .82), z + h * .5), (*P(u0 * .82, v0 * .82), z + h * .5), color=w)
    m.polygon("sand", [P(-s / 2 + t, -s / 2 + t), P(s / 2 - t, -s / 2 + t), P(s / 2 - t, s / 2 - t), P(-s / 2 + t, s / 2 - t)], z + .12, color="#cfc09a")


def garden_bed(m, x, y, ang, r, cb, lod=0):
    """A flat's own patch of vegetables in a wooden frame."""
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
        UV = [(0, 0), (1, 0), (1, 1), (0, 1)]                # leaf cards: uv 0..1 over the whole card
        for i in range(7):                                   # a few rows of something green
            u = r.uniform(-BED_L / 2 + .3, BED_L / 2 - .3); v = r.uniform(-BED_W / 2 + .25, BED_W / 2 - .25)
            g = r.choice(["#5f7a45", "#6d8a4f", "#556b3c"])
            a, b, c, d = P(u - .14, v - .14), P(u + .14, v - .14), P(u + .14, v + .14), P(u - .14, v + .14)
            m.quad("leaf", (*a, z + BED_H + .02), (*b, z + BED_H + .02), (*c, z + BED_H + .02), (*d, z + BED_H + .02), color=g, uv=UV)


# ---------------------------------------------------------------- build / place
SLABS = ["w166217893", "w166217950", "w166218752", "w166219087", "w166219134", "w166219193", "w166219265", "w313090261"]
AMEN = ("leisure=playground", "amenity=parking", "leisure=outdoor_seating", "amenity=school")


def build(cell, m, lod):
    k = Kit(cell)
    r = rng(cell, "details")
    areas = {}
    for a in D.in_cell("areas", cell):
        if a["kind"] in AMEN:
            p = Polygon(a["ring"])
            if not p.is_empty and p.area > 8:
                areas.setdefault(a["kind"], []).append(p)
    targets = [p for v in areas.values() for p in v]

    # ---- worn paths: every stairwell door to the nearest yard it serves
    segs = []
    for bid in SLABS:
        b = D.by_id.get(bid)
        if b is None:
            continue
        ex, ey = _entrance_pt(b)
        best = min(targets, key=lambda p: Point(ex, ey).distance(p.centroid), default=None)
        if best is None:
            continue
        c = best.centroid
        d = math.hypot(c.x - ex, c.y - ey)
        if d < 95:
            segs.append(((ex, ey), (c.x, c.y), PATH_W))
    if segs:
        worn_paths(m, k, segs, r, lod)

    # ---- the café terrace by Дойран 35: paving, tables, benches
    terr = areas.get("leisure=outdoor_seating", [])
    if terr:
        g = unary_union(terr)
        m.drape("paving_slab", g, TER_DZ, 4, color="#c9c2b2")

    if lod == 0:
        # ---- sandbox at the small playground
        small = [p for p in areas.get("leisure=playground", []) if p.area < 200]
        for p in small[:1]:
            x, y = p.centroid.x, p.centroid.y
            if k.free(x, y, 2.5):
                sand_box(m, x, y, r.uniform(0, 90), r, k.cb)
        # ---- clothes lines in the courtyards, away from the roads
        spots = []
        for p in areas.get("leisure=playground", []):
            spots.append((p.centroid.x + 8, p.centroid.y - 4))
        big = [b for b in (D.by_id.get(i) for i in SLABS) if b is not None]
        for b in (big[5], big[1]):                            # two blocks whose courts face each other
            c = Polygon(b.ring).centroid
            spots.append((c.x + 14, c.y + 8))
        for x, y in spots:
            if k.free(x, y, 2.0):
                clothesline(m, k, x, y, r.uniform(0, 180), r, lod)
        # ---- two garden beds in the yards of the old houses
        for bid in ("w258963421", "w166216716"):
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
    areas = {}
    for a in D.in_cell("areas", cell):
        if a["kind"] in AMEN:
            areas.setdefault(a["kind"], []).append(Polygon(a["ring"]))

    # ---- benches and tables at the big playground
    for p in areas.get("leisure=playground", []):
        if p.area < 200:
            continue
        c = p.centroid
        for i in range(3):
            a = math.radians(30 + i * 120 + r.uniform(-15, 15))
            x, y = c.x + math.cos(a) * 14, c.y + math.sin(a) * 14
            if k.free(x, y, 1.5):
                yield "furniture/bench", x, y, k.z(x, y), math.degrees(a) + 90, 1.0

    # ---- the terrace tables
    for p in areas.get("leisure=outdoor_seating", []):
        c = p.centroid
        for i, (dx, dy) in enumerate(((-3, -2), (3, -2), (-3, 3), (3, 3))):
            x, y = c.x + dx, c.y + dy
            if k.free(x, y, 1.2):
                yield "furniture/picnic_table", x, y, float(ground(x, y)) + TER_DZ, r.uniform(0, 180), 1.0

    # ---- benches near the kindergarten and one by each stairwell of blk. 8
    b = D.by_id.get("w313090269")
    if b is not None:
        x, y = Polygon(b.ring).centroid.x + 9, Polygon(b.ring).centroid.y - 6
        if k.free(x, y, 1.5):
            yield "furniture/bench", x, y, k.z(x, y), r.uniform(0, 360), 1.0
    b = D.by_id.get("w166219265")
    if b is not None:
        ex, ey = _entrance_pt(b)
        for s in (-6, 6):
            x, y = ex + s, ey + 3
            if k.free(x, y, 1.5):
                yield "furniture/bench", x, y, k.z(x, y), 90 if s > 0 else 270, 1.0