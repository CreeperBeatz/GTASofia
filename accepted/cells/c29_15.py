"""Cell c29_15 — Орлов мост quarter: the everyday layer the map does not carry.

The Perlovska canal already gets its stone banks and parapet from ground/areas;
this file adds what people leave behind: café terraces with bistro tables and
parasols in front of the ground-floor places (The Movin, Manja kitchen,
Обедна кутия, Art Club, Бар Наклона), benches and bins along the canal where
the strip between bank and carriageway is wide enough, a bench and a bin by the
Орлов мост bus shelter, and worn dirt paths across the bare yards.

Nothing stands in a traffic lane or inside a building; every candidate is
filtered against surfaces() and roads.in_lane() before it is built.
"""
import math

import shapely
from shapely.geometry import LineString, Point

from ks import D, ground, rng, surfaces
from ks import roads as R
from signs import sign_uv

# ------------------------------------------------------------------ constants
TERRACE_OFF = (2.0, 1.6, 2.5)     # m from the facade to try for the table row
TABLE_R = 0.36                    # bistro table top radius
TABLE_H = 0.74
UMB_R = 1.15                      # parasol radius
BENCH_OFF = {"n": 3.9, "s": 3.4}  # m from the water edge to the bench line
BENCH_STEP = 17.0                 # m between benches along a bank
PATH_DZ = 0.09                    # worn dirt over yard (yard sits at 0.06)
PATH_W = 1.1

# worn paths: points across the bare yards (kept only where they stay on yard)
PATHS = [
    # forecourt of Сан Стефано 22А, between the block and the pavement
    ([(4006, 1533.5), (4013, 1537.5), (4020, 1541.5)], 1.0),
    # gap between the Тулово 7 block and its neighbour
    ([(4147, 1447.5), (4154, 1450.5), (4161, 1453.5)], 0.8),
    # along the Цар Иван Асен II row, worn between doors and the pavement
    ([(4132, 1462), (4150, 1468), (4168, 1474)], 0.7),
]

# bench / bin by the Орлов мост bus shelter (4124.9, 1482), on the pavement south of it
STOP_EXTRA = [
    ("furniture/bench", 4123.1, 1479.0, 75.0),
    ("furniture/bin_steel", 4123.9, 1478.2, 0.0),
]

# cafés: (building id, edge, at, parasol?, A-frame with this name or None)
CAFES = [
    ("w346983153", 1, 10.3, True, "The Movin"),
    ("w293370643", 8, 5.7, False, "Manja kitchen"),
    ("w293370643", 8, 3.0, False, None),
    ("w286585777", 5, 3.6, False, None),
    ("w346985959", 0, 9.0, True, None),
]


# ------------------------------------------------------------------ helpers
def _clear(sf, x, y, rad=0.35):
    """True if a disc at (x, y) stays out of buildings, roads, water and parking."""
    p = Point(x, y)
    for k in ("building", "carriageway", "water", "parking", "steps"):
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.intersects(g, p.buffer(rad)):
            return False
    return True


def _z(sf, x, y):
    """Standing height: over pavement +13 cm, over grass/yard +6 cm, else 0."""
    z = ground(x, y)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("grass", .06),
                  ("yard", .06), ("wood", .06)):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return z + dz
    return z


def _in_cell(x, y, m=1.5):
    return 4000 + m < x < 4200 - m and 1400 + m < y < 1600 - m


def _facade(bid, edge, at, off):
    """(x, y, wall angle deg, outward unit normal) at `at` m along the edge,
    moved `off` m out from the facade."""
    b = D.by_id[bid]
    Rg = b.ring
    p0, p1 = Rg[edge], Rg[(edge + 1) % len(Rg)]
    L = math.dist(p0, p1)
    if L < 1.2:
        return None
    t = min(max(at / L, 0.0), 1.0)
    px, py = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
    dx, dy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
    nx, ny = dy, -dx
    cx = sum(q[0] for q in Rg) / len(Rg)
    cy = sum(q[1] for q in Rg) / len(Rg)
    if (px + nx - cx) ** 2 + (py + ny - cy) ** 2 < (px - cx) ** 2 + (py - cy) ** 2:
        nx, ny = -nx, -ny
    return px + nx * off, py + ny * off, math.degrees(math.atan2(dy, dx)), (nx, ny)


