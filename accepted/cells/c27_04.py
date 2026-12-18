"""c27_04 (Lozenets SE, bul. Nikola Y. Vapcarov / Zlatovrah / Vedrina / Simeonovo):
yard life behind the 6-8 floor blocks and the old house plots on the side streets.
Worn dirt routes from the entrance doors into the courtyards and on to the pavement,
clothes lines and tilled beds in the house yards, a sandbox, benches under the
courtyard trees. Everything is placed from the real surfaces, never in a lane or
inside a building."""
import math
import shapely
from shapely.geometry import Point, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48", "#c8c0b0"]


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "industrial"))
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(cell_box(cell))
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
    """the segment if every sampled point may stand on free ground, else a shorter centred piece, else None"""
    L = math.hypot(x1 - x0, y1 - y0)
    if L < .5: return None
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


def _path(m, s, w=1.1):
    """a worn dirt route: thin soil strip lying on the yard, 3 cm above the grass"""
    x0, y0, x1, y1 = s
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5: return
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    n = max(1, round(L / 2.5))
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        sx, sy = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0
        ex, ey = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1
        mx, my = (sx + ex) / 2, (sy + ey) / 2
        z = float(ground(mx, my)) + .09
        m.box("soil", (mx, my, z - .01), (math.hypot(ex - sx, ey - sy) + .3, w, .02), rot=a, color="#a89878")


def _clothesline(m, x0, y0, x1, y1, r):
    h = 1.8
    _pole(m, x0, y0, h, "metal_dark", .07)
    _pole(m, x1, y1, h, "metal_dark", .07)
    z0, z1 = ground(x0, y0) + h, ground(x1, y1) + h
    L = math.hypot(x1 - x0, y1 - y0)
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .04), (L, .022, .022), rot=a)
    for i in range(r.randint(1, 3)):
        t = (i + 1) / 4 + r.uniform(-.06, .06)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


def _woodpile(m, x, y, a, r):
    z = ground(x, y)
    m.box("wood", (x, y, z + .3), (1.15, .7, .6), rot=a, color="#7d6046")
    for i in range(3):
        m.box("wood", (x + math.cos(a) * .58 - math.sin(a) * (-.35 + i * .35), y + math.sin(a) * .58 + math.cos(a) * (-.35 + i * .35), z + .3), (.06, .3, .3), rot=a, color="#9a7c58")


def _garden(m, poly, r):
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


