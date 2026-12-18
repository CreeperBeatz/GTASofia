"""c-5_43, the village edge where Vodeničarski put and the Dimitar Madžarov service
road meet the first sheds: trodden dirt from the house doors to the asphalt, a
gravel drive through the mapped gates, clothes lines in the yards, soil beds by
the walls, waste bags by the sheds. Positions come from the map data only."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng
from ks import roads as R

# ---- sizes (m)
PATH_W = 1.0          # trodden dirt between house and service road
PATH_DZ = 0.075       # above the terrain (yard patches are draped up to .06)
GATE_W = 3.0          # gravel drive through a mapped gate
GATE_DZ = 0.07
GATE_L = 9.0          # how far the drive reaches into the yard
BED_W, BED_L = 1.0, 2.2
LINE_L, LINE_H = 5.5, 1.8
CLOTH_H = 0.85
CLOTH_COL = ["#c9c2b2", "#b9c4b4", "#c4b8a8", "#aebac2"]
SOIL_TINT = "#a0b8cc"        # cool tint: keeps the russet soil texture dusty, not orange
GRAVEL_TINT = "#d0cec8"


def _polys(cell):
    return [(b, Polygon(b["ring"])) for b in D.in_cell("buildings", cell)]


def _roads(cell):
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] == "rail_rail" or len(r["pts"]) < 2: continue
        out.append((LineString(r["pts"]), r["width"] / 2.0))
    return out


def _free(x, y, polys, margin=.6):
    if R.in_lane(x, y, margin): return False
    p = Point(x, y)
    return not any(poly.buffer(margin).covers(p) for _b, poly in polys)


def _edge_facing(poly, c, toward):
    hit = poly.exterior.intersection(LineString([c, toward]))
    if hit.is_empty: return None
    pts = [g for g in getattr(hit, "geoms", [hit]) if g.geom_type == "Point"]
    if not pts: return None
    return max(pts, key=lambda p: p.distance(Point(c)))


def _worn(m, b, poly, roads, box_, r, max_len=42.0):
    cx, cy = b["centre"][:2]
    p0 = Point(cx, cy)
    best = min(((ls.distance(p0), ls, hw) for ls, hw in roads), key=lambda t: t[0], default=None)
    if best is None or best[0] < 2.5 or best[0] > max_len: return
    _d, ls, hw = best
    q = ls.interpolate(ls.project(p0))
    vx, vy = cx - q.x, cy - q.y
    n = math.hypot(vx, vy)
    if n < 1e-6: return
    vx, vy = vx / n, vy / n
    ex, ey = q.x + vx * (hw + .7), q.y + vy * (hw + .7)
    s = _edge_facing(poly, (cx, cy), (q.x, q.y))
    if s is None: return
    sx, sy = s.x + vx * .3, s.y + vy * .3
    if not all(box_[0] - 1 < p[0] < box_[2] + 1 and box_[1] - 1 < p[1] < box_[3] + 1 for p in ((sx, sy), (ex, ey))): return
    if R.in_lane(ex, ey, .2): return
    mid = ((sx + ex) / 2 - vy * r.uniform(-.7, .7), (sy + ey) / 2 + vx * r.uniform(-.7, .7))
    m.ribbon("soil", [(sx, sy), mid, (ex, ey)], PATH_W, lambda xs, ys: ground(xs, ys) + PATH_DZ, SOIL_TINT)


def _bed(m, b, poly, roads, box_, r):
    cx, cy = b["centre"][:2]
    best = min(((ls.distance(Point(cx, cy)), ls, hw) for ls, hw in roads), key=lambda t: t[0], default=None)
    if best is None or best[0] > 30: return
    _d, ls, hw = best
    q = ls.interpolate(ls.project(Point(cx, cy)))
    vx, vy = cx - q.x, cy - q.y
    n = math.hypot(vx, vy)
    if n < 1e-6: return
    vx, vy = vx / n, vy / n
    s = _edge_facing(poly, (cx, cy), (q.x, q.y))
    if s is None: return
    bx, by = s.x + vx * 1.0, s.y + vy * 1.0
    ax, ay = bx - vy * BED_L / 2, by + vx * BED_L / 2
    cx2, cy2 = bx + vy * BED_L / 2, by - vx * BED_L / 2
    if not all(box_[0] < p[0] < box_[2] and box_[1] < p[1] < box_[3] for p in ((ax, ay), (cx2, cy2))): return
    m.ribbon("soil", [(ax, ay), (cx2, cy2)], BED_W, lambda xs, ys: ground(xs, ys) + .08, SOIL_TINT)


def _gate_drive(m, g, roads, box_, r, polys=()):
    """gravel drive from a mapped gate into the yard. The gate usually sits on the
    road centre line, so go perpendicular to the road, on the side that is open."""
    gx, gy = g["x"], g["y"]
    ls, hw = min(((l, w) for l, w in roads), key=lambda t: t[0].distance(Point(gx, gy)))
    s = ls.project(Point(gx, gy))
    a = ls.interpolate(max(0, s - 1.5))
    b = ls.interpolate(min(ls.length, s + 1.5))
    dx, dy = b.x - a.x, b.y - a.y
    n = math.hypot(dx, dy) or 1.0
    dx, dy = dx / n, dy / n
    best = None
    for side in (1, -1):
        px, py = gx - dy * side * GATE_L, gy + dx * side * GATE_L
        if not (box_[0] < px < box_[2] and box_[1] < py < box_[3]): continue
        if any(poly.buffer(1.0).covers(Point(px, py)) for _b, poly in polys): continue
        open_ = sum(1 for t in np.linspace(.2, 1, 5) if _free(gx - dy * side * GATE_L * t, gy + dx * side * GATE_L * t, polys, 1.0))
        if best is None or open_ > best[0]: best = (open_, px, py)
    if best is None: return
    _o, ex, ey = best
    mid = ((gx + ex) / 2 - dx * r.uniform(-.6, .6), (gy + ey) / 2 - dy * r.uniform(-.6, .6))
    m.ribbon("gravel", [(gx, gy), mid, (ex, ey)], GATE_W, lambda xs, ys: ground(xs, ys) + GATE_DZ, GRAVEL_TINT)


def _line(m, x, y, ang, r, polys=()):
    a = math.radians(ang)
    hx, hy = math.cos(a) * LINE_L / 2, math.sin(a) * LINE_L / 2
    posts = ((x - hx, y - hy), (x + hx, y + hy))
    for px, py in posts:
        if not _free(px, py, polys, .35): return
    tops = []
    for px, py in posts:
        gz = float(ground(px, py))
        m.tube("wood", [(px, py, gz - .05), (px, py, gz + LINE_H)], .035, 6, "#8a7a64")
        tops.append((px, py, gz + LINE_H - .04))
    (x1, y1, z1), (x2, y2, z2) = tops
    wire = [(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, z1 + (z2 - z1) * t - .15 * math.sin(math.pi * t)) for t in (0, .25, .5, .75, 1)]
    m.tube("metal_dark", wire, .008, 4)
    for t0 in r.sample([.2, .45, .7], k=r.choice((1, 2))):
        px, py = x1 + (x2 - x1) * t0, y1 + (y2 - y1) * t0
        pz = z1 + (z2 - z1) * t0 - .15 * math.sin(math.pi * t0)
        wd = r.uniform(.8, 1.2)
        ca, sa = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
        m.quad("fabric", (px - ca * wd / 2, py - sa * wd / 2, pz), (px + ca * wd / 2, py + sa * wd / 2, pz),
               (px + ca * wd / 2, py + sa * wd / 2, pz - CLOTH_H), (px - ca * wd / 2, py - sa * wd / 2, pz - CLOTH_H), r.choice(CLOTH_COL))


def build(cell, m, lod):
    r = rng(cell, "detail")
    box_ = D.cells[cell]["bounds"]
    polys, roads = _polys(cell), _roads(cell)
    if lod > 1: return
    for b, p in polys:
        if (b.get("levels") or 1) <= 3:
            if r.random() < .3: continue
            _worn(m, b, p, roads, box_, r)
        if r.random() < .5:
            _bed(m, b, p, roads, box_, r)
    for t in ("gate", "lift_gate"):
        for g in [p for p in D.points.get(t, []) if p.get("cell") == cell]:
            _gate_drive(m, g, roads, box_, r, polys)
    # clothes lines in a couple of open yards
    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)]
    n_lines = 0
    for b, p in polys:
        if n_lines >= 3: break
        if (b.get("levels") or 1) > 2 or (b.get("area") or 0) < 55 or r.random() < .6: continue
        cx, cy = b["centre"][:2]
        for dx, dy in dirs:
            n = math.hypot(dx, dy)
            hit = p.exterior.intersection(LineString([(cx, cy), (cx + dx * 60 / n, cy + dy * 60 / n)]))
            pts = [g for g in getattr(hit, "geoms", [hit]) if g.geom_type == "Point"]
            if not pts: continue
            s = max(pts, key=lambda g: math.dist((g.x, g.y), (cx, cy)))
            x, y = s.x + dx / n * 3.5, s.y + dy / n * 3.5
            if not (box_[0] + 2 < x < box_[2] - 2 and box_[1] + 2 < y < box_[3] - 2): continue
            if not _free(x, y, polys, 1.5): continue
            if min(ls.distance(Point(x, y)) for ls, _hw in roads) < 5.5: continue
            _line(m, x, y, r.uniform(0, 180), r, polys)
            n_lines += 1
            break


def place(cell):
    """waste bags by the sheds, as at every village edge"""
    box_ = D.cells[cell]["bounds"]
    polys = _polys(cell)
    r = rng(cell, "bags")
    sheds = [(b, p) for b, p in polys if (b.get("kind") or "") in ("shed", "yes") and (b.get("area") or 0) < 80]
    for b, p in sheds:
        if r.random() < .55: continue
        q = p.representative_point()
        for _ in range(6):
            x, y = q.x + r.uniform(-4, 4), q.y + r.uniform(-4, 4)
            if not (box_[0] + 1 < x < box_[2] - 1 and box_[1] + 1 < y < box_[3] - 1): continue
            if not _free(x, y, polys, .6): continue
            yield "furniture/trashbag", x, y, float(ground(x, y)), r.uniform(0, 360), r.uniform(.85, 1.1)
            break