def _banks(cell):
    """The two long bank chains of the canal water polygon with their outward
    (away from water) unit normal and which side of the axis they lie on.

    The chains grow along the ring from the longest edge while consecutive
    edges keep roughly the same direction, so the bends of the river stay in
    one chain and the short end caps at the cell border drop out."""
    g = surfaces(cell).get("water")
    if g is None or g.is_empty:
        return []
    ring = list(g.exterior.simplify(0.15).coords)
    pts = [ring[0]]
    for p in ring[1:]:
        if math.dist(p, pts[-1]) > 0.12:
            pts.append(p)
    if len(pts) > 1 and math.dist(pts[0], pts[-1]) < 0.12:
        pts.pop()
    n = len(pts)
    if n < 4:
        return []
    poly = shapely.Polygon(pts)

    def edge(i):
        a, b = pts[i], pts[(i + 1) % n]
        L = math.dist(a, b)
        if L < 1e-6:
            return None
        return i, L, ((b[0] - a[0]) / L, (b[1] - a[1]) / L)

    edges = [edge(i) for i in range(n)]
    valid = [e for e in edges if e]
    if not valid:
        return []
    seed = max(valid, key=lambda e: e[1])                 # longest edge = one bank
    used = {seed[0]}
    chains = {seed[0]: [pts[seed[0]], pts[(seed[0] + 1) % n]]}   # start: seed edge
    for step in (1, -1):                                  # grow both ways
        i = seed[0]
        while True:
            j = (i + step) % n
            e = edges[j]
            if e is None or j in used:
                break
            prev = edges[i]
            d0, d1 = prev[2], e[2]
            if abs(d0[0] * d1[0] + d0[1] * d1[1]) < 0.8:  # direction change too sharp
                break
            used.add(j)
            if step > 0:
                chains[seed[0]].append(pts[(j + 1) % n])
            else:
                chains[seed[0]].insert(0, pts[j])
            i = j
    # the second bank: grow from the longest edge not yet used
    rest = [e for e in valid if e[0] not in used and e[1] > 20]
    if rest:
        seed2 = max(rest, key=lambda e: e[1])
        used2 = {seed2[0]}
        ch2 = [pts[seed2[0]], pts[(seed2[0] + 1) % n]]
        for step in (1, -1):
            i = seed2[0]
            while True:
                j = (i + step) % n
                e = edges[j]
                if e is None or j in used or j in used2:
                    break
                d0, d1 = edges[i][2], e[2]
                if abs(d0[0] * d1[0] + d0[1] * d1[1]) < 0.8:
                    break
                used2.add(j)
                if step > 0:
                    ch2.append(pts[(j + 1) % n])
                else:
                    ch2.insert(0, pts[j])
                i = j
        chains["b2"] = ch2

    out = []
    for key, ch in chains.items():
        if len(ch) < 2 or LineString(ch).length < 20:
            continue
        out.append((ch, poly))
    return out


# ------------------------------------------------------------------ small props
def _table(m, x, y, z):
    """Round bistro table: cast-iron post, round top, cross feet."""
    ring = [(x + TABLE_R * math.cos(i * math.tau / 10), y + TABLE_R * math.sin(i * math.tau / 10))
            for i in range(10)]
    m.prism("metal_dark", ring, z + TABLE_H - 0.03, z + TABLE_H, color="#3f4247")
    m.tube("metal_dark", [(x, y, z + 0.02), (x, y, z + TABLE_H - 0.03)], 0.035, 6, "#3f4247")
    for a in (0.4, 0.4 + math.pi / 2):
        dx, dy = math.cos(a) * 0.24, math.sin(a) * 0.24
        m.box("metal_dark", (x + dx / 2, y + dy / 2, z + 0.02),
              (abs(dx) * 2 + 0.05, abs(dy) * 2 + 0.05, 0.04),
              rot=math.degrees(a), color="#3f4247", bottom=False)


