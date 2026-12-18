"""c17_37 - Nadezhda 2 East, north end ofLEV Tolstoy: street-level life between the
БС-69 slabs (229/230), the 1964-65 row and бл.26: worn dirt paths from every mapped
staircase to the pavement, a chain-link cage around the mini-pitch by the public
building, clothes lines in the yards, benches, bins, bike racks, transformer cabinets
and scrub on the brownfield. Standalone: helpers are copied, nothing is imported
from other cell files."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, roads

X0, Y0, X1, Y1 = 1600, 5800, 1800, 6000          # cell bounds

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

# ------------------------------------------------------------------ the cage
CAGE = (1602.3, 5903.8, 1628.2, 5925.0)          # mini-pitch by the public building
CAGE_H = 2.5
GATE_Y, GATE_W = 5914.4, 2.4                     # opening on the east side

def _cage(m, lod):
    x0, y0, x1, y1 = CAGE
    z = float(ground(x0, y0))
    g0, g1 = GATE_Y - GATE_W / 2, GATE_Y + GATE_W / 2
    # the residential street clips the pitch's SW corner: west and south runs start clear of it
    runs = [((x0, 5909.5), (x0, y1)), ((x1, y0), (x1, g0)), ((x1, g1), (x1, y1)),
            ((x1, y1), (x0, y1)), ((1613.5, y0), (x1, y0))]
    step = 5.0 if lod else 2.6
    for a, b in runs:
        L = math.dist(a, b)
        if L < 0.3: continue
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        n = max(1, int(round(L / step)))
        for k in range(n + 1):
            t = L * k / n
            px, py = a[0] + ux * t, a[1] + uy * t
            m.box("metal", (px, py, z + CAGE_H / 2 - 0.1), (0.06, 0.06, CAGE_H + 0.2), color="#7d8388", bottom=False)
        m.tube("metal", [(a[0], a[1], z + CAGE_H), (b[0], b[1], z + CAGE_H)], 0.025, sides=4, color="#7d8388")
        if lod: continue
        sub = 1.3
        ns = max(1, int(round(L / sub)))
        for k in range(ns):
            ax, ay = a[0] + ux * L * k / ns, a[1] + uy * L * k / ns
            bx, by = a[0] + ux * L * (k + 1) / ns, a[1] + uy * L * (k + 1) / ns
            for (e, f) in (((ax, ay, z + 0.1), (bx, by, z + CAGE_H - 0.05)),
                           ((ax, ay, z + CAGE_H - 0.05), (bx, by, z + 0.1))):
                dx, dy = f[0] - e[0], f[1] - e[1]
                l3 = math.hypot(dx, dy) or 1
                px, py = -dy / l3 * 0.017, dx / l3 * 0.017
                A = (e[0] - px, e[1] - py, e[2]); B = (f[0] - px, f[1] - py, f[2])
                C = (f[0] + px, f[1] + py, f[2]); E = (e[0] + px, e[1] + py, e[2])
                m.quad("metal_dark", A, B, C, E, "#82888e"); m.quad("metal_dark", E, C, B, A, "#82888e")
    # gate leaf, swung open inwards
    m.box("metal", (x1 - 0.03, g0 + 0.05, z + 1.0), (0.05, 0.06, 2.0), color="#666c72", bottom=False)

# ------------------------------------------------------------------ clothes lines
LINES = [((1646.0, 5826.0), (1652.5, 5832.5)), ((1629.5, 5870.5), (1636.5, 5876.0))]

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
                mid = ((x + tp.x) / 2, (y + tp.y) / 2)
                r = rng(x, y, "bend")
                mid = (mid[0] + r.uniform(-2, 2), mid[1] + r.uniform(-2, 2))
                _worn(m, sf, lane, [(x, y), mid, (tp.x, tp.y)])

    _cage(m, lod)
    _clothes(m, sf, lane, lod)

    # soil beds by the public building and at the бл.26 corner
    if not lod:
        for (bx, by, bw, bh) in ((1636.0, 5927.5, 7.0, 2.6), (1782.0, 5822.0, 5.0, 2.4)):
            if not _prop_ok(sf, lane, bx, by): continue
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
        # a bench and a bin beside two of the staircases, a rack a little further on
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
            tang = math.degrees(math.atan2(-nx, ny))
            yield "furniture/bike_rack", rx, ry, _z(sf, rx, ry), tang, 1.0

    # transformer cabinets between the slabs and the shops
    for (x, y) in ((1660.5, 5817.0), (1616.0, 5868.0), (1633.0, 5926.0)):
        if _prop_ok(sf, lane, x, y):
            yield "furniture/cabinet", x, y, _z(sf, x, y), r.uniform(0, 360), 1.2

    # one bench and a bin by the pitch gate, facing the cage
    if _prop_ok(sf, lane, 1630.5, 5914.4):
        yield "furniture/bench_iron", 1630.5, 5914.4, _z(sf, 1630.5, 5914.4), 180.0, 1.0
    if _prop_ok(sf, lane, 1631.5, 5911.0):
        yield "furniture/bin_steel", 1631.5, 5911.0, _z(sf, 1631.5, 5911.0), 0.0, 1.0

    # scrub and young trees colonising the brownfield south-east of бл.26
    bx0, by0, bx1, by1 = 1729.0, 5842.0, 1778.0, 5905.0
    for i in range(16):
        x = bx0 + (bx1 - bx0) * r.random(); y = by0 + (by1 - by0) * r.random()
        if not _prop_ok(sf, lane, x, y): continue
        nm = "trees/shrub" if r.random() < 0.7 else "trees/shrub_b"
        yield nm, x, y, _z(sf, x, y), r.uniform(0, 360), r.uniform(0.75, 1.25)
    for (x, y) in ((1745.0, 5918.0), (1758.0, 5908.0), (1736.0, 5860.0)):
        if _prop_ok(sf, lane, x, y):
            yield "trees/fruit", x, y, _z(sf, x, y), r.uniform(0, 360), r.uniform(0.8, 1.0)