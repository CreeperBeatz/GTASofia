"""c16_36 - Nadezhda 2 East, the four БС-69 slabs (247-250), the school of СУ
"Адам Мицкевич" and its turf pitch, the garage rows: worn dirt paths from every
mapped staircase to the pavement, clothes lines in the inter-block yards, waste
containers by the garages, benches, bins, bike racks, transformer cabinets and a
tended front garden at the one house. Standalone: helpers are copied, nothing is
imported from other cell files."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, roads

X0, Y0, X1, Y1 = 1400, 5600, 1600, 5800          # cell bounds

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "bare": 0.0, "parking": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_WASH = _BLOCK + ("pavement", "path_paved")        # worn paths never cross these

# ------------------------------------------------------------------ helpers
def _inb(x, y, m=1.0):
    return X0 - m <= x <= X1 + m and Y0 - m <= y <= Y1 + m

def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, p): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, p): return k
    return None

def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)

def _lane():
    """Traffic-lane surface of the roads near this cell, buffered as the checker does."""
    near = sbox(X0 - 30, Y0 - 30, X1 + 30, Y1 + 30)
    ls = [roads.line(r).buffer(r["width"] / 2 - 0.1, cap_style=2)
          for r in roads.drivable()
          if not r["tunnel"] and not r["bridge"] and roads.line(r).intersects(near)]
    return shapely.union_all(ls) if ls else sbox(1e9, 1e9, 1e9 + 1, 1e9 + 1)

def _prop_ok(sf, lane, x, y):
    if not _inb(x, y): return False
    g = sf.get("building")
    if g is not None and shapely.contains(g, Point(x, y)): return False
    return not lane.contains(Point(x, y))

def _ents(b):
    """Mapped staircase entrances: point 0.7 m out of the facade + outward normal."""
    ring, out = b["ring"], []
    n = len(ring)
    cx = sum(r[0] for r in ring) / n; cy = sum(r[1] for r in ring) / n
    for e in b.get("entrances") or []:
        p, q = ring[e["edge"]], ring[(e["edge"] + 1) % n]
        L = math.dist(p, q)
        if L < 1e-6: continue
        t = min(max(e["at"] / L, 0.0), 1.0)
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
        if nx * (cx - x) + ny * (cy - y) > 0: nx, ny = -nx, -ny
        out.append((x + 0.7 * nx, y + 0.7 * ny, nx, ny))
    return out

def _worn(m, sf, lane, pts, w=1.6):
    """A worn desire line: soil draped over the open ground, trimmed at kerbs,
    pavements and walls. The terrain under it is yard (0.06) so 0.09 reads as dirt."""
    poly = LineString(pts).buffer(w / 2, cap_style=2).intersection(sbox(X0 + 0.4, Y0 + 0.4, X1 - 0.4, Y1 - 0.4))
    if poly.is_empty: return
    keep = lane
    for k in _WASH:
        g = sf.get(k)
        if g is not None and not g.is_empty: keep = keep.union(g)
    poly = poly.difference(keep.buffer(0.15))
    if poly.is_empty or poly.area < 1.0: return
    m.drape("soil", poly, 0.09, 2)

def _pave_target(sf):
    """Nearest paved surface (pavement / path_paved) as one geometry."""
    gs = [g for g in (sf.get("pavement"), sf.get("path_paved")) if g is not None and not g.is_empty]
    return shapely.union_all(gs) if gs else None

# ------------------------------------------------------------------ clothes lines
LINES = [((1494.0, 5654.0), (1502.0, 5659.5)), ((1427.0, 5697.0), (1435.0, 5703.0))]

def _clothes(m, sf, lane, lod):
    if lod: return
    for (a, b) in LINES:
        if not (_prop_ok(sf, lane, *a) and _prop_ok(sf, lane, *b)): continue
        za = float(ground(*a)); zb = float(ground(*b))
        for (x, y, zz) in (a + (za,), b + (zb,)):
            m.box("wood", (x, y, zz + 0.75), (0.09, 0.09, 1.5), color="#8b765e", bottom=False)
        m.tube("rail", [(a[0], a[1], za + 1.45), (b[0], b[1], zb + 1.45)], 0.008, sides=4, color="#b9bcbe")
        r = rng(a, b, "laundry")
        L = math.dist(a, b)
        for k in range(3):
            t = (k + 1) / 4 + r.uniform(-0.06, 0.06)
            x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
            zz = za + (zb - za) * t + 1.42
            w, h = r.uniform(0.7, 1.1), r.uniform(0.9, 1.3)
            col = r.choice(("#b9c4cc", "#d8d3c8", "#8fa2ad", "#c9b8a8"))
            dx, dy = (b[0] - a[0]) / L * w / 2, (b[1] - a[1]) / L * w / 2
            m.quad("fabric", (x - dx, y - dy, zz), (x + dx, y + dy, zz),
                   (x + dx, y + dy, zz - h), (x - dx, y - dy, zz - h), col)
            m.quad("fabric", (x - dx, y - dy, zz - h), (x + dx, y + dy, zz - h),
                   (x + dx, y + dy, zz), (x - dx, y - dy, zz), col)

# ------------------------------------------------------------------ ground layer
def build(cell, m, lod):
    sf = surfaces(cell)
    lane = _lane()
    tgt = _pave_target(sf)

    # worn paths: every mapped staircase to the nearest pavement
    if tgt is not None:
        for b in D.in_cell("buildings", cell):
            for (x, y, nx, ny) in _ents(b):
                if not _inb(x, y, 0.5): continue
                tp = nearest_points(Point(x, y), tgt)[1]
                if math.dist((x, y), (tp.x, tp.y)) > 60: continue
                r = rng(x, y, "bend")
                mid = ((x + tp.x) / 2 + r.uniform(-2, 2), (y + tp.y) / 2 + r.uniform(-2, 2))
                _worn(m, sf, lane, [(x, y), mid, (tp.x, tp.y)])

    _clothes(m, sf, lane, lod)

    # soil beds: the house front garden and two by the school side
    if not lod:
        for (bx, by, bw, bh) in ((1519.0, 5769.5, 7.0, 2.4), (1583.0, 5700.0, 6.0, 2.4), (1596.0, 5648.0, 3.6, 3.6)):
            if not _prop_ok(sf, lane, bx + bw / 2, by + bh / 2): continue
            m.drape("soil", sbox(bx, by, bx + bw, by + bh), 0.10, 2)

# ------------------------------------------------------------------ props
def place(cell):
    sf = surfaces(cell)
    lane = _lane()
    r = rng(cell, "street-life")

    for b in D.in_cell("buildings", cell):
        es = _ents(b)
        if not es: continue
        n = len(es)
        picks = [es[0], es[min(2, n - 1)]] if n > 2 else es[:1]
        for (x, y, nx, ny) in picks:
            rot = math.degrees(math.atan2(ny, nx))
            bx, by = x + nx * 2.6 - ny * 1.8, y + ny * 2.6 + nx * 1.8
            if _prop_ok(sf, lane, bx, by):
                yield "furniture/bench_iron", bx, by, _z(sf, bx, by), rot + r.uniform(-5, 5), 0.95 + 0.1 * r.random()
            tx, ty = x + nx * 1.2 + ny * 2.2, y + ny * 1.2 - nx * 2.2
            if _prop_ok(sf, lane, tx, ty):
                yield "furniture/bin_steel", tx, ty, _z(sf, tx, ty), r.uniform(0, 360), 1.0
        x, y, nx, ny = es[n // 2]
        rx, ry = x + nx * 3.0 + ny * 3.5, y + ny * 3.0 - nx * 3.5
        if _prop_ok(sf, lane, rx, ry):
            yield "furniture/bike_rack", rx, ry, _z(sf, rx, ry), math.degrees(math.atan2(-nx, ny)), 1.0

    # transformer cabinets between the slabs
    for (x, y) in ((1441.0, 5788.0), (1479.0, 5641.0), (1418.0, 5706.0)):
        if _prop_ok(sf, lane, x, y):
            yield "furniture/cabinet", x, y, _z(sf, x, y), r.uniform(0, 360), 1.2

    # waste containers in the gaps of the garage rows (none mapped in this cell)
    for (x, y, a) in ((1556.0, 5652.0, -40.0), (1557.7, 5651.1, -40.0), (1462.5, 5734.5, -40.0)):
        if _prop_ok(sf, lane, x, y):
            yield "furniture/container", x, y, _z(sf, x, y), a + r.uniform(-4, 4), 1.0
    if _prop_ok(sf, lane, 1554.0, 5650.0):
        yield "furniture/trashbag", 1554.0, 5650.0, _z(sf, 1554.0, 5650.0), r.uniform(0, 360), r.uniform(0.85, 1.1)
    if _prop_ok(sf, lane, 1464.5, 5733.0):
        yield "furniture/trashbag", 1464.5, 5733.0, _z(sf, 1464.5, 5733.0), r.uniform(0, 360), r.uniform(0.85, 1.1)

    # a row of shrubs inside the school yard fence (west run, mapped loop)
    for k in range(8):
        t = 0.12 + 0.11 * k
        x = 1600.0 - 62.6 * t + 0.637 * 1.4; y = 5640.6 + 51.9 * t + 0.769 * 1.4
        if _prop_ok(sf, lane, x, y):
            yield "trees/shrub" if r.random() < 0.7 else "trees/shrub_b", x, y, _z(sf, x, y), r.uniform(0, 360), r.uniform(0.8, 1.2)

    # the house garden: fruit trees and a thuja hedge
    for (x, y) in ((1521.0, 5772.0), (1530.0, 5771.5)):
        if _prop_ok(sf, lane, x, y):
            yield "trees/fruit", x, y, _z(sf, x, y), r.uniform(0, 360), r.uniform(0.8, 0.95)
    for k in range(5):
        x = 1518.0 + 2.6 * k; y = 5768.6
        if _prop_ok(sf, lane, x, y):
            yield "trees/thuja", x, y, _z(sf, x, y), r.uniform(0, 360), r.uniform(0.8, 1.0)