"""c42_00 - Mladost 1 north-west: the green wedge between bl. 29A, bl. 28A and
Tsarigradsko shose, with the Димитър Моллов street along the east.

Filled here: the two mapped playgrounds get their swings and slides (the point
kind is not an area, so the generic placer skips them), benches by the paths,
a picnic table, bins - and the mapped public elevator on the slope gets its
shaft: a slim concrete and glass tower joining the lower yard to the footway
above, the kind Mladost hung between its levels. lod 1 draws nothing.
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


# ---------------------------------------------------------------- the public elevator on the slope
_ELV = (6749.4, -1445.5)          # mapped D.points "elevator"
_ELV_L, _ELV_W = 3.8, 2.3         # shaft along the fall of the ground (E-W), width across


def _vquad(m, mat, cx, cy, z0, z1, nx, ny, width, color):
    """vertical quad centred (cx, cy), facing outward along (nx, ny), width across, z0..z1"""
    wx, wy = -ny, nx
    ax, ay = cx - wx * width / 2, cy - wy * width / 2
    bx, by = cx + wx * width / 2, cy + wy * width / 2
    m.quad(mat, (ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1), color=color)


def build(cell, m, lod):
    if lod:
        return
    x, y = _ELV
    ring = [(x - _ELV_L / 2, y - _ELV_W / 2), (x + _ELV_L / 2, y - _ELV_W / 2),
            (x + _ELV_L / 2, y + _ELV_W / 2), (x - _ELV_L / 2, y + _ELV_W / 2)]
    zs = [float(ground(px, py)) for px, py in ring]
    z0, z1 = min(zs) - .5, max(zs) + 2.5
    # concrete shaft, slightly darker so it does not read as a white bunker
    m.prism("concrete", ring, z0, z1, top=True, color="#a19b8e")
    # steel corner posts carry the roof and break up the flat walls
    for cx, cy in ring:
        m.box("metal_dark", (cx, cy, (z0 + z1) / 2), (.14, .14, z1 - z0 + .12), color="#4c4f52")
    # glazed slots on the two long sides: three strips with mullion gaps
    for sy in (-1, 1):
        for gx in (-1.15, 0.0, 1.15):
            _vquad(m, "glass", x + gx, y + sy * (_ELV_W / 2 + .03), z0 + 1.0, z1 - .55,
                   0, sy, .88, "#6e8089")
        # slim frame bars above and below the glazing band
        _vquad(m, "metal_dark", x, y + sy * (_ELV_W / 2 + .03), z0 + .92, z0 + 1.0, 0, sy, 3.5, "#4c4f52")
        _vquad(m, "metal_dark", x, y + sy * (_ELV_W / 2 + .03), z1 - .55, z1 - .45, 0, sy, 3.5, "#4c4f52")
    # doors at the two ends, framed, on their own landings
    for sx in (-1, 1):
        xx = x + sx * (_ELV_L / 2 + .03)
        zd = float(ground(xx, y)) + .13
        _vquad(m, "metal", xx, y, zd, zd + 2.28, sx, 0, 1.42, "#8d9094")   # frame
        _vquad(m, "door", xx + sx * .012, y, zd + .02, zd + 2.1, sx, 0, 1.12, "#565a5d")
        ap = [(xx, y - .9), (xx + sx * 1.3, y - .9), (xx + sx * 1.3, y + .9), (xx, y + .9)]
        m.polygon("concrete", ap, z=zd - .02, color="#a9a49a")
    # flat roof: deeper overhang, fascia band, dark so the slab reads as a lid
    rr = [(x - _ELV_L / 2 - .45, y - _ELV_W / 2 - .45), (x + _ELV_L / 2 + .45, y - _ELV_W / 2 - .45),
          (x + _ELV_L / 2 + .45, y + _ELV_W / 2 + .45), (x - _ELV_L / 2 - .45, y + _ELV_W / 2 + .45)]
    m.prism("concrete", rr, z1, z1 + .14, top=True, color="#847f74")
    m.box("metal_dark", (x + .9, y, z1 + .14 + .23), (.5, .5, .5), color="#4c4f52")


def place(cell):
    S = _Site(cell)
    r = rng(cell, "place")

    def put(name, x, y, rot, dz=None, sc=1.0):
        if not S.ok(x, y):
            return
        yield name, x, y, S.z(x, y) if dz is None else float(ground(x, y)) + dz, rot, sc

    # the two mapped playgrounds: swing, slide, seesaw round each point
    for p in D.points.get("playground", []):
        if p.get("cell") != cell:
            continue
        px, py = p["x"], p["y"]
        a0 = r.uniform(0, 360)
        spots = [("furniture/swing", 0.0, a0), ("furniture/slide", 4.2, a0 + 130), ("furniture/seesaw", 6.0, a0 + 250)]
        for name, rad, a in spots:
            x, y = px + math.cos(math.radians(a)) * rad, py + math.sin(math.radians(a)) * rad
            yield from put(name, x, y, a + 180 + r.uniform(-12, 12), dz=.06)
        yield from put("furniture/bin_steel", px + 2.6, py - 1.8, 0, dz=.06)
        yield from put("furniture/bench_iron", px - 3.4, py + 2.2, S.face(px - 3.4, py + 2.2))

    # a picnic table in the clearing by the north playground
    yield from put("furniture/picnic_table", 6710.5, -1556.5, r.uniform(0, 180), dz=.06)

    # bl. 29A stair doors facing the park: bench and bin
    for i, (x, y, nx, ny) in enumerate(_ents(D.by_id["w166111336"])):
        if i:
            continue
        yield from put("furniture/bench", x + nx * 3.2, y + ny * 3.2, math.degrees(math.atan2(ny, nx)))
        yield from put("furniture/bin_steel", x + nx * 1.8 - ny * 1.3, y + ny * 1.8 + nx * 1.3, 0)

    # bench by bl. 28A on the street side
    x, y = 6775.0, -1588.0
    yield from put("furniture/bench_iron", x, y, S.face(x, y))

    # bench near the elevator where the footway crosses the slope
    x, y = 6752.5, -1443.0
    yield from put("furniture/bench", x, y, S.face(x, y))
