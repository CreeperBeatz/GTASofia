"""c18_-10 - the villa and garden quarter behind Gen. Ivan Kolev (Krastova vada centre).

What the shared modules leave open: every house stands on bare lawn. This file adds what a
real Sofia villa street has: worn dirt paths from each front door to the street, low garden
fences (iron bars / wire / plaster knee-wall) with a gate where the path crosses, clothes
lines between fence and house, and a bench and a bin where the paths meet the street.
Sizes are in named constants below; all heights come from ground(x, y).
"""
import math
import numpy as np
import shapely
from ks import D, ground, rng, Mesh, Wall
from ks import roads as R

# ---- sizes (m) -----------------------------------------------------------------
PATH_W = 1.15          # worn dirt path
PATH_DZ = 0.07         # ... stands this far above the terrain (grass is at .06)
FENCE_OFF = 1.35       # garden fence this far behind the carriageway edge
FENCE_MIN = 0.65       # ... never closer than this to the lane buffer
POST_STEP = 2.2        # iron fence posts
BAR_STEP = 0.55        # iron fence bars
WIRE_STEP = 2.5        # wire fence posts
RAIL_STEP = 1.1        # rail segments
GATE_W = 1.7           # opening in the fence where the path crosses
IRON_H = 1.15
WIRE_H = 1.05
KNEE_H = 0.55          # plaster knee-wall
CLOTH_H = 1.75         # clothes line
SAMPLE = 0.3           # fence sampling along its line
SITE_OFF = 1.2         # hoarding stands this far outside a construction footprint
HOARD_H = 2.2          # panel height
PANEL_W = 2.4          # panel width between posts
POST = 0.07            # square post
HOARD_COLS = ["#8d9494", "#7e8a8e", "#a19a8c", "#6f7a7e", "#a8946f"]
SITES = ("w1419091779", "w1288792570", "w1288792571", "w1222368995")


def _clip(cell):
    return shapely.box(*D.cells[cell]["bounds"]).buffer(-1.0)


def _near_roads(clip):
    """(line, half width) of every drivable road crossing the neighbourhood of the cell."""
    out = []
    for r in R.drivable():
        g = R.line(r)
        if g.intersects(clip.buffer(30)):
            out.append((g, r["width"] / 2.0))
    return out


def _nearest(roads, p):
    best, bp, bw = 1e9, None, 6.0
    for g, hw in roads:
        d = g.distance(shapely.Point(p))
        if d < best:
            best, cp, bw = d, g.interpolate(g.project(shapely.Point(p))), hw
    n = np.array(p) - np.array(cp.coords[0])
    n = n / (np.linalg.norm(n) or 1)
    return cp.coords[0], n, bw


def _front(b):
    """Point 0.5 m in front of the wall that faces the street, and its outward normal."""
    e = b.main_edge()
    Rr = b["ring"]
    p, q = np.array(Rr[e["i"]], float), np.array(Rr[(e["i"] + 1) % len(Rr)], float)
    n = np.array(e["normal"], float)
    n = n / (np.linalg.norm(n) or 1)
    return (p + q) / 2 + n * 0.5, n


def _path(m, pts):
    """Worn dirt: a ribbon following the terrain, clipped to the cell."""
    line = shapely.LineString(pts).intersection(_CLIP)
    parts = [l.coords for l in getattr(line, "geoms", [line]) if l.geom_type == "LineString" and l.length > 0.5]
    for c in parts:
        m.ribbon("soil", np.array(c), PATH_W, lambda x, y: ground(x, y) + PATH_DZ, color="#b7a98f")


def _posts(m, mat, pts, rad, h, color):
    for (x, y) in pts:
        m.tube(mat, [(x, y, ground(x, y) - 0.05), (x, y, ground(x, y) + h)], rad, 4, color)


def _rail(m, mat, p0, p1, h, thick, hh, color):
    za, zb = ground(*p0[:2]), ground(*p1[:2])
    ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    m.box(mat, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (za + zb) / 2 + h),
          (math.dist(p0[:2], p1[:2]), thick, hh), ang, color)


def _run_pts(run, spacing):
    """Resample one fence run (list of (u, (x, y))) at about `spacing` metres."""
    pts = [np.asarray(p, float) for _, p in run]
    out = [pts[0]]
    for p0, p1 in zip(pts[:-1], pts[1:]):
        n = max(1, int(round(math.dist(p0, p1) / spacing)))
        for k in range(1, n + 1):
            out.append(p0 + (p1 - p0) * (k / n))
    return out


