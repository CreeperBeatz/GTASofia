"""c41_00 - Mladost 1 north-west: courtyards between bl. 82A / 85 / 86 / 86A.

What the generic modules leave empty here: the grass between the slabs gets the
few things residents actually put there - iron benches by the stairwell doors,
a bin or two, bike racks, and the small fenced flower plots (vrtinka) that
pensioners keep at the foot of the panel walls. lod 1 draws nothing.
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
        """degrees towards the nearest mapped footway / road (props face +x)"""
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
    """world x, y + outward normal of every mapped entrance of a building"""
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


# ---------------------------------------------------------------- the little fenced flower plots
# (cx, cy, angle deg, long, wide) - checked against lanes and buildings at run time
_GARDENS = [(6410.0, -1443.0, 8, 4.2, 2.6), (6428.0, -1578.0, 80, 4.0, 2.4), (6404.0, -1560.0, 0, 4.0, 2.4), (6452.0, -1580.0, 0, 4.0, 2.4)]


def _garden_ring(cx, cy, ang, L, W):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2)):
        pts.append((cx + u * ca - v * sa, cy + u * sa + v * ca))
    return pts


def build(cell, m, lod):
    if lod:
        return
    S = _Site(cell)
    for gi, (cx, cy, ang, L, W) in enumerate(_GARDENS):
        ring = _garden_ring(cx, cy, ang, L, W)
        if not all(S.ok(p[0], p[1]) for p in ring + [(cx, cy)]):
            continue
        z0 = float(ground(cx, cy))
        # soil, a hand's breadth above the grass
        m.polygon("soil", ring, z=z0 + .09)
        # low wire fence: steel posts, two strands of wire, following the ground
        n_post = max(2, round(L / 1.4))
        pts = ring + [ring[0]]
        for i in range(4):
            p, q = pts[i], pts[i + 1]
            for k in range(n_post):                       # post at t = k/n, none at t = 1 (closes on the first)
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

    # bl. 85 (w166112238): an iron bench by every third stairwell door
    b = D.by_id["w166112238"]
    for i, (x, y, nx, ny) in enumerate(_ents(b)):
        if i % 3:
            continue
        bx, by = x + nx * 3.0 + r.uniform(-.4, .4), y + ny * 3.0 + r.uniform(-.4, .4)
        rot = math.degrees(math.atan2(ny, nx)) + r.uniform(-7, 7)
        yield from put("furniture/bench_iron" if i % 2 else "furniture/bench", bx, by, rot)
        if i == 3:
            yield from put("furniture/bin_steel", x + nx * 1.7, y + ny * 1.7, r.uniform(0, 360))

    # bl. 86 tower (w166112247): bench and bin at the one door
    for x, y, nx, ny in _ents(D.by_id["w166112247"]):
        yield from put("furniture/bench", x + nx * 3.2, y + ny * 3.2, math.degrees(math.atan2(ny, nx)))
        yield from put("furniture/bin_steel", x + nx * 1.8 + ny * 1.2, y + ny * 1.8 - nx * 1.2, 0)

    # bl. 86A (w166112245): two benches, one bike rack
    es = _ents(D.by_id["w166112245"])
    for i, (x, y, nx, ny) in enumerate(es):
        if i == 1:
            yield from put("furniture/bench_iron", x + nx * 3.0, y + ny * 3.0, math.degrees(math.atan2(ny, nx)))
        if i == 2:
            yield from put("furniture/bike_rack", x + nx * 2.4, y + ny * 2.4, math.degrees(math.atan2(ny, nx)) + 90)

    # two benches out on the grass by the footway that runs past the tower
    for x, y in ((6444.0, -1500.0), (6439.0, -1512.0)):
        yield from put("furniture/bench_iron", x, y, S.face(x, y))

    # shrubs inside the fenced plots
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
