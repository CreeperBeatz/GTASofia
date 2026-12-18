"""c19_-7 (Krastova vada centre, by бул. Черни връх): the courtyards behind the 6-floor
rows on Рангел Вълчанов / Ген. Иван Колев, the cafe terraces on the ground floors
(Bakeology, Кварталмаг, Minimart), one small playground, laundry lines and worn paths.
Every element is verified against the real building and road geometry before it is drawn;
heights from ground(x, y); nothing in a traffic lane, nothing inside a building."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, surfaces
from ks import roads as R

# ------------------------------------------------------------------ helpers (self-contained)
_SFC = {}
_G = {}


def _classes(cell):
    if cell not in _SFC:
        sf = surfaces(cell)
        _SFC[cell] = {k: v for k, v in sf.items() if v is not None and not v.is_empty}
    return _SFC[cell]


def _guard(cell):
    """The checker's own geometry: traffic lanes (road buffers minus 0.1) and buildings shrunk
    by 0.3 m, over everything within 30 m of the cell.  Nothing solid is drawn inside either."""
    if cell not in _G:
        near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
        lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                  for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                                  and R.line(r).intersects(near)] or [Point(1e7, 1e7)])
        hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                                if b.poly().intersects(near)] or [Point(1e7, 1e7)])
        shapely.prepare(lane)
        shapely.prepare(hs)
        _G[cell] = lane, hs
    return _G[cell]


def _free(cell, x, y, pad=0.25):
    lane, hs = _guard(cell)
    p = Point(x, y)
    return not lane.contains(p) and not hs.contains(p) and lane.distance(p) >= pad and hs.distance(p) >= pad


def _foot_free(cell, x, y, hx, hy, pad=0.2):
    """3x3 sample grid over a footprint of half sizes hx, hy: all samples must be free."""
    return all(_free(cell, x + dx, y + dy, pad) for dx in (-hx, 0.0, hx) for dy in (-hy, 0.0, hy))


def _line_free(cell, a, b, pad=0.2):
    """Every half metre along a line must be free."""
    n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.5) + 1)
    return all(_free(cell, a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, pad) for i in range(n + 1))


def _class_at(cell, x, y):
    for k, v in _classes(cell).items():
        if k in ("yard", "grass", "bare", "pavement", "path_paved", "path_unpaved") and v.contains(Point(x, y)):
            return k
    return None


_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06, "wood": .06,
       "flowerbed": .06, "bare": .06, "path_unpaved": .02}


def _ok(cell, x, y):
    """A free standing spot for place(): inside the cell, off the lanes and the buildings, on open ground."""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    if not (x0 <= x <= x1 and y0 <= y <= y1):
        return None
    if R.in_lane(x, y, 0.25) or not _free(cell, x, y, 0.25):
        return None
    k = _class_at(cell, x, y)
    if not k:
        return None
    return ground(x, y) + _DZ.get(k, 0.06)


def _first_ok(cell, x, y, offs, hx=0.0, hy=0.0):
    for dx, dy in offs:
        xx, yy = x + dx, y + dy
        if hx and not _foot_free(cell, xx, yy, hx, hy):
            continue
        z = _ok(cell, xx, yy)
        if z is not None:
            return xx, yy, z
    return None


def _poi_facade(bid):
    """(x, y, nx, ny) of the first POI of a building: its facade point and the outward normal."""
    b = D.by_id.get(bid)
    if not b:
        return None
    pois = (getattr(b, "pois", None) or [None])[0]
    if not pois:
        return None
    e = b.edges[pois["edge"]]
    ring = b.ring
    p0, p1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    t = min(1.0, pois["at"] / max(0.1, math.hypot(p1[0] - p0[0], p1[1] - p0[1])))
    return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, e["normal"][0], e["normal"][1])


def _laundry(m, cell, x0, y0, x1, y1):
    """Two steel poles with two wires between them: the yard's own washing line."""
    if not _line_free(cell, (x0, y0), (x1, y1)):
        return
    h = 1.9
    for (x, y) in ((x0, y0), (x1, y1)):
        z = ground(x, y)
        m.box("metal_dark", (x, y, z + h / 2), (0.06, 0.06, h), 0.0)
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    L = math.hypot(x1 - x0, y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    z = ground(cx, cy)
    for dz in (1.72, 1.52):
        m.box("metal_dark", (cx, cy, z + dz), (L, 0.012, 0.012), ang)


def _hut(m, cell, x, y):
    """Grey transformer / meter hut in the yard."""
    if not _foot_free(cell, x, y - 0.02, 1.05, 0.82):
        return
    z = ground(x, y)
    m.box("concrete_panel", (x, y, z + 1.15), (2.0, 1.5, 2.3), 0.0)
    m.box("metal_dark", (x, y - 0.76, z + 1.0), (0.8, 0.04, 1.8), 0.0)
    m.box("concrete", (x, y, z + 2.34), (2.1, 1.6, 0.08), 0.0)


def _path(m, cell, pts, w):
    """A worn dirt path people actually take, laid 1.5 cm over the yard."""
    for a, b in zip(pts, pts[1:]):
        if not _line_free(cell, a, b, 0.15):
            return
    m.drape("gravel", LineString(pts).buffer(w / 2, cap_style=2), 0.075, 2.0)


def _terrace(m, cell, x0, y0, x1, y1):
    """Paving of a cafe terrace, 10 cm over the grass."""
    if not all(_free(cell, x, y, 0.15) for x in (x0, (x0 + x1) / 2, x1) for y in (y0, (y0 + y1) / 2, y1)):
        return
    m.drape("paving", shapely.box(x0, y0, x1, y1), 0.10, 2.0)


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 0:
        return
    # laundry lines in the courtyards
    _laundry(m, cell, 2036.5, -2880.0, 2041.5, -2880.0)
    _laundry(m, cell, 2086.5, -2862.0, 2089.5, -2862.0)
    _laundry(m, cell, 2157.5, -2895.0, 2162.5, -2895.0)
    # transformer hut between the rows
    _hut(m, cell, 2046.0, -2921.0)
    # Bakeology terrace on the grass strip south of the shop row
    _terrace(m, cell, 2040.0, -2872.2, 2050.0, -2869.2)
    # worn paths through the yards
    _path(m, cell, [(2046, -2866), (2042, -2872), (2038, -2878), (2036, -2884)], 2.0)
    _path(m, cell, [(2110, -2882), (2112, -2890), (2115, -2896)], 1.8)
    _path(m, cell, [(2020, -2935), (2024, -2941), (2022, -2946)], 1.8)
    _path(m, cell, [(2126, -2870), (2141, -2887.5), (2147.5, -2875), (2161.5, -2891.5)], 1.8)
    _path(m, cell, [(2030, -2879.5), (2034, -2875.5)], 1.6)


# ------------------------------------------------------------------ place
def place(cell):
    # --- playground in the east yard
    for name, x, y in (("furniture/swing", 2106.0, -2890.0), ("furniture/slide", 2110.0, -2891.0),
                       ("furniture/climbing_frame", 2114.0, -2890.0), ("furniture/picnic_table", 2108.0, -2894.0)):
        p = _first_ok(cell, x, y, ((0, 0), (1, 1), (-1, 1), (1, -1), (-1, -1), (2, 0)))
        if p:
            yield name, p[0], p[1], p[2], 0.0, 1.0
    # --- tables on the terrace paving
    for x, y in ((2043.0, -2870.8), (2046.5, -2870.8)):
        if _free(cell, x, y, 0.25):
            yield "furniture/picnic_table", x, y, ground(x, y) + 0.10, 15.0, 0.95
    # --- shop fronts named by the data: Bakeology tables, Кварталмаг bench and bin, Minimart bench and container
    for bid, kinds, offs in (("w902590778", ("furniture/picnic_table", "furniture/picnic_table"), (1.6, 3.0)),
                             ("w174629255", ("furniture/bench_iron", "furniture/bin_steel"), (1.4, 2.6)),
                             ("w1176246795", ("furniture/bench_iron", "furniture/container"), (1.6, 3.0))):
        f = _poi_facade(bid)
        if not f:
            continue
        fx, fy, nx, ny = f
        rot = math.degrees(math.atan2(-ny, -nx))
        for kind, off in zip(kinds, offs):
            x, y = fx + nx * off, fy + ny * off
            z = _ok(cell, x, y)
            if z is None:
                continue
            yield kind, x, y, z, rot, 0.95
    # --- benches in the courtyards
    for x, y, rot in ((2043.0, -2885.5, 0.0), (2118.0, -2893.5, 90.0), (2025.0, -2940.0, 270.0), (2175.0, -2898.0, 270.0)):
        z = _ok(cell, x, y)
        if z is not None:
            yield "furniture/bench_iron", x, y, z, rot, 1.0
    # --- a bin by the passage
    z = _ok(cell, 2054.5, -2866.0)
    if z is not None:
        yield "furniture/bin_steel", 2054.5, -2866.0, z, 0.0, 1.0
    # --- cars parked nose-in in the yards, off the service lane
    for name, x, y, rot in (("vehicles/compact", 2040.0, -2921.0, 90.0), ("vehicles/logan", 2092.0, -2931.0, 90.0),
                            ("vehicles/hatch5", 2020.0, -2936.0, 0.0)):
        hx, hy = (0.95, 2.0) if rot % 180 else (2.0, 0.95)
        p = _first_ok(cell, x, y, ((0, 0), (1, 0), (-1, 0), (0, -1), (0, 1)), hx, hy)
        if p:
            yield name, p[0], p[1], p[2], rot, 1.0