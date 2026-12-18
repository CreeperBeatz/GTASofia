"""c-2_25: the service quarter behind the west end of bul. Д-р Дертлиев - the 4-level shop
block with its forecourt, the fenced parking, the repair sheds and the old house row on
residential ул. 179117074, meadows with worn shortcuts, and the power pylon at -2021, 3518.

Everything stands on real free ground (yards / grass / meadow), never in a lane or a building.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "wood": .06,
       "yard": .06, "bare": .06, "parking": .0, "industrial": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_GROUT = "#6d7073"


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "parking", "industrial"))
    free = U(("yard", "grass", "bare", "wood")).difference(blocked).intersection(cell_box(cell))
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


def _pylon(m, x, y, h=24.0):
    """a simple lattice power pylon: tapered 4-leg body, two cross-arms, no branding"""
    z = ground(x, y)
    rot = math.radians(28.0)
    ca, sa = math.cos(rot), math.sin(rot)
    lv = [0.0, .22, .45, .68, .86, 1.0]
    wb, wt = 3.4, 1.1
    def corner(i, t):
        w = wb + (wt - wb) * t
        sx, sy = ((1, 1), (1, -1), (-1, -1), (-1, 1))[i]
        u, v = sx * w / 2, sy * w / 2
        return (x + u * ca - v * sa, y + u * sa + v * ca, z + h * t)
    for b in range(len(lv) - 1):
        for i in range(4):
            m.tube("metal_dark", [corner(i, lv[b]), corner(i, lv[b + 1])], .07, 4, _GROUT)
    for t in lv[1:]:
        for i in range(4):
            m.tube("metal_dark", [corner(i, t), corner((i + 1) % 4, t)], .045, 4, _GROUT)
    for b in range(len(lv) - 1):
        for i in range(4):
            m.tube("metal_dark", [corner(i, b), corner((i + 1) % 4, b + 1)], .04, 4, _GROUT)
    for t, span in ((.68, 3.2), (.86, 2.6)):
        for s in (-1, 1):
            tip = (x + (-sa) * s * span, y + ca * s * span, z + h * t)
            m.tube("metal_dark", [(x, y, z + h * t), tip], .06, 4, _GROUT)
            m.tube("metal_dark", [(tip[0], tip[1], tip[2] - 1.1), tip], .03, 4, _GROUT)
    m.tube("metal_dark", [(x, y, z + h * .86), (x, y, z + h * 1.05)], .05, 4, _GROUT)


def _draped_path(m, free, pts, w=1.0, mat="gravel", dz=.085, color=None):
    g = LineString(pts).buffer(w)
    g2 = g.intersection(free)
    if not g2.is_empty and g2.area > 6:
        m.drape(mat, g2, dz, 2.0, color=color)


def _long_edge(poly):
    c = list(poly.minimum_rotated_rectangle.exterior.coords)
    best = None
    for i in range(len(c) - 1):
        dx, dy = c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]
        L = math.hypot(dx, dy)
        if best is None or L > best[3]: best = ((c[i][0] + c[i + 1][0]) / 2, (c[i][1] + c[i + 1][1]) / 2, math.atan2(dy, dx), L)
    return best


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


def _garden(m, poly, r):
    m.drape("soil", poly, .09, 2.0)
    for _ in range(r.randint(1, 3)):
        p = poly.representative_point()
        q = poly.intersection(sbox(p.x - 1.6, p.y - 1.2, p.x + 1.6, p.y + 1.2))
        if q.is_empty: continue
        pt = q.representative_point()
        kit.add(m, "tree/shrub", 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .55))


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)

    # ---- the pylon in the meadow (mapped point, drawn by nothing else)
    _pylon(m, -2021.7, 3518.6, 24.0)

    # ---- worn apron in front of the shop block (its south side has no pavement)
    _draped_path(m, free, [(-2139.5, 3579.5), (-2110, 3584), (-2082, 3588.5)], w=3.2, mat="concrete", dz=.15, color="#b4afa3")
    # ---- worn shortcuts across the meadows: gate to the sheds, residential street to the parking
    _draped_path(m, free, [(-2012, 3598), (-2019, 3572), (-2027, 3546), (-2031, 3524)], w=.9)
    _draped_path(m, free, [(-2052, 3556), (-2078, 3560), (-2101, 3563)], w=.8)
    # ---- yard in front of the repair hall: a worn track from the service road to its doors
    _draped_path(m, free, [(-2152, 3418), (-2160, 3422), (-2166, 3426)], w=1.4, dz=.08)

    # ---- yard life of the old house row on residential street
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes") or (b.get("levels") or 9) > 3: continue
        if not (-2100 < sum(p[0] for p in b["ring"]) / len(b["ring"]) < -2060): continue
        zone = b.poly().buffer(7).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 30]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .3, 3.0), math.sin(ang) * min(L * .3, 3.0)
        if r.random() < .6 and L > 6:
            _clothesline(m, c.x - hx, c.y - hy, c.x + hx, c.y + hy, r)
        if r.random() < .5:
            bed = yard.buffer(-1.5).intersection(sbox(c.x - 2.6, c.y - 2.0, c.x + 2.6, c.y + 2.0))
            if not bed.is_empty and bed.area > 8:
                _garden(m, bed, r)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    def near(x, y, want=None, rad=4.0):
        """first free-ground point within rad metres of (x, y)"""
        if ok(x, y, want): return (x, y)
        for rr in (.8, 1.6, 2.4, 3.2, 4.0):
            for k in range(8):
                a = k * math.pi / 4
                px, py = x + rr * math.cos(a), y + rr * math.sin(a)
                if ok(px, py, want): return (px, py)
        return None
    # bollards along the shop-block forecourt so cars do not park on the doors
    p1, p2 = (-2141.04, 3582.15), (-2077.03, 3592.08)
    for i in range(13):
        t = i / 12
        x = p1[0] + (p2[0] - p1[0]) * t + .153 * 1.5
        y = p1[1] + (p2[1] - p1[1]) * t - .988 * 1.5
        if ok(x, y, ("grass", "yard", "bare")):
            out.append(("furniture/bollard", x, y, z(x, y), 0, 1.0))
    # bins by the two shops and the hall
    for x, y in [(-2163.5, 3482.5), (-2054.5, 3596.5), (-2159, 3424)]:
        q = near(x, y)
        if q: out.append(("furniture/bin_steel", q[0], q[1], z(q[0], q[1]), 0, 1.0))
    if ok(-2156.5, 3421.5, ("yard", "grass", "bare", "industrial")):
        out.append(("furniture/trashbag", -2156.5, 3421.5, z(-2156.5, 3421.5), 60, 1.0))
    return out