def _fence(m, a, b, kind, gate_u, lane, hs, clip, wall_col):
    """Low garden fence along a->b: follows the terrain, drops any sample that would stand in a
    traffic lane or inside a building, and leaves a gate gap at gate_u metres."""
    t = np.array(b, float) - np.array(a, float)
    L = float(np.linalg.norm(t))
    if L < 2.0:
        return
    t = t / L
    keep = []
    for u in np.arange(0.0, L + 1e-6, SAMPLE):
        p = np.array(a, float) + t * u
        q = shapely.Point(float(p[0]), float(p[1]))
        if not clip.contains(q) or lane.contains(q) or any(h.contains(q) for h in hs):
            continue
        if abs(u - gate_u) < GATE_W / 2:
            continue
        keep.append((float(u), (float(p[0]), float(p[1]))))
    runs, cur = [], []
    for item in keep:
        if cur and item[0] - cur[-1][0] > SAMPLE * 1.6:
            if len(cur) > 1:
                runs.append(cur)
            cur = []
        cur.append(item)
    if len(cur) > 1:
        runs.append(cur)
    for run in runs:
        if kind == "wall":
            pts = _run_pts(run, RAIL_STEP)
            for p0, p1 in zip(pts[:-1], pts[1:]):
                _rail(m, "plaster", p0, p1, KNEE_H / 2, 0.16, KNEE_H, wall_col)
            _posts(m, "plaster", [pts[0], pts[-1]], 0.1, KNEE_H + 0.05, wall_col)
            continue
        if kind == "iron":
            for h in (IRON_H - 0.06, 0.42):
                pts = _run_pts(run, RAIL_STEP)
                for p0, p1 in zip(pts[:-1], pts[1:]):
                    _rail(m, "metal_dark", p0, p1, h, 0.05, 0.06, "#565b58")
            for p in _run_pts(run, BAR_STEP):
                m.box("metal_dark", (p[0], p[1], ground(*p) + (IRON_H + 0.3) / 2),
                      (0.035, 0.035, IRON_H - 0.3),
                      math.degrees(math.atan2(t[1], t[0])), "#565b58")
            _posts(m, "metal_dark", _run_pts(run, POST_STEP), 0.035, IRON_H, "#565b58")
        else:                                              # wire on wooden posts
            for h in (0.35, 0.62, 0.88):
                pts = _run_pts(run, RAIL_STEP)
                for p0, p1 in zip(pts[:-1], pts[1:]):
                    _rail(m, "metal", p0, p1, h, 0.016, 0.016, "#8b8f8c")
            _posts(m, "wood", _run_pts(run, WIRE_STEP), 0.045, WIRE_H, "#7a6046")


def _hoard(m, poly, roads, lane, hs, r):
    """Steel hoarding on posts round a construction footprint, one edge left open as the gate."""
    rp = poly.buffer(SITE_OFF).difference(poly).intersection(_CLIP)
    for part in [p for p in getattr(rp, "geoms", [rp]) if getattr(p, "geom_type", "") == "Polygon" and p.area > 6]:
        ring = list(part.exterior.coords)[:-1]
        edges = list(zip(ring, ring[1:] + ring[:1]))
        edges = [(a, b) for a, b in edges
                 if poly.distance(shapely.Point(*((np.array(a) + np.array(b)) / 2))) > 0.6]
        if not edges:
            continue
        mid = [(np.array((a[0] + b[0]) / 2), np.array((a[1] + b[1]) / 2)) for a, b in edges]
        gate = min(range(len(edges)), key=lambda i: min(g.distance(shapely.Point(*mid[i])) for g, _ in roads))
        for i, (a, b) in enumerate(edges):
            t = np.array(b) - np.array(a)
            L = float(np.linalg.norm(t))
            if L < 1.0:
                continue
            t = t / L
            ang = math.degrees(math.atan2(t[1], t[0]))
            col = r.choice(HOARD_COLS)
            n = max(1, int(round(L / PANEL_W)))
            if i == gate:
                n = 0                                    # the open gate edge
            for k in range(n):
                p = np.array(a) + t * (L * (k + 0.5) / n)
                if lane.contains(shapely.Point(*p)) or any(h.contains(shapely.Point(*p)) for h in hs):
                    continue
                z = ground(*p)
                m.box("metal", (p[0], p[1], z + HOARD_H / 2), (L / n - 0.08, 0.06, HOARD_H), ang, col)
                m.box("metal_dark", (p[0], p[1], z + HOARD_H + 0.03), (L / n - 0.08, 0.10, 0.06), ang, "#5c5f5e")
            for k in range(n + 1):
                if n == 0:
                    break
                p = np.array(a) + t * (L * k / n)
                if lane.contains(shapely.Point(*p)) or any(h.contains(shapely.Point(*p)) for h in hs):
                    continue
                z = ground(*p)
                m.box("metal_dark", (p[0], p[1], z + (HOARD_H + 0.15) / 2 - 0.05), (POST, POST, HOARD_H + 0.15), ang, "#565b58")


