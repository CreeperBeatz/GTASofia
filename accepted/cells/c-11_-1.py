"""c-11_-1, Knyazhevo north-east: the warren of small streets between Sirna reka and Bozhentsi
(Sirna, Polk. Stoyno Bachiyski, Bozhentsi, Kapka, Rosyanka, Dobrovolets, Zvezditsa).
Former village, built up with self-built houses of the 50s-90s, garage rows behind the plots,
small flat boxes of the 60s-80s and two 1992 blocks; the Tankisto restaurant sits on Bachiyski.

What the generic modules leave empty, filled here:
  - worn dirt paths from each house gate across the yard to the pavement,
  - gravel aprons and dirt tracks in front of the garage rows,
  - clothes lines in the back yards, small plots fenced with low wire,
  - one transformer cabinet by the flats of Kapka,
  - waste containers by the two 1992 blocks (and the restaurant when a street-side spot allows),
    benches, picnic tables, garden fruit trees.
Nothing in a traffic lane, nothing inside a building, every height from ground(x, y).
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-11_-1"
BOX = cell_box(CELL)

_SF = None
_BS = None
_RDS = None

def _init():
    global _SF, _BS, _RDS
    if _SF is None:
        _SF = surfaces(CELL)
        _BS = [b for b in D.buildings if BOX.buffer(45).contains(Point(b.centre[0], b.centre[1]))]
        _RDS = []
        for r in D.roads:
            ln = LineString([p[:2] for p in r["pts"]])
            if BOX.buffer(30).intersects(ln):
                _RDS.append((ln, r))

def _cls(x, y):
    p = Point(x, y)
    for k, g in _SF.items():
        if g is not None and shapely.covers(g, p):
            return k
    return None

def _road_near(x, y):
    """(nearest road line, distance, point on it, direction degrees of that road)."""
    p = Point(x, y)
    best = None
    for ln, r in _RDS:
        d = ln.distance(p)
        if best is None or d < best[1]:
            q = ln.interpolate(ln.project(p))
            best = (ln, d, (q.x, q.y), r)
    ln, d, q, r = best
    # direction of the road at the closest point: along its segment
    s = ln.project(Point(x, y))
    s0 = max(0, s - 1.5); s1 = min(ln.length, s + 1.5)
    p0, p1 = ln.interpolate(s0), ln.interpolate(s1)
    ang = math.degrees(math.atan2(p1.y - p0.y, p1.x - p0.x))
    return ln, d, q, ang

def _in_building(x, y, gap=.0):
    p = Point(x, y)
    for b in _BS:
        poly = shapely.Polygon(b.ring)
        if shapely.distance(poly.exterior, p) < gap or poly.contains(p):
            return True
    return False

OK_YARD = ("yard", "grass", "bare")

def _walk(x, y, dx, dy, stop, n=24, step=.5):
    """Walk from (x,y) along (dx,dy) in .5 m steps while cls(x,y) in stop and not inside a building;
    returns (points reached including the first, reached the street edge)."""
    pts = [(x, y)]
    reached = False
    for i in range(n):
        nx, ny = x + dx * step, y + dy * step
        if not BOX.buffer(-1).contains(Point(nx, ny)):
            break
        c = _cls(nx, ny)
        if c not in stop:
            reached = c in ("pavement", "path_paved", "carriageway")   # ran into the footway
            break
        if _in_building(nx, ny, .3):
            break
        if R.in_lane(nx, ny, .2):
            break
        x, y = nx, ny
        pts.append((x, y))
    return pts, reached

def _path(m, pts, wd, mat, dz, col=None):
    """A worn strip: line through pts buffered, draped on the terrain."""
    if len(pts) < 2:
        return
    ln = LineString(pts).simplify(.3)
    if ln.length < 1.2:
        return
    g = ln.buffer(wd, cap_style=2, join_style=2).intersection(BOX)
    if g.is_empty:
        return
    m.drape(mat, g, dz, 2.0, col)

# ------------------------------------------------------------------ worn paths house -> street
def _paths(m, lod):
    r = rng(CELL, "paths")
    cand = []
    for b in _BS:
        if b.cell != CELL:
            continue
        k = b.get("kind") or ""
        if k in ("garage", "garages", "restaurant", "retail", "industrial", "shed"):
            continue
        if b.area < 55:
            continue
        e = b.main_edge()
        if not e or e.get("road_dist", 99) > 26:
            continue
        i = e["i"]
        p0, p1 = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        nx, ny = e["normal"]
        sx, sy = mx + nx * .5, my + ny * .5
        _ln, d, q, _ang = _road_near(sx, sy)
        vx, vy = q[0] - sx, q[1] - sy
        vl = math.hypot(vx, vy)
        if vl < 1.5:
            continue
        dx, dy = vx / vl, vy / vl
        if dx * nx + dy * ny < .1:                       # street is behind this wall
            continue
        # wander a little, like a path worn by feet rather than ruled
        pts = [(sx, sy)]
        x, y = sx, sy
        a = math.atan2(dy, dx)
        reached = False
        for _ in range(16):
            a += r.uniform(-.22, .22)
            nx2, ny2 = x + math.cos(a) * .6, y + math.sin(a) * .6
            c = _cls(nx2, ny2)
            if not BOX.buffer(-1).contains(Point(nx2, ny2)) or _in_building(nx2, ny2, .3) or R.in_lane(nx2, ny2, .2):
                break
            if c not in OK_YARD:
                reached = c in ("pavement", "path_paved", "carriageway")   # ran into the footway
                break
            x, y = nx2, ny2
            pts.append((x, y))
        # only a path that really reaches the street edge; no stubs ending in the grass
        _ln2, d2, _q2, _a2 = _road_near(*pts[-1])
        if len(pts) >= 3 and (reached or d2 < 3.5):
            cand.append(((sx, sy), pts))
    # spread over the whole cell: keep paths whose gate is 22 m from the ones before
    kept, kept_pts = 0, []
    for (sx, sy), pts in cand:
        if kept >= 24:
            break
        if all(math.hypot(sx - kx, sy - ky) > 22 for kx, ky in kept_pts):
            _path(m, pts, .5, "soil", .09)     # above the terrain's grass_dry (+.06) so it stays visible
            kept_pts.append((sx, sy))
            kept += 1

# ------------------------------------------------------------------ garage rows: gravel apron + dirt track
def _garages(m, lod):
    for b in _BS:
        if b.cell != CELL:
            continue
        k = b.get("kind") or ""
        if k not in ("garage", "garages"):
            continue
        # the edge facing a street, longest of the free ones
        es = [e for e in b.edges if e.get("road_dist", 99) < 40 and e["party"] < .5]
        if not es:
            continue
        e = max(es, key=lambda e: e["len"])
        i = e["i"]
        p0, p1 = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        nx, ny = e["normal"]
        L = e["len"]
        # apron: rectangle in front of the doors
        a0 = (p0[0] + nx * .2, p0[1] + ny * .2)
        a1 = (p1[0] + nx * .2, p1[1] + ny * .2)
        a2 = (p1[0] + nx * 3.6, p1[1] + ny * 3.6)
        a3 = (p0[0] + nx * 3.6, p0[1] + ny * 3.6)
        g = shapely.Polygon([a0, a1, a2, a3]).intersection(BOX)
        if not g.is_empty and g.area > 4:
            m.drape("gravel", g, .09, 2.0)     # above the terrain surfaces (+.035..+.06)
        # a dirt track from the apron towards the street, only if it really reaches it
        mx, my = (a0[0] + a1[0]) / 2 + nx * 3.6, (a0[1] + a1[1]) / 2 + ny * 3.6
        _ln, d, q, _ang = _road_near(mx, my)
        if d > 2.5:
            vx, vy = q[0] - mx, q[1] - my
            vl = math.hypot(vx, vy) or 1
            pts, reached = _walk(mx, my, vx / vl, vy / vl, ("yard", "grass", "bare", "gravel"), 14, .6)
            _ln2, d2, q2, _a2 = _road_near(*pts[-1])
            if reached or d2 < 3.5:
                _path(m, pts, .9, "soil", .09)

# ------------------------------------------------------------------ clothes lines in the back yards
CLOTH = ["#d8d4c8", "#b9c4cc", "#c9a29a", "#93a7b5", "#d6c9a8", "#b04f43"]

def _line_at(m, x, y, ang):
    r = rng(round(x * 3), round(y * 3), "line")
    zg = ground(x, y)
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    half = r.uniform(2.2, 3.0)
    p0 = (x - ca * half, y - sa * half)
    p1 = (x + ca * half, y + sa * half)
    h = 2.15
    for p in (p0, p1):
        m.tube("metal", [(p[0], p[1], ground(p[0], p[1]) - .05), (p[0], p[1], ground(p[0], p[1]) + h)], .03, 4, "#8f9498")
    z0, z1 = ground(*p0) + h, ground(*p1) + h
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (z0 + z1) / 2 - .12)
    m.tube("metal_dark", [(p0[0], p0[1], z0), mid, (p1[0], p1[1], z1)], .008, 3, "#4a4d50")
    for k in range(r.randint(2, 4)):
        t = (k + .5) / r.uniform(2.4, 4.0)
        if t > .95:
            break
        cx, cy = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        cz = z0 + (z1 - z0) * t - .12 * (1 - abs(2 * t - 1))
        wdt, hgt = r.uniform(.7, 1.3), r.uniform(1.0, 1.5)
        sway = r.uniform(-.12, .12)
        m.quad("fabric", (cx - ca * wdt / 2, cy - sa * wdt / 2, cz),
               (cx + ca * wdt / 2, cy + sa * wdt / 2, cz),
               (cx + ca * wdt / 2 + sway, cy + sa * wdt / 2 + sway, cz - hgt),
               (cx - ca * wdt / 2 + sway, cy - sa * wdt / 2 + sway, cz - hgt),
               r.choice(CLOTH))

def _line_clear(x, y, ang, half):
    """The whole clothes line (poles, wire, hanging cloth) clear of buildings, lanes and the cell edge?"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for t in (-1.0, -.75, -.5, -.25, 0, .25, .5, .75, 1.0):
        for side in (-.8, 0, .8):
            px, py = x + ca * half * t - sa * side, y + sa * half * t + ca * side
            if not BOX.buffer(-1).contains(Point(px, py)) or _cls(px, py) not in OK_YARD \
                    or _in_building(px, py, .6) or R.in_lane(px, py, .3):
                return False
    return True

