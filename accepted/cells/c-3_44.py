"""c-3_44, the village grid where Rila / 5-ta / Dimitar Madzharov meet: hand-made
street detail the automated modules cannot know - worn dirt paths from gates and
garage doors to the asphalt, gravel aprons in front of the garage rows, clothes
lines in the front yards, soil beds by the door, and a bench or two under the
poplars. Everything is measured off the map data (building centres, road
polylines), so it sits exactly where the houses really are."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m)
PATH_W = 1.1          # worn dirt footpath between house and street
PATH_DZ = 0.075       # above the terrain (the yard patches are draped up to .06)
APRON_W = 3.6         # gravel apron in front of a garage door
APRON_DZ = 0.07
BED_W, BED_L = 1.1, 2.4        # soil bed along a front wall
LINE_L, LINE_H = 6.0, 1.85     # clothes line: span between posts, post height
CLOTH_H = 0.85                    # how far a hanging sheet reaches below the wire
CLOTH_COL = ["#c9c2b2", "#b9c4b4", "#c4b8a8", "#aebac2"]      # sun-bleached sheets, light tints only
SOIL_TINT = "#a0b8cc"        # cool tint: the soil texture is russet, unfiltered it reads saturated orange
GRAVEL_TINT = "#d0cec8"


def _polys(cell):
    """[(building, footprint polygon)] for the cell"""
    return [(b, Polygon(b["ring"])) for b in D.in_cell("buildings", cell)]


def _roads(cell):
    """[(centre line, half width)] of the drivable streets of the cell"""
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] == "rail_rail" or len(r["pts"]) < 2: continue
        out.append((LineString(r["pts"]), r["width"] / 2.0))
    return out


def _free(x, y, polys, margin=.6):
    """True where nothing is built and no traffic lane reaches"""
    if R.in_lane(x, y, margin): return False
    p = Point(x, y)
    return not any(poly.buffer(margin).covers(p) for _b, poly in polys)


def _edge_facing(poly, c, toward):
    """point of the footprint boundary on the segment c->toward, closest to toward"""
    hit = poly.exterior.intersection(LineString([c, toward]))
    if hit.is_empty: return None
    pts = [g for g in getattr(hit, "geoms", [hit]) if g.geom_type == "Point"]
    if not pts: return None
    return max(pts, key=lambda p: p.distance(Point(c)))


def _trim(pts, fences):
    """the part of the polyline before the first plot fence it would cross"""
    line = LineString(pts)
    cut = None
    for f in fences:
        inter = line.intersection(f)
        for g in getattr(inter, "geoms", [inter]):
            if g.is_empty: continue
            for p in ([g] if g.geom_type == "Point" else list(g.geoms)):
                if p.geom_type != "Point": continue
                d = line.project(p)
                if cut is None or d < cut: cut = d
    if cut is None: return pts
    d = cut - .3
    if d < 1.2: return []
    k = max(2, int(d / 3) + 1)
    return [tuple(line.interpolate(t).coords[0]) for t in np.linspace(0, d, k)]


def _clear(pts, polys, pad=.15):
    """True when no sample of the polyline lands inside a building"""
    for x, y in pts:
        p = Point(x, y)
        if any(poly.buffer(pad).covers(p) for _b, poly in polys): return False
    return True


def _worn(m, b, poly, roads, box_, r, fences=(), polys=(), width=PATH_W, mat="soil", dz=PATH_DZ, max_len=26.0):
    """A trodden strip from the wall facing the nearest street to its edge"""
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
    ex, ey = q.x + vx * (hw + .7), q.y + vy * (hw + .7)               # road shoulder, not the lane
    s = _edge_facing(poly, (cx, cy), (q.x, q.y))
    if s is None: return
    sx, sy = s.x + vx * .3, s.y + vy * .3                              # start a little out from the wall
    if not all(box_[0] - 1 < p[0] < box_[2] + 1 and box_[1] - 1 < p[1] < box_[3] + 1 for p in ((sx, sy), (ex, ey))): return
    if R.in_lane(ex, ey, .2): return
    mid = ((sx + ex) / 2 - vy * r.uniform(-.8, .8), (sy + ey) / 2 + vx * r.uniform(-.8, .8))
    pts = _trim([(sx, sy), mid, (ex, ey)], fences)
    if len(pts) < 2 or not _clear(pts, polys): return
    m.ribbon(mat, pts, width, lambda xs, ys: ground(xs, ys) + dz,
             color=SOIL_TINT if mat == "soil" else GRAVEL_TINT)


def _apron(m, b, poly, roads, box_, r, fences=(), polys=()):
    """Wide gravel drive from a garage row to the street"""
    cx, cy = b["centre"][:2]
    p0 = Point(cx, cy)
    best = min(((ls.distance(p0), ls, hw) for ls, hw in roads), key=lambda t: t[0], default=None)
    if best is None or best[0] > 30: return
    _d, ls, hw = best
    q = ls.interpolate(ls.project(p0))
    vx, vy = cx - q.x, cy - q.y
    n = math.hypot(vx, vy)
    if n < 1e-6: return
    vx, vy = vx / n, vy / n
    s = _edge_facing(poly, (cx, cy), (q.x, q.y))
    if s is None: return
    sx, sy = s.x, s.y
    ex, ey = q.x + vx * (hw + .5), q.y + vy * (hw + .5)
    # the drive crosses the plot fence through the garage gate: no trimming here
    if not _clear([(sx, sy), ((sx + ex) / 2, (sy + ey) / 2), (ex, ey)], polys): return
    m.ribbon("gravel", [(sx, sy), (ex, ey)], APRON_W + r.uniform(-.4, .6), lambda xs, ys: ground(xs, ys) + APRON_DZ, GRAVEL_TINT)


def _bed(m, b, poly, roads, box_, r, polys=()):
    """narrow tilled soil bed along the wall that faces the street"""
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
    off = 1.0                                  # bed starts an arm's length off the wall
    bx, by = s.x + vx * off, s.y + vy * off
    # the bed runs parallel to the wall: perpendicular to the direction to the road
    ax, ay = bx - vy * BED_L / 2, by + vx * BED_L / 2
    cx2, cy2 = bx + vy * BED_L / 2, by - vx * BED_L / 2
    if not all(box_[0] < p[0] < box_[2] and box_[1] < p[1] < box_[3] for p in ((ax, ay), (cx2, cy2))): return
    if not _clear([(ax, ay), (cx2, cy2)], polys): return
    m.ribbon("soil", [(ax, ay), (cx2, cy2)], BED_W, lambda xs, ys: ground(xs, ys) + .08, SOIL_TINT)


def _line(m, x, y, ang, r, polys=()):
    """clothes line: two wooden posts, a sagging wire, one or two sheets"""
    a = math.radians(ang)
    hx, hy = math.cos(a) * LINE_L / 2, math.sin(a) * LINE_L / 2
    posts = ((x - hx, y - hy), (x + hx, y + hy))
    for px, py in posts:
        if not _free(px, py, polys, .35): return            # a post may not stand in a wall or a lane
    tops = []
    for px, py in posts:
        gz = float(ground(px, py))
        m.tube("wood", [(px, py, gz - .05), (px, py, gz + LINE_H)], .035, 6, "#8a7a64")
        tops.append((px, py, gz + LINE_H - .04))
    (x1, y1, z1), (x2, y2, z2) = tops
    wire = [(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, z1 + (z2 - z1) * t - .16 * math.sin(math.pi * t)) for t in (0, .25, .5, .75, 1)]
    m.tube("metal_dark", wire, .008, 4)
    for t0 in r.sample([.18, .42, .66], k=r.choice((1, 2))):
        px, py = x1 + (x2 - x1) * t0, y1 + (y2 - y1) * t0
        pz = z1 + (z2 - z1) * t0 - .16 * math.sin(math.pi * t0)
        wd = r.uniform(.8, 1.3)
        ca, sa = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
        col = r.choice(CLOTH_COL)
        m.quad("fabric", (px - ca * wd / 2, py - sa * wd / 2, pz), (px + ca * wd / 2, py + sa * wd / 2, pz),
               (px + ca * wd / 2, py + sa * wd / 2, pz - CLOTH_H), (px - ca * wd / 2, py - sa * wd / 2, pz - CLOTH_H), col)


def build(cell, m, lod):
    r = rng(cell, "detail")
    box_ = D.cells[cell]["bounds"]
    polys, roads = _polys(cell), _roads(cell)
    fences = [LineString(l["pts"]) for l in D.in_cell("lines", cell) if "fence" in (l.get("kind") or "")]
    by_id = {b["id"]: (b, p) for b, p in polys}
    houses = [(b, p) for b, p in polys if (b.get("levels") or 1) <= 3]
    if lod > 1: return
    # worn paths from most houses and sheds to their street
    for b, p in houses:
        if r.random() < .25: continue                     # not every gate has a trodden path yet
        _worn(m, b, p, roads, box_, r, fences, polys)
    # gravel aprons in front of the garages
    for b, p in polys:
        if "garage" in (b.get("kind") or "") or (b.get("addr") or "").lower().find("garage") >= 0:
            _apron(m, b, p, roads, box_, r, fences, polys)
    # soil beds beside a few house walls
    for b, p in houses:
        if r.random() < .55: continue
        _bed(m, b, p, roads, box_, r, polys)
    # clothes lines in the open ground behind / beside three houses
    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)]
    for bid in ("w544887457", "w544887568", "w544887620"):
        if bid not in by_id: continue
        b, p = by_id[bid]
        cx, cy = b["centre"][:2]
        placed = False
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
            placed = True
            break


def place(cell):
    """Benches by the lamp poles on Rila, waste bags by the sheds"""
    box_ = D.cells[cell]["bounds"]
    polys = _polys(cell)
    roads = _roads(cell)
    lamps = [p for p in D.points.get("light_pole", []) if p.get("cell") == cell]
    for i, p in enumerate(sorted(lamps, key=lambda q: q["y"])):
        if i % 2: continue                                    # every second pole gets a bench
        ls, hw = min(((l, w) for l, w in roads), key=lambda t: t[0].distance(Point(p["x"], p["y"])))
        q = ls.interpolate(ls.project(Point(p["x"], p["y"])))
        ux, uy = p["x"] - q.x, p["y"] - q.y                    # from the road centre to the pole
        n = math.hypot(ux, uy) or 1.0
        ux, uy = ux / n, uy / n
        for off in (hw + 2.0, hw + 3.0, hw + 1.4):             # stand back from the carriageway
            x, y = q.x + ux * off, q.y + uy * off
            if not (box_[0] + 1 < x < box_[2] - 1 and box_[1] + 1 < y < box_[3] - 1): continue
            if R.in_lane(x, y, .8): continue
            if any(poly.buffer(.8).covers(Point(x, y)) for _b, poly in polys): continue
            rot = math.degrees(math.atan2(q.y - y, q.x - x))   # seat looks at the street
            yield "furniture/bench", x, y, float(ground(x, y)), rot, .95
            break
    # a couple of bags beside the sheds, as anywhere in a village
    r = rng(cell, "bags")
    sheds = [(b, p) for b, p in polys if "shed" in (b.get("kind") or "")]
    for b, p in sheds[:6]:
        if r.random() < .6: continue
        cx, cy = b["centre"][:2]
        q = p.representative_point()
        for _ in range(6):
            x, y = q.x + r.uniform(-4, 4), q.y + r.uniform(-4, 4)
            if not (box_[0] + 1 < x < box_[2] - 1 and box_[1] + 1 < y < box_[3] - 1): continue
            if R.in_lane(x, y, .5) or any(poly.buffer(.6).covers(Point(x, y)) for _bb, poly in polys): continue
            yield "furniture/trashbag", x, y, float(ground(x, y)), r.uniform(0, 360), r.uniform(.85, 1.1)
            break