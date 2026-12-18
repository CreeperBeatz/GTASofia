"""c02_18 - Fakulteta Southeast: a villa and garage-colony quarter on four quiet
residential streets (Дръстър, Елисейна, 313-та and an unnamed lane), 1930s-2000s
single-family houses with deep gardens, rows of garages behind the plots, a few
low shop pavilions, and one grass square with old trees at about (-1328, 2145).

What the generic modules leave empty here (no mapped lines, paths or areas):
  * gravel forecourts in front of the garages,
  * a worn dirt path across the grass square, with benches by the trees,
  * clothes lines in the back gardens,
  * small fenced vegetable plots,
  * transformer huts standing in front gardens between house and pavement.
Nothing goes into a traffic lane; every height comes from ground(x, y)."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

SOIL_DZ = .085            # worn path / apron above the terrain (yard surface itself is .06)
GRASS_DZ = .06

W_WOOD = ("#98826a", "#8b765e", "#a18d73")
CLOTH = ("#ddd8cc", "#c8ccd2", "#b9a68f", "#a68f8f")
METAL = "#8f9498"


# ---------------------------------------------------------------- helpers
def _cache(cell):
    if not hasattr(_cache, "d") or _cache.d[0] != cell:
        bs = D.in_cell("buildings", cell)
        sf = surfaces(cell)
        groundg = shapely.union_all([g for k in ("yard", "grass", "bare") if (g := sf.get(k)) is not None and not g.is_empty])
        roads = [(LineString(r["pts"]), float(r.get("width") or 6.0)) for r in D.in_cell("roads", cell)]
        btree = shapely.STRtree([Polygon(b.ring) for b in bs])
        _cache.d = (cell, bs, groundg, roads, Polygon(cell_box(cell)), btree)
    return _cache.d


def _free(cell, x, y, gap=0.0):
    """True where nothing is built and no car drives at x, y."""
    _, _, _, _, _, btree = _cache(cell)
    p = Point(x, y)
    if R.in_lane(x, y):
        return False
    for i in btree.query(p.buffer(gap), predicate="intersects"):
        if shapely.distance(btree.geometries[int(i)], p) < gap:
            return False
    return True


def _clear(cell, ring, gap=.3):
    """True where a whole footprint keeps clear of buildings and traffic lanes."""
    _, _, _, _, _, btree = _cache(cell)
    g = Polygon(ring)
    for i in btree.query(g.buffer(gap + .1), predicate="intersects"):
        if shapely.distance(btree.geometries[int(i)], g) < gap:
            return False
    return not any(R.in_lane(x, y) for x, y in ring)


def _road_near(cell, p):
    """(nearest road line, width, projected point) to a point."""
    _, _, _, roads, _, _ = _cache(cell)
    ln, w = min(roads, key=lambda rw: rw[0].distance(p))
    return ln, w, ln.interpolate(ln.project(p))


def _outward_normal(b, edge_i):
    """Unit normal of ring edge i pointing away from the building."""
    ring = b.ring
    p, q = ring[edge_i], ring[(edge_i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    n = (dy / L, -dx / L)
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    if Polygon(ring).contains(Point(mid[0] + n[0] * .4, mid[1] + n[1] * .4)):
        n = (-n[0], -n[1])
    return mid, n


# ---------------------------------------------------------------- pieces
def _apron(m, cell, b):
    """Gravel forecourt in front of a garage, kept inside its own yard."""
    e = b.main_edge()
    if not e:
        return
    mid, n = _outward_normal(b, e["i"])
    ring = b.ring
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    d = 5.5                                   # forecourt depth
    w = min(L + 1.0, 9.0)
    off = (L - w) / 2
    c = [(mid[0] + ux * off, mid[1] + uy * off),
         (mid[0] + ux * (off + w), mid[1] + uy * (off + w)),
         (mid[0] + ux * (off + w) + n[0] * d, mid[1] + uy * (off + w) + n[1] * d),
         (mid[0] + ux * off + n[0] * d, mid[1] + uy * off + n[1] * d)]
    r = rng(b.id, "apron")
    g = Polygon(c).intersection(_cache(cell)[2])
    if g.is_empty or g.area < 4:
        return
    m.drape("gravel", g, SOIL_DZ, 2.0, "#a8a094" if r.random() < .5 else "#9b9488")


def _clothesline(m, x, y, ang, r):
    """Two steel poles with a wire and often a sheet, in a back garden."""
    zg = ground(x, y) + GRASS_DZ
    L = 5.0
    ux, uy = math.cos(ang), math.sin(ang)
    for s in (-1, 1):
        px, py = x + s * L / 2 * ux, y + s * L / 2 * uy
        if R.in_lane(px, py):
            return
        m.tube("metal", [(px, py, zg), (px, py, zg + 2.2)], .035, 6, METAL)
    m.tube("metal_dark", [(x - L / 2 * ux, y - L / 2 * uy, zg + 2.15),
                          (x + L / 2 * ux, y + L / 2 * uy, zg + 2.15)], .012, 4, "#666c72")
    if r.random() < .65:                      # a sheet or two hanging
        for t0, wd in ((r.uniform(-.3, .1), r.uniform(1.2, 2.0)),):
            cx, cy = x + t0 * L * ux, y + t0 * L * uy
            m.quad("fabric", (cx - wd / 2 * ux, cy - wd / 2 * uy, zg + 2.1),
                   (cx + wd / 2 * ux, cy + wd / 2 * uy, zg + 2.1),
                   (cx + wd / 2 * ux, cy + wd / 2 * uy, zg + .95),
                   (cx - wd / 2 * ux, cy - wd / 2 * uy, zg + .95), r.choice(CLOTH))


def _plot(m, x, y, ang, r):
    """A small fenced vegetable plot: plank border, soil, three crop rows."""
    a, wd = 4.4, 3.0
    ux, uy = math.cos(ang), math.sin(ang)
    vx, vy = -uy, ux
    z = ground(x, y) + GRASS_DZ
    deg = math.degrees(ang)
    cor = [(x + su * a / 2 * ux + sv * wd / 2 * vx, y + su * a / 2 * uy + sv * wd / 2 * vy)
           for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.polygon("soil", cor, z + .02, color="#7d6a52")
    wc = r.choice(W_WOOD)
    for side in ((-1, 0, wd, deg + 90), (1, 0, wd, deg + 90), (0, -1, a, deg), (0, 1, a, deg)):
        su, sv, ln, rot = side
        cx = x + su * a / 2 * ux + sv * wd / 2 * vx
        cy = y + su * a / 2 * uy + sv * wd / 2 * vy
        m.box("wood", (cx, cy, z + .2), (ln, .07, .42), rot, wc)
    for k in (-1, 0, 1):                      # crop rows
        cx = x + k * .95 * vx
        cy = y + k * .95 * vy
        m.box("grass", (cx, cy, z + .18), (a - 1.0, .38, .3), deg, "#5c6f3e")


def _hut(m, x, y, ang, r):
    """Transformer hut: grey metal box on a concrete pad."""
    z = ground(x, y)
    m.box("concrete", (x, y, z + .08), (1.9, 1.5, .16), ang, "#b0aca3")
    m.box("metal_dark", (x, y, z + 1.15), (1.6, 1.2, 2.1), ang, r.choice(["#7d8288", "#6f7a80", "#8a8f93"]))
    ux, uy = math.cos(ang), math.sin(ang)                     # vent panel on one face
    vx, vy = -uy, ux
    m.quad("metal", (x - .55 * ux + .61 * vx, y - .55 * uy + .61 * vy, z + 1.7),
           (x + .55 * ux + .61 * vx, y + .55 * uy + .61 * vy, z + 1.7),
           (x + .55 * ux + .61 * vx, y + .55 * uy + .61 * vy, z + .5),
           (x - .55 * ux + .61 * vx, y - .55 * uy + .61 * vy, z + .5), "#5f6468")


def _square(m, cell):
    """Worn path across the big grass square, from street to street."""
    _, bs, groundg, roads, box, _ = _cache(cell)
    sf = surfaces(cell)
    g = sf.get("grass")
    if g is None:
        return
    parts = [q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > 800]
    if not parts:
        return
    sq = max(parts, key=lambda q: q.area)
    c = sq.centroid
    cp = Point(c)
    # nearest two different roads around the square, each point pulled off the carriageway
    ends, seen = [], []
    for k in range(16):
        a = k * math.pi / 8
        p = cp.buffer(min(70, math.hypot(*box.bounds[2:]) / 3)).exterior
        q = Point(c.x + 45 * math.cos(a), c.y + 45 * math.sin(a))
        ln, w = min(roads, key=lambda rw: rw[0].distance(q))
        if any(ln is s for s in seen):
            continue
        seen.append(ln)
        s = ln.project(q)
        ends.append(ln.interpolate(max(0.0, min(ln.length, s - (w / 2 + 1.2)))))
        if len(ends) == 2:
            break
    if len(ends) < 2 or ends[0].distance(ends[1]) < 20:
        return
    mid = LineString([ends[0], ends[1]]).interpolate(.5)
    line = LineString([ends[0], (mid.x + 3, mid.y - 2), ends[1]])
    m.drape("soil", line.buffer(1.15).intersection(sq), SOIL_DZ, 2.0)


# ---------------------------------------------------------------- entry
def build(cell, m, lod):
    if lod:
        return
    bs, groundg = _cache(cell)[1], _cache(cell)[2]
    box = _cache(cell)[4]
    g_in = groundg.buffer(-2.2)                       # keep clear of the garden fences
    houses = [b for b in bs if b.kind in ("house", "yes", "apartments")]
    # garage forecourts
    for b in bs:
        if b.kind in ("garage", "garages"):
            _apron(m, cell, b)
    # square path
    _square(m, cell)
    # garden life: clothes lines, plots, transformer huts
    n_line = n_plot = n_hut = 0
    for b in houses:
        r = rng(b.id, "yard")
        c = Point(b.centre)
        ln, w, rp = _road_near(cell, c)
        dx, dy = c.x - rp.x, c.y - rp.y
        d = math.hypot(dx, dy) or 1.0
        ux, uy = dx / d, dy / d                        # away from the street
        rad = .30 * math.hypot(b.box[0], b.box[1])     # house half-depth + garden strip
        r2 = rng(b.id, "yard2")
        ang = math.atan2(uy, ux) + (math.pi / 2 if r2.random() < .5 else 0)
        ax, ay = math.cos(ang), math.sin(ang)
        vx, vy = -ay, ax
        placed = False
        for depth in (3.5, 6.0, 8.5):                  # a few candidate back-garden spots
            bx, by = c.x + ux * (rad + depth), c.y + uy * (rad + depth)
            if not (g_in.contains(Point(bx, by)) and box.buffer(-3).contains(Point(bx, by))):
                continue
            line_ring = [(bx + su * 2.7 * ax + sv * .6 * vx, by + su * 2.7 * ay + sv * .6 * vy)
                         for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            plot_ring = [(bx + su * 2.3 * ax + sv * 1.6 * vx, by + su * 2.3 * ay + sv * 1.6 * vy)
                         for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            if n_line < 14 and r.random() < .34 and _clear(cell, line_ring, 1.2):
                _clothesline(m, bx, by, ang, rng(b.id, "line"))
                n_line += 1
            elif n_plot < 10 and r.random() < .30 and _clear(cell, plot_ring, .6):
                _plot(m, bx, by, ang, rng(b.id, "plot"))
                n_plot += 1
            placed = True
            break
        # transformer hut in the front garden
        if n_hut < 4:
            e = b.main_edge()
            if e and e.get("road_dist", 99) < 25 and r.random() < .10:
                mid, n = _outward_normal(b, e["i"])
                hx, hy = mid[0] + n[0] * 3.2, mid[1] + n[1] * 3.2
                ring = [(hx + su * 1.0 * n[0] + sv * .8 * -n[1], hy + su * 1.0 * n[1] + sv * .8 * n[0])
                        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                if groundg.contains(Point(hx, hy)) and box.buffer(-3).contains(Point(hx, hy)) and _clear(cell, ring):
                    _hut(m, hx, hy, math.atan2(n[1], n[0]) + math.pi / 2, rng(b.id, "hut"))
                    n_hut += 1


def place(cell):
    """Benches and a bin under the trees of the grass square."""
    _, bs, groundg, roads, box, _ = _cache(cell)
    sf = surfaces(cell)
    g = sf.get("grass")
    if g is None:
        return
    parts = [q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > 800]
    if not parts:
        return
    sq = max(parts, key=lambda q: q.area)
    c = sq.centroid
    trees = [t for t in D.points.get("tree", []) if sq.buffer(15).contains(Point(t["x"], t["y"]))]
    chosen = []
    for t in sorted(trees, key=lambda t: -float(t.get("h") or 8)):
        if all(math.hypot(t["x"] - o["x"], t["y"] - o["y"]) > 7 for o in chosen):
            chosen.append(t)
        if len(chosen) >= 3:
            break
    for t in chosen:
        tx, ty = t["x"], t["y"]
        dx, dy = c.x - tx, c.y - ty
        d = math.hypot(dx, dy) or 1
        bx, by = tx + dx / d * 2.0, ty + dy / d * 2.0
        if not box.contains(Point(bx, by)) or R.in_lane(bx, by):
            continue
        yield "furniture/bench", bx, by, ground(bx, by) + GRASS_DZ, math.degrees(math.atan2(-dy, -dx)) + 90, 1.0
    # a waste bin where the path meets the biggest tree
    if chosen:
        t = chosen[0]
        bx, by = t["x"] + 1.2, t["y"] + 1.2
        if box.contains(Point(bx, by)) and not R.in_lane(bx, by):
            yield "furniture/bin_steel", bx, by, ground(bx, by) + GRASS_DZ, 0, 1.0