"""Gorna banya south-west (c-16_02): the villa gardens between the winding streets.

Yard life behind and beside the houses: worn dirt paths from the street gate to the
front door, gate posts flanking them, clothes lines, tilled beds with bushes, wood
piles and short low fences. Everything stands on free ground (yard/grass/bare) and
never in a traffic lane or inside a building. Heights from ground(x, y).
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48", "#c8c0b0"]      # faded village paint


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    """surfaces + the polygon everything may stand on (yards, grass, bare ground minus roads and wood)."""
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved"))
    free = U(("yard", "grass", "bare")).difference(blocked).difference(sf.get("wood") or shapely.Polygon())
    free = free.intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


def _long_edge(poly):
    c = list(poly.minimum_rotated_rectangle.exterior.coords)
    best = None
    for i in range(len(c) - 1):
        dx, dy = c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]
        L = math.hypot(dx, dy)
        if best is None or L > best[3]: best = ((c[i][0] + c[i + 1][0]) / 2, (c[i][1] + c[i + 1][1]) / 2, math.atan2(dy, dx), L)
    return best


def _seg(free, x0, y0, x1, y1):
    """the segment if every sampled point stands on free ground, else a shorter centred piece, else None"""
    L = math.hypot(x1 - x0, y1 - y0)
    def ok(t0, t1):
        n = max(2, math.ceil((t1 - t0) * L / .6))
        return all(free.contains(Point(x0 + (x1 - x0) * (t0 + (t1 - t0) * i / n),
                                       y0 + (y1 - y0) * (t0 + (t1 - t0) * i / n))) for i in range(n + 1))
    if ok(0, 1):
        return (x0, y0, x1, y1)
    for k in (.75, .5, .3):
        t0, t1 = (1 - k) / 2, (1 + k) / 2
        if ok(t0, t1):
            return (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
    return None


def _clothesline(m, x0, y0, x1, y1, r):
    h = 1.8
    _pole(m, x0, y0, h, "metal_dark", .07)
    _pole(m, x1, y1, h, "metal_dark", .07)
    z0, z1 = ground(x0, y0) + h, ground(x1, y1) + h
    L = math.hypot(x1 - x0, y1 - y0)
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .04), (L, .022, .022), rot=a)
    for i in range(r.randint(1, 3)):                                  # a few pieces of laundry
        t = (i + 1) / 4 + r.uniform(-.06, .06)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


def _woodpile(m, x, y, a, r):
    z = ground(x, y)
    m.box("wood", (x, y, z + .3), (1.15, .7, .6), rot=a, color="#7d6046")
    for i in range(3):
        m.box("wood", (x + math.cos(a) * .58 - math.sin(a) * (-.35 + i * .35),
                       y + math.sin(a) * .58 + math.cos(a) * (-.35 + i * .35), z + .3),
              (.06, .3, .3), rot=a, color="#9a7c58")


def _garden(m, poly, r):
    """one tilled bed with a few bushes"""
    m.drape("soil", poly, .09, 2.0)
    for _ in range(r.randint(1, 3)):
        p = poly.representative_point()
        q = poly.intersection(sbox(p.x - 1.6, p.y - 1.2, p.x + 1.6, p.y + 1.2))
        if q.is_empty: continue
        pt = q.representative_point()
        kit.add(m, "tree/shrub", 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .55))


def _fence(m, x0, y0, x1, y1, color):
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5: return
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    h = 1.05
    n = max(2, round(L / 2.4))
    for i in range(n + 1):
        t = i / n
        _pole(m, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h, "wood", .09, color)
    zm = ground((x0 + x1) / 2, (y0 + y1) / 2)
    for vv in (h - .12, h * .52):
        m.box("wood", ((x0 + x1) / 2, (y0 + y1) / 2, zm + vv), (L, .05, .1), rot=a, color=color)


def _door_point(b):
    """(x, y, outward normal x, y) of the front door on the wall."""
    ring = b.ring
    ed = b.get("entrances") or []
    E = {e["i"]: e for e in b.get("edges") or []}
    if ed:
        e = ed[0]; i = e["edge"]; at = e.get("at") or 0
    else:
        i = (b.main_edge() or {}).get("i"); at = 0
        if i is None: return None
    p, q = ring[i], ring[(i + 1) % len(ring)]
    L = math.dist(p, q)
    if L < .5: return None
    t = min(max(at / L, .1), .9)
    x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    nx, ny = E.get(i, {}).get("normal") or (0, 0)
    n = math.hypot(nx, ny) or 1
    return x, y, nx / n, ny / n


def _near_road_line(b):
    """the drivable road line nearest to the building, within 55 m: (LineString, distance)"""
    best = None
    cx, cy = b["centre"]
    for r in R.drivable():
        ln = R.line(r)
        d = ln.distance(Point(cx, cy))
        if d < 55 and (best is None or d < best[1]): best = (ln, d)
    return best


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "apartment"): continue
        r = rng(b.id, "yard")
        dp = _door_point(b)
        road = _near_road_line(b)
        # ---- worn dirt path: gate by the street to the front door
        if dp and road and r.random() < .8:
            x, y, nx, ny = dp
            sx, sy = x + nx * 1.0, y + ny * 1.0                    # a step out from the door
            gp = road[0].interpolate(road[0].project(Point(sx, sy)))       # nearest point on the road
            gx, gy = gp.x, gp.y
            ln = LineString([(sx, sy), (gx, gy)])
            if 4 < ln.length < 60:
                # keep the piece that stays on free ground, nearest to the door
                pts = [ln.interpolate(t / 40) for t in range(41)]
                run, best_run = [], None
                for p in pts:
                    if free.contains(p):
                        run.append(p)
                    elif len(run) > 2 and (best_run is None or len(run) > len(best_run)):
                        best_run = run
                    run = [] if not free.contains(p) else run
                if len(run) > 2 and (best_run is None or len(run) > len(best_run)): best_run = run
                if best_run and len(best_run) > 3:
                    path = LineString([(p.x, p.y) for p in best_run]).buffer(.75, cap_style=2)
                    path = path.intersection(free)
                    if not path.is_empty and path.area > 6:
                        m.drape("soil", path, .085, 1.2)
                        # gate posts flanking the street end of the path
                        e = best_run[0] if math.dist((best_run[0].x, best_run[0].y), (sx, sy)) > math.dist((best_run[-1].x, best_run[-1].y), (sx, sy)) else best_run[-1]
                        if math.dist((e.x, e.y), (gx, gy)) < 12:
                            dx, dy = gx - e.x, gy - e.y
                            n = math.hypot(dx, dy) or 1
                            px, py = -dy / n, dx / n
                            col = r.choice(_FENCE)
                            for s in (-1, 1):
                                qx, qy = e.x + px * s * 1.3, e.y + py * s * 1.3
                                if free.contains(Point(qx, qy)) and not R.in_lane(qx, qy):
                                    _pole(m, qx, qy, 1.1, "wood", .1, col)
                                    w = _seg(free, qx, qy, qx + dx / n * s * 2.2, qy + dy / n * s * 2.2)
                                    if w: _fence(m, *w, col)
        # ---- yard life behind the house
        zone = b.poly().buffer(8).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 45]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .3, 3.5), math.sin(ang) * min(L * .3, 3.5)
        if r.random() < .45 and L > 7:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if r.random() < .45:
            bed = yard.buffer(-1.8).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 12:
                _garden(m, bed, r)
        if r.random() < .4:                                          # wood pile by the house side
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = ang + math.pi / 2
            ca, sa = math.cos(fa), math.sin(fa)
            for pull in (.12, .3, .5):
                wx, wy = ext[0] + (c.x - ext[0]) * pull, ext[1] + (c.y - ext[1]) * pull
                corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
                if all(free.contains(Point(*q)) for q in corners):
                    _woodpile(m, wx, wy, fa, r)
                    break
        if r.random() < .22 and L > 9:                               # low fence along one yard side
            col = r.choice(_FENCE)
            ex, ey = math.cos(ang) * L * .42, math.sin(ang) * L * .42
            s = _seg(free, mx - ex, my - ey, mx + ex, my + ey)
            if s: _fence(m, *s, col)


def place(cell):
    return []