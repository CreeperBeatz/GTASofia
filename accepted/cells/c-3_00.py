"""c-3_00 cell details.

Three un-fenced work sites get their mapped compound fences (clipped to the
cell box, gaps where roads or buildings meet the line): the Мар Маг строй
building-materials yard (w498009904, with a silo, pipe stack, brick pallets
and worn truck tracks), the construction site (w1545162009, sheet fence,
gravel and soil cones) and the small industrial plot (w498055598, with a
container and a wood stack).  The EKO canopy, the kiosk row and the village
houses keep what the shared modules already draw; the playground next to the
kiosks is auto-placed by gen/props/furniture.py and is not repeated here.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as RO

# ---------------------------------------------------------------- palette
SHEETS = ("#97948c", "#8d8a82", "#a19e95")      # warm grey sheet, muted
POST = "#565b5f"
TRACK = "#a09789"
SOIL = "#a59b8c"
GRAVEL = "#a29d92"
BRICK = "#a5705c"
WOODS = ("#8d7a5f", "#7c6a52", "#98826a")

FENCE_H = 2.4                                   # materials yard, m
FENCE_H_SITE = 1.9                              # construction site, m
FENCE_H_IND = 2.0                               # small industrial plot, m
STEP = 2.5
GAP = 0.6


def _resample(pts, step):
    P = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.ceil(math.dist(a, b) / step)))
        for k in range(1, n + 1):
            t = k / n
            P.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return P


def _ctx(cell):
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
    # posts drawn once per compound by _fence_area


def _fence_area(m, area_id, ctx, h, lod):
    poly = shapely.Polygon(next(a for a in D.areas if a["id"] == area_id)["ring"])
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
    m.ribbon("gravel", pts, w, lambda xs, ys: ground(xs, ys) + .09, TRACK)


def _patch(m, x, y, r):
    m.drape("gravel", Point(x, y).buffer(r, resolution=10), dz=.09, step=2.0, color=SOIL)


def _pile(m, x, y, r, h, col, lod):
    z = ground(x, y) - .06
    m.revolve("gravel", [(r, 0), (r * .5, h * .62), (.03, h)], (x, y, z), 10 if lod == 0 else 6, col, smooth=False)


def _silo(m, x, y, lod):
    """Sheet-steel silo for sand or cement."""
    z = ground(x, y) - .05
    m.revolve("metal", [(1.75, 0), (1.75, 5.6), (1.15, 6.7), (.18, 7.15)], (x, y, z),
              14 if lod == 0 else 8, "#8b9194", smooth=(lod == 0))


def _pipes(m, x, y, rot, n=5):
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


def _bricks(m, x, y, rot, lod):
    """Pallet stacks of brick, one or two high."""
    z = ground(x, y) + .04
    a = math.radians(rot)
    dx, dy = math.cos(a), math.sin(a)
    r = rng(x, y, "bricks")
    for k in range(3):
        t = (k - 1) * .8
        px, py = x - dy * t, y + dx * t
        h = .55 if k != 1 else .8
        m.box("brick", (px, py, z + h / 2), (1.1, .7, h), rot, BRICK if r.random() < .7 else "#8d5f4d", bottom=False)


def _woodstack(m, x, y, rot):
    z = ground(x, y) + .04
    r = rng(x, y, "wood")
    for k in range(4):
        t = (k - 1.5) * .3
        px, py = x - math.sin(math.radians(rot)) * t, y + math.cos(math.radians(rot)) * t
        m.tube("wood", [(px - math.cos(math.radians(rot)) * 1.1, py - math.sin(math.radians(rot)) * 1.1, z + .16),
                        (px + math.cos(math.radians(rot)) * 1.1, py + math.sin(math.radians(rot)) * 1.1, z + .16)],
               .15, 6, WOODS[k % 3] if r.random() < .8 else "#6e5d48")


def build(cell, m, lod):
    ctx = _ctx(cell)
    # -- Мар Маг строй building-materials yard (positions verified against the checker lane;
    #    the service roads w1232660050/51 run inside the yard, so storage keeps clear of them)
    _fence_area(m, "w498009904", ctx, FENCE_H, lod)
    _silo(m, -2283.5, -1415.1, lod)
    _bricks(m, -2290.9, -1418.5, 40, lod)
    _pipes(m, -2267.0, -1432.6, 130, 5)
    _pile(m, -2278.5, -1420.1, 2.8, 1.3, GRAVEL, lod)
    _track(m, [(-2284, -1417), (-2274, -1422), (-2264, -1429), (-2256, -1437)], 2.2)
    _patch(m, -2255, -1438, 2.2)
    # -- construction site
    _fence_area(m, "w1545162009", ctx, FENCE_H_SITE, lod)
    _pile(m, -2361.3, -1511.6, 2.6, 1.2, GRAVEL, lod)
    _pile(m, -2358.7, -1520.0, 2.2, 1.0, SOIL, lod)
    _patch(m, -2354, -1512, 6.0)
    # -- small industrial plot
    _fence_area(m, "w498055598", ctx, FENCE_H_IND, lod)
    _woodstack(m, -2379.9, -1485.2, 12)


def place(cell):
    sf = surfaces(cell)

    def z(x, y):
        for k, d in (("pavement", .13), ("path_paved", .13), ("grass", .06), ("wood", .06), ("yard", .05), ("industrial", .05), ("bare", .04)):
            g = sf.get(k)
            if g is not None and shapely.covers(g, Point(x, y)):
                return float(ground(x, y)) + d
        return float(ground(x, y)) + .05

    # picnic table in the wood by the western road
    yield "furniture/picnic_table", -2360.0, -1416.0, z(-2360.0, -1416.0), 35, 1.0
    # site container and delivery truck on the industrial plot
    yield "furniture/container", -2375.1, -1470.4, z(-2375.1, -1470.4), 12, 1.0
    yield "vehicles/ducato", -2258.1, -1439.7, z(-2258.1, -1439.7), 215, 1.0
    yield "vehicles/logan", -2368.7, -1516.0, z(-2368.7, -1516.0), 300, 1.0