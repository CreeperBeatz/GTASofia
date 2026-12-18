"""c40_13: low-house quarter north of the park (Зора / Калиманци / Георги Обретенов).
What the generic modules leave empty: worn door-to-pavement paths people really take,
clothes lines and a small fenced garden in the yards, a shortcut from the parking to the
bus stop, benches and bins where people stand anyway. All heights from ground(x, y)."""
import math
import shapely
from shapely.geometry import Polygon, Point, LineString, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

BOX = None
S = {}
BIDS = None


def _setup(cell):
    global BOX, S, BIDS
    if BIDS != cell:
        BOX = cell_box(cell)
        S = surfaces(cell)
        BIDS = [b for b in D.in_cell("buildings", cell) if b.area < 400]
    return S


def _cls(x, y):
    for k, g in S.items():
        if g.contains(Point(x, y)):
            return k
    return None


def _door(b):
    """World x, y of the front door (mapped entrance, else main edge midpoint)."""
    ring = b.ring
    ed = b.entrances or []
    if ed:
        e = ed[0]
        i = e["edge"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q) or 1.0
        a = max(0.0, min(L, e.get("at") or L / 2))
        return (p[0] + (q[0] - p[0]) * a / L, p[1] + (q[1] - p[1]) * a / L)
    me = b.main_edge()
    if me:
        i = me["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    cx, cy = b.centre
    return cx, cy


LANE = None


def _lane():
    """Union of the drivable carriageways (plus a hand-width), so paths stop at the kerb."""
    global LANE
    if LANE is None:
        near = BOX.buffer(30)
        LANE = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .1, cap_style=2)
                                  for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
                                 or [shapely.Point(1e9, 1e9)])
    return LANE


def _path(m, a, b, w, mat, dz, step=2.0, clip=True):
    """Worn / paved strip a-b, kept inside the cell; clipped where it would meet a lane."""
    g = LineString([a, b]).buffer(w, cap_style=2, join_style=2).intersection(BOX)
    if g.is_empty or g.area < 1:
        return
    mx = (a[0] + b[0]) / 2
    my = (a[1] + b[1]) / 2
    if R.in_lane(mx, my, .3) or R.in_lane(a[0], a[1], .2):
        return                      # a trail that crosses the road is not a trail
    if clip:
        g = g.difference(_lane())
    if g.is_empty or g.area < 1:
        return
    m.drape(mat, g, dz, step)


def _build(cell, m, lod):
    S = _setup(cell)
    if lod >= 2:
        return
    pav = S.get("pavement")
    bpolys = [Polygon(b.ring) for b in BIDS]
    crosser = unary_union(bpolys) if bpolys else None

    # ---- worn door-to-pavement paths (the diagonal cuts across the grass)
    if lod == 0 and pav is not None:
        for b in BIDS:
            r = rng(b.id, "path")
            if r.random() > .65:
                continue
            if (b.kind or "") not in ("house", "apartments", "yes") or (b.levels or 1) > 3:
                continue
            dx, dy = _door(b)
            # nearest point of the pavement edge to stand the path on
            near = nearest_points(Point(dx, dy), pav.boundary)[1]
            px, py = near.x, near.y
            if math.dist((dx, dy), (px, py)) > 26:
                continue
            mid = shapely.LineString([(dx, dy), (px, py)]).interpolate(.5)
            if crosser is not None and crosser.contains(mid):
                continue
            _path(m, (dx, dy), (px, py), .55, "soil", .09, 2.0)

    if lod == 0:
        _yards(cell, m)
        # ---- worn shortcut: parking (east) over the grass to the footway / crossing
        pk = S.get("parking")
        if pk is not None:
            r = rng("c40_13", "parkpath")
            for k in range(3):
                p = pk.representative_point()
                tx, ty = p.x + r.uniform(-30, 30), p.y + r.uniform(-25, 25)
                if _cls(tx, ty) in ("grass", "yard", "bare", None):
                    _path(m, (p.x, p.y), (tx, ty), .6, "soil", .09, 2.0)


def _open(pts, margin=.4):
    """True if every point is open ground (no building, no lane) with margin."""
    for x, y in pts:
        if _cls(x, y) not in ("grass", "yard", "bare"):
            return False
        if R.in_lane(x, y, margin):
            return False
    return True


def _rect_pts(x, y, L, Wd, grow=0.0):
    """Corners, edge midpoints and centre of a rectangle (plus tyre spots)."""
    h, w = L / 2 + grow, Wd / 2 + grow
    c = [(x - h, y - w), (x + h, y - w), (x + h, y + w), (x - h, y + w)]
    mid = [(x, y - w), (x + h, y), (x, y + w), (x - h, y)]
    return c + mid + [(x, y)]


def _yards(cell, m):
    """Clothes lines + one small fenced garden with tyre planters and soil ridges."""
    byid = {b.id: b for b in BIDS}
    # clothes line in the side yard of two houses: whole 4 m span must be free
    for bid in ("w251322603", "w251469138"):
        b = byid.get(bid)
        if b is None:
            continue
        cx, cy = b.centre
        for ang in range(0, 360, 45):
            x = cx + 9 * math.cos(math.radians(ang))
            y = cy + 9 * math.sin(math.radians(ang))
            a = math.radians(ang + 90)
            pts = [(x + s * 2.3 * math.cos(a), y + s * 2.3 * math.sin(a)) for s in (-1, 0, 1)]
            if _open(pts):
                _clothes_line(m, x, y, ang + 90)
                break
    # fenced kitchen garden with tyres beside Зора 3: first fully free spot wins
    b = byid.get("w251322603")
    if b is not None:
        cx, cy = b.centre
        for dx, dy in ((2, 12), (-14, 6), (4, 12), (2, 16), (6, 18), (-9, 2)):
            gx, gy = cx + dx, cy + dy
            if _open(_rect_pts(gx, gy, 7.8, 5.8, grow=.6)):
                _garden(m, gx, gy, 7, 5)
                break


