"""c17_36 - Nadezhda 2 East, south of the school: the 16-storey towers бл.36/39,
the БС-2-63 six-storeys бл.35/38, the "Музите" shop and the houses along Елов дол.
Street-level life: worn dirt paths from every mapped staircase to the pavement,
benches, bins and bike racks at the towers and the shop, flowerbeds, clothes
lines, fruit trees and shrubs in the house gardens. Standalone: helpers are
copied, nothing is imported from other cell files."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, roads

X0, Y0, X1, Y1 = 1600, 5600, 1800, 5800          # cell bounds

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

def _long_edge(b):
    """Midpoint of the longest facade edge + outward normal (for unmapped doors)."""
    ring = b["ring"]; n = len(ring)
    cx = sum(p[0] for p in ring) / n; cy = sum(p[1] for p in ring) / n
    best, bi = -1, 0
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        if math.dist(p, q) > best: best, bi = math.dist(p, q), i
    p, q = ring[bi], ring[(bi + 1) % n]
    L = best or 1
    x, y = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
    if nx * (cx - x) + ny * (cy - y) > 0: nx, ny = -nx, -ny
    return x, y, nx, ny

# ------------------------------------------------------------------ clothes lines
LINES = [((1774.0, 5706.5), (1780.5, 5703.5)), ((1775.0, 5768.5), (1781.5, 5766.5))]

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

    # soil beds in front of the Елов дол houses and by the shop
    if not lod:
        for (bx, by, bw, bh) in ((1779.5, 5698.0, 6.0, 2.2), (1762.0, 5705.0, 5.0, 2.2),
                                 (1776.0, 5766.0, 6.0, 2.2), (1660.0, 5624.5, 5.0, 2.0)):
            if not _prop_ok(sf, lane, bx + bw / 2, by + bh / 2): continue
            m.drape("soil", sbox(bx, by, bx + bw, by + bh), 0.10, 2)

# ------------------------------------------------------------------ props
def place(cell):
    sf = surfaces(cell)
    lane = _lane()
    r = rng(cell, "street-life")

    for b in D.in_cell("buildings", cell):
        es = _ents(b)
        if es:
            n = len(es)
            picks = [es[0], es[min(2, n - 1)]] if n > 2 else es[:1]
        else:
            if (b.get("kind") or "") not in ("apartments",): continue
            if b.get("levels", 0) < 10: continue           # only the towers get guess-furniture
            picks = [_long_edge(b)]
        for (x, y, nx, ny) in picks:
            rot = math.degrees(math.atan2(ny, nx))
            bx, by = x + nx * 2.6 - ny * 1.8, y + ny * 2.6 + nx * 1.8
            if _prop_ok(sf, lane, bx, by):
                yield "furniture/bench_iron", bx, by, _z(sf, bx, by), rot + r.uniform(-5, 5), 0.95 + 0.1 * r.random()
            tx, ty = x + nx * 1.2 + ny * 2.2, y + ny * 1.2 - nx * 2.2
            if _prop_ok(sf, lane, tx, ty):
                yield "furniture/bin_steel", tx, ty, _z(sf, tx, ty), r.uniform(0, 360), 1.0
        x, y, nx, ny = picks[-1]
        rx, ry = x + nx * 3.0 + ny * 3.5, y + ny * 3.0 - nx * 3.5
        if _prop_ok(sf, lane, rx, ry):
            yield "furniture/bike_rack", rx, ry, _z(sf, rx, ry), math.degrees(math.atan2(-nx, ny)), 1.0

    # the shop front: a bench, a bin and a rack on the pavement side
    for (nm, x, y, rot) in (("furniture/bench_iron", 1663.0, 5626.5, 90.0),
                            ("furniture/bin_steel", 1665.5, 5626.0, 0.0),
                            ("furniture/bike_rack", 1670.0, 5626.0, 0.0)):
        if _prop_ok(sf, lane, x, y):
            yield nm, x, y, _z(sf, x, y), rot, 1.0

    # transformer cabinets by the towers
    for (x, y) in ((1690.0, 5712.0), (1680.0, 5652.0)):
        if _prop_ok(sf, lane, x, y):
            yield "furniture/cabinet", x, y, _z(sf, x, y), r.uniform(0, 360), 1.2

    # containers on the service side of бл.38 (none mapped in this cell)
    for (x, y) in ((1731.0, 5652.0), (1732.7, 5651.3)):
        if _prop_ok(sf, lane, x, y):
            yield "furniture/container", x, y, _z(sf, x, y), -35.0 + r.uniform(-4, 4), 1.0

    # benches on the school-side path
    for (x, y, rot) in ((1622.0, 5756.0, 180.0), (1648.0, 5762.0, 160.0)):
        if _prop_ok(sf, lane, x, y):
            yield "furniture/bench_iron", x, y, _z(sf, x, y), rot, 1.0

    # house gardens along Елов дол: shrubs, fruit trees, thuja hedge
    for i in range(12):
        x = 1762.0 + 30.0 * r.random(); y = 5600.0 + 180.0 * r.random()
        if not _prop_ok(sf, lane, x, y): continue
        nm = "trees/shrub" if r.random() < 0.7 else "trees/shrub_b"
        yield nm, x, y, _z(sf, x, y), r.uniform(0, 360), r.uniform(0.75, 1.2)
    for (x, y) in ((1782.0, 5697.0), (1786.0, 5700.5), (1779.0, 5764.0), (1766.0, 5703.0)):
        if _prop_ok(sf, lane, x, y):
            yield "trees/fruit", x, y, _z(sf, x, y), r.uniform(0, 360), r.uniform(0.8, 0.95)
    for k in range(6):
        x = 1770.0 + 1.0 * k * r.uniform(0.9, 1.1); y = 5764.5 + 0.4 * math.sin(k)
        if _prop_ok(sf, lane, x, y):
            yield "trees/thuja", x, y, _z(sf, x, y), r.uniform(0, 360), r.uniform(0.8, 1.0)