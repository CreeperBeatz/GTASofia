"""c16_26 - west side of бул. "Княз Церетели" area: 15-storey tower (restaurant at
grade), kindergarten ДДГ "Слава", low office row.

Hand-made details: railings fence around the kindergarten yard with a gate gap,
sandbox, worn dirt paths from entrances to the street, soil planting beds.
Props: playground sets in the yard, benches + bins at entrances, bins by the row.
"""
import functools
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, roads, cell_box

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
KINDER = "w166926156"
TOWER = "w1033295408"
ROW = ["w395683681", "w166920368", "w395683669", "w395683674", "w395683676", "w166926734"]


class _Site:
    def __init__(self, cell):
        self.sf = surfaces(cell)

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt):
                return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt):
                return k
        return None

    def ok(self, x, y):
        return self.cls(x, y) not in _BLOCK

    def z(self, x, y, c=None):
        return float(ground(x, y)) + _DZ.get(c or self.cls(x, y), 0.0)


def _roadlines(cell, kinds):
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in kinds and len(r.get("pts") or []) > 1:
            out.append(shapely.LineString(r["pts"]))
    return out


def _entrance(bid, roadlines, off=3.5):
    b = D.by_id[bid]
    ring = [tuple(p[:2]) for p in b["ring"]]
    poly = Polygon(ring)
    if not poly.exterior.is_ccw:
        ring = ring[::-1]; poly = Polygon(ring)
    c = poly.centroid
    rl = LineString(ring + [ring[0]])
    best, bd = None, 1e18
    for g in roadlines:
        e = nearest_points(rl, g)[1]
        d = e.distance(c)
        if d < bd:
            bd, best = d, e
    if best is None:
        return None
    dx, dy = best.x - c.x, best.y - c.y
    n = math.hypot(dx, dy) or 1.0
    return (best.x + dx / n * off, best.y + dy / n * off), math.degrees(math.atan2(dy, dx)), best


def _worn(m, S, box, p, q, w=1.6):
    """worn dirt ribbon, clipped to the cell and kept off carriageway and buildings"""
    g = LineString([p, q]).buffer(w / 2, cap_style=1, join_style=1)
    for k in ("carriageway", "tram_bed", "water", "building", "cut"):
        s = S.sf.get(k)
        if s is not None and not g.is_empty:
            g = g.difference(s)
    if not g.is_empty:
        g = g.intersection(box)
    if g.is_empty:
        return
    for part in (g.geoms if hasattr(g, "geoms") else [g]):
        if not part.is_empty:
            m.drape("soil", part, 0.09, 4, "#e6dfd2")


_OKC = ("grass", "yard", "bare", "flowerbed", "pitch", "playground")


@functools.lru_cache(maxsize=None)
def _yard_cached(cell):
    return _kindergarten_yard(cell)


