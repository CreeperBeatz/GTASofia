"""c43_00 - Mladost 1 north-west: the 172 m slab of bl. 30 along Tsarigradsko
shose, bl. 29 behind it, bl. 132 with its ground-floor shops, and the old
three-storey rows (bl. 122/123/129) by the service lane.

Filled here: benches and bins at the stair doors of the two big slabs, a
bike rack or two, the little terrace of the Сладкарница "Малина" (two tables
and a bench on the pavement by its door), a bench and bin by the shop row,
benches on the grass where the footways bend, and the fenced flower plots
the residents of the low rows keep in front of their windows. lod 1: nothing.
"""
import math
import shapely
from shapely.ops import nearest_points
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---------------------------------------------------------------- helpers (copied, cells stand alone)
_WALK = ("grass", "yard", "path_paved", "pavement", "path_unpaved", "wood", "playground", "flowerbed", "pitch")
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}


class _Site:
    def __init__(self, cell):
        self.cell = cell
        self.sf = surfaces(cell)
        x0, y0, x1, y1 = D.cells[cell]["bounds"]
        self.box = (x0, y0, x1, y1)
        near = shapely.box(x0, y0, x1, y1).buffer(30)
        self.hs = [b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and g.covers(pt):
                return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and g.covers(pt):
                return k
        return None

    def ok(self, x, y, kinds=_WALK):
        x0, y0, x1, y1 = self.box
        if not (x0 + 1.0 <= x <= x1 - 1.0 and y0 + 1.0 <= y <= y1 - 1.0):
            return False
        if R.in_lane(x, y, .35):
            return False
        if self.cls(x, y) not in kinds:
            return False
        pt = Point(x, y)
        return not any(h.covers(pt) for h in self.hs)

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y) or "", 0.0)

    def face(self, x, y):
        best, bd = None, 1e18
        for r in D.in_cell("roads", self.cell):
            if r["kind"] not in ("footway", "path", "residential", "service", "steps") or len(r.get("pts") or []) < 2:
                continue
            g = shapely.LineString(r["pts"])
            q = nearest_points(Point(x, y), g)[1]
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < bd:
                bd, best = d, q
        if best is None:
            return 0.0
        return math.degrees(math.atan2(best.y - y, best.x - x))


def _ents(b):
    out = []
    r = b.ring
    n = len(r)
    for e in getattr(b, "entrances", None) or []:
        k = e["edge"] % n
        p, q = r[k], r[(k + 1) % n]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1.0
        t = max(0.0, min(e["at"], L * .92)) / L
        out.append((p[0] + dx * t, p[1] + dy * t, dy / L, -dx / L))
    return out


def _poi_pt(b, poi):
    r = b.ring
    n = len(r)
    k = poi["edge"] % n
    p, q = r[k], r[(k + 1) % n]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    t = max(0.0, min(poi.get("at") or 0.0, L * .95)) / L
    return p[0] + dx * t, p[1] + dy * t, dy / L, -dx / L


# ---------------------------------------------------------------- the fenced flower plots of the low rows
_GARDENS = [(6940.0, -1560.0, 35, 4.0, 2.4), (6970.0, -1527.0, 35, 4.0, 2.4), (6935.0, -1552.0, 35, 3.6, 2.4)]


def _garden_ring(cx, cy, ang, L, W):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + u * ca - v * sa, cy + u * sa + v * ca) for u, v in
            ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]


def build(cell, m, lod):
    if lod:
        return
    S = _Site(cell)
    for gi, (cx, cy, ang, L, W) in enumerate(_GARDENS):
        ring = _garden_ring(cx, cy, ang, L, W)
        if not all(S.ok(p[0], p[1]) for p in ring + [(cx, cy)]):
            continue
        m.polygon("soil", ring, z=float(ground(cx, cy)) + .09)
        n_post = max(2, round(L / 1.4))
        pts = ring + [ring[0]]
        for i in range(4):
            p, q = pts[i], pts[i + 1]
            for k in range(n_post):
                t = k / n_post
                x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
                zg = float(ground(x, y))
                m.tube("metal_dark", [(x, y, zg + .05), (x, y, zg + .82)], .022, 5)
            zp, zq = float(ground(*p)), float(ground(*q))
            for h in (.42, .78):
                m.tube("metal", [(p[0], p[1], zp + h), (q[0], q[1], zq + h)], .008, 4, color="#66696b")