def _chair(m, x, y, z, rot):
    """Metal café chair facing +x before rotation: seat, back, four legs."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def P(dx, dy):
        return x + ca * dx - sa * dy, y + sa * dx + ca * dy
    m.box("metal_dark", (*P(0, 0), z + 0.44), (0.36, 0.36, 0.035), rot=rot, color="#4a4d52", bottom=False)
    m.box("metal_dark", (*P(-0.17, 0), z + 0.62), (0.03, 0.36, 0.34), rot=rot, color="#4a4d52")
    for dx, dy in ((-0.15, -0.15), (0.15, -0.15), (0.15, 0.15), (-0.15, 0.15)):
        lx, ly = P(dx, dy)
        m.tube("metal_dark", [(lx, ly, z + 0.01), (lx, ly, z + 0.43)], 0.014, 4, "#4a4d52")


def _parasol(m, x, y, z, color):
    """Market parasol over a table: wooden pole + shallow cone."""
    m.tube("wood", [(x, y, z + 0.02), (x, y, z + 2.15)], 0.025, 6, "#6b573f")
    m.revolve("fabric", [(0.03, 2.34), (UMB_R, 2.0)], (x, y, z), sides=8, color=color)


def _planter(m, x, y, z, rot, r):
    m.box("concrete", (x, y, z + 0.21), (0.55, 0.55, 0.42), rot=rot, color="#a9a296")
    m.box("hedge", (x, y, z + 0.56), (0.46, 0.46, 0.34), rot=rot + 20,
          color=("#6f8a4d", "#7d9455", "#647d47")[int(r.random() * 3)], bottom=False)


def _aframe(m, x, y, z, rot, nrm, text):
    """Sandwich stand: two boards leaning together, the front one carries the
    shop name from the sign atlas and faces down the street."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    nx, ny = nrm
    tilt = math.radians(12)
    st, ct = math.sin(tilt), math.cos(tilt)
    w, h = 0.34, 0.72

    def P(dx, dz, n):
        lean = st * dz
        return (x + ca * dx + nx * (n + lean), y + sa * dx + ny * (n + lean), z + ct * dz)
    for s in (1, -1):                      # front board (sign), back board (wood)
        n = 0.04 * s
        A, B = P(-w, 0.02, n), P(w, 0.02, n)
        C, Dd = P(w, h, n), P(-w, h, n)
        if s > 0:
            m.quad("sign", A, B, C, Dd, uv=sign_uv(text))
        else:
            m.quad("wood", Dd, C, B, A, color="#7a6647")
    m.box("wood", (*P(0, h + 0.02, 0)[:2], z + ct * (h + 0.02)),
          (2 * w + 0.06, 0.06, 0.05), rot=rot, color="#7a6647")


def _terrace(m, sf, bid, edge, at, umb, sign_name, r):
    """A café terrace: two tables with chairs, planters, maybe parasol, A-frame."""
    spot = None
    for off in TERRACE_OFF:
        f = _facade(bid, edge, at, off)
        if f is None:
            return
        x, y, ang, (nx, ny) = f
        if not _in_cell(x, y, 1.2) or not _clear(sf, x, y, 0.5) or R.in_lane(x, y, 0.25):
            continue
        spot = (x, y, ang, nx, ny)
        break
    if spot is None:
        return
    x, y, ang, nx, ny = spot
    z = _z(sf, x, y)
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for du in (-1.5, 1.5):
        tx, ty = x + ca * du, y + sa * du
        if not _clear(sf, tx, ty, 0.45) or R.in_lane(tx, ty, 0.25):
            continue
        tz = _z(sf, tx, ty)
        _table(m, tx, ty, tz)
        # chairs flank the table across it, both facing the table
        for s in (1, -1):
            cxp, cyp = tx + nx * 0.72 * s, ty + ny * 0.72 * s
            if not _clear(sf, cxp, cyp, 0.3) or R.in_lane(cxp, cyp, 0.2):
                continue
            face = math.degrees(math.atan2(-ny * s, -nx * s)) + r.uniform(-12, 12)
            _chair(m, cxp, cyp, _z(sf, cxp, cyp), face)
        if umb and du < 0:
            _parasol(m, tx, ty, tz, r.choice(("#a8543f", "#b0a98f", "#77808a")))
    for du in (-3.1, 3.1):                 # planters at both ends
        px, py = x + ca * du, y + sa * du
        if _clear(sf, px, py, 0.4) and not R.in_lane(px, py, 0.2):
            _planter(m, px, py, _z(sf, px, py), ang, r)
    if sign_name:
        sx, sy = x + ca * 2.7 + nx * 0.6, y + sa * 2.7 + ny * 0.6
        if _in_cell(sx, sy, 1.0) and _clear(sf, sx, sy, 0.4) and not R.in_lane(sx, sy, 0.2):
            _aframe(m, sx, sy, _z(sf, sx, sy), ang, (nx, ny), sign_name)


