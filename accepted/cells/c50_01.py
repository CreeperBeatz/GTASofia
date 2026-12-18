"""Cell c50_01 (Druzhba 1, centre): the big grass courts between бл.110-120,
the two mapped playgrounds (points only - no equipment anywhere else builds
them), the low shop row on 5042-ра / Христофор Колумб and the substation.
Here: sand beds with a full play set at the two playgrounds, worn ribbons
from the courts to the stairwell doors, benches under the trees, bins by the
stairwells."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

SAND_Z = 0.06
PLAYS = ((8251.0, -1280.0, 8.0), (8320.0, -1348.0, 7.0))
SAND_TINTS = ("#e4e7e6", "#dae0df", "#d1d8d7")
WORN = ("#cfd6d4", "#c6cdcb")
PAVE_Z = 0.10
PATH_W = 1.8
PATCH_DARK = ("#b2aea4", "#a8a49a")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


def _b(i):
    return D.by_id[i]


def _edge(b, i):
    ring = b["ring"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    return p, (dx / L, dy / L), (dy / L, -dx / L), L


def _obstacles(cell):
    x0, y0, x1, y1 = cell_box(cell).bounds
    obs = []
    for b in D.buildings:
        cx, cy = b["centre"]
        if x0 - 80 <= cx <= x1 + 80 and y0 - 80 <= cy <= y1 + 80:
            obs.append(Polygon(b["ring"]).buffer(0.4))
    for rd in D.in_cell("roads", cell):
        if rd["kind"] == "footway":
            continue
        w = rd.get("width") or 3.0
        obs.append(LineString([(p[0], p[1]) for p in rd["pts"]]).buffer(w / 2 + 0.7))
    return shapely.union_all(obs)


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols, obs=None, cb=None):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    if cb is not None:
        g = g.intersection(cb)
    if obs is not None:
        g = g.difference(obs)
    for gg in getattr(g, "geoms", [g]):
        if gg.is_empty or gg.area < 0.5:
            continue
        m.drape(mat, gg, dz, step, tint)
    if not patches or g.is_empty:
        return
    for _ in range(max(2, int(line.length / 14))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    obs = _obstacles(cell)
    cb = cell_box(cell)
    # sand beds of the two playgrounds
    for (x, y, rad) in PLAYS:
        pad = Point(x, y).buffer(rad, 20)
        m.drape("sand", pad, SAND_Z, step, r.choice(SAND_TINTS))
        if fine:
            for _ in range(3):
                p = Point(x + r.uniform(-0.4, 0.4) * rad, y + r.uniform(-0.4, 0.4) * rad)
                m.drape("sand", p.buffer(r.uniform(2.5, 5.0), 8), SAND_Z + 0.025, 6, r.choice(WORN))
    # worn ribbons from each playground towards the nearest stairwell side
    for (x, y, rad), bid in zip(PLAYS, ("w17372926", "w17372980")):
        b = _b(bid)
        ei = b["entrances"][0]["edge"] if b.get("entrances") else None
        if ei is None:
            continue
        p, u, n, L = _edge(b, ei)
        tx, ty = p[0] + u[0] * L * 0.5 + n[0] * 2.2, p[1] + u[1] * L * 0.5 + n[1] * 2.2
        d = math.hypot(tx - x, ty - y)
        if d < 4:
            continue
        _ribbon(m, [(x + (tx - x) / d * rad * 0.7, y + (ty - y) / d * rad * 0.7), (tx, ty)],
                PATH_W, "paving_slab", "#c4c0b6", PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT, obs, cb)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "props")
    cb = cell_box(cell)
    hs = [Polygon(b["ring"]) for b in D.buildings if b["cell"] == cell]
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == cell]

    def ok(x, y, margin=1.5):
        if not cb.buffer(-margin).covers(Point(x, y)):
            return False
        if R.in_lane(x, y, 0.4):
            return False
        if any(p.covers(Point(x, y)) for p in hs):
            return False
        return True

    # playground sets on the sand
    for (x, y, rad) in PLAYS:
        items = [("furniture/swing", -0.35, 0.30, 25), ("furniture/slide", 0.38, -0.18, 200),
                 ("furniture/climbing_frame", 0.15, 0.38, 90), ("furniture/seesaw", -0.20, -0.35, 10)]
        for (nm, fx, fy, rot) in items:
            xx, yy = x + fx * rad, y + fy * rad
            if not ok(xx, yy, 1.0):
                continue
            yield nm, round(xx, 2), round(yy, 2), round(ground(xx, yy) + SAND_Z, 2), round(rot + r.uniform(-8, 8), 1), 1.0
        # a bench and a bin at the edge of the bed, facing the middle
        for (ang, nm) in ((200, "furniture/bench"), (320, "furniture/bin_steel")):
            xx = x + math.cos(math.radians(ang)) * (rad + 1.3)
            yy = y + math.sin(math.radians(ang)) * (rad + 1.3)
            if not ok(xx, yy, 1.0):
                continue
            rot = math.degrees(math.atan2(y - yy, x - xx))
            yield nm, round(xx, 2), round(yy, 2), round(ground(xx, yy) + 0.02, 2), round(rot, 1), 1.0

    # bins by the stairwell doors of the big slabs
    for bid in ("w17373021", "w17372980", "w17372662", "w17372714"):
        b = _b(bid)
        if not b.get("entrances"):
            continue
        ei = b["entrances"][0]["edge"]
        p, u, n, L = _edge(b, ei)
        for t in (0.35, 0.7):
            x = p[0] + u[0] * L * t + n[0] * 1.6
            y = p[1] + u[1] * L * t + n[1] * 1.6
            if ok(x, y, 1.0):
                yield "furniture/bin_steel", round(x, 2), round(y, 2), round(ground(x, y), 2), round(r.uniform(0, 360), 1), 1.0

    # benches under the court trees
    made = 0
    for p in trees:
        if made >= 8 or r.random() > 0.08:
            continue
        x, y = p["x"], p["y"]
        for ang in (0, 90, 180, 270, 45, 135, 225, 315):
            xx = x + math.cos(math.radians(ang)) * 1.9
            yy = y + math.sin(math.radians(ang)) * 1.9
            if not ok(xx, yy):
                continue
            rot = math.degrees(math.atan2(y - yy, x - xx))
            yield ("furniture/bench_iron" if r.random() < 0.5 else "furniture/bench"), \
                round(xx, 2), round(yy, 2), round(ground(xx, yy) + 0.02, 2), round(rot + r.uniform(-6, 6), 1), \
                0.95 + 0.1 * r.random()
            made += 1
            break