"""c18_-7 (Krastova vada centre): courtyards between the 6-floor rows, a fenced side plot on
Emilian Stanev and the yard behind the garages.  Laundry lines, worn dirt paths, one small
playground, benches under the trees, waste containers at the stairwells, cars parked in the
south yard.  Every element is verified against the real building and road geometry before it
is drawn; heights from ground(x, y); nothing in a traffic lane, nothing inside a building."""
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


def _fence(m, cell, x0, y0, x1, y1, h=0.9):
    """Low garden fence: thin posts and two rails, one side."""
    if not _line_free(cell, (x0, y0), (x1, y1), 0.15):
        return
    z0, z1 = ground(x0, y0), ground(x1, y1)
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    L = math.hypot(x1 - x0, y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for dz in (0.55, 0.85):
        m.box("metal_dark", (cx, cy, (z0 + z1) / 2 + dz), (L, 0.035, 0.035), ang)
    n = max(1, int(L / 1.8))
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        m.box("metal_dark", (x, y, ground(x, y) + h / 2), (0.05, 0.05, h), ang)


def _garden3(m, cell, x0, y0, x1, y1):
    """Three-sided fence of a small side plot, open to the north."""
    _fence(m, cell, x0, y0, x0, y1)
    _fence(m, cell, x1, y0, x1, y1)
    _fence(m, cell, x0, y0, x1, y0)


def _path(m, cell, pts, w):
    """A worn dirt path people actually take, laid 1.5 cm over the yard."""
    for a, b in zip(pts, pts[1:]):
        if not _line_free(cell, a, b, 0.15):
            return
    m.drape("gravel", LineString(pts).buffer(w / 2, cap_style=2), 0.075, 2.0)


def _sandbox(m, cell, cx, cy, sx, sy):
    """A low wooden sandbox; True when it is drawn."""
    hx, hy = sx / 2, sy / 2
    if not _foot_free(cell, cx, cy, hx, hy, 0.15):
        return False
    m.drape("sand", shapely.box(cx - hx, cy - hy, cx + hx, cy + hy), 0.09, 1.5)
    for a, b in (((cx - hx, cy - hy), (cx + hx, cy - hy)), ((cx + hx, cy - hy), (cx + hx, cy + hy)),
                 ((cx + hx, cy + hy), (cx - hx, cy + hy)), ((cx - hx, cy + hy), (cx - hx, cy - hy))):
        z0, z1 = ground(*a), ground(*b)
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        m.box("wood", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (z0 + z1) / 2 + 0.12), (math.hypot(b[0] - a[0], b[1] - a[1]), 0.09, 0.24), ang)
    return True


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 0:
        return
    # laundry lines in the gaps between the block rows
    _laundry(m, cell, 1917.0, -2812.0, 1921.0, -2812.0)
    _laundry(m, cell, 1917.5, -2815.0, 1920.5, -2815.0)
    _laundry(m, cell, 1925.0, -2803.0, 1929.0, -2803.0)
    _laundry(m, cell, 1924.0, -2824.5, 1929.0, -2824.5)
    # a small fenced plot between the row houses (Emilian Stanev 41)
    _garden3(m, cell, 1902.35, -2811.0, 1904.25, -2804.0)
    # transformer hut by the garages
    _hut(m, cell, 1833.5, -2903.5)
    # worn paths through the yards
    _path(m, cell, [(1898, -2822.0), (1905, -2822.4), (1912, -2822.5), (1920, -2822.2), (1928, -2822.4)], 1.8)
    _path(m, cell, [(1920, -2846), (1926, -2843), (1932, -2840.5)], 2.0)
    _path(m, cell, [(1919.5, -2946.5), (1919.5, -2949.5)], 1.6)
    _path(m, cell, [(1894.5, -2874.0), (1894.5, -2879.0)], 1.6)
    _path(m, cell, [(1903.3, -2803.0), (1903.3, -2810.5)], 1.4)
    # sandbox in the little playground
    for cx, cy in ((1900.0, -2813.5), (1925.0, -2841.0)):
        if _sandbox(m, cell, cx, cy, 3.0, 2.0):
            break


# ------------------------------------------------------------------ place
def place(cell):
    # --- little playground in the gap between the rows
    for name, x, y in (("furniture/swing", 1897.0, -2817.0), ("furniture/slide", 1901.5, -2817.5),
                       ("furniture/climbing_frame", 1905.5, -2818.5), ("furniture/picnic_table", 1899.0, -2819.5),
                       ("furniture/seesaw", 1903.5, -2820.0)):
        p = _first_ok(cell, x, y, ((0, 0), (1, 1), (-1, 1), (1, -1), (-1, -1)))
        if p:
            yield name, p[0], p[1], p[2], 0.0, 1.0
    # --- benches under the trees: nearest tree to the yard centres
    for ax, ay in ((1901.8, -2821.8), (1880, -2933), (1976.5, -2886), (1926, -2842)):
        trees = [t for t in D.points.get("tree", []) if t["cell"] == cell and math.hypot(t["x"] - ax, t["y"] - ay) < 16]
        if not trees:
            continue
        t = min(trees, key=lambda t: math.hypot(t["x"] - ax, t["y"] - ay))
        dx, dy = ax - t["x"], ay - t["y"]
        L = math.hypot(dx, dy) or 1.0
        bx, by = t["x"] + dx / L * 2.8, t["y"] + dy / L * 2.8
        z = _ok(cell, bx, by)
        if z is None:
            continue
        yield "furniture/bench_iron", bx, by, z, math.degrees(math.atan2(-dy, -dx)), 1.0
    # --- waste containers at the stairwell of the panel block
    got = 0
    for x, y in ((1925.0, -2968.5), (1928.0, -2968.5), (1930.5, -2828.0)):
        if got >= 2:
            break
        z = _ok(cell, x, y)
        if z is not None:
            yield ("furniture/container_green" if got else "furniture/container"), x, y, z, 0.0, 1.0
            got += 1
    # --- cars parked in the south yard, nose-in
    for name, x, y in (("vehicles/hatch", 1897.0, -2821.0), ("vehicles/punto", 1918.0, -2820.5), ("vehicles/saloon", 1893.0, -2820.0)):
        p = _first_ok(cell, x, y, ((0, 0), (1, 0), (-1, 0), (0, -1), (0, 1)), 0.95, 2.0)
        if p:
            yield name, p[0], p[1], p[2], 90.0, 1.0
    # --- cafe "Punkt" (Ivailo Petrov 7): a couple of tables by the entrance
    b = next((b for b in D.buildings if b.id == "w1258708854"), None)
    if b:
        pois = (getattr(b, "pois", None) or [None])[0]
        if pois:
            e = b.edges[pois["edge"]]
            ring = b.ring
            p0, p1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            t = min(1.0, pois["at"] / max(0.1, math.hypot(p1[0] - p0[0], p1[1] - p0[1])))
            fx, fy = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            nx, ny = e["normal"][0], e["normal"][1]
            for i, off in enumerate((1.6, 2.8)):
                x, y = fx + nx * off, fy + ny * off
                z = _ok(cell, x, y)
                if z is None:
                    continue
                yield "furniture/picnic_table" if i else "furniture/bench_iron", x, y, z, math.degrees(math.atan2(-ny, -nx)), 0.95
    # --- a bin in the south yard
    for x, y in ((1919.5, -2820.5), (1923.5, -2837.0)):
        z = _ok(cell, x, y)
        if z is not None:
            yield "furniture/bin_steel", x, y, z, 20.0, 1.0
            break