# ------------------------------------------------------------------ entry point
def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "c29_15")

    # ---- worn dirt paths across the bare yards (flat: safe at any lod)
    yard = sf.get("yard")
    if yard is not None and not yard.is_empty:
        for pts, wm in PATHS:
            line = LineString(pts).buffer(PATH_W * wm, cap_style=2, join_style=2)
            worn = line.intersection(yard)
            if worn.is_empty or worn.area < 4:
                continue
            mat = "gravel" if r.random() < 0.4 else "soil"
            tint = None if r.random() < 0.5 else ("#c9c2b4" if mat == "gravel" else "#b7a894")
            m.drape(mat, worn, PATH_DZ, 4 if lod == 0 else 10, tint)

    if lod:                       # lod 1: paths only
        return

    # ---- café terraces on the ground-floor places
    done = {}
    for bid, edge, at, umb, sign_name in CAFES:
        key = (bid, edge)
        if key in done and abs(at - done[key]) < 4.0:
            continue                      # one terrace per shop cluster
        done[key] = at
        _terrace(m, sf, bid, edge, at, umb, sign_name, r)


def place(cell):
    sf = surfaces(cell)
    rr = rng(cell, "canal")

    # ---- benches and bins along the canal, facing the water
    for ch, poly in _banks(cell):
        line = LineString(ch)
        s = 8.0
        while s < line.length - 6.0:
            p = line.interpolate(s)
            q = line.interpolate(min(s + 0.8, line.length))
            r0 = line.interpolate(max(s - 0.8, 0.0))
            dx, dy = q.x - r0.x, q.y - r0.y
            L = math.hypot(dx, dy) or 1.0
            tx, ty = dx / L, dy / L
            nx, ny = ty, -tx                       # one perpendicular...
            if poly.contains(Point(p.x + nx * 0.8, p.y + ny * 0.8)):
                nx, ny = -nx, -ny                  # ...turned away from the water
            off = BENCH_OFF["n" if ny > 0 else "s"]
            x, y = p.x + nx * off, p.y + ny * off
            face = math.degrees(math.atan2(-ny, -nx))   # toward the water
            if _in_cell(x, y, 2.0) and _clear(sf, x, y, 0.5) and not R.in_lane(x, y, 0.35):
                if any((g := sf.get(k)) is not None and not g.is_empty and g.contains(Point(x, y))
                       for k in ("grass", "yard", "pavement", "path_paved")):
                    yield "furniture/bench", round(x, 2), round(y, 2), round(_z(sf, x, y), 2), \
                        round(face + rr.uniform(-6, 6), 1), round(0.92 + 0.16 * rr.random(), 3)
                    w = line.interpolate(min(s + 1.6, line.length))
                    bx, by = x + (w.x - p.x), y + (w.y - p.y)
                    if _clear(sf, bx, by, 0.35) and not R.in_lane(bx, by, 0.3):
                        yield "furniture/bin_steel", round(bx, 2), round(by, 2), \
                            round(_z(sf, bx, by), 2), round(rr.uniform(0, 360), 1), 1.0
            s += BENCH_STEP

    # ---- by the Орлов мост bus shelter
    for name, x, y, rot in STOP_EXTRA:
        if _in_cell(x, y, 2.0) and _clear(sf, x, y, 0.5) and not R.in_lane(x, y, 0.35):
            yield name, x, y, round(_z(sf, x, y), 2), rot, 1.0