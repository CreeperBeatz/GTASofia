"""Streets and courtyards of cell c10_07 (Belite brezi: Лерин, Смърч, Нишава,
Проф. д-р Димитър Атанасов, Хайдушка гора).

What the shared modules leave empty here:
- worn dirt paths people actually take: from the yard gates to the nearest street;
- benches in the shade of the yard trees, one by the church;
- clothes lines in the small house gardens (Смърч 20-25, Хайдушка гора, Смърч 40);
- a few low tyre-and-wire garden edges near the house plots.

All heights from ground(x, y); nothing in traffic lanes or inside buildings.
lod 0: paths + lines + gardens. lod 1: paths only (cheap). lod 2: nothing.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_W = 1.25           # worn footpath width, m
PATH_DZ = 0.045         # how much the packed dirt stands above the yard
POLE_H = 2.35           # clothes-line pole height
WIRE_SAG = 0.16         # sag of a wet sheet in the middle
LINE_LEN = 5.0          # distance between the two poles
GARDEN_R = 3.2          # radius of a fenced garden patch


def _roads(cell):
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in ("residential", "service", "footway", "pedestrian", "unclassified"):
            out.append(shapely.LineString(r["pts"]))
    return out


def _near(roads, x, y, rad=30.0):
    best = None
    for ln in roads:
        p = ln.interpolate(ln.project(Point(x, y)))
        d = math.dist((x, y), (p.x, p.y))
        if d < rad and (best is None or d < best[0]):
            best = (d, p.x, p.y)
    return best


def _ok(x, y, inb, hs, lane, gap=0.8):
    """A spot where a person can stand: inside the cell, out of the lane, out of buildings."""
    if not inb.contains(Point(x, y)): return False
    if lane.contains(Point(x, y)) or lane.distance(Point(x, y)) < gap * .3: return False
    if any(b.covers(Point(x, y)) or b.distance(Point(x, y)) < gap for b in hs): return False
    return True


def _wire(m, mat, pts, r, color):
    """A wire through pts, skipping segments that are too short to build a tube around
    (two identical points would make the cross product 0/0 and poison the whole mesh)."""
    out = []
    for p in pts:
        if not out or math.dist(out[-1], p) > 1e-3:
            out.append(p)
    if len(out) < 2: return
    m.tube(mat, out, r, 4, color)


def build(cell, m, lod):
    if lod > 1: return
    bx = D.cells[cell]["bounds"]
    inb = box(bx[0] + 2.5, bx[1] + 2.5, bx[2] - 2.5, bx[3] - 2.5)
    roads = _roads(cell)
    near = box(bx[0], bx[1], bx[2], bx[3]).buffer(30)
    hs = [b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]  # neighbours count too
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                              and R.line(r).intersects(near)] or [shapely.Point(1e7, 1e7)])

    # ---- worn paths: yard gates -> nearest street, the way feet cut corners
    for p in D.points.get("gate", []):
        if p["cell"] != cell: continue
        x, y = p["x"], p["y"]
        n = _near(roads, x, y, 24.0)
        if not n or n[0] < 2.5 or n[0] > 23.0: continue
        r = rng(x, y, "wear")
        a, b = Point(x, y), Point(n[1], n[2])
        # a slight bend, real worn paths are never straight
        mx, my = (a.x + b.x) / 2, (a.y + b.y) / 2
        dx, dy = b.x - a.x, b.y - a.y
        L = math.hypot(dx, dy) or 1
        jx, jy = -dy / L, dx / L
        off = r.uniform(-.12, .12) * L
        line = LineString([(a.x, a.y), (mx + jx * off, my + jy * off), (b.x, b.y)]).buffer(PATH_W / 2, cap_style=2)
        line = line.intersection(inb.buffer(1.0))
        for h in hs: line = line.difference(h)  # worn dirt never crosses a house
        if line.is_empty: continue
        m.drape("soil", line, dz=PATH_DZ, step=2.0, color="#b7a98c")

    if lod > 0: return

    # ---- clothes lines in the house gardens
    HOUSES = ("w323150759", "w1121052395", "w392609230", "w252187133", "w340294290", "w1576860143", "w252187138")
    for bid in HOUSES:
        b = D.by_id.get(bid)
        if not b: continue
        cx, cy = b["centre"]
        n = _near(roads, cx, cy, 30.0)
        if not n: continue
        dx, dy = n[1] - cx, n[2] - cy
        L = math.hypot(dx, dy) or 1
        dx, dy = dx / L, dy / L
        rr = rng(bid, "line")
        dist = math.sqrt(b["area"]) / 2 + rr.uniform(2.2, 3.4)
        x, y = cx + dx * dist, cy + dy * dist
        if not _ok(x, y, inb, hs, lane, 1.0): 
            x, y = R.push_out(x, y, 1.2) or (x, y)
            if not _ok(x, y, inb, hs, lane, 1.0): continue
        # line perpendicular to the direction to the street, so the sheets face the house
        px, py = -dy, dx
        ax, ay = x - px * LINE_LEN / 2, y - py * LINE_LEN / 2
        bx2, by2 = x + px * LINE_LEN / 2, y + py * LINE_LEN / 2
        if not (_ok(ax, ay, inb, hs, lane, .5) and _ok(bx2, by2, inb, hs, lane, .5)): continue
        za, zb = ground(ax, ay), ground(bx2, by2)
        for (u, v, z) in ((ax, ay, za), (bx2, by2, zb)):
            m.tube("metal_dark", [(u, v, z), (u, v, z + POLE_H)], .035, 6, "#6d7076")
        for k in range(3):
            h = POLE_H - .12 - k * .38
            pts = []
            for i in range(5):
                t = i / 4
                u = ax + (bx2 - ax) * t; v = ay + (by2 - ay) * t
                z = za + (zb - za) * t + h - WIRE_SAG * math.sin(math.pi * t)
                if not _ok(u, v, inb, hs, lane, .3): pts = None; break
                pts.append((u, v, z))
            if not pts: continue
            _wire(m, "metal", pts, .008, "#8d9094")

    # ---- low wire-and-tyre garden edges by two house plots (Смърч 20А, Хайдушка гора 51)
    for bid in ("w392609230", "w252187133"):
        b = D.by_id.get(bid)
        if not b: continue
        cx, cy = b["centre"]
        n = _near(roads, cx, cy, 30.0)
        if not n: continue
        dx, dy = n[1] - cx, n[2] - cy
        L = math.hypot(dx, dy) or 1
        dx, dy = dx / L, dy / L
        rr = rng(bid, "garden")
        gx, gy = cx + dx * (math.sqrt(b["area"]) / 2 + GARDEN_R), cy + dy * (math.sqrt(b["area"]) / 2 + GARDEN_R)
        if not _ok(gx, gy, inb, hs, lane, 1.2): continue
        px, py = -dy, dx
        ring = []
        for t in range(8):  # 8 distinct points; a 9th would land on the 1st and the closing segment would be zero-length
            a = t / 8 * 2 * math.pi
            u = gx + (px * math.cos(a) * GARDEN_R + dx * math.sin(a) * GARDEN_R * .75)
            v = gy + (py * math.cos(a) * GARDEN_R + dy * math.sin(a) * GARDEN_R * .75)
            if not _ok(u, v, inb, hs, lane, .6): break
            ring.append((u, v, ground(u, v)))
        if len(ring) < 5: continue
        # three thin posts + two loops of wire, a tyre or two at the corner
        posts = ring[::3]
        for (u, v, z) in posts:
            m.tube("wood", [(u, v, z), (u, v, z + .8)], .04, 5, "#7a6a52")
        for h in (.45, .75):
            _wire(m, "metal", [(u, v, z + h) for (u, v, z) in ring] + [(ring[0][0], ring[0][1], ring[0][2] + h)], .012, "#8d9094")
        for (u, v, z) in posts[:2]:
            m.revolve("rubber", [(.30, 0), (.34, .05), (.34, .16), (.30, .21)], (u + .3, v, z), 10, "#3a3a3c")


def place(cell):
    """Benches under the yard trees and one by the church. Names are module/name of the shared props."""
    bx = D.cells[cell]["bounds"]
    inb = box(bx[0] + 3, bx[1] + 3, bx[2] - 3, bx[3] - 3)
    roads = _roads(cell)
    hs = [b.poly().buffer(-.5) for b in D.buildings if b.poly().intersects(box(bx[0], bx[1], bx[2], bx[3]).buffer(30))]
    sf = surfaces(cell)
    yard = shapely.union_all([g for k in ("yard", "grass") for g in
                              ([sf[k]] if sf.get(k) is not None and not sf[k].is_empty else [])] or [shapely.Point(1e7, 1e7)])
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .3, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"]] or [shapely.Point(1e7, 1e7)])

    def ok(x, y):
        return (inb.contains(Point(x, y)) and yard.contains(Point(x, y))
                and not lane.contains(Point(x, y)) and not any(b.covers(Point(x, y)) for b in hs))

    # benches in the shade: next to yard trees, turned to the street
    n = 0
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    for p in trees:
        if n >= 5: break
        x, y = p["x"], p["y"]
        if not yard.contains(Point(x, y)): continue
        t = _near(roads, x, y, 20.0)
        if not t: continue
        dx, dy = t[1] - x, t[2] - y
        L = math.hypot(dx, dy) or 1
        bx2, by2 = x + dx / L * 2.0, y + dy / L * 2.0
        if not ok(bx2, by2): continue
        r = rng(x, y, "benchspot")
        yield "furniture/bench", bx2, by2, ground(bx2, by2) + .02, math.degrees(math.atan2(dy, dx)) + r.uniform(-8, 8), 1.0
        n += 1

    # one bench by the church on Хайдушка гора, facing the street
    c = D.by_id.get("w166216846")
    if c:
        cx, cy = c["centre"]
        t = _near(roads, cx, cy, 20.0)
        if t:
            dx, dy = t[1] - cx, t[2] - cy
            L = math.hypot(dx, dy) or 1
            x, y = cx + dx / L * 5.5, cy + dy / L * 5.5
            if ok(x, y):
                yield "furniture/bench", x, y, ground(x, y) + .02, math.degrees(math.atan2(dy, dx)), 1.0