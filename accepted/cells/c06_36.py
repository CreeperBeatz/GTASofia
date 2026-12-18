"""c06_36: the working edge under the wide road bridge — a patchwork of industry, sheds
and two old houses on 276-та between the viaduct piers. Added here: gravel working aprons
in front of the Multirock hall (south doors and north wall) and the shed row, waste
containers and parked vans by the doors, bins and a worn track by the 4-floor block, and
the small-yard life of the two houses on 276-та (clothes line, wood pile, low fence).
"""
import math
import shapely
from shapely.geometry import Point, box as sbox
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
    blocked = U(_BLOCK + ("pavement", "path_paved"))
    free = U(("yard", "grass", "bare", "industrial", "path_unpaved")).difference(blocked).intersection(cell_box(cell))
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


def _home(sf, b):
    """True for the small houses: their ring is yard, not the industrial park."""
    c = b["centre"]
    kinds = []
    for a in range(0, 360, 45):
        kinds.append(_cls(sf, c[0] + 6 * math.cos(math.radians(a)), c[1] + 6 * math.sin(math.radians(a))))
    return "yard" in kinds and "industrial" not in kinds


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


def _clothesline(m, x0, y0, x1, y1, r):
    h = 1.8
    _pole(m, x0, y0, h, "metal_dark", .07)
    _pole(m, x1, y1, h, "metal_dark", .07)
    z0, z1 = ground(x0, y0) + h, ground(x1, y1) + h
    L = math.hypot(x1 - x0, y1 - y0)
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .04), (L, .022, .022), rot=a)
    for i in range(r.randint(1, 2)):
        t = (i + 1) / 3
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .85)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .8), .03, ln), rot=a, color=r.choice(_CLOTH))


def _woodpile(m, x, y, a, r):
    z = ground(x, y)
    m.box("wood", (x, y, z + .3), (1.15, .7, .6), rot=a, color="#7d6046")
    for i in range(3):
        m.box("wood", (x + math.cos(a) * .58 - math.sin(a) * (-.35 + i * .35), y + math.sin(a) * .58 + math.cos(a) * (-.35 + i * .35), z + .3), (.06, .3, .3), rot=a, color="#9a7c58")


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


def _walk(m, pts, w, box, dz=.08):
    g = shapely.LineString(pts).buffer(w).intersection(box)
    if g.is_empty or g.area < 6: return
    m.drape("gravel", g, dz, 1.5)


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)

    # ---- working apron in front of the Multirock hall (south doors, north wall) and the shed row
    _walk(m, [(-588, 5652), (-566, 5648), (-545, 5650), (-536, 5656)], 3.0, box)
    _walk(m, [(-588, 5704), (-560, 5707), (-536, 5703)], 3.0, box)
    _walk(m, [(-524, 5638), (-513, 5638), (-506, 5640)], 2.0, box)

    # ---- worn track and apron by the 4-floor block on the grass south of it
    _walk(m, [(-492, 5762), (-502, 5768), (-508, 5774)], 2.0, box)

    # ---- the two houses on 276-та keep a small yard life
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes") or (b.get("levels") or 9) > 2: continue
        if not _home(sf, b): continue
        zone = b.poly().buffer(7).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 35]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        if r.random() < .6:
            s = _seg_free(free, c, yard, r)
            if s: _clothesline(m, *s, r)
        ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
        wx, wy = ext[0] + (c.x - ext[0]) * .25, ext[1] + (c.y - ext[1]) * .25
        if free.contains(Point(wx, wy)):
            _woodpile(m, wx, wy, r.uniform(0, 180), r)
        if r.random() < .5:
            a = r.uniform(0, math.pi)
            ex, ey = math.cos(a) * 4, math.sin(a) * 4
            if all(free.contains(Point(c.x + ex * t, c.y + ey * t)) for t in (-1, -.5, 0, .5, 1)):
                _fence(m, c.x - ex, c.y - ey, c.x + ex, c.y + ey, r.choice(_FENCE))


def _seg_free(free, c, yard, r):
    a = r.uniform(0, math.pi)
    ex, ey = math.cos(a) * 3.0, math.sin(a) * 3.0
    if all(free.contains(Point(c.x + ex * t, c.y + ey * t)) for t in (-1, -.5, 0, .5, 1)):
        return (c.x - ex, c.y - ey, c.x + ex, c.y + ey)
    return None


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # work yard of the hall: a van and a car parked by the doors, containers, bins
    for name, x, y, rot in [("vehicles/ducato", -572, 5649, 95), ("vehicles/vaz", -557, 5646, 95)]:
        if ok(x, y, ("industrial", "yard", "bare", "path_unpaved")):
            out.append((name, x, y, z(x, y), rot, 1.0))
    for x, y, rot in [(-585, 5647, 90), (-540, 5653, 100), (-573, 5706, 90)]:
        if ok(x, y, ("industrial", "yard", "bare")):
            out.append(("furniture/container_green", x, y, z(x, y), rot, 1.0))
    for x, y in [(-560, 5648), (-534, 5658), (-558, 5708), (-545, 5705)]:
        if ok(x, y, ("industrial", "yard", "bare")):
            out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    # bins by the 4-floor works and the houses on 276-та
    for x, y in [(-490, 5770), (-498, 5771), (-412, 5692)]:
        if ok(x, y, ("grass", "yard")):
            out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    return out