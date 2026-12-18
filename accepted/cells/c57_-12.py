"""c57_-12: the shop row on Obikolna - Niagara, bl. 402 with its ground-floor
shops, the JYSK / Nedelya box, the brick 4-flat, plus the parking lot east and
the fenced construction plot in the middle of the block.

Details here: steel bollards along the shopfronts that face the pavement, worn
soil where people step from the pavement to the doors, benches by the two bus
stops, bike racks, and the construction fence.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

_SHOPS = ("w35962744", "w262192046", "w219515498", "w219514208")
_STOPS = ((9708.9, -3868.1), (9735.1, -3895.0))
_WEAR = ("grass", "yard", "parking", "bare", "path_unpaved")
_BOLL_D = 1.35          # bollard line distance from the shop wall
_BOLL_STEP = 5.5

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06, "parking": 0.0, "bare": 0.0}


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, p): return k
    for k, g in sf.items():
        if k in _BLOCK or g is None: continue
        if shapely.covers(g, p): return k
    return None


def _ok(sf, x, y):
    c = _cls(sf, x, y)
    return c is not None and c not in _BLOCK and not R.in_lane(x, y, .25)


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _shop_edges(sf):
    """(mid, unit dir, outward normal) of every shop wall edge that looks onto a
    pavement: the bollard line and the worn step to the door run along these"""
    out = []
    for sid in _SHOPS:
        b = D.by_id.get(sid)
        if b is None: continue
        ring = b["ring"]
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            dx, dy = q[0] - p[0], q[1] - p[1]
            L = math.hypot(dx, dy)
            if L < 6: continue
            ux, uy = dx / L, dy / L
            nx, ny = uy, -ux                      # outward for a counter-clockwise ring
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            if _cls(sf, mid[0] + nx * _BOLL_D, mid[1] + ny * _BOLL_D) not in ("pavement", "path_paved"):
                continue
            if R.in_lane(mid[0] + nx * _BOLL_D, mid[1] + ny * _BOLL_D, .25): continue
            out.append((mid, (ux, uy), (nx, ny), L))
    return out


def _ln_dir(ln, t):
    """direction (radians) of the segment of ln that contains arc-length t"""
    cs = ln.coords
    acc = 0.0
    for i in range(len(cs) - 1):
        x0, y0 = cs[i]; x1, y1 = cs[i + 1]
        seg = math.hypot(x1 - x0, y1 - y0)
        if acc + seg >= t - 1e-9 and seg > 0:
            return math.atan2(y1 - y0, x1 - x0)
        acc += seg
    return math.atan2(cs[-1][1] - cs[-2][1], cs[-1][0] - cs[-2][0]) if len(cs) > 1 else 0.0


def build(cell, m, lod):
    sf = surfaces(cell)
    if lod > 0:
        # far view: the construction fence silhouette, coarse panels, no posts
        for a in D.in_cell("areas", cell):
            if a["kind"] != "landuse=construction": continue
            g = Polygon(a["ring"]).intersection(sbox(9600, -4000, 9800, -3800))
            for ln in getattr(g.boundary, "geoms", [g.boundary]):
                if ln.geom_type != "LineString" or ln.length < 1.5: continue
                n = max(1, int(round(ln.length / 5.0)))
                for i in range(n):
                    t0, t1 = ln.length * i / n, ln.length * (i + 1) / n
                    ang = _ln_dir(ln, (t0 + t1) / 2)
                    p = ln.interpolate((t0 + t1) / 2)
                    m.box("metal", (p.x, p.y, float(ground(p.x, p.y)) + 1.0),
                          (ln.length / n - 0.1, 0.05, 2.0), rot=math.degrees(ang),
                          color="#7f8a92")
        return
    # worn soil from the pavement edge to every shop door
    for mid, (ux, uy), (nx, ny), L in _shop_edges(sf):
        ln = LineString([(mid[0] + nx * 0.3, mid[1] + ny * 0.3),
                         (mid[0] + nx * 2.4, mid[1] + ny * 2.4)])
        buf = ln.buffer(0.8)
        for k in _WEAR:
            g = sf.get(k)
            if g is None: continue
            cut = buf.intersection(g)
            if cut.is_empty or cut.area < 1.5: continue
            m.drape("soil", cut, _DZ.get(k, 0.0) + .02, 2.0, color="#8a7a63")
    # construction fence of the plot in the middle of the block
    for a in D.in_cell("areas", cell):
        if a["kind"] != "landuse=construction": continue
        g = Polygon(a["ring"]).intersection(sbox(9600, -4000, 9800, -3800))
        for ln in getattr(g.boundary, "geoms", [g.boundary]):
            if ln.geom_type != "LineString" or ln.length < 1.5: continue
            n = max(1, int(round(ln.length / 2.5)))
            for i in range(n):
                t0, t1 = ln.length * i / n, ln.length * (i + 1) / n
                ang = _ln_dir(ln, (t0 + t1) / 2)
                p = ln.interpolate((t0 + t1) / 2)
                z = float(ground(p.x, p.y))
                m.box("metal", (p.x, p.y, z + 1.0), (ln.length / n - 0.08, 0.05, 2.0),
                      rot=math.degrees(ang), color="#7f8a92")
                q = ln.interpolate(ln.length * i / n)
                m.tube("metal_dark", [(q.x, q.y, float(ground(q.x, q.y))),
                                      (q.x, q.y, float(ground(q.x, q.y)) + 2.05)], 0.035, 4, "#5a5f62")


def place(cell):
    sf = surfaces(cell)
    r = rng("c57_-12", "cell")
    # steel bollards along the shopfronts, so no car ends up on the pavement
    n_bol = 0
    for mid, (ux, uy), (nx, ny), L in _shop_edges(sf):
        t = 2.0
        while t <= L - 2.0 and n_bol < 40:
            x, y = mid[0] + ux * t + nx * _BOLL_D, mid[1] + uy * t + ny * _BOLL_D
            if _ok(sf, x, y) and not R.in_lane(x, y, .4):
                yield "furniture/bollard", x, y, _z(sf, x, y), 0.0, 1.0
                n_bol += 1
            t += _BOLL_STEP
    # a bench a few metres along the pavement from each bus stop
    for sx, sy in _STOPS:
        paved = sf.get("path_paved")
        if paved is None: paved = sf.get("pavement")
        if paved is None: continue
        q = nearest_points(Point(sx, sy), paved)[1]
        if math.dist((q.x, q.y), (sx, sy)) > 9: continue
        tx, ty = q.x - sx, q.y - sy
        d = math.hypot(tx, ty) or 1.0
        px, py = -ty / d, tx / d                       # along the pavement
        x, y = q.x + px * 3.0, q.y + py * 3.0
        if not _ok(sf, x, y): continue
        if any(math.dist((x, y), (ox, oy)) < 3.0 for ox, oy in _STOPS): continue
        rot = math.degrees(math.atan2(sy - y, sx - x)) + 180.0   # seated, looking down the road
        yield "furniture/bench", x, y, _z(sf, x, y), rot + r.uniform(-6, 6), 1.0
    # bike racks: the restaurant and the small shop row
    for x, y, rot in ((9744.0, -3912.0, 90.0), (9697.0, -3857.0, 0.0)):
        if _ok(sf, x, y): yield "furniture/bike_rack", x, y, _z(sf, x, y), rot, 1.0