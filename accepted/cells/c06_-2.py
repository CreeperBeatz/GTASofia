"""c06_-2: the 2000s blocks between Ралевица, Иван Сусанин and Акад. Илчо Димитров.

Worn gravel door paths on the yards, a few clotheslines between the blocks, benches at
the bus stops and under the courtyard trees, one picnic table by the big block.
"""
import math
import shapely
from ks import D, ground, rng
from ks import roads as R
# ---- helpers that lived in cells/common.py, inlined here (each cell file carries its own copy) ----
# prep(cell) builds the context c the helpers below work with:
#   bs    the buildings whose centre lies in this cell
#   sf    surfaces(cell): {class: geometry} of the ground
#   hs    union of every building footprint that touches the cell (shapely geometry)
#   hsx   the same, buffered a little: the strip no prop may stand in
#   box   the cell box;  roads: [(centre line, width)] of the drivable roads near the cell

from shapely.geometry import Point, LineString
from ks import cell_box, surfaces
from ks import roads as R

PAV = ("pavement", "path_paved", "steps")                    # paved ground, props may stand on it
OPEN = ("yard", "grass", "bare", "wood", "flowerbed")        # open ground where trees and benches belong
ZOFF = {"pavement": .13, "path_paved": .13, "steps": .13, "path_unpaved": .02,
        "yard": .06, "grass": .06, "wood": .06, "flowerbed": .06, "bare": .02,
        "parking": .02, "playground": .02}
_prep_cache = {}


def prep(cell):
    if cell in _prep_cache:
        return _prep_cache[cell]
    bx = cell_box(cell)
    near = bx.buffer(20)
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)] or [shapely.Point(1e9, 1e9)])
    roads = []
    for rd in R.drivable():
        ln = LineString([p[:2] for p in rd["pts"]])
        if ln.intersects(near):
            roads.append((ln, rd["width"]))
    c = {"cell": cell, "bs": D.in_cell("buildings", cell), "sf": surfaces(cell),
         "hs": hs, "hsx": hs.buffer(.3), "box": bx, "roads": roads}
    shapely.prepare(hs)
    shapely.prepare(c["hsx"])
    c["_cls"] = [(k, g) for k, g in c["sf"].items() if g is not None and not g.is_empty]
    for _, g in c["_cls"]:
        shapely.prepare(g)
    _prep_cache[cell] = c
    return c


def cls(c, x, y):
    """The ground-surface class at x, y, or None where nothing covers it."""
    p = Point(x, y)
    for k, g in c["_cls"]:
        if shapely.contains(g, p):
            return k
    return None


def zof(c, x, y):
    """The z a prop stands at: the terrain plus its own surface height."""
    return ground(x, y) + ZOFF.get(cls(c, x, y) or "", .02)


def in_cell_ok(c, x, y, m=0.0):
    x0, y0, x1, y1 = c["box"].bounds
    return x0 + m <= x <= x1 - m and y0 + m <= y <= y1 - m


def open_at(c, x, y, w=.8, h=.5):
    """True where an object of about w x h m may stand: inside the cell, out of the
    buildings, off the carriageway and out of any traffic lane."""
    if not in_cell_ok(c, x, y, max(w, h)):
        return False
    if c["hs"].distance(Point(x, y)) < .1:
        return False
    if cls(c, x, y) in ("water", "cut", "tram_bed", "carriageway", "building"):
        return False
    for dx, dy in ((w, 0), (-w, 0), (0, h), (0, -h), (w * .7, h * .7), (-w * .7, -h * .7)):
        if R.in_lane(x + dx, y + dy, .15):
            return False
    return True


def clear_of(c, x, y, w=.45, h=.35):
    """Stricter than open_at, for the parts of a small assembly (a barrier, a rail):
    clear of buildings, of the carriageway and of every traffic lane."""
    if not in_cell_ok(c, x, y, max(w, h)):
        return False
    if c["hs"].distance(Point(x, y)) < .25:
        return False
    if cls(c, x, y) in ("water", "cut", "tram_bed", "carriageway", "building", "steps"):
        return False
    return not R.in_lane(x, y, .5)


def bench_near(c, x, y, tx, ty, r):
    """A free spot for a bench within a few metres of (x, y), the bench looking at
    (tx, ty). -> (x, y, rot_deg) or None when nothing near is free."""
    for d in (2.2, 3.0, 3.8, 4.6):
        angs = list(range(0, 360, 30))
        r.shuffle(angs)
        for a in angs:
            bx, by = x + math.cos(math.radians(a)) * d, y + math.sin(math.radians(a)) * d
            if not open_at(c, bx, by, .6, .4):
                continue
            if cls(c, bx, by) in ("parking", "pitch", "playground", "cycleway", "tram_bed"):
                continue
            return (bx, by, math.degrees(math.atan2(ty - by, tx - bx)))
    return None