def _clothes(m, lod):
    r = rng(CELL, "lines")
    n = 0
    for b in _BS:
        if b.cell != CELL or n >= 7:
            continue
        if b.area < 80 or (b.get("kind") or "") in ("garage", "garages", "industrial"):
            continue
        if r.random() > .45:
            continue
        cx, cy = b.centre[0], b.centre[1]
        _ln, d, q, ang = _road_near(cx, cy)
        # away from the street, into the yard
        vx, vy = cx - q[0], cy - q[1]
        vl = math.hypot(vx, vy) or 1
        vx, vy = vx / vl, vy / vl
        found = None
        for off in range(6, 18, 2):
            for da in (0, .4, -.4, .8, -.8):
                x, y = cx + math.cos(math.atan2(vy, vx) + da) * off, cy + math.sin(math.atan2(vy, vx) + da) * off
                if _cls(x, y) in OK_YARD and not _in_building(x, y, 1.2) and not R.in_lane(x, y, .5) \
                        and _line_clear(x, y, ang + 90 + da * 57 + r.uniform(-25, 25), 3.0):
                    found = (x, y, ang + 90 + da * 57 + r.uniform(-25, 25))
                    break
            if found:
                break
        if found:
            _line_at(m, found[0], found[1], found[2])
            n += 1

