"""Cell c-6_-10 (Boyana West, the Егреците edge): the last village houses along the
Стефан Николов service lane, a worn gravel lane climbing north through the plots to
the old homesteads, concrete apron at the two-storey garage block, clothes lines
strung between the chestnuts, and a bench where the forest path leaves the lane.
Nothing in the traffic lanes, nothing inside a building."""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, surfaces, cell_box

# ---- constants (metres) ----------------------------------------------------
DRIVE_W = 3.0          # gravel drive from the lane to a house
LANE_W = 2.6           # the worn village lane
DRIVE_Z = 0.10         # gravel just above the 0.06 grass
APRON_Z = 0.13         # concrete, level with the pavements
LINE_H = 1.88          # clothes-line post height
GRAVEL = "#c3b9a3"
GRAVEL_D = ("#b0a48e", "#a89c86", "#cfc4ac")
CONC = "#a9a59d"
CONC_D = ("#8f8b83", "#b6b2aa")
FABRIC = ("#b6aea0", "#9aa3aa", "#b1a595", "#8b968f", "#a99890", "#c1bcae")

# houses whose gate touches the Стефан Николов lane (id, nothing else; geometry is computed)
DRIVES = ("w494290840", "w494290837", "w494290849", "m1706916478", "w169801320")
# the village lane: from the service lane north between the plots to the old houses
LANE = [(-2957.0, -3501.0), (-2953.0, -3482.0), (-2950.0, -3462.0), (-2948.0, -3444.0),
        (-2950.0, -3430.0), (-2953.0, -3418.0), (-2950.0, -3408.0)]
# concrete apron at the garage block w494290830, on its street side
APRONS = [(-2846.5, -3428.5, -2837.5, -3420.5)]
# clothes lines in the front yards (pole to pole)
LINES = [((-2953.0, -3484.0), (-2948.0, -3482.5)),
         ((-2980.0, -3481.0), (-2975.0, -3480.0))]


# ---- helpers ---------------------------------------------------------------
def _poly_of(bid):
    b = D.by_id[bid]
    return b.poly()


def _ribbon(m, pts, w, mat, dz, step, r, patches, cols, cb):
    """A worn ribbon of surface material with a few darker / lighter pours on top."""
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
    poly = _poly_of(bid)
    c = poly.centroid
    q = road.interpolate(road.project(Point(c)))
    hits = LineString([c, q]).intersection(poly.boundary)
    pts = [g for g in (getattr(hits, "geoms", None) or [hits]) if not g.is_empty]
    if not pts:
        return
    e = max(pts, key=lambda g: g.distance(c))          # where the line leaves the house
    e = Point(e.coords[0]) if e.geom_type == "Point" else e.centroid
    dx, dy = q.x - e.x, q.y - e.y
    L = math.hypot(dx, dy)
    if L < 1.0:
        return
    back = min(L - 0.2, 2.3)                          # stop at the carriageway edge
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
    r = rng(cell, "village")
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
    lane = roads.get("Стефан Николов")

    # gravel drives from the lane to the houses
    if lane is not None:
        for bid in DRIVES:
            if bid in D.by_id:
                _drive(m, bid, lane, DRIVE_W, DRIVE_Z, step, r, fine, GRAVEL_D, clip, cb)
    # the worn village lane climbing north
    _ribbon(m, LANE, LANE_W, "gravel", DRIVE_Z, step, r, fine, GRAVEL_D, cb)
    if fine:
        # concrete aprons at the garage block
        for x0, y0, x1, y1 in APRONS:
            g = box(x0, y0, x1, y1).intersection(cb)
            for cut in clip:
                g = g.difference(cut)
            if g.is_empty:
                continue
            m.drape("concrete", g, APRON_Z, 8, CONC)
            for _ in range(2):
                cx, cy = r.uniform(x0 + .5, x1 - .5), r.uniform(y0 + .5, y1 - .5)
                s = r.uniform(0.3, 0.9)
                m.drape("concrete", box(cx - s, cy - s * .7, cx + s, cy + s * .7), APRON_Z + 0.02, 2, r.choice(CONC_D))
        for p0, p1 in LINES:
            _clothesline(m, p0, p1, r)


# ---- place ------------------------------------------------------------------
def place(cell):
    from ks import roads as R
    r = rng(cell, "place")
    sf = surfaces(cell)

    def ok(x, y):
        return not R.in_lane(x, y)

    for n, x, y, rot, dz in (
        ("furniture/bench", -2957.5, -3535.5, -95, 0.13),      # on the forest path, looking down the slope
        ("furniture/bin_steel", -2951.5, -3533.5, 20, 0.06),   # by the path bend
        ("furniture/bin_steel", -2950.5, -3436.5, 130, 0.06),  # where the village lane passes the houses
        ("furniture/bollard", -2945.5, -3503.0, 0, 0.06),      # keeps cars off the lane mouth
    ):
        if ok(x, y):
            yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()