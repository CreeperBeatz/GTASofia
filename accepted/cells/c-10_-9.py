"""c-10_-9 (Boyana West, Стар Беловодски път / Акация, gated villa rows): private concrete and gravel
driveways from the street edge to each villa, hedge shrubs along them, a car or two
parked in the yard beside the drive. Nothing else: the shared ground, vehicle and
furniture modules own the roads, the mapped trees and the bus stops."""
import math, functools
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, surfaces, rng, cell_box
from ks import roads as R

DRIVE_P = 0.65                      # share of the houses that get a driveway
DRIVE_W = (3.0, 3.6)              # driveway width, m
DRIVE_DZ = .075                   # above the yard patches (max .06), under the 0.2 m check
DRIVE_MAX = 32.0                  # longest drive, m
SHRUB_P = 0.6                      # share of the spots beside a drive that get a shrub
SHRUB_STEP = 2.6
CAR_P = 0.5                        # share of the drives with a car parked beside them
MATS = [("paving_slab", "#b7b5af"), ("gravel", "#bfbdb6"), ("asphalt_old", "#c7c6c4")]   # worn, not fresh
CARS = ["punto", "hatch", "logan", "saloon", "wagon", "tucson", "compact", "hatch5", "merc", "vaz"]

@functools.lru_cache(None)
def _ctx(cell):
    bx = cell_box(cell)
    sf = surfaces(cell)
    soft = shapely.union_all([sf[k] for k in ("grass", "yard", "bare") if sf.get(k) is not None])
    blds = [(b, b.poly()) for b in D.buildings if bx.buffer(40).intersects(b.poly())]
    hard = shapely.union_all([p for _, p in blds])
    mapped = [R.line(r) for r in R.drivable() if r["tags"].get("service") in ("driveway", "alley")]
    stops = [Point(p["x"], p["y"]) for p in D.points.get("bus_stop", []) if p.get("cell") == cell]
    roads = [(r, R.line(r)) for r in R.drivable() if not r["bridge"] and not r.get("tunnel")]
    return bx, soft, blds, hard, mapped, stops, roads

def _norm(line, t):
    """unit vector along the line and its left normal at arclength t"""
    L = line.length
    p = line.interpolate(min(max(t, 0), L)); q = line.interpolate(min(max(t - .5, 0), L)); s = line.interpolate(min(max(t + .5, 0), L))
    dx, dy = s.x - q.x, s.y - q.y; n = math.hypot(dx, dy) or 1
    return (dx / n, dy / n), (-dy / n, dx / n), p

def _drives(cell):
    """the driveways of one cell: dicts with the draped polygon, material, tint, line, width"""
    bx, soft, blds, hard, mapped, stops, roads = _ctx(cell)
    out, used = [], []
    for b, poly in sorted(blds, key=lambda t: t[0]["id"]):
        if b["cell"] != cell: continue
        if b["kind"] in ("apartments", "industrial") or b["levels"] >= 4: continue
        r = rng(b["id"], "drive")
        if not b.get("addr") and r.random() > DRIVE_P: continue     # houses on an address are the visible ones
        c = poly.centroid
        for rr, ln in roads:
            d = ln.distance(c)
            if d < 2 or d > 34: continue
            p0 = ln.interpolate(ln.project(c))
            ux, uy = c.x - p0.x, c.y - p0.y; L = math.hypot(ux, uy) or 1
            ux, uy = ux / L, uy / L
            s0 = (p0.x + ux * (rr["width"] / 2 + .25), p0.y + uy * (rr["width"] / 2 + .25))
            if not bx.buffer(1.0).contains(Point(s0)): continue
            hit = LineString([s0, (c.x, c.y)]).intersection(poly.exterior)
            if hit.is_empty: continue
            pts = [hit] if hit.geom_type == "Point" else list(hit.geoms)
            e = min(pts, key=lambda q: q.distance(Point(s0)))
            Ld = Point(s0).distance(e)
            if Ld < 4 or Ld > DRIVE_MAX: continue
            mx, my = (s0[0] + e.x) / 2, (s0[1] + e.y) / 2
            if any(ml.distance(Point(mx, my)) < 3.0 for ml in mapped): continue          # a mapped drive is already there
            if any(u.distance(Point(mx, my)) < 2.4 for u in used): continue               # two drives may not merge
            vx, vy = e.x - s0[0], e.y - s0[1]
            mx -= vy / Ld * r.uniform(-1.0, 1.0); my += vx / Ld * r.uniform(-1.0, 1.0)    # a worn curve, never a ruler line
            line = LineString([s0, (mx, my), (e.x, e.y)])
            if any(line.intersection(o).length > .3 for r2, o in roads if r2 is not rr): continue   # never cross another street
            w = r.uniform(*DRIVE_W)
            g = line.buffer(w / 2, cap_style=2, join_style=2).intersection(bx.buffer(1.5)).difference(hard)
            if g.area < 6: continue
            mat, tint = MATS[r.randrange(len(MATS))]
            out.append(dict(id=b["id"], line=line, w=w, mat=mat, tint=tint, poly=g))
            used.append(line)
            break
    return out

