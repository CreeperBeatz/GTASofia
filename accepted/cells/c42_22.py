"""c42_22 - the yard between bl. 84/85/85A and the house rows off Ivan Shonev,
Botyo Petkov and Konstantin Fotinov. Worn dirt paths from the block entrances, clothes
lines in the house gardens, and a small playground by the mapped playground point in
the bl. 84 yard (the garden fences belong to the shared barriers module). All sizes in
metres, all heights from ground()."""
import math
import shapely
from shapely.geometry import Point, LineString, box
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06,
       "playground": .06, "pitch": .06, "bare": .04, "parking": .0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "steps")
CLOTH = ["#d8d3c8", "#a8b0bc", "#c4b7a4", "#8f9aa5", "#b98d7e", "#cdc4b2"]
SOFT = ("yard", "grass", "path_unpaved", "bare", "wood", "playground")
PLAY = (6699, 2930)                      # the mapped playground point of the bl. 84 yard


def _site(cell):
    sf = surfaces(cell)
    clip = cell_box(cell)
    parts = [sf[k] for k in SOFT if sf.get(k) is not None]
    ground_ok = shapely.union_all(parts) if parts else shapely.Point(1e9, 1e9)
    def cls(x, y):
        pt = Point(x, y)
        for k, g in sf.items():
            if g is not None and g.covers(pt):
                return k
        return None
    def free(x, y, margin=.25):
        """surface class where a person, a bench or a fence post may stand, else None"""
        if not clip.covers(Point(x, y)):
            return None
        c = cls(x, y)
        if c in _BLOCK or c is None:
            return None
        if R.in_lane(x, y, margin):
            return None
        return c
    return sf, cls, free, clip, ground_ok


def _worn(m, pts, width, ground_ok, lod):
    """a worn dirt path: the part of the ribbon that lies on soft ground, draped 8 cm up"""
    poly = LineString(pts).buffer(width / 2, cap_style=1, join_style=1).intersection(ground_ok)
    if poly.is_empty or poly.area < 4:
        return
    m.drape("soil", poly, dz=.08, step=(4.0 if lod == 0 else 6.0), color="#b2a184")


def _entrance_paths(cell, m, cls, free, ground_ok, lod):
    """worn path from every block / shop entrance towards the yard"""
    for b in D.in_cell("buildings", cell):
        big = b.get("levels", 1) >= 4 or b.get("pois")
        if not big:
            continue
        for e in b.get("edges", []):
            if e["len"] < 10 or (e.get("party") or 0) > .5:
                continue
            i = e["i"]
            p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            dx, dy = q[0] - p[0], q[1] - p[1]
            L = math.hypot(dx, dy) or 1.0
            nx, ny = dy / L, -dx / L                      # outward normal of a ccw ring
            if cls(mx + nx, my + ny) == "building":
                nx, ny = -nx, -ny
            pts, run = [(mx + nx * 1.0, my + ny * 1.0)], 1.0
            for s in (2, 4, 6, 8, 10, 12, 14):
                x, y = mx + nx * s, my + ny * s
                if free(x, y, .1) is None:
                    break
                pts.append((x, y))
            if len(pts) >= 4:
                _worn(m, pts, 1.7, ground_ok, lod)


def _clothesline(m, p, q, r):
    z0, z1 = ground(*p), ground(*q)
    for x, y in (p, q):
        m.tube("metal_dark", [(x, y, ground(x, y) - .05), (x, y, ground(x, y) + 2.3)], .035, 6)
    m.tube("metal", [(p[0], p[1], z0 + 2.2), (q[0], q[1], z1 + 2.2)], .006, 4)
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy, vx, vy = dx / L, dy / L, -dy / L, dx / L
    for i in range(r.randint(2, 3)):
        t0, t1 = (i + .35) / 3.0, (i + .75) / 3.0
        col = r.choice(CLOTH)
        for sgn in (1, -1):
            a = (p[0] + ux * t0 * L + vx * .02 * sgn, p[1] + uy * t0 * L + vy * .02 * sgn, z0 + 2.15)
            b = (p[0] + ux * t1 * L + vx * .02 * sgn, p[1] + uy * t1 * L + vy * .02 * sgn, z0 + 2.15)
            c = (b[0], b[1], z0 + 1.25)
            d = (a[0], a[1], z0 + 1.25)
            m.quad("fabric", a, b, c, d, color=col)


def build(cell, m, lod):
    sf, cls, free, clip, ground_ok = _site(cell)
    if lod:
        return                                      # lod 1/2: the yard details are too small to read
    _entrance_paths(cell, m, cls, free, ground_ok, lod)
    # ---- clothes lines in the gardens between bl. 84 and Ivan Shonev
    for p, q in (((6644, 2908), (6656, 2911)), ((6684, 2925), (6696, 2928)),
                 ((6616, 2900), (6628, 2903)), ((6700, 2946), (6712, 2949))):
        if all(free(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for t in (0, .5, 1)):
            _clothesline(m, p, q, rng(p[0], p[1], "cloth"))
    # house garden fences: the shared barriers module already fences the street side
    # of every house yard, so this cell adds none of its own.


def place(cell):
    sf, cls, free, clip, ground_ok = _site(cell)
    out = []
    n = 0
    for p in D.points["tree"]:
        if p["cell"] != cell or n >= 8:
            continue
        x, y = p["x"], p["y"]
        if cls(x, y) not in ("grass", "yard", "wood"):
            continue
        rr = rng(x, y, "seat")
        if rr.random() > .35:
            continue
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(2.6, 4.2)
        bx, by = x + math.cos(a) * d, y + math.sin(a) * d
        c2 = free(bx, by)
        if c2 is None:
            continue
        name = "furniture/bench_iron" if rr.random() < .4 else "furniture/bench"
        out.append((name, bx, by, ground(bx, by) + _DZ.get(c2, .06),
                    math.degrees(math.atan2(by - y, bx - x)), .95 + .1 * rr.random()))
        n += 1
        if rr.random() < .5:
            tx, ty = bx + math.cos(a + 1.9) * 2.2, by + math.sin(a + 1.9) * 2.2
            c3 = free(tx, ty)
            if c3:
                out.append(("furniture/bin_steel", tx, ty, ground(tx, ty) + _DZ.get(c3, .06), rr.uniform(0, 360), 1.0))
    # ---- the small playground of the bl. 84 yard: two sets and a bench facing them
    for nm, x, y, rot in (("furniture/slide", 6702, 2928, 205), ("furniture/swing", 6696, 2931, 25),
                          ("furniture/spring_rider", 6700, 2934, 120)):
        c = free(x, y, .4)
        if c:
            out.append((nm, x, y, ground(x, y) + _DZ.get(c, .06), rot, .9))
    bx, by = 6698, 2936
    c = free(bx, by)
    if c:
        out.append(("furniture/bench_iron", bx, by, ground(bx, by) + _DZ.get(c, .06),
                    math.degrees(math.atan2(PLAY[1] - by, PLAY[0] - bx)), 1.0))
    return out