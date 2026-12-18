"""Cell c05_37 (Krasno Selo, wooded hillside of the Moderno predgradie,
x -800..-600, y 5800..6000): the Sofia-Bankya track climbs the hill past a small
farmstead (sheds, a workshop, the long 2-floor house and the 4-floor modern
building at the top of the lane), among orchard-like rows of mapped trees.

What is added here (the shared modules leave these empty):
  - worn dirt paths from the farm doors and sheds down to the track
  - gravel aprons in front of the shed and workshop doors
  - a low wooden rail fence round the farm yard, from the mapped lift gate
  - clothes lines beside the two houses
  - a bench by the mapped drinking fountain at the top of the lane
  - a few parked cars by the workshop and the gate
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

DZ_PATH = 0.09
DZ_GRAVEL = 0.10
SOIL = "#c9beaa"
WOOD = ("#98826a", "#8b765e", "#a18d73")
CLOTH = ["#b7bdbf", "#a8b0a0", "#c4b8a8", "#8f9aa5", "#b9a8a0"]


# ------------------------------------------------------------------ shared helpers
def _ctx(cell):
    sf = surfaces(cell)
    pick = lambda names: unary_union([sf[n] for n in names if n in sf and not sf[n].is_empty]) \
        if any(n in sf and not sf[n].is_empty for n in names) else shapely.GeometryCollection()
    near = sbox(*D.cells[cell]["bounds"]).buffer(30)
    lane = unary_union([R.line(r).buffer(r["width"] / 2 + .25, cap_style=2)
                        for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                        and R.line(r).intersects(near)] or [Point(1e7, 1e7)])
    hs = unary_union([b.poly() for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    return dict(sf=sf, free=pick(("grass", "yard", "bare", "wood")), hs=hs, lane=lane,
                paved=pick(("pavement", "path_paved", "path_unpaved", "parking", "cycleway")),
                cb=sbox(*D.cells[cell]["bounds"]),
                trees=[(p["x"], p["y"]) for p in D.points.get("tree", ()) if p.get("cell") == cell])


def worn(m, ctx, pts, width=1.1, dz=DZ_PATH, color=SOIL, lod=0):
    ls = LineString(pts).buffer(width / 2, cap_style=1, join_style=2)
    piece = ls.intersection(ctx["free"]).difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    if piece.is_empty or piece.area < 2.5:
        return None
    m.drape("soil", piece, dz, 2.0 if not lod else 5.0, color)
    return ls


def pad(m, ctx, x, y, r, mat="gravel", dz=DZ_GRAVEL, color=None):
    piece = Point(x, y).buffer(r, 12).intersection(ctx["free"]).difference(ctx["hs"]).difference(ctx["lane"])
    if piece.is_empty or piece.area < 2:
        return
    m.drape(mat, piece, dz, 2.0, color)


def _front(b):
    best = None
    for e in b.get("edges") or []:
        if not e.get("road"):
            continue
        d = e.get("road_dist", 99)
        if best is None or d < best[0]:
            best = (d, e)
    if best is None:
        return None
    e = best[1]; i = e["i"]
    Rg = b.ring
    p = np.asarray(Rg[i], float); q = np.asarray(Rg[(i + 1) % len(Rg)], float)
    return (p + q) / 2, np.asarray(e["normal"], float)


def _rail_fence(m, a, b, r, h=1.15):
    """Farm fence: wooden posts every 2.4 m, two rails. Posts in a traffic lane are skipped."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    L = float(np.hypot(*(b - a)))
    if L < 0.8:
        return
    u = (b - a) / L
    ang = math.degrees(math.atan2(u[1], u[0]))
    n = max(2, int(round(L / 2.4)))
    top = []
    for k in range(n + 1):
        p = a + u * (L * k / n)
        if R.in_lane(p[0], p[1], 0.3):
            top.append(None)
            continue
        z = float(ground(p[0], p[1]))
        m.box("wood", (p[0], p[1], z + h / 2 - 0.05), (0.09, 0.09, h + 0.1), ang, r.choice(WOOD), bottom=False)
        top.append((p[0], p[1], z))
    for hh in (0.5, 0.95):
        run = []
        for p in top + [None]:
            if p is None:
                if len(run) > 1:
                    m.tube("wood", run, 0.03, 4, "#8a765c")
                run = []
            else:
                run.append((p[0], p[1], p[2] + hh))
        if len(run) > 1:
            m.tube("wood", run, 0.03, 4, "#8a765c")


def _clothesline(m, a, b, r, n_cloth=2):
    a = np.asarray(a, float); b = np.asarray(b, float)
    za, zb = float(ground(*a)), float(ground(*b))
    for p, z in ((a, za), (b, zb)):
        m.box("wood", (p[0], p[1], z + .95), (.08, .08, 1.9), 0, "#7d6a52")
    mid = (a + b) / 2
    m.tube("rail", [[a[0], a[1], za + 1.82], [mid[0], mid[1], (za + zb) / 2 + 1.72], [b[0], b[1], zb + 1.82]], .012, 4, "#9a9a94")
    for k in range(n_cloth):
        t = .25 + .5 * r.random()
        p = a + (b - a) * t
        z = (za + zb) / 2 + 1.72
        w = .7 + .4 * r.random(); h = .9 + .5 * r.random()
        u = (b - a) / max(1e-6, np.hypot(*(b - a)))
        q0 = p - u * w / 2; q1 = p + u * w / 2
        m.quad("fabric", [q0[0], q0[1], z - .04], [q1[0], q1[1], z - .04],
               [q1[0], q1[1], z - .04 - h], [q0[0], q0[1], z - .04 - h], r.choice(CLOTH))


