"""c-1_44 — villa quarter of Obelya South (Sofia): small streets Стамат Икономов,
Руси Славов, 7-ма and Акад. Дмитрий Лихачов around 1-3 floor houses, garages and sheds.

What the shared modules leave empty here, this file fills:
  * worn dirt paths from the front door to the fence line (the fences the barriers
    module raises have no gates mapped here, so the path simply runs to the fence),
  * gravel aprons in front of the garage doors, clipped to the plot,
  * clothes lines with faded sheets in some back yards,
  * small soil flower beds with clumps beside a few porches,
  * and at the two bus stops: groups of grey waste containers, a bin and a bench.

lod 0: paths, aprons, lines with cloth, flower clumps.   lod 1: paths, aprons, bare lines.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ sizes (m)
PATH_DZ = 0.09             # worn path above the yard grass (0.06)
PATH_W = (0.8, 1.25)       # width range of the worn paths
APRON_D = 4.2              # depth of a garage apron from the door wall
APRON_DZ = 0.07
LINE_H = 2.05              # clothes wire height
POST_W = 0.075             # clothes post section
POST_H = 2.3
CLOTH_H = (0.95, 1.25)     # hanging sheet height
BED = (1.35, 0.55)         # flower bed by the porch
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]
CLOTH = ["#a8524a", "#4a628a", "#d8d4c8", "#77804f", "#8a6a4a", "#5e6e72", "#b0a98f"]
WOOD_POST = "#8b765e"
EDGE = 1.5                 # keep small props this far inside the cell bounds (check allows 2)


# ------------------------------------------------------------------ small helpers
def _dbl(m, mat, A, B, C, Dp, color=None):
    """Double-sided quad (visible from both sides)."""
    m.tri(mat, [A, B, C, A, C, Dp, C, B, A, Dp, C, A], None, color)


def _edge_frame(b, i):
    """(midpoint x, midpoint y, outward unit normal x, y, wall length) of outline edge i of b."""
    ring = b["ring"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    for e in b.get("edges") or []:
        if e["i"] == i:
            n = e.get("normal")
            if n:
                ln = math.hypot(n[0], n[1]) or 1.0
                return (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, n[0] / ln, n[1] / ln, L
    return (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, dy / L, -dx / L, L


def _door(b):
    """Point just outside the front door (house archetype puts it mid-wall of the
    entrance edge, else the main edge), with the outward normal there."""
    ed = b.get("entrances") or []
    i = ed[0]["edge"] if ed else (b.main_edge() or {}).get("i")
    if i is None or i >= len(b["ring"]):
        return None
    mx, my, nx, ny, L = _edge_frame(b, i)
    return mx + nx * .6, my + ny * .6, nx, ny, L


def _ray_exit(p0, n, yard, limit=45.0):
    """How far a ray from p0 along n stays inside yard; None when yard is unknown."""
    if yard is None or yard.is_empty:
        return None
    ray = LineString([p0, (p0[0] + n[0] * limit, p0[1] + n[1] * limit)])
    inter = ray.intersection(yard)
    if inter.is_empty:
        return None
    geoms = list(inter.geoms) if hasattr(inter, "geoms") else [inter]
    best = None
    for g in geoms:
        if g.geom_type not in ("LineString", "Point"):
            continue
        for c in g.coords:
            t = (c[0] - p0[0]) * n[0] + (c[1] - p0[1]) * n[1]
            if t >= 0 and (best is None or t > best):
                best = t
    return best


def _polys(g):
    if g is None or g.is_empty:
        return []
    return list(g.geoms) if hasattr(g, "geoms") else [g]


# ------------------------------------------------------------------ the pieces
def _worn_path(m, b, yard, lane, allowed, r, lod):
    """A trodden dirt path from the front door out to the fence line."""
    d = _door(b)
    if not d:
        return
    x0, y0, nx, ny, _ = d
    t = _ray_exit((x0, y0), (nx, ny), yard)
    if t is None or t < 2.0:
        t = 7.0
    t = min(t, 32.0)
    ex, ey = x0 + nx * t, y0 + ny * t
    # a walk is never straight: two gentle kinks
    ux, uy = ex - x0, ey - y0
    L = math.hypot(ux, uy) or 1.0
    ux, uy = ux / L, uy / L
    px, py = -uy, ux
    pts = [(x0, y0)]
    for k, s in ((.33, r.uniform(-.9, .9)), (.66, r.uniform(-.9, .9))):
        j = s * min(1.0, L / 10.)
        pts.append((x0 + ux * L * k + px * j, y0 + uy * L * k + py * j))
    pts.append((ex, ey))
    w = r.uniform(*PATH_W)
    if lod:                                    # from afar: a flat strip is enough
        g = LineString(pts).intersection(allowed).difference(lane.buffer(w / 2 + .25))
        for q in _polys(g):
            if q.geom_type == "LineString" and q.length > 1.0:
                m.ribbon("soil", list(q.coords), w, lambda xs, ys: ground(xs, ys) + PATH_DZ)
        return
    g = LineString(pts).buffer(w / 2, cap_style=1)
    g = g.intersection(allowed).difference(lane)
    if g.is_empty or g.area < 1.0:
        return
    m.drape("soil", g, PATH_DZ, 2)
    # a couple of darker, well worn patches of the same dirt
    if r.random() < .6:
        c = g.representative_point()
        q = Point(c).buffer(r.uniform(.5, .9)).intersection(g)
        if not q.is_empty and q.area > .5:
            m.drape("soil", q, PATH_DZ + .012, 2, "#b7a68c")


def _garage_apron(m, b, lane, allowed, r, step):
    """Gravel in front of the wall that faces the road (where the garage door is)."""
    best = None
    for e in b.get("edges") or []:
        if e.get("party", 0) > .5:
            continue
        rd = e.get("road_dist", 99)
        if rd > 30 or rd < .5:
            continue
        if best is None or rd < best[0]:
            best = (rd, e["i"])
    if best is None:
        return
    i = best[1]
    mx, my, nx, ny, L = _edge_frame(b, i)
    wdt = min(max(L * .85, 3.0), 7.5)
    ux, uy = ny, -nx                      # along the wall
    cx, cy = mx + nx * APRON_D / 2, my + ny * APRON_D / 2
    ring = [(cx + ux * wdt / 2 + nx * APRON_D / 2, cy + uy * wdt / 2 + ny * APRON_D / 2),
            (cx + ux * wdt / 2 - nx * APRON_D / 2, cy + uy * wdt / 2 - ny * APRON_D / 2),
            (cx - ux * wdt / 2 - nx * APRON_D / 2, cy - uy * wdt / 2 - ny * APRON_D / 2),
            (cx - ux * wdt / 2 + nx * APRON_D / 2, cy - uy * wdt / 2 + ny * APRON_D / 2)]
    g = Polygon(ring).intersection(allowed).difference(lane)
    if g.is_empty or g.area < 2.0:
        return
    m.drape("gravel", g, APRON_DZ, step, r.choice((None, "#c9c4b8", "#bfb9ac")))


def _clothes_line(m, b, others, lane, bound, r, lod):
    """Poles + wire in the back yard; sheets only up close."""
    cands = [e for e in (b.get("edges") or []) if e.get("party", 0) < .5]
    if not cands:
        return
    e = max(cands, key=lambda e: e.get("road_dist", 0))     # wall facing away from the street
    mx, my, nx, ny, L = _edge_frame(b, e["i"])
    cx, cy = mx + nx * 3.6, my + ny * 3.6
    c = Point(cx, cy)
    if lane.contains(c) or any(o.distance(c) < .8 for o in others) or not bound.contains(c):
        return
    half = min(3.4, max(2.0, L * .38))
    ux, uy = ny, -nx
    a = (cx - ux * half, cy - uy * half)
    bb = (cx + ux * half, cy + uy * half)
    mid = ((cx + a[0]) / 2, (cy + a[1]) / 2), ((cx + bb[0]) / 2, (cy + bb[1]) / 2)
    for p in (a, bb, mid[0], mid[1]):
        pt = Point(*p)
        if lane.contains(pt) or not bound.contains(pt) or any(o.distance(pt) < .4 for o in others):
            return
    za, zb = ground(*a), ground(*bb)
    for (x, y), z in ((a, za), (bb, zb)):
        m.box("wood", (x, y, z + POST_H / 2 - .05), (POST_W, POST_W, POST_H), 0, WOOD_POST)
    m.tube("metal_dark", [(a[0], a[1], za + LINE_H), (bb[0], bb[1], zb + LINE_H)], .011, 4)
    if lod:
        return
    for k in range(r.randrange(3)):                          # 0-2 sheets on the line
        t = r.uniform(.2, .8)
        x = a[0] + (bb[0] - a[0]) * t
        y = a[1] + (bb[1] - a[1]) * t
        z = za + (zb - za) * t + LINE_H - .04
        w = r.uniform(.7, 1.05)
        h = r.uniform(*CLOTH_H)
        col = r.choice(CLOTH)
        _dbl(m, "fabric", (x - ux * w / 2, y - uy * w / 2, z), (x + ux * w / 2, y + uy * w / 2, z),
             (x + ux * w / 2, y + uy * w / 2, z - h), (x - ux * w / 2, y - uy * w / 2, z - h), col)


def _flower_bed(m, b, lane, bound, r, step):
    """Two small soil beds with flower clumps flanking the walk by the porch."""
    d = _door(b)
    if not d:
        return
    x0, y0, nx, ny, L = d
    px, py = -ny, nx
    for s in (-1, 1):
        if r.random() < .35:
            continue
        t = r.uniform(1.8, 3.2)
        cx, cy = x0 + nx * t + px * s * 1.15, y0 + ny * t + py * s * 1.15
        if not bound.contains(Point(cx, cy)):
            continue
        w, h = BED[0] * r.uniform(.8, 1.1), BED[1]
        ring = [(cx + px * w / 2 + nx * h / 2, cy + py * w / 2 + ny * h / 2),
                (cx + px * w / 2 - nx * h / 2, cy + py * w / 2 - ny * h / 2),
                (cx - px * w / 2 - nx * h / 2, cy - py * w / 2 - ny * h / 2),
                (cx - px * w / 2 + nx * h / 2, cy - py * w / 2 + ny * h / 2)]
        g = Polygon(ring).difference(lane)                    # never on the carriageway
        if g.is_empty or g.area < .3:
            continue
        m.drape("soil", g, .1, step)
        z = ground(cx, cy) + .1
        for k in range(r.randrange(3, 6)):
            fx = cx + r.uniform(-w / 2, w / 2) * px + r.uniform(-h / 2, h / 2) * nx
            fy = cy + r.uniform(-w / 2, w / 2) * py + r.uniform(-h / 2, h / 2) * ny
            if not bound.contains(Point(fx, fy)) or lane.buffer(.55).contains(Point(fx, fy)):
                continue
            fw = r.uniform(.4, .7)
            fh = r.uniform(.22, .4)
            col = r.choice(FLOWERS)
            _dbl(m, "plastic", (fx - fw / 2, fy - fw / 2, z), (fx + fw / 2, fy + fw / 2, z),
                 (fx + fw / 2, fy + fw / 2, z + fh), (fx - fw / 2, fy - fw / 2, z + fh), col)
            _dbl(m, "plastic", (fx + fw / 2, fy - fw / 2, z), (fx - fw / 2, fy + fw / 2, z),
                 (fx - fw / 2, fy + fw / 2, z + fh * .85), (fx + fw / 2, fy - fw / 2, z + fh * .85), col)


# ------------------------------------------------------------------ entry points
def build(cell, m, lod):
    bx = D.cells[cell]["bounds"]
    clip = sbox(*bx)
    bound = clip.buffer(EDGE)
    sf = surfaces(cell)
    yards = _polys(sf.get("yard"))
    lane = shapely.union_all([R.line(rr).buffer(rr["width"] / 2 - .1, cap_style=2)
                              for rr in R.drivable() if not rr.get("tunnel") and not rr.get("bridge")])
    step = 2 if lod == 0 else 5          # lod1 only needs the shapes from afar
    houses = [b for b in D.in_cell("buildings", cell) if b.get("kind") in ("house", "yes", "apartments", "residential")]
    polys = {b["id"]: Polygon(b["ring"]) for b in D.in_cell("buildings", cell)}
    others = list(polys.values())
    walls = shapely.union_all(others)

    def yard_of(b):
        cp = polys[b["id"]].representative_point()
        best, bd = None, 1e9
        for y in yards:
            d = y.distance(cp)
            if d < bd:
                best, bd = y, d
        return best if bd < 3.0 else None

    for b in houses:
        yd = yard_of(b)
        # the walk may only tread its own plot (or the open cell where no plot is mapped)
        allowed = (yd if yd is not None else clip)
        allowed = allowed.difference(walls)
        _worn_path(m, b, yd, lane, allowed, rng(b["id"], "c44"), lod)
    for b in D.in_cell("buildings", cell):
        if b.get("kind") in ("garage", "garages"):
            _garage_apron(m, b, lane, clip.difference(walls), rng(b["id"], "apron"), step)
        elif b.get("kind") in ("house", "yes"):
            r2 = rng(b["id"], "yard")
            if r2.random() < .34:
                _clothes_line(m, b, [p for p in others if p is not polys[b["id"]]], lane, bound, r2, lod)
            if r2.random() < .30 and lod == 0:
                _flower_bed(m, b, lane, bound, rng(b["id"], "flowers"), step)


def place(cell):
    """Grey waste containers, a bin and a bench beside each of the two bus stops.
    The shelter the furniture module puts at the mapped point stays untouched;
    this group sits a few metres further along the pavement."""
    sf = surfaces(cell)
    bx = D.cells[cell]["bounds"]
    clip = sbox(*bx).buffer(EDGE)
    pav = (sf.get("pavement"), sf.get("path_paved"), sf.get("cycleway"))
    hs = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    roads = [rr for rr in R.drivable() if not rr.get("tunnel") and not rr.get("bridge")]
    lines = [(R.line(rr), rr) for rr in roads]

    def on(k, x, y):
        g = sf.get(k)
        return g is not None and not g.is_empty and g.contains(Point(x, y))

    def zof(x, y):
        if any(on(k, x, y) for k in ("pavement", "path_paved", "cycleway")):
            return ground(x, y) + .13
        if on("path_unpaved", x, y):
            return ground(x, y) + .02
        return ground(x, y) + .06

    def free(x, y, margin=.35):
        pt = Point(x, y)
        return clip.contains(pt) and not hs.contains(pt) and not R.in_lane(x, y, margin)

    stops = [p for p in D.points.get("bus_stop", ()) if p["cell"] == cell]
    for p in stops:
        x, y = p["x"], p["y"]
        # direction of the street at the stop
        ln, _ = min(lines, key=lambda t: t[0].distance(Point(x, y)))
        t = ln.project(Point(x, y))
        p0, p1 = ln.interpolate(max(0, t - 3)), ln.interpolate(min(ln.length, t + 3))
        ang = math.degrees(math.atan2(p1.y - p0.y, p1.x - p0.x))
        r = rng(round(x), round(y), "wd")
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        # start past the shelter (which stands at the mapped point itself)
        q0 = (x + ca * 4.2, y + sa * 4.2)
        if not free(*q0, .5):
            q0 = R.push_out(x + ca * 4.2, y + sa * 4.2, .6) or q0
        n = 2 if r.random() < .7 else 3
        for i in range(n):
            xx, yy = q0[0] + ca * 1.7 * i, q0[1] + sa * 1.7 * i
            if not free(xx, yy):
                continue
            yield "furniture/container" if r.random() < .8 else "furniture/container_green", \
                xx, yy, zof(xx, yy), ang + r.uniform(-5, 5), 1.0
        for i in range(r.randrange(2)):                      # bags that did not fit in
            u, v = r.uniform(-1, 1.5 * n), r.choice((-1, 1)) * r.uniform(.8, 1.1)
            xx, yy = q0[0] + ca * u - sa * v, q0[1] + sa * u + ca * v
            if free(xx, yy, .3):
                yield "furniture/trashbag", xx, yy, zof(xx, yy), r.uniform(0, 360), r.uniform(.8, 1.1)
        # a bin a little further along, a bench on the other side of the shelter
        bx2, by2 = q0[0] + ca * (1.7 * n + 2.2), q0[1] + sa * (1.7 * n + 2.2)
        if free(bx2, by2):
            yield "furniture/bin_steel", bx2, by2, zof(bx2, by2), r.uniform(0, 360), 1.0
        sx, sy = x - ca * 4.6, y - sa * 4.6
        if any(on(k, sx, sy) for k in ("pavement", "path_paved")) and free(sx, sy, .5):
            yield "furniture/bench_iron", sx, sy, zof(sx, sy), ang + 180 + r.uniform(-6, 6), 1.0