# ---------------------------------------------------------------- props
def place(cell):
    S = _Site(cell)
    r = rng(cell, "place")

    def put(name, x, y, rot, dz=None, sc=1.0):
        if not S.ok(x, y):
            return
        yield name, x, y, S.z(x, y) if dz is None else float(ground(x, y)) + dz, rot, sc

    # bl. 29 (w166111340): bench by every second stair door on the courtyard side
    for i, (x, y, nx, ny) in enumerate(_ents(D.by_id["w166111340"])):
        if i % 2:
            continue
        yield from put("furniture/bench_iron" if i % 4 else "furniture/bench",
                       x + nx * 3.0, y + ny * 3.0, math.degrees(math.atan2(ny, nx)) + r.uniform(-6, 6))
        if i == 3:
            yield from put("furniture/bin_steel", x + nx * 1.7 + ny * 1.1, y + ny * 1.7 - nx * 1.1, 0)

    # bl. 30 (w166111365): the long slab - benches, bins and racks at chosen doors,
    # outward where the pavement allows, otherwise against the wall inside
    es = _ents(D.by_id["w166111365"])
    for i, (x, y, nx, ny) in enumerate(es):
        if i in (0, 2, 4):
            for s in (1, -1):
                bx, by = x + nx * 3.4 * s, y + ny * 3.4 * s
                if S.ok(bx, by):
                    yield from put("furniture/bench", bx, by, math.degrees(math.atan2(ny * s, nx * s)))
                    break
            yield from put("furniture/bin_steel", x + nx * 1.8, y + ny * 1.8, 0)
        if i == 1:
            yield from put("furniture/bike_rack", x + nx * 2.6, y + ny * 2.6, math.degrees(math.atan2(ny, nx)) + 90)
        if i == 3:
            yield from put("furniture/bike_rack", x - nx * 2.6, y - ny * 2.6, math.degrees(math.atan2(-ny, -nx)) + 90)

    # bl. 132: the sweet shop "Малина" - a small terrace by its door
    b = D.by_id["w224200560"]
    for poi in getattr(b, "pois", None) or []:
        if poi.get("kind") != "amenity=cafe":
            continue
        x, y, nx, ny = _poi_pt(b, poi)
        for k, (off, lat) in enumerate(((2.6, -1.2), (2.6, 1.2), (4.4, 0.0))):
            px, py = x + nx * off + ny * lat, y + ny * off - nx * lat
            name = "furniture/picnic_table" if k < 2 else "furniture/bench_iron"
            yield from put(name, px, py, math.degrees(math.atan2(ny, nx)) + (0 if k < 2 else 180) + r.uniform(-8, 8))
        yield from put("furniture/bin_steel", x + nx * 1.6 - ny * 1.6, y + ny * 1.6 + nx * 1.6, 0)

    # the shop row by bl. 30's end: a bench and a bin on the footway
    for x, y in ((6841.0, -1481.0), (6849.0, -1474.0)):
        yield from put("furniture/bench_iron" if y < -1478 else "furniture/bin_steel", x, y, S.face(x, y))

    # benches on the grass where the footways bend between the slabs
    for x, y in ((6860.0, -1540.0), (6905.0, -1495.0), (6880.0, -1430.0)):
        yield from put("furniture/bench_iron", x, y, S.face(x, y))

    # shrubs inside the fenced plots of the low rows
    for gi, (cx, cy, ang, L, W) in enumerate(_GARDENS):
        ring = _garden_ring(cx, cy, ang, L, W)
        if not all(S.ok(p[0], p[1]) for p in ring + [(cx, cy)]):
            continue
        rr = rng(cell, "gshrub%d" % gi)
        z0 = float(ground(cx, cy)) + .09
        for _ in range(rr.randint(2, 4)):
            u, v = rr.uniform(-L / 2 + .5, L / 2 - .5), rr.uniform(-W / 2 + .4, W / 2 - .4)
            a = math.radians(ang)
            x, y = cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a)
            yield "trees/shrub", x, y, z0, rr.uniform(0, 360), rr.uniform(.7, 1.15)