# ------------------------------------------------------------------ small plots fenced with low wire
def _plot(m, x, y, ang, w, d):
    r = rng(round(x), round(y), "plot")
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    P = lambda u, v: (x + ca * u - sa * v, y + sa * u + ca * v)
    corners = [P(-w / 2, -d / 2), P(w / 2, -d / 2), P(w / 2, d / 2), P(-w / 2, d / 2)]
    gate = r.randrange(4)
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        n = max(2, int(math.dist(a, b) / 2.0))
        for k in range(n + 1):
            if i == gate and k == n // 2:
                continue
            t = k / n
            px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            zg = ground(px, py)
            m.box("wood", (px, py, zg + .5), (.06, .06, 1.0), 0, "#8b765e", bottom=False)
        for hgt in (.45, .85):
            pts = []
            for k in range(n + 1):
                t = k / n
                px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                pts.append((px, py, ground(px, py) + hgt))
            m.tube("metal_dark", pts, .006, 3, "#565b60")
    # a couple of tyres and a shrub inside
    for k in range(r.randint(1, 3)):
        px, py = P(r.uniform(-w / 2 + .6, w / 2 - .6), r.uniform(-d / 2 + .6, d / 2 - .6))
        zg = ground(px, py)
        m.prism("rubber", [(px + .33 * math.cos(t * math.pi / 8), py + .33 * math.sin(t * math.pi / 8)) for t in range(16)],
                zg + .02, zg + .2, color="#3a3a38")
        m.prism("flat", [(px + .17 * math.cos(t * math.pi / 8), py + .17 * math.sin(t * math.pi / 8)) for t in range(16)],
                zg + .2, zg + .21, color="#6a675f")

