"""c29_-4 (Проф. Георги Златарски): the community garden "Био градина Витоша" at the west
edge with its tilled beds, yard life behind the low blocks, and a few bins / bike racks /
a picnic table on the pavement where the street has mapped benches but nothing else."""
import math
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads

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


def _seg(free, x0, y0, x1, y1):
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
    for i in range(r.randint(1, 3)):
        t = (i + 1) / 4 + r.uniform(-.06, .06)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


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


def _long_edge(poly):
    c = list(poly.minimum_rotated_rectangle.exterior.coords)
    best = None
    for i in range(len(c) - 1):
        dx, dy = c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]
        L = math.hypot(dx, dy)
        if best is None or L > best[3]: best = ((c[i][0] + c[i + 1][0]) / 2, (c[i][1] + c[i + 1][1]) / 2, math.atan2(dy, dx), L)
    return best


def _garden_area(cell):
    for a in D.areas:
        if a["id"] == "w450023001":
            g = shapely.geometry.Polygon(a["ring"], a.get("holes") or [])
            return g.intersection(cell_box(cell))
    return shapely.Polygon()


def _near_buildings(near):
    """everything whose footprint (plus a margin) touches the box: details must keep clear"""
    gs = [b.poly().buffer(.8) for b in D.buildings if b.poly().intersects(near)]
    g = shapely.union_all(gs) if gs else shapely.Polygon()
    shapely.prepare(g)
    return g


def _pavement_spots(sf, want, near, n, step=2.0, min_gap=6.0):
    """standing spots on `want` surfaces close to `near`, min_gap apart, out of the lanes
    and clear of every building footprint"""
    out = []
    hs = _near_buildings(near)
    x0, y0, x1, y1 = near.bounds
    y = y0
    while y <= y1:
        x = x0
        while x <= x1:
            if _cls(sf, x, y) in want and not roads.in_lane(x, y, .3) and not hs.contains(Point(x, y)):
                if all(math.hypot(x - px, y - py) >= min_gap for px, py in out):
                    out.append((x, y))
                    if len(out) >= n: return out
            x += step
        y += step
    return out


def build(cell, m, lod):
    sf, free = _site(cell)

    # ---- yard life behind the two lowest buildings
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("detached", "yes", "apartments") or (b.get("levels") or 9) > 4: continue
        zone = b.poly().buffer(7).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 40]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .3, 3.5), math.sin(ang) * min(L * .3, 3.5)
        if r.random() < .6 and L > 7:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if r.random() < .4 and L > 8:
            col = r.choice(_FENCE)
            ex, ey = math.cos(ang) * L * .42, math.sin(ang) * L * .42
            s = _seg(free, mx - ex, my - ey, mx + ex, my + ey)
            if s: _fence(m, *s, col)

    if lod > 0: return                                               # beds stay lod0-heavy

    # ---- the community garden: rows of tilled beds with a few bushes and a water butt
    gar = _garden_area(cell)
    if not gar.is_empty and gar.area > 200:
        r = rng("w450023001", "garden")
        x0, y0, x1, y1 = gar.bounds
        bushes = 6                                    # every kit shrub costs ~900 tris
        row = y0 + 2.0
        while row < y1 - 1.6:
            xa = x0 + 1.5
            while xa < x1 - 3.0:
                xb = min(xa + r.uniform(6.0, 9.0), x1 - 1.5)
                bed = sbox(xa, row, xb, row + 1.2).intersection(gar)
                if not bed.is_empty and bed.area > 6:
                    m.drape("soil", bed, .14, 2.0)                  # a mound, not a stain
                    zm = ground((xa + xb) / 2, row + .6)
                    for ey in (row - .06, row + 1.26):              # boards round the whole plot
                        m.box("wood", ((xa + xb) / 2, ey, zm + .11), (xb - xa + .12, .07, .22), color="#8a6a48")
                    for ex in (xa - .06, xb + .06):
                        m.box("wood", (ex, row + .6, zm + .11), (.07, 1.4, .22), color="#8a6a48")
                    for i in range(r.randint(2, 4)):                # a few seedlings in the mound
                        if bushes <= 0: break
                        bushes -= 1
                        px, py = r.uniform(xa + .5, xb - .5), r.uniform(row + .3, row + .9)
                        kit.add(m, "tree/shrub", 0, pos=(px, py, ground(px, py) + .12), rot=r.uniform(0, 360), scale=r.uniform(.22, .3))
                xa = xb + r.uniform(1.8, 2.8)                       # grass aisle between plots
            aisle = sbox(x0 + 1.5, row + 1.3, x1 - 1.5, row + 2.0).intersection(gar)
            if not aisle.is_empty and aisle.area > 10:
                m.drape("gravel", aisle, .1, 2.0)                   # the walking strips between rows
            row += 2.2
        for _ in range(3):
            p = gar.representative_point()
            q = gar.intersection(sbox(p.x - 2, p.y - 1.5, p.x + 2, p.y + 1.5))
            if q.is_empty: continue
            pt = q.representative_point()
            kit.add(m, "tree/shrub", 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.4, .6))


def place(cell):
    sf, free = _site(cell)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    for anchor, names in [((4086, -2290, 4141, -2240), ["furniture/bin_steel", "furniture/bike_rack"]),
                          ((4062, -2330, 4098, -2290), ["furniture/bin_steel"]),
                          ((4000, -2354, 4050, -2302), ["furniture/picnic_table"])]:
        k = 0
        for (x, y) in _pavement_spots(sf, ("pavement", "path_paved", "grass", "yard"), shapely.box(*anchor), 2, min_gap=5.0):
            out.append((names[k] if k < len(names) else names[-1], x, y, z(x, y), 0, 1.0))
            k += 1
    return out