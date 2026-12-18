"""Cell c-6_-9 (Boyana West / Стар Беловодски път): the villa streets Сребърна гора,
Малкото копито and Стар Беловодски път. Gravel drives from the pavements to the house
gates, a worn service lane past the three garage blocks with concrete aprons, a paved
forecourt at the flat block №12, mesh barrier fences and a gravel pad around the two
houses under construction, clothes lines in the side yards, a bench under the chestnut
at the Сребърна гора corner and bins at the lane mouth."""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, surfaces, cell_box

DRIVE_W = 2.8
LANE_W = 3.0
DRIVE_Z = 0.10
APRON_Z = 0.13
LINE_H = 1.88
FENCE_H = 1.55
GRAVEL = "#c3b9a3"
GRAVEL_D = ("#b0a48e", "#a89c86", "#cfc4ac")
CONC = "#a9a59d"
CONC_D = ("#8f8b83", "#b6b2aa")
FABRIC = ("#b6aea0", "#9aa3aa", "#b1a595", "#8b968f", "#a99890", "#c1bcae")

STREETS = ("Сребърна гора", "Малкото копито", "Стар Беловодски път")
# house gates that get a gravel drive: id -> street name
DRIVES = {
    "w169801249": "Сребърна гора", "w494290858": "Сребърна гора", "w494290851": "Сребърна гора",
    "w494290829": "Сребърна гора", "w169801248": "Сребърна гора",
    "w494290842": "Малкото копито", "w169801319": "Малкото копито",
    "w494290824": "service", "w169801368": "service", "w169801281": "service",
}
# the flat block №12 gets a paved forecourt instead (id, street)
COURT = ("w169801329", "Стар Беловодски път")
# worn lane past the garages, from Стар Беловодски път south to the last block
GARAGE_LANE = [(-2993.0, -3224.0), (-2989.0, -3238.0), (-2985.0, -3254.0), (-2982.0, -3266.0),
               (-2980.0, -3280.0), (-2978.0, -3290.0), (-2977.0, -3297.0)]
# concrete aprons in front of the three garage blocks (x0, y0, x1, y1)
APRONS = [(-2994.0, -3238.5, -2990.0, -3230.5),    # w494024930, lane side
          (-2976.5, -3279.5, -2972.5, -3271.5),    # w494024884, lane side
          (-2974.5, -3294.5, -2970.5, -3286.5)]    # w494290831, lane side
# houses under construction: (id, gravel pad half sizes, fence margin)
SITES = (("w1286634726", 11.0, 8.5, 2.0), ("w1286634725", 10.5, 8.0, 2.0))
LINES = [((-2892.0, -3350.0), (-2887.0, -3349.0)),     # side yard of Малкото копито 1
         ((-2856.0, -3372.0), (-2851.0, -3371.0))]     # side yard of Малкото копито 3


# ---- helpers ---------------------------------------------------------------
def _ribbon(m, pts, w, mat, dz, step, r, patches, cols, cb):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(cb)
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, GRAVEL if mat == "gravel" else None)
    if not patches:
        return
    line = LineString(pts)
    for _ in range(max(2, int(line.length / 12))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.8, 2.0)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(cols))


def _drive(m, bid, road, w, dz, step, r, patches, cols, clip, cb):
    """Gravel drive from a house's street wall to the edge of its road."""
    poly = D.by_id[bid].poly()
    c = poly.centroid
    q = road.interpolate(road.project(Point(c)))
    hits = LineString([c, q]).intersection(poly.boundary)
    pts = [g for g in (getattr(hits, "geoms", None) or [hits]) if not g.is_empty]
    if not pts:
        return
    e = max(pts, key=lambda g: g.distance(c))
    e = Point(e.coords[0]) if e.geom_type == "Point" else e.centroid
    dx, dy = q.x - e.x, q.y - e.y
    L = math.hypot(dx, dy)
    if L < 1.0:
        return
    back = min(L - 0.2, 2.3)
    end = (q.x - dx / L * back, q.y - dy / L * back)
    g = LineString([(e.x, e.y), end]).buffer(w / 2, cap_style=2, join_style=1).intersection(cb)
    for cut in clip:
        g = g.difference(cut)
    if g.is_empty:
        return
    m.drape("gravel", g, dz, step, GRAVEL)
    if patches:
        for _ in range(2):
            p = g.representative_point()
            s = r.uniform(0.6, 1.4)
            poly2 = shapely.box(p.x - s, p.y - s * .7, p.x + s, p.y + s * .7).intersection(g)
            if not poly2.is_empty and poly2.area > 0.3:
                m.drape("gravel", poly2, dz + 0.02, 2, r.choice(cols))