def build(cell, m, lod):
    if lod > 1: return                                                  # lod1 stays empty on purpose
    for d in _drives(cell):
        m.drape(d["mat"], d["poly"], DRIVE_DZ, 4, d["tint"])

def place(cell):
    bx, soft, blds, hard, mapped, stops, roads = _ctx(cell)
    out, cars = [], []
    for d in _drives(cell):
        line, w, L = d["line"], d["w"], d["line"].length
        rc = rng(d["id"], "car")
        car = None
        if rc.random() < CAR_P:
            t = rc.uniform(3.5, max(3.6, L - 3.0)); side = rc.choice((1, -1))
            (dx, dy), (nx, ny), p = _norm(line, t)
            off = w / 2 + 1.7
            x, y = p.x + nx * side * off, p.y + ny * side * off
            ang = math.degrees(math.atan2(dy, dx)) + (180 if rc.random() < .5 else 0)
            a = math.radians(ang)
            ok = bx.buffer(1).contains(Point(x, y)) and soft.contains(Point(x, y))
            ok = ok and not hard.buffer(-.3).contains(Point(x, y))
            ok = ok and all(not R.in_lane(x + u * 2.2 * math.cos(a), y + u * 2.2 * math.sin(a), .0) for u in (0, 1, -1))
            ok = ok and all(ml.distance(Point(x, y)) > 4 for ml in mapped)
            ok = ok and all(s.distance(Point(x, y)) > 8 for s in stops)
            ok = ok and all(Point(x, y).distance(q) > 6 for q in cars)
            if ok:
                car = (t, side, x, y, ang, "vehicles/" + rc.choice(CARS))
                cars.append(Point(x, y))
        for side in (1, -1):
            t = 2.0
            while t < L - 1.5:
                rr = rng(d["id"], side, round(t, 1))
                if car and car[1] == side and abs(car[0] - t) < 5.0: t += SHRUB_STEP; continue
                if rr.random() < SHRUB_P:
                    (dx, dy), (nx, ny), p = _norm(line, t + rr.uniform(-.8, .8))
                    off = w / 2 + .9 + rr.uniform(-.35, .5)                              # a hedge, not a hedge of soldiers
                    x, y = p.x + nx * side * off, p.y + ny * side * off
                    if bx.buffer(.5).contains(Point(x, y)) and soft.contains(Point(x, y)) \
                       and not hard.buffer(-.2).contains(Point(x, y)) and not R.in_lane(x, y, .1):
                        out.append((rr.choice(("trees/shrub", "trees/shrub_b")), x, y, ground(x, y) + .02, rr.uniform(0, 360), rr.uniform(.7, 1.3)))
                t += SHRUB_STEP
        if car: out.append((car[5], car[2], car[3], ground(car[2], car[3]), car[4], 1.0))
    return out