def _plot_clear(x, y, ang, w, d):
    """Every post, wire and tyre of the fenced plot clear of buildings, lanes and the cell edge?"""
    r = rng(round(x), round(y), "plot")
    _ = r.randrange(4)                     # same draw order as _plot (gate side)
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    P = lambda u, v: (x + ca * u - sa * v, y + sa * u + ca * v)
    corners = [P(-w / 2, -d / 2), P(w / 2, -d / 2), P(w / 2, d / 2), P(-w / 2, d / 2)]
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        n = max(2, int(math.dist(a, b) / 2.0))
        for k in range(n + 1):
            t = k / n
            px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if not BOX.buffer(-1).contains(Point(px, py)) or _cls(px, py) not in OK_YARD \
                    or _in_building(px, py, .6) or R.in_lane(px, py, .3):
                return False
    for k in range(r.randint(1, 3)):
        px, py = P(r.uniform(-w / 2 + .6, w / 2 - .6), r.uniform(-d / 2 + .6, d / 2 - .6))
        if not BOX.buffer(-1).contains(Point(px, py)) or _cls(px, py) not in OK_YARD \
                or _in_building(px, py, .6) or R.in_lane(px, py, .3):
            return False
    return True

def _plots(m, lod):
    r = rng(CELL, "plots")
    n = 0
    for b in _BS:
        if b.cell != CELL or n >= 3:
            continue
        if b.area < 90 or r.random() > .3:
            continue
        cx, cy = b.centre[0], b.centre[1]
        _ln, d, q, ang = _road_near(cx, cy)
        vx, vy = cx - q[0], cy - q[1]
        vl = math.hypot(vx, vy) or 1
        found = None
        for off in range(7, 20, 2):
            for da in (0, .5, -.5, 1.0, -1.0):
                a = math.atan2(vy, vx) + da
                w, d = r.uniform(4.5, 6.5), r.uniform(3.2, 4.2)
                x, y = cx + math.cos(a) * off, cy + math.sin(a) * off
                if _plot_clear(x, y, a, w, d):
                    found = (x, y, a, w, d)
                    break
            if found:
                break
        if found:
            _plot(m, found[0], found[1], found[2], found[3], found[4])
            n += 1

# ------------------------------------------------------------------ one transformer cabinet by the Kapka flats
def _transformer(m, lod):
    r = rng(CELL, "tx")
    # scan the yard near the cluster of small flats south of Kapka
    best = None
    for gx in range(-3975, -3945, 3):
        for gy in range(-1670, -1640, 3):
            if _cls(gx, gy) in OK_YARD and not _in_building(gx, gy, 2.0) and not R.in_lane(gx, gy, 1.0):
                best = (gx + r.uniform(-.8, .8), gy + r.uniform(-.8, .8))
                break
        if best:
            break
    if best is None:
        return
    x, y = best
    zg = ground(x, y)
    ang = r.uniform(0, 180)
    m.box("concrete", (x, y, zg + .08), (1.5, 1.1, .16), ang, "#a9a59b")
    m.box("metal", (x, y, zg + .85), (1.25, .85, 1.4), ang, "#7f8a80")
    m.box("metal_dark", (x, y, zg + 1.58), (1.4, 1.0, .08), ang, "#5c6660")

# ------------------------------------------------------------------ entry points
def build(cell, m, lod):
    if cell != CELL:
        return
    _init()
    _paths(m, lod)
    _garages(m, lod)
    if lod == 0:
        _clothes(m, lod)
        _plots(m, lod)
        _transformer(m, lod)