def _apron(m, x0, y0, x1, y1, step, r, clip, cb):
    g = box(x0, y0, x1, y1).intersection(cb)
    for cut in clip:
        g = g.difference(cut)
    if g.is_empty:
        return
    m.drape("concrete", g, APRON_Z, step, CONC)
    for _ in range(2):
        cx, cy = r.uniform(x0 + .4, x1 - .4), r.uniform(y0 + .4, y1 - .4)
        s = r.uniform(0.3, 0.8)
        poly = box(cx - s, cy - s * .7, cx + s, cy + s * .7).intersection(g)
        if not poly.is_empty and poly.area > 0.2:
            m.drape("concrete", poly, APRON_Z + 0.02, 2, r.choice(CONC_D))


def _site(m, bid, hx, hy, margin, r, clip, cb):
    """Gravel pad and a mesh barrier fence (posts + two rails) around a building site."""
    poly = D.by_id[bid].poly()
    x0, y0, x1, y1 = poly.bounds
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    pad = box(cx - hx, cy - hy, cx + hx, cy + hy).intersection(cb)
    for cut in clip:
        pad = pad.difference(cut)
    if not pad.is_empty:
        m.drape("gravel", pad, DRIVE_Z, 6, "#b8ac96")
    # fence loop
    fx0, fy0, fx1, fy1 = x0 - margin, y0 - margin, x1 + margin, y1 + margin
    corners = [(fx0, fy0), (fx1, fy0), (fx1, fy1), (fx0, fy1)]
    posts = []
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        n = max(1, round(math.hypot(b[0] - a[0], b[1] - a[1]) / 2.5))
        for k in range(n):
            t = k / n
            posts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    tops = []
    for (x, y) in posts:
        gz = ground(x, y)
        m.tube("metal_dark", [(x, y, gz - 0.05), (x, y, gz + FENCE_H)], 0.045, 5, "#5f6468")
        tops.append((x, y, gz))
    for h in (0.45, 1.35):
        rail = [(x, y, gz + h) for (x, y, gz) in tops]
        m.tube("metal", rail + [rail[0]], 0.032, 5, "#63686c")


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + LINE_H)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = g0 + (g1 - g0) * t + LINE_H - 0.22 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.25, 0.7) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = (top0[0] + (b[0] - a[0]) * 0.5, top0[1] + (b[1] - a[1]) * 0.5, top0[2] - 0.05)
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop)
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


# ---- build ------------------------------------------------------------------
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "villas")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    sf = surfaces(cell)
    clip = [sf[k] for k in ("carriageway", "building", "water") if k in sf]
    cb = cell_box(cell)

    roads = {}
    for rd in D.in_cell("roads", cell):
        nm = rd.get("tags", {}).get("name") or rd["kind"]
        pts = rd.get("pts") or []
        if len(pts) > 1:
            roads.setdefault(nm, LineString(pts))

    # gravel drives to the house gates
    for bid, nm in DRIVES.items():
        road = roads.get(nm)
        if road is not None and bid in D.by_id:
            _drive(m, bid, road, DRIVE_W, DRIVE_Z, step, r, fine, GRAVEL_D, clip, cb)
    # paved forecourt at the flat block
    bid, nm = COURT
    if nm in roads and bid in D.by_id:
        _drive(m, bid, roads[nm], 4.5, APRON_Z - 0.03, step, r, False, (), clip, cb)
    # the worn lane past the garages
    _ribbon(m, GARAGE_LANE, LANE_W, "gravel", DRIVE_Z, step, r, fine, GRAVEL_D, cb)
    if fine:
        for a in APRONS:
            _apron(m, *a, step, r, clip, cb)
        for bid, hx, hy, margin in SITES:
            if bid in D.by_id:
                _site(m, bid, hx, hy, margin, r, clip, cb)
        for p0, p1 in LINES:
            _clothesline(m, p0, p1, r)


# ---- place ------------------------------------------------------------------
def place(cell):
    from ks import roads as R
    r = rng(cell, "place")
    for n, x, y, rot, dz in (
        ("furniture/bench_iron", -2843.8, -3333.2, -95, 0.13),   # pavement at the Сребърна гора corner, under the chestnut
        ("furniture/bench", -2934.0, -3264.0, 160, 0.13),        # edge of the flat block's forecourt
        ("furniture/postbox", -2914.5, -3354.0, 30, 0.06),       # village T-junction
        ("furniture/bin_steel", -2990.0, -3227.0, 200, 0.06),    # garage lane mouth
        ("furniture/bin_steel", -2932.5, -3262.5, 60, 0.13),     # by the forecourt
        ("furniture/bin_steel", -2877.5, -3344.0, 120, 0.06),    # Малкото копито bend
    ):
        if not R.in_lane(x, y):
            yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()