# ------------------------------------------------------------------ the cell itself
def build(cell, m, lod):
    if lod >= 2:
        return
    ctx = _ctx(cell)
    r = rng(cell, "cell37")
    cb = ctx["cb"]
    blds = [b for b in D.buildings if b.cell == cell]
    roads = [R.line(rd) for rd in D.in_cell("roads", cell) if not (rd.get("tags") or {}).get("bridge")]

    # ---- worn dirt paths: every door to the track / lane it uses
    for b in blds:
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        start = (mx + nx * 0.8, my + ny * 0.8)
        best = min(roads, key=lambda s: s.distance(Point(start)), default=None)
        if best is None:
            continue
        q = best.interpolate(best.project(Point(start)))
        if math.dist(start, (q.x, q.y)) > 45:
            continue
        worn(m, ctx, [start, (q.x, q.y)], lod=lod)
        # gravel apron right at the door of the working buildings
        if b["kind"] in ("shed", "industrial") or b.id == "w1593191553":
            pad(m, ctx, mx + nx * 2.4, my + ny * 2.4, 2.0 + r.random())

    # ---- farm yard fence: wooden rails from the mapped lift gate towards the sheds
    gate = [p for p in D.points.get("lift_gate", []) if p.get("cell") == cell]
    if gate and lod == 0:
        gx, gy = gate[0]["x"], gate[0]["y"]
        sheds = [b for b in blds if b["kind"] in ("shed", "industrial")]
        for b in sheds:
            c = b.poly().centroid
            d = math.dist((gx, gy), (c.x, c.y))
            if d > 45:
                continue
            # fence line from the gate to a corner of the yard facing it
            ring = list(b.poly().exterior.coords)
            corner = min(ring[:-1], key=lambda p: math.dist((gx, gy), p))
            cx, cy = float(corner[0]), float(corner[1])
            # stop the fence short of the building
            dx, dy = cx - gx, cy - gy
            L = math.hypot(dx, dy) or 1
            ex, ey = cx - dx / L * 2.5, cy - dy / L * 2.5
            _rail_fence(m, (gx, gy), (ex, ey), rng(b.id, "ffence"))

    if lod:
        return

    # ---- clothes lines beside the two houses
    for b in blds:
        if b.id not in ("w1593191553", "w1593191554"):
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        cx, cy = b.poly().centroid.coords[0]
        a = np.array([cx, cy]) + np.array([ny, -nx]) * (5.0 + 2.0 * r.random())
        bb = a + np.array([nx, ny]) * (6.0 + 2.0 * r.random())
        if (ctx["hs"].buffer(.4).covers(Point(*a)) or ctx["hs"].buffer(.4).covers(Point(*bb))
                or R.in_lane(*a, .3) or R.in_lane(*bb, .3) or not cb.buffer(-3).covers(Point(*a))
                or not cb.buffer(-3).covers(Point(*bb))):
            continue
        _clothesline(m, a, bb, rng(b.id, "cloth"), 2)


def place(cell):
    """A bench by the drinking fountain; a few cars by the workshop and the gate."""
    cb = sbox(*D.cells[cell]["bounds"])
    hs = [b.poly() for b in D.buildings if b.cell == cell]
    sf = surfaces(cell)
    free = unary_union([sf[n] for n in ("grass", "yard", "bare")
                        if n in sf and not sf[n].is_empty])
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", ()) if p.get("cell") == cell]
    r = rng(cell, "props37")
    out = []

    def ok(x, y):
        return (cb.buffer(-2.5).covers(Point(x, y)) and not R.in_lane(x, y, .6)
                and not any(p.covers(Point(x, y)) for p in hs) and free.covers(Point(x, y))
                and not any(math.dist((x, y), t) < 1.6 for t in trees))

    # bench below the drinking fountain at the top of the lane
    for p in D.points.get("drinking_water", []):
        if p.get("cell") != cell:
            continue
        for ang in range(8):
            a = math.radians(ang * 45 + 20)
            x, y = p["x"] + 2.6 * math.cos(a), p["y"] + 2.6 * math.sin(a)
            if ok(x, y):
                out.append(("furniture/bench", round(x, 2), round(y, 2),
                            round(float(ground(x, y)) + 0.06, 2), round((ang * 45 + 20 + 180) % 360, 1), 1.0))
                break
    # cars: by the workshop, the long house and the gate
    spots = [("w1593191552", 5.0), ("w1593191553", 6.0), ("w1593191554", 6.0)]
    for bid, dep in spots:
        b = D.by_id.get(bid)
        if not b:
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        x, y = mx + nx * dep + ny * (r.random() - 0.5) * 3, my + ny * dep - nx * (r.random() - 0.5) * 3
        if ok(x, y):
            out.append((r.choice(("vehicles/punto", "vehicles/hatch", "vehicles/wagon", "vehicles/ducato")),
                        round(x, 2), round(y, 2), round(float(ground(x, y)), 2),
                        round(math.degrees(math.atan2(-nx, ny)), 1), 1.0))
    for o in out:
        yield o