def _kindergarten_yard(cell):
    """the largest clear rectangle (>= 16 x 10 m) of soft ground within 35 m of the
    kindergarten, fully inside the cell - searched on a 2 m grid at build time."""
    b = D.by_id[KINDER]
    ring = [tuple(p[:2]) for p in b["ring"]]
    cx = (min(p[0] for p in ring) + max(p[0] for p in ring)) / 2
    cy = (min(p[1] for p in ring) + max(p[1] for p in ring)) / 2
    S = _Site(cell)
    box = cell_box(cell)
    x0, y0, x1, y1 = box.bounds
    best, bs = None, 0
    for W, Dp in ((20, 14), (18, 12), (16, 10)):
        for x in range(max(int(x0) + 1, int(cx - 35)), min(int(x1) - W, int(cx + 35)), 2):
            for y in range(max(int(y0) + 1, int(cy - 35)), min(int(y1) - Dp, int(cy + 35)), 2):
                # quick reject on 5 samples before the full scan
                quick = [S.cls(x + i, y + j) for i, j in
                         ((0, 0), (W, 0), (0, Dp), (W, Dp), (W // 2, Dp // 2))]
                if any(c not in _OKC for c in quick):
                    continue
                okn = 0
                for i in range(0, W + 1, 2):
                    for j in range(0, Dp + 1, 2):
                        if S.cls(x + i, y + j) in _OKC:
                            okn += 1
                tot = (W // 2 + 1) * (Dp // 2 + 1)
                if okn == tot and W * Dp > bs:
                    best, bs = (x, y, x + W, y + Dp), W * Dp
        if best:
            break
    return best


def build(cell, m, lod):
    rl = _roadlines(cell, ("residential", "tertiary", "secondary", "service", "living_street", "unclassified"))
    S = _Site(cell)
    box = cell_box(cell)

    # worn paths: tower + kindergarten + a few offices -> street
    for bid in [TOWER, KINDER] + ROW:
        e = _entrance(bid, rl)
        if not e:
            continue
        (px, py), ang, q = e
        if S.ok(px, py):
            _worn(m, S, box, (px, py), (q.x, q.y), 1.5)

    if lod > 0:
        return

    yard = _yard_cached(cell)
    if yard:
        rx0, ry0, rx1, ry1 = yard
        # railings fence: posts + 3 rails, gate gap in the middle of the south side
        gate_w = 2.4
        zc = float(ground((rx0 + rx1) / 2, (ry0 + ry1) / 2))
        sides = [((rx0, ry1), (rx1, ry1)),          # north (to the building)
                 ((rx0, ry0), (rx0, ry1)),          # west
                 ((rx1, ry0), (rx1, ry1)),          # east
                 ((rx0, ry0), ((rx0 + rx1) / 2 - gate_w / 2, ry0)),   # south W
                 (((rx0 + rx1) / 2 + gate_w / 2, ry0), (rx1, ry0))]   # south E
        for (ax, ay), (bx, by) in sides:
            L = math.hypot(bx - ax, by - ay)
            if L < .5:
                continue
            n = max(1, int(L / 2.5))
            za, zb = float(ground(ax, ay)), float(ground(bx, by))
            for k in range(n + 1):
                t = k / n
                x, y = ax + (bx - ax) * t, ay + (by - ay) * t
                gz = float(ground(x, y))
                m.box("metal_dark", (x, y, gz + .6), (.06, .06, 1.2), color="#5c6165")
            for hgt in (.35, .75, 1.12):
                pts = [(ax + (bx - ax) * t / 8, ay + (by - ay) * t / 8,
                        float(ground(ax + (bx - ax) * t / 8, ay + (by - ay) * t / 8)) + hgt) for t in range(9)]
                m.tube("metal_dark", pts, .016, 5, color="#5c6165")
        # sandbox: timber border + sand, west end of the yard
        sx, sy = rx0 + 5.5, (ry0 + ry1) / 2
        gz = float(ground(sx, sy))
        m.prism("wood", [(sx - 2.2, sy - 2.2), (sx + 2.2, sy - 2.2), (sx + 2.2, sy + 2.2), (sx - 2.2, sy + 2.2)],
                gz + .02, gz + .32, color="#9a8265")
        m.prism("sand", [(sx - 2.0, sy - 2.0), (sx + 2.0, sy - 2.0), (sx + 2.0, sy + 2.0), (sx - 2.0, sy + 2.0)],
                gz + .04, gz + .26, top=True, walls=False)
        # gate posts at the entrance gap
        for gx in ((rx0 + rx1) / 2 - gate_w / 2, (rx0 + rx1) / 2 + gate_w / 2):
            gz = float(ground(gx, ry0))
            m.box("metal_dark", (gx, ry0, gz + .7), (.09, .09, 1.4), color="#5c6165")


_OKCLS = ("pavement", "path_paved", "grass", "yard", "bare", "path_unpaved")


def _wall_spots(S, box, bid, rl):
    """(x, y, facing) for a bench along the wall nearest the road + a bin spot 3 m along"""
    b = D.by_id[bid]
    ring = [tuple(p[:2]) for p in b["ring"]]
    poly = Polygon(ring + [ring[0]])
    c = poly.centroid
    best, bd = None, 1e18
    for g in rl:
        e = nearest_points(poly.boundary, g)[1]
        if e.distance(c) < bd:
            bd, best = e.distance(c), e
    if best is None:
        return []
    nx, ny = best.x - c.x, best.y - c.y
    n = math.hypot(nx, ny) or 1.0
    nx, ny = nx / n, ny / n
    tx, ty = -ny, nx
    spot = None
    for s in (-8, -5, 5, 8):
        for a in (2.0, 3.5, 5.5):
            x, y = best.x + nx * a + tx * s, best.y + ny * a + ty * s
            if not box.contains(Point(x, y)) or S.cls(x, y) not in _OKCLS:
                continue
            if roads.in_lane(x, y, .5) or roads.prop_blocks_lane("furniture/bench", x, y, 0, 1.0):
                continue
            spot = (x, y, math.degrees(math.atan2(ny, nx)))
            break
        if spot:
            break
    if not spot:
        return []
    out = [spot]
    x, y, ang = spot
    bx, by = x + tx * 3, y + ty * 3
    if box.contains(Point(bx, by)) and S.cls(bx, by) in _OKCLS and not roads.in_lane(bx, by, .5):
        out.append((bx, by, ang))
    return out


def place(cell):
    rl = _roadlines(cell, ("residential", "tertiary", "secondary", "service", "living_street", "unclassified"))
    S = _Site(cell)
    box = cell_box(cell)
    r = rng(cell, "furniture")
    yard = _yard_cached(cell)

    # playground sets inside the kindergarten yard
    if yard:
        rx0, ry0, rx1, ry1 = yard
        spots = [("furniture/swing", rx1 - 6, ry1 - 3.5), ("furniture/slide", rx1 - 4, ry0 + 3),
                 ("furniture/climbing_frame", rx0 + 6.5, ry1 - 3.5),
                 ("furniture/spring_rider", (rx0 + rx1) / 2, (ry0 + ry1) / 2 - 1)]
        for nm, x, y in spots:
            if S.ok(x, y) and not roads.prop_blocks_lane(nm, x, y, 0, 1.0):
                yield nm, x, y, S.z(x, y), r.uniform(0, 360), 1.0

    # benches + bins at tower and kindergarten entrances
    for bid in [TOWER, KINDER]:
        spots = _wall_spots(S, box, bid, rl)
        if not spots:
            continue
        x, y, ang = spots[0]
        yield "furniture/bench", x, y, S.z(x, y), ang, 1.0
        if len(spots) > 1:
            x, y, _ = spots[1]
            yield "furniture/bin_steel", x, y, S.z(x, y), r.uniform(0, 360), 1.0

    # bins by two offices of the row
    for bid in ROW[:2]:
        spots = _wall_spots(S, box, bid, rl)
        if not spots:
            continue
        x, y, ang = spots[0]
        bx, by = x - 3 * math.sin(math.radians(ang)), y + 3 * math.cos(math.radians(ang))
        if box.contains(Point(bx, by)) and S.ok(bx, by) and not roads.prop_blocks_lane("furniture/bin_steel", bx, by, 0, 1.0):
            yield "furniture/bin_steel", bx, by, S.z(bx, by), r.uniform(0, 360), 1.0