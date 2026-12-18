"""c00_33 — villa quarter at the Slivnica boulevard edge (Модерно предградие югозапад).

Old garden suburb: 1-3 floor houses on big plots between Брянска гора / Бръшлянска
низина / Капитан Никола Божков, shed and garage outbuildings behind them, two big
empty grass lots, a fuel-station and car-wash canopy on the boulevard.

What the generic modules leave empty, filled here:
  - yard life: clothes lines, tilled beds with bushes, wood piles, low painted fences,
    concrete drive aprons from house to garage that people actually use,
  - worn dirt shortcuts across the two big grass lots,
  - a few benches and bins on the pavements of the two named streets (place()).
Everything stands on free ground (yard / grass / bare, minus roads, pavements,
buildings) and at ground(x, y) height.
"""
import math
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]     # faded laundry
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48", "#c8c0b0"]                # faded village paint
_WOOD_PILE = "#7d6046"
_SHRUB_MAX = 16                                                      # kit trees cost ~900 tris each


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    """surfaces + the polygon everything may stand on: yards, grass, bare ground minus roads/pavements/buildings."""
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "industrial"))
    cb = cell_box(cell)
    canopies = [b.poly() for b in D.buildings if b.poly().intersects(cb)]   # fuel/car-wash "roof" canopies are not in the building surface
    if canopies: blocked = shapely.union_all([blocked, *canopies])
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(cb)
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


def _axes(poly):
    """both sides of the minimum rotated rectangle, longest first: (mx, my, angle_rad, length)"""
    c = list(poly.minimum_rotated_rectangle.exterior.coords)
    sides = []
    for i in range(len(c) - 1):
        dx, dy = c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]
        L = math.hypot(dx, dy)
        sides.append(((c[i][0] + c[i + 1][0]) / 2, (c[i][1] + c[i + 1][1]) / 2, math.atan2(dy, dx), L))
    sides.sort(key=lambda s: -s[3])
    return sides


def _seg(free, x0, y0, x1, y1):
    """the segment if every point on it (sampled every 0.6 m) may stand on free ground,
    else a shorter centred piece, else None"""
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
    m.box("wood", (x, y, z + .3), (1.15, .7, .6), rot=a, color=_WOOD_PILE)
    for i in range(3):                                                # log ends on the front
        m.box("wood", (x + math.cos(a) * .58 - math.sin(a) * (-.35 + i * .35), y + math.sin(a) * .58 + math.cos(a) * (-.35 + i * .35), z + .3), (.06, .3, .3), rot=a, color="#9a7c58")


def _garden(m, poly, r, budget):
    """one tilled bed with a few bushes (shared tree budget for the whole cell)"""
    m.drape("soil", poly, .09, 2.0, color="#7b6748")
    for _ in range(r.randint(1, 3)):
        if budget[0] <= 0: return
        p = poly.representative_point()
        q = poly.intersection(sbox(p.x - 1.6, p.y - 1.2, p.x + 1.6, p.y + 1.2))
        if q.is_empty: continue
        pt = q.representative_point()
        kit.add(m, r.choice(["tree/shrub", "tree/shrub_b"]), 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .55))
        budget[0] -= 1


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


