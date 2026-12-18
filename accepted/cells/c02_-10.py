"""Cell c02_-10 (Boyana East - Бояна изток, streets Севастократор Калоян, Брезите,
Кумата, Боянска китка): a villa quarter of 1-3 floor houses with side yards, garage
sheds and a small 1975 school on Брезите.  The map has pavements but no front paths,
no yard surfaces in front of the sheds and nothing at the school gate, so this adds
what a person walking the quarter finds: worn concrete front-door paths from every
house to the pavement, gravel aprons in front of the garage/shed walls, clothes
lines in the roomy front gardens, a wider paved walk to the school and kindergarten
gates, and benches by the two bus stops on the eastern road."""
import math
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

PAVE_Z = 0.15          # front path: 2 cm over the generic pavement (0.13), no flicker
GATE_W = 2.2           # paved walk to the school / kindergarten gate
YARD_Z = 0.09          # gravel yard in front of garage sheds
PATH_W = 1.5           # front-door path width
SLAB = ("#c6c2b8", "#c9c5bb", "#bcb8ae", "#c4c0b6", "#cfc9bd")     # concrete slabs, dusty
GRAVEL = ("#c3b9a3", "#c8bea8", "#b8ae98")
DIRT = ("#b0a48e", "#cfc4ac")
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
MAX_PATH = 40.0        # a front path longer than this belongs to a field, not a house
SCHOOLS = ("w171190064", "w221309244")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols, clip):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1).intersection(clip)
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        col = r.choice(patch_cols)
        m.drape(mat, poly, dz + 0.02, 2, col)


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L          # line normal, for the cloth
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
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):                  # two faces 3 cm apart, no flicker
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def _apron(m, p0, p1, nx, ny, cb, B, r, fine):
    """Gravel apron 4 m deep along a shed / garage wall that faces the street."""
    dep = 4.0
    g = shapely.Polygon([(p0[0], p0[1]), (p1[0], p1[1]),
                         (p1[0] + nx * dep, p1[1] + ny * dep),
                         (p0[0] + nx * dep, p0[1] + ny * dep)])
    g = g.difference(B).intersection(cb.buffer(2))
    if g.is_empty or g.area < 6:
        return
    m.drape("gravel", g, YARD_Z, 4, r.choice(GRAVEL))
    if not fine:
        return
    for _ in range(2):                               # oil-stained patches
        cx = r.uniform(min(p0[0], p1[0]) - 1, max(p0[0], p1[0]) + 2)
        cy = r.uniform(min(p0[1], p1[1]) - 1, max(p0[1], p1[1]) + 2)
        s = r.uniform(0.3, 0.9)
        pt = shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7).intersection(cb.buffer(2))
        if not pt.is_empty:
            m.drape("gravel", pt, YARD_Z + 0.02, 2, "#8f887a")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 0:
        return                                     # lod 1: nothing, the budget is tiny here
    r = rng(cell, "villa")
    fine = lod == 0
    step = 4
    cb = shapely.box(*D.cells[cell]["bounds"])
    box = cb.buffer(30)
    bs = [b for b in D.buildings if shapely.Polygon(b["ring"]).intersects(box)]
    B = unary_union([shapely.Polygon(b["ring"]).buffer(0.25) for b in bs])
    lines = []
    for rr in R.drivable():
        L = R.line(rr)
        if L.distance(box) < 60 and not rr.get("bridge"):
            lines.append((L, rr["width"]))
    sf = surfaces(cell)
    soft = unary_union([sf[k] for k in ("grass", "yard", "bare", "parking") if k in sf])

    for b in bs:
        es = [e for e in b.get("edges", []) if e.get("road") and e.get("party", 0) < 0.5]
        if not es:
            continue
        e = min(es, key=lambda e: e.get("road_dist", 99))
        ring, n = b["ring"], len(b["ring"])
        p0, p1 = ring[e["i"]], ring[(e["i"] + 1) % n]
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        nx, ny = e["normal"]
        front = Point(mid[0] + nx * 0.5, mid[1] + ny * 0.5)
        best = None
        for L, w in lines:
            q = L.interpolate(L.project(front))
            d = front.distance(q)
            if best is None or d < best[0]:
                best = (d, q, w)
        d, q, w = best
        kind = b.get("kind")
        if kind in ("garage", "garages", "shed", "industrial", "service") or (kind == "yes" and b.get("levels", 9) <= 1 and b["area"] < 60):
            _apron(m, p0, p1, nx, ny, cb, B, r, fine)
            continue
        if d > MAX_PATH:
            continue
        gate = b["id"] in SCHOOLS
        vx, vy = mid[0] - q.x, mid[1] - q.y
        nl = math.hypot(vx, vy) or 1
        red = Point(q.x + vx / nl * (w / 2 + 1.2), q.y + vy / nl * (w / 2 + 1.2))
        ln = LineString([(front.x, front.y), (red.x, red.y)])
        clipped = ln.difference(B)
        parts = [g for g in getattr(clipped, "geoms", [clipped]) if g.length >= 2.5]
        wid = GATE_W if gate else PATH_W
        for g in parts:
            dirt = r.random() < 0.25 and not gate
            _ribbon(m, list(g.coords), wid if not dirt else 1.2,
                    "gravel" if dirt else "paving_slab",
                    r.choice(DIRT) if dirt else r.choice(SLAB),
                    0.10 if dirt else PAVE_Z, step, r, fine, DIRT if dirt else ("#b2aea4", "#d6d2c8"), cb.buffer(2))
        # clothes line in the front garden of a roomy house: irregular plan (a rectangle
        # only reaches ~1.0) or a deep setback from the road
        ratio = b["area"] / (b["box"][0] * b["box"][1])
        if fine and kind == "house" and (ratio > 1.25 or d > 10) and r.random() < 0.5:
            L = min(b["box"]) * 0.5
            tx, ty = -ny, nx
            c0 = (mid[0] + nx * 4.2 - tx * L / 2, mid[1] + ny * 4.2 - ty * L / 2)
            c1 = (mid[0] + nx * 4.2 + tx * L / 2, mid[1] + ny * 4.2 + ty * L / 2)
            if all(soft.contains(Point(x, y)) for x, y in (c0, c1)):
                _clothesline(m, c0, c1, r)


