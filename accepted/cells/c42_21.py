"""c42_21 - courtyards of bl. 58/59/66/67, the yard of DG 105 "Raketa" kindergarten
and the old house gardens off Konstantin Fotinov / Lipov rat / Boyarin Ilitsa.
Worn dirt paths from the block entrances into the yard, benches and bins under the
courtyard trees, clothes lines between the house gardens, a sandbox
and tables in the kindergarten yard (the garden fences belong to the shared barriers
module). All sizes in metres, all heights from ground()."""
import math
import shapely
from shapely.geometry import Point, LineString, box
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06,
       "playground": .06, "pitch": .06, "bare": .04, "parking": .0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "steps")
CLOTH = ["#d8d3c8", "#a8b0bc", "#c4b7a4", "#8f9aa5", "#b98d7e", "#cdc4b2"]
SOFT = ("yard", "grass", "path_unpaved", "bare", "wood", "playground")


def _site(cell):
    sf = surfaces(cell)
    clip = box(*D.cells[cell]["bounds"])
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
    """worn path from every block / shop / kindergarten entrance towards the yard"""
    for b in D.in_cell("buildings", cell):
        big = b.get("levels", 1) >= 4 or b.get("kind") in ("kindergarten", "hospital") or b.get("pois")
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


def _wire_fence(m, pts, h, step):
    """concrete posts and wire: the fence of a garden or a kindergarten"""
    line = LineString(pts)
    n = max(2, int(line.length / step))
    tops = []
    for i in range(n + 1):
        q = line.interpolate(i * line.length / n)
        x, y = q.x, q.y
        if R.in_lane(x, y, .2):
            continue
        z = ground(x, y)
        m.tube("concrete", [(x, y, z - .05), (x, y, z + h)], .03, 5)
        tops.append((x, y, z))
    for f in (.45, .75, 1.0):
        run = [(x, y, z + h * f) for x, y, z in tops]
        for a, b in zip(run, run[1:]):
            if math.dist(a[:2], b[:2]) > 6:
                continue
            m.tube("metal", [a, b], .005, 3)


def _sandbox(m, x, y):
    w, h, t = 3.0, .32, .12
    z = ground(x, y)
    m.box("wood", (x, y - w / 2 + t / 2, z + h / 2), (w, t, h), color="#8a6a48")
    m.box("wood", (x, y + w / 2 - t / 2, z + h / 2), (w, t, h), color="#8a6a48")
    m.box("wood", (x - w / 2 + t / 2, y, z + h / 2), (t, w - 2 * t, h), color="#8a6a48")
    m.box("wood", (x + w / 2 - t / 2, y, z + h / 2), (t, w - 2 * t, h), color="#8a6a48")
    m.polygon("sand", [(x - w / 2 + t, y - w / 2 + t), (x + w / 2 - t, y - w / 2 + t),
                       (x + w / 2 - t, y + w / 2 - t), (x - w / 2 + t, y + w / 2 - t)], z + h - .1)


def build(cell, m, lod):
    sf, cls, free, clip, ground_ok = _site(cell)
    if lod:
        return                                      # lod 1/2: the yard details are too small to read
    _entrance_paths(cell, m, cls, free, ground_ok, lod)
    # ---- clothes lines in the house yards between bl. 66/67 and Fotinov
    for p, q in (((6650, 2746), (6662, 2750)), ((6674, 2764), (6686, 2766)), ((6748, 2752), (6760, 2750))):
        if all(free(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for t in (0, .5, 1)):
            _clothesline(m, p, q, rng(p[0], p[1], "cloth"))
    # ---- the yard of the kindergarten: fence round the mapped area, sandbox inside
    for a in D.in_cell("areas", cell):
        if a.get("kind") != "amenity=kindergarten":
            continue
        y0 = clip.bounds[1] + 1.0
        ring = [p for p in LineString(list(a["ring"]) + [a["ring"][0]]).coords if p[1] >= y0]
        if len(ring) > 3:
            _wire_fence(m, ring, 1.7, 2.4)
        cx = sum(p[0] for p in a["ring"]) / len(a["ring"])
        cy = (y0 + clip.bounds[3]) / 2
        for dx, dy in ((-16, -14), (6, -18), (18, -6)):
            x, y = cx + dx, cy + dy
            if free(x, y):
                _sandbox(m, x, y)
                break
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
    # ---- kindergarten yard: tables under the trees
    for x, y in ((6668, 2652), (6742, 2650), (6700, 2610), (6652, 2620)):
        c = free(x, y)
        if c:
            out.append(("furniture/picnic_table", x, y, ground(x, y) + _DZ.get(c, .06), rng(x, y, "tab").uniform(0, 180), 1.0))
    return out