def _clothes_line(m, x, y, rot):
    """Two steel poles, cross bar and two sagging-free lines at 1.8 m."""
    a = math.radians(rot)
    u = (math.cos(a), math.sin(a))
    v = (-u[1], u[0])
    z = float(ground(x, y))
    for s in (-2.0, 2.0):
        px, py = x + u[0] * s, y + u[1] * s
        m.tube("metal", [[px, py, z], [px, py, z + 1.9]], .03, 5, "#8b8f92")
    for h in (1.75, 1.35):
        m.tube("metal", [[x - u[0] * 2, y - u[1] * 2, z + h], [x + u[0] * 2, y + u[1] * 2, z + h]], .008, 4, "#a9adaf")
    # a couple of hung cloths (muted fabric)
    for s, c in ((-.9, "#c8c2b4"), (.4, "#8f9aa5")):
        px, py = x + u[0] * s, y + u[1] * s
        m.quad("fabric", [px - v[0] * .35, py - v[1] * .35, z + 1.7], [px + v[0] * .35, py + v[1] * .35, z + 1.7],
               [px + v[0] * .35 + u[0] * .02, py + v[1] * .35 + u[1] * .02, z + 1.15],
               [px - v[0] * .35 + u[0] * .02, py - v[1] * .35 + u[1] * .02, z + 1.15], c)


def _garden(m, x, y, L, Wd):
    """Low wire fence on wooden posts + 3 tyres + 3 soil ridges with green rows."""
    z = float(ground(x, y))
    rr = rng(x, y, "garden")
    corners = [(x - L / 2, y - Wd / 2), (x + L / 2, y - Wd / 2), (x + L / 2, y + Wd / 2), (x - L / 2, y + Wd / 2)]
    pts = []
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        n = max(2, round(math.dist(p, q) / 2.2))
        for k in range(n):
            a, b = k / n, (k + 1) / n
            px, py = p[0] + (q[0] - p[0]) * a, p[1] + (q[1] - p[1]) * a
            pts.append((px, py))
            zz = float(ground(px, py))
            m.box("wood", (px, py, zz + .45), (.07, .07, .9), 0, rr.choice(["#8a7a62", "#7c6d55", "#948468"]))
    for i in range(len(pts)):
        p, q = pts[i], pts[(i + 1) % len(pts)]
        for h in (.75, .45):
            m.tube("metal", [[p[0], p[1], z + h], [q[0], q[1], z + h]], .006, 4, "#8f9294")
    # soil ridges inside
    for k in range(3):
        yy = y - Wd / 2 + 1.2 + k * 1.3
        g = sbox(x - L / 2 + .6, yy - .25, x + L / 2 - .6, yy + .25)
        m.drape("soil", g, .12, 1.0)
        m.drape("grass_dry", g.buffer(-.15), .16, 1.0)   # young rows, dry-green
    # tyres at two corners
    for (tx, ty) in ((x - L / 2 - .4, y - Wd / 2 - .4), (x + L / 2 + .3, y + Wd / 2 + .5)):
        zz = float(ground(tx, ty))
        m.revolve("rubber", [(.32, 0), (.36, .12), (.30, .26), (.26, .3)], (tx, ty, zz), sides=10, color="#4a4744")


def place(cell):
    """Extra furniture where the generic props module finds nothing: benches under the
    park trees, bins at the parking and the bus stops."""
    S = _setup(cell)
    r = rng("c40_13", "place")
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    out = []
    # benches: pick spread-out trees near the park paths, stand a bench 1.6 m beside
    chosen = 0
    for p in trees:
        if chosen >= 4:
            break
        x, y = p["x"], p["y"]
        if not (6200 < x < 6400 and 1000 < y < 1120):      # south park half
            continue
        if R.in_lane(x, y, .5):
            continue
        a = r.uniform(0, 360)
        bx, by = x + 1.8 * math.cos(math.radians(a)), y + 1.8 * math.sin(math.radians(a))
        if _cls(bx, by) not in ("grass", "yard", "bare", "path_paved"):
            continue
        if R.in_lane(bx, by, .4):
            continue
        z = float(ground(bx, by)) + .06
        out.append(("furniture/bench_iron", bx, by, z, math.degrees(math.atan2(y - by, x - bx)), 1.0))
        chosen += 1
    # bins at the parking lot and by the footway
    pk = S.get("parking")
    if pk is not None:
        p = pk.representative_point()
        for k in range(2):
            bx, by = p.x + 6 - k * 12, p.y - 4
            if _cls(bx, by) in ("parking", "pavement", "grass", None) and not R.in_lane(bx, by, .3):
                out.append(("furniture/bin_steel", bx, by, float(ground(bx, by)) + .02, r.uniform(0, 360), 1.0))
    for p in D.points.get("bus_stop", []):
        if p["cell"] != cell:
            continue
        bx, by = p["x"] + 1.2, p["y"]
        if not R.in_lane(bx, by, .2):
            out.append(("furniture/bin_steel", bx, by, float(ground(bx, by)) + .13, 0, 1.0))
    return iter(out)


def build(cell, m, lod):
    _build(cell, m, lod)