def place(cell):
    if cell != CELL:
        return
    _init()
    r = rng(CELL, "props")

    def z_at(x, y):
        c = _cls(x, y)
        return ground(x, y) + (.13 if c in ("pavement", "path_paved") else .05 if c in ("yard", "grass", "bare") else 0.0)

    def ok(x, y, gap=.8):
        return (not R.in_lane(x, y, .4)) and _cls(x, y) in ("yard", "grass", "pavement", "path_paved", "parking") \
            and not _in_building(x, y, gap) and BOX.buffer(-2).contains(Point(x, y))

    # ---- waste containers: beside the two 1992 blocks and by the restaurant,
    #      on the spot nearest a street that is out of the lane and clear of buildings
    def edge_spots(b, gap=1.2, step_list=(1.5, 2.5, 4.0, 6.0)):
        out = []
        for e in b.edges:
            if e.get("party", 0) > .5:
                continue
            i = e["i"]
            p0, p1 = b.ring[i], b.ring[(i + 1) % len(b.ring)]
            ex, ey = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(ex, ey) or 1
            nx, ny = e["normal"]
            for step in step_list:
                for along in (-8, -6, -4, -2, 0, 2, 4, 6, 8):
                    if abs(along) > L / 2 + 2:
                        continue
                    x = (p0[0] + p1[0]) / 2 + nx * step + ex / L * along
                    y = (p0[1] + p1[1]) / 2 + ny * step + ey / L * along
                    if ok(x, y, gap):
                        _ln, d, q, ang = _road_near(x, y)
                        out.append((d, x, y, ang))
        out.sort(key=lambda t: t[0])
        return out

    for bid in ("w442498253", "w442498255", "w442498245"):
        b = next((b for b in _BS if b.id == bid), None)
        if b is None:
            continue
        spots = edge_spots(b)
        if not spots:
            continue
        d, x, y, ang = spots[0]
        if bid == "w442498245" and d > 12:      # no street-side spot: leave the frontage alone
            continue
        ca = math.cos(math.radians(ang))
        sa = math.sin(math.radians(ang))
        for k in range(2):                       # two containers side by side along the street
            xx, yy = x + ca * 1.8 * k, y + sa * 1.8 * k
            if ok(xx, yy, 1.2):
                yield "furniture/container", xx, yy, z_at(xx, yy), ang + r.uniform(-5, 5), 1.0
        bx, by = x - ca * 1.6, y - sa * 1.6
        if ok(bx, by, 1.0):
            yield "furniture/bin_steel", bx, by, z_at(bx, by), r.uniform(0, 360), 1.0

    # ---- benches: one under the limes on Sirna, one at the east end of Bozhentsi
    for (bx, by) in ((-3852, -1668), (-3812, -1782)):
        _ln, d, q, ang = _road_near(bx, by)
        # nudge from the road point away from the lane centre towards the pavement
        vx, vy = bx - q[0], by - q[1]
        vl = math.hypot(vx, vy) or 1
        for off in (.8, 1.6, 2.6, 3.8):
            x, y = q[0] + vx / vl * off, q[1] + vy / vl * off
            if ok(x, y, .5) and _cls(x, y) in ("pavement", "path_paved", "grass", "yard"):
                yaw = math.degrees(math.atan2(q[1] - y, q[0] - x))    # faces the street
                yield "furniture/bench_iron", x, y, z_at(x, y), yaw, 1.0
                break

    # ---- picnic tables: one at the garage row on Kapka, one in the courtyard behind w442498255
    for (tx, ty) in ((-3984, -1614), (-3864, -1626)):
        for rad in (2, 3, 4, 5):
            for a in range(0, 360, 45):
                x = tx + math.cos(math.radians(a)) * rad
                y = ty + math.sin(math.radians(a)) * rad
                if ok(x, y, 1.2) and _cls(x, y) in ("pavement", "yard", "grass"):
                    yield "furniture/picnic_table", x, y, z_at(x, y), r.uniform(0, 180), 1.0
                    break
            else:
                continue
            break

    # ---- young fruit trees in three gardens, spread over the cell (45 m apart)
    n = 0
    placed = []
    for b in _BS:
        if b.cell != CELL or n >= 3:
            continue
        if b.area < 90:
            continue
        cx, cy = b.centre[0], b.centre[1]
        _ln, d, q, ang = _road_near(cx, cy)
        vx, vy = cx - q[0], cy - q[1]
        vl = math.hypot(vx, vy) or 1
        for off in range(5, 16, 2):
            x, y = cx + vx / vl * off, cy + vy / vl * off
            if ok(x, y, 1.6) and _cls(x, y) in ("yard", "grass") \
                    and all(math.hypot(x - px, y - py) > 45 for px, py in placed):
                yield "trees/fruit", x, y, z_at(x, y), r.uniform(0, 360), r.uniform(.75, 1.0)
                placed.append((x, y))
                n += 1
                break