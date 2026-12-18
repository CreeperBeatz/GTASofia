"""Cell c51_00 (Druzhba 1, east edge): the row of four 6-floor panel slabs
(bl.3-6, 1968-85) with their service roads, the 11-floor tower bl.181 and the
two small commercial sheds.  The stairwell doors open straight onto the
pavement; the courtyards are the lawn bands behind the slabs.  What the
generic modules leave empty: the worn paved ribbon along each courtyard wall,
benches and bins in that band, benches under the court trees and two clothes
lines strung on the grass."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PAVE_Z = 0.10          # worn ribbon above the 0.06 grass, below the 0.13 pavement
PATH_W = 2.0
COURT_D = 13.5         # courtyard ribbon, metres behind the entrance wall
SLABS = ("w15241603", "w15241886", "w15241887", "w15241888")
FABRIC = ("#e8e5dc", "#cdd7dc", "#b56f60", "#d9cbaa", "#a9bcb0", "#c2ccd4", "#e0d8c8", "#8fa3b0")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


def _b(i):
    return D.by_id[i]


def _edge(b, i):
    ring = b["ring"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    u = (dx / L, dy / L)
    n = (dy / L, -dx / L)          # outward normal of a counter-clockwise ring
    return p, u, n, L


def _entrance_edge(b):
    es = [e["edge"] for e in b.get("entrances") or []]
    if not es:
        return None
    return max(set(es), key=es.count)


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


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols, obs, cb):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1).intersection(cb).difference(obs)
    if g.is_empty or g.area < 25.0:      # nothing usable left after roads/parking
        return
    for gg in getattr(g, "geoms", [g]):
        if gg.is_empty or gg.area < 0.5:
            continue
        m.drape(mat, gg, dz, step, tint)
    if not patches:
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


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    # two pieces of laundry, at least one panel apart so they never overlap
    ts = sorted(r.sample(range(1, n - 1), 2)) if n > 4 else [1, n - 2]
    for ti in ts:
        t0 = ti / n
        wid = r.uniform(0.40, 0.95)                      # t-shirt vs sheet
        t1 = min(1.0, t0 + wid / L)
        drop = r.uniform(0.70, 1.10)
        sway = r.uniform(-0.16, 0.16)
        col = r.choice(FABRIC)
        k = 3                                            # columns across the piece
        tops, bots = [], []
        for ci in range(k + 1):
            f = ci / k
            tt = t0 + (t1 - t0) * f
            ii = min(n - 1, max(0, int(tt * n)))
            a, b = pts[ii], pts[ii + 1]
            g = tt * n - ii
            top = tuple(a[q] + (b[q] - a[q]) * g for q in range(3))
            edge = 0.55 + 0.45 * math.sin(math.pi * f)   # ends hang straighter
            dz = drop * edge * r.uniform(0.88, 1.0)
            sw = sway * edge + r.uniform(-0.06, 0.06)
            bots.append((top[0] + nx * sw, top[1] + ny * sw, top[2] - dz))
            tops.append(top)
        for off in (0.014, -0.014):                      # both sides visible
            ox, oy = nx * off, ny * off
            for ci in range(k):
                a = (tops[ci][0] + ox, tops[ci][1] + oy, tops[ci][2])
                b = (tops[ci + 1][0] + ox, tops[ci + 1][1] + oy, tops[ci + 1][2])
                c = (bots[ci + 1][0] + ox, bots[ci + 1][1] + oy, bots[ci + 1][2])
                d = (bots[ci][0] + ox, bots[ci][1] + oy, bots[ci][2])
                m.tri("fabric", [a, b, c], color=col)
                m.tri("fabric", [a, c, d], color=col)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    cb = cell_box(cell)
    obs = _obstacles(cell)
    grass = (surfaces(cell) or {}).get("grass")
    for bid in SLABS:
        b = _b(bid)
        ei = _entrance_edge(b)
        if ei is None:
            continue
        p, u, n, L = _edge(b, ei)
        # the worn ribbon runs along the courtyard wall, on the grass
        ax, ay = p[0] - n[0] * COURT_D + u[0] * 3.0, p[1] - n[1] * COURT_D + u[1] * 3.0
        bx, by = p[0] - n[0] * COURT_D + u[0] * (L - 3.0), p[1] - n[1] * COURT_D + u[1] * (L - 3.0)
        _ribbon(m, [(ax, ay), (bx, by)], PATH_W, "paving_slab", "#c6c2b8", PAVE_Z, step,
                r, fine, PATCH_DARK + PATCH_LIGHT, obs, cb)
    # two clothes lines on the grass band, behind the two south slabs
    for bid in ("w15241603", "w15241886"):
        b = _b(bid)
        ei = _entrance_edge(b)
        p, u, n, L = _edge(b, ei)
        cx, cy = p[0] + u[0] * L * 0.5 - n[0] * 21.0, p[1] + u[1] * L * 0.5 - n[1] * 21.0
        if grass is not None and not grass.covers(Point(cx, cy)):
            continue
        if R.in_lane(cx, cy, 1.2):
            continue
        p0 = (cx - u[0] * 3.0, cy - u[1] * 3.0)
        p1 = (cx + u[0] * 3.0, cy + u[1] * 3.0)
        _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "props")
    cb = cell_box(cell)
    hs = [Polygon(b["ring"]) for b in D.buildings if b["cell"] == cell]
    grass = (surfaces(cell) or {}).get("grass")
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == cell]

    def ok(x, y, margin=1.5, on_grass=False):
        if not cb.buffer(-margin).covers(Point(x, y)):
            return False
        if R.in_lane(x, y, 0.4):
            return False
        if any(p.covers(Point(x, y)) for p in hs):
            return False
        if on_grass and grass is not None and not grass.covers(Point(x, y)):
            return False
        return True

    # benches and a bin along each courtyard ribbon
    for bid in SLABS:
        b = _b(bid)
        ei = _entrance_edge(b)
        if ei is None:
            continue
        p, u, n, L = _edge(b, ei)
        rot = math.degrees(math.atan2(-n[1], -n[0]))       # sit facing the courtyard
        for t in (0.28, 0.66):
            x = p[0] - n[0] * (COURT_D + 1.3) + u[0] * L * t
            y = p[1] - n[1] * (COURT_D + 1.3) + u[1] * L * t
            if ok(x, y, on_grass=True):
                yield ("furniture/bench_iron" if r.random() < 0.5 else "furniture/bench"), \
                    round(x, 2), round(y, 2), round(ground(x, y) + 0.02, 2), round(rot + r.uniform(-6, 6), 1), 1.0
        x = p[0] - n[0] * (COURT_D - 1.0) + u[0] * L * 0.47
        y = p[1] - n[1] * (COURT_D - 1.0) + u[1] * L * 0.47
        if ok(x, y, on_grass=True):
            yield "furniture/bin_steel", round(x, 2), round(y, 2), round(ground(x, y), 2), round(r.uniform(0, 360), 1), 1.0

    # benches under the court trees, facing the tree
    made = 0
    for p in trees:
        if made >= 6 or r.random() > 0.10:
            continue
        x, y = p["x"], p["y"]
        for ang in (0, 90, 180, 270, 45, 135, 225, 315):
            xx = x + math.cos(math.radians(ang)) * 1.9
            yy = y + math.sin(math.radians(ang)) * 1.9
            if not ok(xx, yy, on_grass=True):
                continue
            rot = math.degrees(math.atan2(y - yy, x - xx))
            yield ("furniture/bench_iron" if r.random() < 0.5 else "furniture/bench"), \
                round(xx, 2), round(yy, 2), round(ground(xx, yy) + 0.02, 2), round(rot + r.uniform(-6, 6), 1), \
                0.95 + 0.1 * r.random()
            made += 1
            break