def yard_spots(c, r, n, step=14.0, min_dist=8.0):
    """Up to n spots on the open ground between the blocks: no building within 3 m,
    no traffic lane within 1.5 m, and at least min_dist m between the spots."""
    x0, y0, x1, y1 = c["box"].bounds
    sx, sy = (x1 - x0) / max(1, int((x1 - x0) / step)), (y1 - y0) / max(1, int((y1 - y0) / step))
    out = []
    for j in range(max(1, int((y1 - y0) / step))):
        yy = y0 + (j + .5) * sy + r.uniform(-.3, .3) * sy
        xs = [x0 + (k + .5) * sx + r.uniform(-.3, .3) * sx for k in range(max(1, int((x1 - x0) / step)))]
        r.shuffle(xs)
        for xx in xs:
            if len(out) >= n:
                return out
            if cls(c, xx, yy) not in ("yard", "grass", "bare"):
                continue
            if c["hs"].distance(Point(xx, yy)) < 3.0:
                continue
            if R.in_lane(xx, yy, 1.5):
                continue
            if any(math.dist((xx, yy), p) < min_dist for p in out):
                continue
            out.append((xx, yy))
    return out


def _facade_point(b, e):
    """(x, y, nx, ny): a point on the wall under an entrance record, and the outward normal."""
    es = b.edges or []
    k = e.get("edge", 0)
    ed = es[k] if 0 <= k < len(es) else (es[0] if es else {"i": 0, "normal": (0., -1.)})
    ring = b.ring
    i = ed.get("i", 0) % len(ring)
    p, q = ring[i], ring[(i + 1) % len(ring)]
    L = ed.get("len") or math.dist(p, q) or 1.0
    t = min(max(e.get("at", 0.0), 0.0), L) / L
    nx, ny = (ed.get("normal") or (0., -1.))[:2]
    return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, nx, ny


def aprons(cell, m, c, r, share=.6):
    """The worn gravel door paths: from each entrance (or the main door wall) toward the
    street, the way residents actually walk across the yard instead of the paved path."""
    for b in c["bs"]:
        if r.random() > share:
            continue
        if b.entrances:
            x, y, nx, ny = _facade_point(b, b.entrances[0])
        else:
            e = b.main_edge()
            i = e.get("i", 0) % len(b.ring)
            p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
            x, y = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            nx, ny = (e.get("normal") or (0., -1.))[:2]
        x, y = x + nx * .7, y + ny * .7                       # just outside the wall
        if not in_cell_ok(c, x, y, .5):
            continue
        best = None
        for ln, w in c["roads"]:
            d = ln.distance(Point(x, y))
            if best is None or d < best[0]:
                best = (d, ln, w)
        if best is None or best[0] > 45:
            continue
        d, ln, w = best
        e = ln.interpolate(ln.project(Point(x, y)))
        vx, vy = x - e.x, y - e.y
        L = math.hypot(vx, vy) or 1
        ex, ey = e.x + vx / L * (w / 2 + .3), e.y + vy / L * (w / 2 + .3)   # the road edge, not the carriageway
        L = math.dist((x, y), (ex, ey))
        if L < 1.5:
            continue
        ux, uy = (ex - x) / L, (ey - y) / L
        pts = [(x, y)]
        n = max(2, int(L / 2.5))
        for k in range(1, n + 1):
            t = k / n
            s = math.sin(math.pi * t) * 1.1                   # the wander of a worn path
            px = x + ux * L * t - uy * r.uniform(-1, 1) * s
            py = y + uy * L * t + ux * r.uniform(-1, 1) * s
            if not in_cell_ok(c, px, py, 1.0):
                break
            if c["hs"].distance(Point(px, py)) < .4:
                break
            if cls(c, px, py) in ("carriageway", "tram_bed", "water", "cut", "pavement", "path_paved", "steps"):
                break                                         # it ends where the pavement begins
            pts.append((px, py))
        if len(pts) < 2:
            continue
        m.ribbon("gravel", pts, r.uniform(1.0, 1.4), lambda xs, ys: ground(xs, ys) + .09)