# ---------------------------------------------------------------- place
def _bin_spot(b, pav):
    """A bin stand by the door: from the entrance (or the road-edge middle) walk
    towards the nearest road and take the first point that is on the pavement."""
    ring, n = b["ring"], len(b["ring"])
    start = None
    pois = b.get("pois") or []
    if pois:
        e = pois[0]
        i = e["edge"] % n
        p0, p1 = ring[i], ring[(i + 1) % n]
        ex, ey = p1[0] - p0[0], p1[1] - p0[1]
        el = math.hypot(ex, ey) or 1
        at = min(max(e.get("at", el / 2), 0.6), el - 0.6)
        start = (p0[0] + ex / el * at, p0[1] + ey / el * at)
    else:
        es = [e for e in b.get("edges", []) if e.get("road")]
        if not es:
            return None
        e = min(es, key=lambda e: e.get("road_dist", 99))
        i = e["i"]
        p0, p1 = ring[i], ring[(i + 1) % n]
        start = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    best = None
    for rr in R.drivable():
        L = R.line(rr)
        if L.distance(Point(start)) > 80 or rr.get("bridge"):
            continue
        q = L.interpolate(L.project(Point(start)))
        d = math.hypot(q.x - start[0], q.y - start[1])
        if best is None or d < best[0]:
            best = (d, q)
    if best is None:
        return None
    d, q = best
    if d < 1:
        return None
    ux, uy = (q.x - start[0]) / d, (q.y - start[1]) / d
    import shapely
    houses = [shapely.Polygon(o["ring"]) for o in D.buildings
              if shapely.Polygon(o["ring"]).distance(Point(start)) < 60]
    fallback = None
    for s in (1.0, 1.6, 2.4, 3.4, 4.6, 6.0, 8.0, 10.0, 12.0):
        x, y = start[0] + ux * s, start[1] + uy * s
        if R.in_lane(x, y):
            continue
        if pav is not None and pav.contains(Point(x, y)):
            return (x, y, math.degrees(math.atan2(-uy, -ux)))
        if fallback is None and s >= 2.0 and not any(h.contains(Point(x, y)) for h in houses):
            fallback = (x, y, math.degrees(math.atan2(-uy, -ux)))   # apron by the door
    return fallback


def place(cell):
    r = rng(cell, "place")
    sf = surfaces(cell)
    pav = sf.get("pavement")
    out = []

    def z_at(x, y):
        return ground(x, y) + (0.13 if pav is not None and pav.contains(Point(x, y)) else 0.0)

    # benches by the two bus stops on the eastern road, on the pavement
    for p in [p for p in D.points.get("bus_stop", []) if p["cell"] == cell]:
        for dx, dy, rot in ((2.2, 1.5, 200), (-2.5, -1.0, 20), (0.5, 2.5, 160)):
            x, y = p["x"] + dx, p["y"] + dy
            if pav is not None and pav.contains(Point(x, y)) and not R.in_lane(x, y):
                out.append(("furniture/bench_iron", x, y, z_at(x, y), rot + r.uniform(-5, 5), 1.0))
                break
    # two benches under street trees that stand by the pavement
    trees = [t for t in D.points.get("tree", []) if t.get("cell") == cell]
    placed = 0
    for t in trees:
        if placed >= 2:
            break
        for k in range(8):
            a = k * math.pi / 4
            x, y = t["x"] + 1.6 * math.cos(a), t["y"] + 1.6 * math.sin(a)
            if pav is not None and pav.contains(Point(x, y)) and not R.in_lane(x, y) \
               and all(math.hypot(x - o[1], y - o[2]) > 6 for o in out):
                out.append(("furniture/bench", x, y, z_at(x, y), math.degrees(a) + 180 + r.uniform(-8, 8), 1.0))
                placed += 1
                break
    # bin at the restaurant facades on Kumata, on the pavement by the door
    for bid in ("w1214926546", "w171190046"):
        spot = _bin_spot(D.by_id[bid], pav)
        if spot is not None:
            x, y, rot = spot
            out.append(("furniture/bin_steel", x, y, z_at(x, y), rot + r.uniform(-8, 8), 1.0))
    return out