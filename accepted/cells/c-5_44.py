"""c-5_44, the industrial fringe under the Ocolyeshten put: worn gravel between the
warehouse doors and the service road, transformer cabinets against the walls,
waste bags by the garage row, and a few bare-earth patches where trucks have
turned. The trunk ramps and the ring-road lanes stay clear (R.in_lane)."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng
from ks import roads as R

# ---- sizes (m)
YARD_W = 4.2          # worn gravel between a warehouse door and the service road
YARD_DZ = 0.07        # above the terrain (industrial patches are draped up to .06)
CAB_OFF = 1.6         # cabinet stands this far off the wall
PATCH_R = (2.5, 5.0)  # radius of a bare-earth patch
GRAVEL_TINT = "#d0cec8"
SOIL_TINT = "#a0b8cc"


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


def _yard(m, b, poly, roads, box_, r):
    """worn gravel from the wall facing the nearest service road to its shoulder"""
    cx, cy = b["centre"][:2]
    p0 = Point(cx, cy)
    best = min(((ls.distance(p0), ls, hw) for ls, hw in roads), key=lambda t: t[0], default=None)
    if best is None or best[0] < 3 or best[0] > 34: return
    _d, ls, hw = best
    q = ls.interpolate(ls.project(p0))
    vx, vy = cx - q.x, cy - q.y
    n = math.hypot(vx, vy)
    if n < 1e-6: return
    vx, vy = vx / n, vy / n
    ex, ey = q.x + vx * (hw + .6), q.y + vy * (hw + .6)
    s = _edge_facing(poly, (cx, cy), (q.x, q.y))
    if s is None: return
    sx, sy = s.x + vx * .3, s.y + vy * .3
    if not all(box_[0] - 1 < p[0] < box_[2] + 1 and box_[1] - 1 < p[1] < box_[3] + 1 for p in ((sx, sy), (ex, ey))): return
    if R.in_lane(ex, ey, .2): return
    mid = ((sx + ex) / 2 - vy * r.uniform(-1.0, 1.0), (sy + ey) / 2 + vx * r.uniform(-1.0, 1.0))
    m.ribbon("gravel", [(sx, sy), mid, (ex, ey)], YARD_W + r.uniform(-.6, .8), lambda xs, ys: ground(xs, ys) + YARD_DZ, GRAVEL_TINT)


def _patch(m, x, y, rad, r):
    """irregular bare-earth patch where vehicles have scraped the yard"""
    k = 9
    ring = [(x + rad * r.uniform(.7, 1.15) * math.cos(2 * math.pi * i / k),
             y + rad * r.uniform(.7, 1.15) * math.sin(2 * math.pi * i / k)) for i in range(k)]
    m.polygon("soil", ring, lambda xs, ys: ground(xs, ys) + .075, color=SOIL_TINT)


def build(cell, m, lod):
    r = rng(cell, "detail")
    box_ = D.cells[cell]["bounds"]
    polys, roads = _polys(cell), _roads(cell)
    if lod > 1: return
    for b, p in polys:
        _yard(m, b, p, roads, box_, r)
    # bare earth in the open ground between the sheds
    for _ in range(7):
        x = r.uniform(box_[0] + 8, box_[2] - 8)
        y = r.uniform(box_[1] + 8, box_[3] - 8)
        if not _free(x, y, polys, 2.5): continue
        if min(ls.distance(Point(x, y)) for ls, _hw in roads) < 4: continue
        _patch(m, x, y, r.uniform(*PATCH_R), r)


def place(cell):
    """transformer cabinets against the warehouse walls, waste bags by the garage row"""
    box_ = D.cells[cell]["bounds"]
    polys = _polys(cell)
    roads = _roads(cell)
    r = rng(cell, "cabs")
    by_id = {b["id"]: (b, p) for b, p in polys}
    # cabinets: one per large shed, on the wall side facing the service road
    for b, p in polys:
        if (b.get("area") or 0) < 100: continue
        if r.random() < .35: continue
        cx, cy = b["centre"][:2]
        best = min(((ls.distance(Point(cx, cy)), ls) for ls, _hw in roads), key=lambda t: t[0], default=None)
        if best is None or best[0] > 40: continue
        _d, ls = best
        q = ls.interpolate(ls.project(Point(cx, cy)))
        vx, vy = cx - q.x, cy - q.y
        n = math.hypot(vx, vy) or 1.0
        vx, vy = vx / n, vy / n
        s = _edge_facing(p, (cx, cy), (q.x, q.y))
        if s is None: continue
        x, y = s.x - vx * CAB_OFF, s.y - vy * CAB_OFF          # against the wall, road side
        if not (box_[0] + 1 < x < box_[2] - 1 and box_[1] + 1 < y < box_[3] - 1): continue
        if not _free(x, y, polys, .8): continue
        rot = math.degrees(math.atan2(vy, vx))                 # door faces away from the wall
        yield "furniture/cabinet_s", x, y, float(ground(x, y)), rot, 1.0
    # waste bags along the garage row and the big warehouses
    for bid in ("w166923572", "w26672873", "w26672118"):
        if bid not in by_id: continue
        b, p = by_id[bid]
        q = p.representative_point()
        for _ in range(8):
            x, y = q.x + r.uniform(-8, 8), q.y + r.uniform(-8, 8)
            if not (box_[0] + 1 < x < box_[2] - 1 and box_[1] + 1 < y < box_[3] - 1): continue
            if not _free(x, y, polys, .7): continue
            if min(ls.distance(Point(x, y)) for ls, _hw in roads) < 3: continue
            yield "furniture/trashbag", x, y, float(ground(x, y)), r.uniform(0, 360), r.uniform(.85, 1.15)