def clothesline(c, m, x, y, ang, r, lod):
    """Two poles with a sagging wire and a piece or two of washing between them."""
    if lod:
        return
    L = r.uniform(5.5, 8.5)
    h = r.uniform(1.9, 2.3)
    ca, sa = math.cos(ang), math.sin(ang)
    ends = [(x - ca * L / 2, y - sa * L / 2), (x + ca * L / 2, y + sa * L / 2)]
    if not all(clear_of(c, px, py, .3, .3) for px, py in ends):
        return
    (ax, ay), (bx, by) = ends
    za, zb = ground(ax, ay), ground(bx, by)
    for px, py, pz in ((ax, ay, za), (bx, by, zb)):
        m.tube("metal_dark", [(px, py, pz - .05), (px, py, pz + h)], .035, 5, "#5b5e63")
    mz = (za + zb) / 2 + h - r.uniform(.1, .2)                # the sag in the middle
    m.tube("metal", [(ax, ay, za + h), ((ax + bx) / 2, (ay + by) / 2, mz), (bx, by, zb + h)], .008, 4, "#8b8e93")

    def wire_z(t):
        return (za + h) + (mz - (za + h)) * (t / .5) if t <= .5 else mz + (zb + h - mz) * ((t - .5) / .5)

    for _ in range(r.randint(1, 3)):                          # the washing itself
        t = r.uniform(.25, .75)
        w, ln = r.uniform(.55, .95), r.uniform(.7, 1.15)
        wx, wy, wz = ax + (bx - ax) * t, ay + (by - ay) * t, wire_z(t)
        col = r.choice(["#c9c4b8", "#aeb9c2", "#c2b7a6", "#9fb0a8", "#d3cec2"])
        m.quad("fabric", (wx - ca * w / 2, wy - sa * w / 2, wz), (wx + ca * w / 2, wy + sa * w / 2, wz),
               (wx + ca * w / 2, wy + sa * w / 2, wz - ln), (wx - ca * w / 2, wy - sa * w / 2, wz - ln), col)

def build(cell, m, lod):
    if lod:
        return                                              # far away the ground modules read fine
    c = prep(cell)
    r = rng(cell, "details")
    aprons(cell, m, c, r, share=.6)
    for x, y in yard_spots(c, r, 3, min_dist=22.0)[:3]:
        b = min(c["bs"], key=lambda b: math.dist((x, y), b.centre))
        clothesline(c, m, x, y, math.atan2(b.centre[1] - y, b.centre[0] - x) + math.pi / 2, r, lod)


def place(cell):
    c = prep(cell)
    r = rng(cell, "place")
    out = []
    # benches beside the two bus stops, facing the road
    for p in [q for q in D.points.get("bus_stop", []) if q["cell"] == cell]:
        best = None
        for a in range(0, 360, 45):
            for d in (2.6, 3.4, 4.2):
                x, y = p["x"] + math.cos(math.radians(a)) * d, p["y"] + math.sin(math.radians(a)) * d
                if open_at(c, x, y, .8, .5) or cls(c, x, y) in PAV:
                    if cls(c, x, y) in PAV or open_at(c, x, y, .8, .5):
                        best = (x, y)
                        break
            if best:
                break
        if best:
            x, y = best
            out.append(("furniture/bench", x, y, zof(c, x, y),
                        math.degrees(math.atan2(p["y"] - y, p["x"] - x)), 1.0))
    # benches under the trees that stand in the yards
    trees = [t for t in D.points.get("tree", []) if t["cell"] == cell and cls(c, t["x"], t["y"]) in OPEN]
    r.shuffle(trees)
    n = 0
    for t in trees:
        if n >= 4:
            break
        q = bench_near(c, t["x"], t["y"], t["x"], t["y"], r)
        if q:
            out.append(("furniture/bench", q[0], q[1], zof(c, q[0], q[1]), q[2], 1.0))
            n += 1
    # a picnic table in the biggest yard, by a tree
    big = yard_spots(c, r, 1, step=12.0, min_dist=0.0)
    if big:
        x, y = big[0]
        out.append(("furniture/picnic_table", x, y, ground(x, y) + .06, r.uniform(0, 180), 1.0))
    # the long blank clinker walls get what Sofia puts against them:
    # a wheelie bin or an electric cabinet every so often, on the pavement side
    n = 0
    for b in c["bs"]:
        if n >= 10:
            break
        if b.pois or b.entrances or (b.levels or 0) < 3:
            continue
        ring = b.ring
        for e in b.edges:
            if n >= 10:
                break
            i = e.get("i")
            if i is None or e.get("road_dist", 99) > 8:
                continue
            L = e.get("len") or e.get("length") or 0
            if L < 10:
                continue
            p, q = ring[i], ring[(i + 1) % len(ring)]
            dx, dy = q[0] - p[0], q[1] - p[1]
            ll = math.hypot(dx, dy) or 1.0
            nx, ny = dy / ll, -dx / ll                     # outward normal (ring is ccw)
            s = r.uniform(3.0, 6.0)
            while s < L - 3.0 and n < 10:
                wx, wy = p[0] + dx / ll * s + nx * 1.1, p[1] + dy / ll * s + ny * 1.1
                s += r.uniform(7.0, 12.0)
                if not in_cell_ok(c, wx, wy, 1.0) or cls(c, wx, wy) not in PAV + ("carriageway", "yard", "path_unpaved"):
                    continue
                if R.in_lane(wx, wy, .4) or c["hsx"].distance(shapely.Point(wx, wy)) < .7:
                    continue
                nm = "furniture/cabinet" if r.random() < .4 else "furniture/bin_steel"
                out.append((nm, wx, wy, zof(c, wx, wy),
                            math.degrees(math.atan2(ny, nx)) + r.uniform(-6, 6), 1.0))
                n += 1
    return out