def _drive(m, x0, y0, x1, y1, w=2.4):
    """concrete drive apron house -> garage: a ribbon on the terrain, subdivided so it follows the ground."""
    n = max(2, math.ceil(math.hypot(x1 - x0, y1 - y0) / 2.0))
    pts = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)]
    m.ribbon("concrete", pts, w, lambda xs, ys: ground(xs, ys) + .10, color="#b3aea4")


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    budget = [_SHRUB_MAX]
    houses, outs = [], []
    for b in D.in_cell("buildings", cell):
        k, L = b.get("kind"), (b.get("levels") or 1)
        if k in ("house", "yes", "apartments") and L <= 3 and 36 <= b["area"] <= 400:
            houses.append(b)
        elif k in ("garage", "garages", "shed") or (k == "yes" and L == 1 and b["area"] < 40):
            outs.append(b)

    # ---- yard life of the villa houses
    for b in houses:
        zone = b.poly().buffer(8).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 45]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        mx, my, ang, L = _axes(yard)[0]
        hx, hy = math.cos(ang) * min(L * .3, 3.5), math.sin(ang) * min(L * .3, 3.5)
        if r.random() < .5 and L > 7:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if r.random() < .55:
            bed = yard.buffer(-1.8).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 12:
                _garden(m, bed, r, budget)
        if r.random() < .38:                                          # wood pile by the house side
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = ang + math.pi / 2                                   # pile standing along the yard edge
            ca, sa = math.cos(fa), math.sin(fa)
            for pull in (.12, .3, .5):                               # deep enough that all its corners stay off the house
                wx, wy = ext[0] + (c.x - ext[0]) * pull, ext[1] + (c.y - ext[1]) * pull
                corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
                if all(free.contains(Point(*q)) for q in corners):
                    _woodpile(m, wx, wy, fa, r)
                    break
        if r.random() < .3 and L > 9:                                # low fence along one yard side
            col = r.choice(_FENCE)
            ex, ey = math.cos(ang) * L * .42, math.sin(ang) * L * .42
            s = _seg(free, mx - ex, my - ey, mx + ex, my + ey)
            if s: _fence(m, *s, col)

    # ---- concrete drive from house to its garage / shed, when no road is in between
    road = sf.get("carriageway")
    for b in houses:
        r = rng(b.id, "drive")
        if r.random() > .55: continue
        hc = Point(b["centre"])
        near = sorted((o for o in outs if o.poly().distance(hc) < 22), key=lambda o: o.poly().distance(hc))
        for o in near[:1]:
            ls = shapely.LineString([hc, Point(o["centre"])])
            mid = ls.difference(b.poly().buffer(.4)).difference(o.poly().buffer(.4))
            ps = [p for p in _polys(mid) if p.geom_type == "LineString"] if mid.geom_type.startswith("Multi") else ([mid] if mid.geom_type == "LineString" else [])
            if not ps: continue
            seg = max(ps, key=lambda q: q.length)
            if seg.length < 3: continue
            n = max(2, math.ceil(seg.length / .8))
            pts = [seg.interpolate(i / n, normalized=True) for i in range(n + 1)]
            if road and any(road.covers(p) for p in pts): continue       # never over a carriageway
            if not all(free.covers(p) for p in pts): continue
            _drive(m, pts[0].x, pts[0].y, pts[-1].x, pts[-1].y)
            break

    # ---- worn dirt shortcuts across the big empty lots: both axes, a few parallel offsets
    for g in _polys(sf.get("grass")):
        if g.area < 420: continue
        for mx, my, ang, L in _axes(g):
            if L < 18: continue
            px, py = -math.sin(ang), math.cos(ang)                      # across this axis
            for off in (0, 4.5, -4.5, 9, -9):
                cx, cy = mx + px * off, my + py * off
                ex, ey = math.cos(ang) * L * .42, math.sin(ang) * L * .42
                s = _seg(g.buffer(-2), cx - ex, cy - ey, cx + ex, cy + ey)
                if not s: continue
                x0, y0, x1, y1 = s
                n = max(2, math.ceil(math.hypot(x1 - x0, y1 - y0) / 2.0))
                pts = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)]
                m.ribbon("soil", pts, 1.4, lambda xs, ys: ground(xs, ys) + .085, color="#ab9a7c")
                break
            else: continue
            break


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # benches on the pavements of the two named streets, facing the road
    for x, y, rot in [(-1740.0, 5129.1, 147), (-1766.5, 5089.4, 146), (-1611.7, 5067.9, 233),
                      (-1649.4, 5095.8, 233), (-1706.1, 5137.9, 233)]:
        if ok(x, y, ("pavement",)):
            out.append(("furniture/bench_iron", x, y, z(x, y), rot, 1.0))
    # wheelie bins where houses meet the pavement (villa street waste), and by the shops
    for x, y in [(-1749.0, 5135.0), (-1762.2, 5115.2), (-1792.4, 5049.5), (-1602.8, 5040.3),
                 (-1630.5, 5081.8), (-1668.3, 5109.8), (-1717.0, 5155.0), (-1737.5, 5192.0)]:
        if ok(x, y, ("pavement", "path_paved", "yard")):
            out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    return out