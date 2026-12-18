"""c-4_00 cell details.

The Пътинвест engineering yard (landuse=industrial w498055601) has no mapped
fence and no barrier lines anywhere in this cell, so the compound gets a
corrugated-sheet fence clipped to the cell box, with gaps wherever a service
road crosses it.  Inside: worn truck tracks along the yard road, a pipe stack,
a gravel cone, crates and a site container.  The village rows and the
boulevard keep their auto-placed street furniture and the garden fences that
gen/ground/barriers.py already draws - nothing here repeats them.  A few iron
benches go up on the shop frontage (restaurant, bakery, hairdresser).
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as RO

# ---------------------------------------------------------------- palette
SHEETS = ("#96999c", "#8b8f93", "#9fa3a5")      # galvanised corrugated, muted
POST = "#565b5f"
TRACK = "#a09789"                               # worn shoulders, warm grey (gravel tex)
SOIL = "#a59b8c"
GRAVEL = "#a29d92"
WOODS = ("#8d7a5f", "#7c6a52", "#98826a")

FENCE_H = 2.2                                   # yard fence, m
STEP = 2.5                                      # terrain-following step, m
GAP = 0.6                                       # fence stops this far from a lane edge


def _resample(pts, step):
    P = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.ceil(math.dist(a, b) / step)))
        for k in range(1, n + 1):
            t = k / n
            P.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return P


def _ctx(cell):
    """Cell box, traffic lanes and building footprints exactly as the checker sees them."""
    bx = sbox(*D.cells[cell]["bounds"])
    near = bx.buffer(30)
    lanes = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
             if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    lane = shapely.union_all(lanes) if lanes else Point(1e7, 1e7)
    # same rule as the checker: every building within 30 m of the cell box, not only in-cell ones
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    wl = [LineString(l["ring"] if "ring" in l else l["pts"]) for l in D.in_cell("lines", cell)
          if "barrier" in (l.get("kind") or "") and ("ring" in l or "pts" in l)]
    walls = shapely.union_all(wl) if wl else None
    return dict(box=bx, lane=lane, hs=hs, walls=walls)


def _sheet_fence(m, run, h):
    """Corrugated-sheet fence: double-sided panels on posts, following the terrain.
    The run points are already spaced at STEP by _fence_area and every one of
    them passed the lane/building test - never resample here, new points would
    be untested."""
    P = run
    Z = ground([p[0] for p in P], [p[1] for p in P])
    r = rng(run[0], run[-1], "sheet")
    for i in range(len(P) - 1):
        x0, y0, z0 = P[i][0], P[i][1], Z[i]
        x1, y1, z1 = P[i + 1][0], P[i + 1][1], Z[i + 1]
        col = SHEETS[r.randrange(len(SHEETS))]
        # panels start below ground so terrain steps never open a gap under them
        a, b, c, d = (x0, y0, z0 - .12), (x1, y1, z1 - .12), (x1, y1, z1 + h), (x0, y0, z0 + h)
        m.quad("metal", a, b, c, d, col)
        m.quad("metal", d, c, b, a, col)
    # posts are drawn once per compound by _fence_area (deduplicated at corners)


def _fence_area(m, area_id, ctx, h, lod):
    """Fence the mapped edges of one landuse area: clipped to the cell, gaps at
    roads, buildings and already-mapped walls."""
    poly = shapely.Polygon(D.areas[area_id]["ring"] if isinstance(D.areas, dict) else
                            next(a for a in D.areas if a["id"] == area_id)["ring"])
    box, lane, hs, walls = ctx["box"], ctx["lane"].buffer(GAP), ctx["hs"].buffer(.5), ctx["walls"]
    ring = list(poly.exterior.coords)
    posts = {}
    for a, b in zip(ring[:-1], ring[1:]):
        g = LineString([a, b]).intersection(box)
        for q in shapely.get_parts(g):
            if q.geom_type != "LineString" or q.length < 2.5:
                continue
            P = _resample(list(q.coords), STEP)
            runs, cur = [], []
            for p, s in zip(P[:-1], P[1:]):
                mid = Point((p[0] + s[0]) / 2, (p[1] + s[1]) / 2)
                if any(g.contains(t) for g in (lane, hs) for t in (Point(p), mid, Point(s))) or \
                   (walls is not None and walls.buffer(1.0).contains(mid)):
                    if len(cur) > 1:
                        runs.append(cur)
                    cur = []
                else:
                    if not cur:
                        cur.append(p)
                    cur.append(s)
            if len(cur) > 1:
                runs.append(cur)
            for run in runs:
                _sheet_fence(m, run, h)
                for p in run:
                    posts[(round(p[0], 1), round(p[1], 1))] = p
    if lod == 0:
        for (x, y) in posts.values():
            z = ground(x, y)
            m.box("metal_dark", (x, y, z + (h + .3) / 2 - .12), (.09, .09, h + .3), bottom=False, color=POST)


def _track(m, pts, w=3.0):
    """Worn compacted shoulders where trucks manoeuvre (flat, terrain-following)."""
    m.ribbon("gravel", pts, w, lambda xs, ys: ground(xs, ys) + .09, TRACK)


def _patch(m, x, y, r):
    m.drape("gravel", Point(x, y).buffer(r, resolution=10), dz=.09, step=2.0, color=SOIL)


def _pile(m, x, y, r, h, col, lod):
    z = ground(x, y) - .06
    m.revolve("gravel", [(r, 0), (r * .5, h * .62), (.03, h)], (x, y, z), 10 if lod == 0 else 6, col, smooth=False)


def _pipes(m, x, y, rot, n=5):
    """A low stack of steel pipes lying on the ground."""
    z = ground(x, y) + .05
    a = math.radians(rot)
    dx, dy = math.cos(a), math.sin(a)
    r, L = .16, 4.2
    for lev, cnt in ((0, n), (1, n - 1)):
        for k in range(cnt):
            t = (k - (cnt - 1) / 2) * .34
            px, py = x - dy * t, y + dx * t
            pz = z + r + lev * .29
            m.tube("metal_dark", [(px - dx * L / 2, py - dy * L / 2, pz), (px + dx * L / 2, py + dy * L / 2, pz)],
                   r, 6, "#7a6c58" if k == 2 else "#70767a")


def _crates(m, x, y, rot, n=3):
    z = ground(x, y)
    r = rng(x, y, "crates")
    for _ in range(n):
        ox, oy = r.uniform(-1.4, 1.4), r.uniform(-1.4, 1.4)
        s = r.uniform(.75, 1.15)
        m.box("wood", (x + ox, y + oy, z + s * .45), (s * 1.25, s, s * .9), rot + r.uniform(-24, 24),
              WOODS[r.randrange(len(WOODS))], bottom=False)


def build(cell, m, lod):
    ctx = _ctx(cell)
    # -- the Пътинвест engineering compound: no fence exists anywhere near it
    _fence_area(m, "w498055601", ctx, FENCE_H, lod)
    # -- worn dirt along the yard road w1257544388 (one thin shoulder on its
    #    north-west side, dirt only at the two yard entrances - anything wider
    #    reads as a second dirt road in renders)
    _track(m, [(-2539, -1559), (-2510, -1544), (-2482, -1529), (-2457, -1515)], 2.0)
    _patch(m, -2540, -1565, 2.8)
    _patch(m, -2452, -1521, 3.0)
    # -- material storage in the yard (positions verified against the checker lane)
    _pipes(m, -2538.1, -1554.7, 26, 5)
    _pile(m, -2508.2, -1539.8, 3.2, 1.5, GRAVEL, lod)
    _crates(m, -2513.7, -1570.3, 26, 3)


def place(cell):
    """Benches on the shop frontage, a container and two cars in the yard."""
    sf = surfaces(cell)

    def z(x, y):
        for k, d in (("pavement", .13), ("path_paved", .13), ("grass", .06), ("wood", .06), ("yard", .05), ("industrial", .05)):
            g = sf.get(k)
            if g is not None and shapely.covers(g, Point(x, y)):
                return float(ground(x, y)) + d
        return float(ground(x, y)) + .05

    # iron benches: restaurant, bakery, and the hairdresser by the tram crossing
    yield "furniture/bench_iron", -2491.7, -1411.2, z(-2491.7, -1411.2), 24, 1.0
    yield "furniture/bench_iron", -2478.4, -1403.2, z(-2478.4, -1403.2), -12, .96
    yield "furniture/bench_iron", -2405.0, -1430.0, z(-2405.0, -1430.0), 118, 1.0
    # site container and parked cars in the Пътинвест yard
    yield "furniture/container", -2502.3, -1565.4, z(-2502.3, -1565.4), 26, 1.0
    yield "vehicles/vaz", -2527.7, -1576.3, z(-2527.7, -1576.3), 206, 1.0
    yield "vehicles/logan", -2521.7, -1547.8, z(-2521.7, -1547.8), 26, 1.0