def _clothes(m, p, t, r):
    """Two poles and a sagging wire between fence and house."""
    a, b = np.array(p) - np.array(t) * 2.1, np.array(p) + np.array(t) * 2.1
    for q in (a, b):
        m.tube("metal", [(q[0], q[1], ground(*q) - 0.05), (q[0], q[1], ground(*q) + CLOTH_H)], 0.03, 4, "#8b8f8c")
    mid = (np.array(p)[0], np.array(p)[1], ground(*p) + CLOTH_H - 0.12)
    m.tube("metal", [(a[0], a[1], ground(*a) + CLOTH_H), mid, (b[0], b[1], ground(*b) + CLOTH_H)], 0.008, 4, "#9aa0a0")


def build(cell, m, lod):
    global _CLIP
    _CLIP = _clip(cell)
    roads = _near_roads(_CLIP)
    if not roads:
        return
    lane = shapely.union_all([g.buffer(hw - 0.1, cap_style=2) for g, hw in roads])
    shapely.prepare(lane)
    hs = [b.poly() for b in D.buildings if b.poly().intersects(_CLIP.buffer(2.0))]
    if lod == 0:                                       # steel hoarding round the building sites
        byid = {b["id"]: b for b in D.buildings}
        for sid in SITES:
            b = byid.get(sid)
            if b is not None:
                _hoard(m, b.poly(), roads, lane, hs, rng(sid, "hoard"))
    houses = [b for b in D.in_cell("buildings", cell) if b["levels"] <= 3 and b["kind"] in
              ("house", "detached", "semidetached_house", "yes") and b["area"] > 40]
    for b in houses:
        r = rng(b["id"], "yard")
        f, n = _front(b)
        c, ndir, hw = _nearest(roads, f)            # ndir: unit vector road centre -> house front
        d_front = float(np.dot(np.array(f) - np.array(c), ndir))
        off = max(hw + FENCE_MIN, min(FENCE_OFF + hw, d_front - 1.6))
        g = np.array(c) + ndir * off                # gate point on the fence line
        t = np.array([ndir[1], -ndir[0]])           # along the street
        if r.random() < 0.85:                       # the worn path everybody walks
            mid = (np.array(f) + g) / 2 + t * r.uniform(-1.2, 1.2)
            end = np.array(c) + ndir * (hw + 0.25)
            _path(m, [f, mid, g, end])
        if lod >= 1:
            continue                               # distant view: paths only, fences come back up close
        if r.random() < 0.6 and d_front > off + 2.5 and _CLIP.contains(shapely.Point(g)):    # garden fence
            span = r.uniform(5.0, 9.0)
            a, bb = g - t * span, g + t * span
            kind = r.choice(["iron", "iron", "wire", "wall"])
            wall_col = r.choice(["#d9d2c0", "#cfc6b2", "#e0d8c6", "#c9c0ac"])
            _fence(m, a, bb, kind, span, lane, hs, _CLIP, wall_col)
            if r.random() < 0.5:                    # clothes line in the yard
                p = g + ndir * r.uniform(2.0, 3.2)
                _clothes(m, p, t, r)


def place(cell):
    """A bench and a bin where the paths meet the street, under one of the old trees."""
    clip = _clip(cell)
    roads = _near_roads(clip)
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell
             and 5.0 < min(g.distance(shapely.Point(p["x"], p["y"])) for g, _ in roads) < 16.0]
    trees.sort(key=lambda p: (round(p["x"]), round(p["y"])))
    for i, frac in enumerate((0.3, 0.72)):
        if not trees:
            break
        p = trees[int(frac * (len(trees) - 1))]
        g, n, hw = _nearest(roads, (p["x"], p["y"]))
        q = np.array((p["x"], p["y"])) + np.array(n) * 2.2
        if not clip.contains(shapely.Point(q)) or R.in_lane(q[0], q[1], 0.4):
            q = np.array((p["x"], p["y"])) + np.array(n) * 3.5
        z = ground(q[0], q[1]) + 0.06
        rot = math.degrees(math.atan2(g[1] - q[1], g[0] - q[0])) + 90
        yield "furniture/bench", round(float(q[0]), 2), round(float(q[1]), 2), round(z, 2), round(rot, 1), 1.0
        if i == 0:
            b2 = q + np.array(n) * 1.6
            yield "furniture/bin_steel", round(float(b2[0]), 2), round(float(b2[1]), 2), round(ground(*b2) + 0.06, 2), round(rot, 1), 1.0
    # one container by the biggest building site in the quarter
    q = np.array((1943.0, -3571.0))
    p = shapely.Point(q)
    lane = shapely.union_all([g.buffer(hw - 0.1, cap_style=2) for g, hw in roads])
    if clip.contains(p) and not lane.contains(p) and not any(b.poly().buffer(-0.2).contains(p) for b in D.buildings):
        yield "furniture/container", 1943.0, -3571.0, round(ground(*q) + 0.05, 2), 30.0, 1.0


_CLIP = shapely.box(*D.cells["c18_-10"]["bounds"]).buffer(-1.0)