def _sandbox(m, x, y, a, r):
    """a plywood-framed sandbox with sand and a couple of toys"""
    z = ground(x, y)
    s = 1.3
    for u0, v0, u1, v1 in [(-s, -s, s, -s + .08), (-s, s - .08, s, s), (-s, -s, -s + .08, s), (s - .08, -s, s, s)]:
        mu, mv = (u0 + u1) / 2, (v0 + v1) / 2
        m.box("wood", (x + math.cos(a) * mu - math.sin(a) * mv, y + math.sin(a) * mu + math.cos(a) * mv, z + .13),
              (math.hypot(u1 - u0, v1 - v0) + .08, .16 if u0 == u1 else abs(u1 - u0) + .02, .26), rot=a + 90 if u0 == u1 else a, color="#a8875e")
    ring = [(x + math.cos(a) * u - math.sin(a) * v, y + math.sin(a) * u + math.cos(a) * v)
            for u, v in [(-s + .1, -s + .1), (s - .1, -s + .1), (s - .1, s - .1), (-s + .1, s - .1)]]
    m.polygon("sand", ring, z=z + .2, color="#cbb488")
    for _ in range(r.randint(1, 2)):
        u, v = r.uniform(-.7, .7), r.uniform(-.7, .7)
        m.box("plastic", (x + math.cos(a) * u - math.sin(a) * v, y + math.sin(a) * u + math.cos(a) * v, z + .26), (.16, .16, .12), rot=a, color=r.choice(["#b84a36", "#4a7ab8", "#d9b43a"]))


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)
    pav = sf.get("pavement")

    for b in D.in_cell("buildings", cell):
        lv = b.get("levels") or 9
        kind = b.get("kind")
        zone = b.poly().buffer(7).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 40]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()

        if lv > 3:
            # worn route: entrance door -> courtyard middle -> the pavement gate
            e = b.main_edge()
            ring = b["ring"]
            p0, p1 = e["i"], (e["i"] + 1) % len(ring)
            n = e["normal"]
            mx = (ring[p0][0] + ring[p1][0]) / 2 + n[0] * 1.2
            my = (ring[p0][1] + ring[p1][1]) / 2 + n[1] * 1.2
            s = _seg(free, mx, my, c.x, c.y)
            if s: _path(m, s, 1.3)
            if pav is not None:
                q = nearest_points(Point(c.x, c.y), pav)[1]
                s = _seg(free, c.x, c.y, q.x, q.y)
                if s: _path(m, s, 1.3)
            continue

        # ---- house plots: clothes line, bed, wood pile, low fence, maybe a sandbox
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .3, 3.5), math.sin(ang) * min(L * .3, 3.5)
        if r.random() < .55 and L > 7:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if r.random() < .5:
            bed = yard.buffer(-1.8).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 12:
                _garden(m, bed, r)
        if r.random() < .4:
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = ang + math.pi / 2
            ca, sa = math.cos(fa), math.sin(fa)
            for pull in (.12, .3, .5):
                wx, wy = ext[0] + (c.x - ext[0]) * pull, ext[1] + (c.y - ext[1]) * pull
                corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
                if all(free.contains(Point(*q)) for q in corners):
                    _woodpile(m, wx, wy, fa, r)
                    break
        if r.random() < .35 and L > 9:
            col = r.choice(_FENCE)
            ex, ey = math.cos(ang) * L * .42, math.sin(ang) * L * .42
            s = _seg(free, mx - ex, my - ey, mx + ex, my + ey)
            if s: _fence(m, *s, col)
        if r.random() < .22 and L > 8:
            _sandbox(m, c.x, c.y, ang, r)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # benches under the courtyard trees, bins and a table where the blocks meet the yard
    trees = [p for p in D.points.get("tree", ()) if p["cell"] == cell
             and p.get("leaf") != "conifer" and free.contains(Point(p["x"], p["y"]))]
    r = rng(cell, "benches")
    r.shuffle(trees)
    picked = []
    for p in trees:
        if len(picked) >= 5: break
        if all(math.dist((p["x"], p["y"]), q) > 16 for q in picked):
            picked.append((p["x"], p["y"]))
    for x, y in picked:
        bx, by = x + r.uniform(-1.6, 1.6), y + r.uniform(-1.6, 1.6)
        if not ok(bx, by, ("yard", "grass", "bare")): continue
        rot = math.degrees(math.atan2(y - by, x - bx)) + r.uniform(-15, 15)   # back to the tree, face the yard
        out.append(("furniture/bench_iron", bx, by, z(bx, by), rot, 1.0))
    # shop frontage on the boulevard: a bin pair by the entrances
    for x, y, rot in [(3646.5, -793.5, 180), (3672.0, -770.5, 180), (3739.0, -686.0, -128), (3776.0, -640.5, -42)]:
        if ok(x, y, ("pavement", "path_paved")):
            out.append(("furniture/bin_steel", x, y, z(x, y), rot, 1.0))
    if ok(3652.5, -725.5, ("yard", "grass")):
        out.append(("furniture/picnic_table", 3652.5, -725.5, z(3652.5, -725.5), 25, 1.0))
    return _out_lane(out)


def _out_lane(out):
    """no prop in a traffic lane: push it out of the carriageway like the furniture module"""
    from ks import roads as R
    res = []
    for n, x, y, zz, rot, k in out:
        if R.in_lane(x, y, .25):
            q = R.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4: continue
            zz += ground(*q) - ground(x, y) + .13; x, y = q
        res.append((n, x, y, zz, rot, k))
    return res