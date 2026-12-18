"""Cell c01_33 (Модерно предградие – югозапад, villa quarter at Братя Станиславови /
Красино / Ростов): worn slab paths from every front door to the pavement, gravel
and dirt aprons in front of the garage and shed row, a few clothes lines, raised
vegetable beds and low wire garden fences in the yards, concrete pads at the
public building, and flowerbeds by the wood in the north.  Nothing tall goes into
a traffic lane or inside a building."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

SLAB_Z = 0.12          # worn slab paths: just under the pavement's 0.13, no coplanar faces
GRAVEL_Z = 0.09        # aprons over the 0.06 yard
SOIL_Z = 0.10          # beds
PAV = 0.13

TINTS = ("#c6c2b8", "#c9c5bb", "#c4c0b6", "#beb9ae")
DARK = ("#b2aea4", "#a8a49a")
GRAVEL = ("#c9c0ae", "#c2b9a6", "#cfc6b2")
SOILS = ("#8a7256", "#93795c", "#7e6a50")
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2", "#8f9aa8")
WOOD = "#6b4a33"


def _box(cell):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return sbox(x0, y0, x1, y1)


def _free(S, cb, g, dz_min=0.0):
    """Clip a shape to the cell and off everything that is already paved or built."""
    g = g.intersection(cb)
    for k in ("building", "carriageway", "pavement", "path_paved", "water"):
        q = S.get(k)
        if q is not None and not q.is_empty:
            g = g.difference(q.buffer(0.05))
    return g if (not g.is_empty and g.area > 0.4) else None


def _roads_near(cb):
    out = []
    for r in R.drivable():
        L = LineString([p[:2] for p in r["pts"]])
        if L.intersects(cb.buffer(25)):
            out.append((L, r["width"] / 2))
    return out


def _door(b):
    """Point just outside the front door of a house: middle of its main edge, pushed out."""
    e = b.main_edge()
    if not e or e["party"] > 0.5:
        return None
    ring = b.ring; i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    n = e["normal"]
    return (m[0] + n[0] * 0.5, m[1] + n[1] * 0.5), (m[0], m[1]), n


def _ok(x, y, S, cb, margin=0.6):
    """A spot where nothing may stand: off the lanes, out of the buildings, inside the cell."""
    if not cb.contains(Point(x, y)):
        return False
    if R.in_lane(x, y, margin):
        return False
    for k in ("building",):
        q = S.get(k)
        if q is not None and q.buffer(0.3).contains(Point(x, y)):
            return False
    return True


def _toward(roads, p):
    """Nearest road edge point in front of p: (x, y) on the carriageway edge, or None."""
    best = None
    for L, half in roads:
        s = L.project(Point(p))
        c = L.interpolate(s)
        d = math.dist(p, (c.x, c.y))
        if best is None or d < best[0]:
            best = (d, c, half)
    if best is None:
        return None
    d, c, half = best
    if d < half + 1.0:
        return None
    k = (d - half - 0.3) / d      # run from the door up to 30 cm short of the kerb
    return (p[0] + (c.x - p[0]) * k, p[1] + (c.y - p[1]) * k)


def _ribbon(m, g, mat, dz, step, tint, patches, r):
    m.drape(mat, g, dz, step, tint)
    if patches and g.area > 6:
        for _ in range(2):
            q = shapely.get_parts(g.representative_point().buffer(0).intersection(g))  # no-op guard
            b = g.bounds
            w = min(b[2] - b[0], b[3] - b[1]) or 1
            x = b[0] + (b[2] - b[0]) * r.uniform(0.25, 0.75); y = b[1] + (b[3] - b[1]) * r.uniform(0.25, 0.75)
            s = max(0.8, min(w * 0.4, 2.2))
            p = Point(x, y).buffer(s / 2, resolution=4).intersection(g)
            if p.area > 0.3:
                m.drape(mat, p, dz + 0.021, 4, r.choice(DARK))


def _pole_line(m, p0, p1, h, r):
    """Two poles and a sagging wire between them."""
    z0 = ground(*p0); z1 = ground(*p1)
    for p, z in ((p0, z0), (p1, z1)):
        m.tube("metal", [(p[0], p[1], z), (p[0], p[1], z + h)], 0.035, 5, "#6d7073")
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (z0 + z1) / 2 + h - 0.18)
    m.tube("rail", [(p0[0], p0[1], z0 + h), mid, (p1[0], p1[1], z1 + h)], 0.012, 4, "#5a5d60")
    # laundry hanging on the line
    L = math.dist(p0, p1)
    n = max(2, int(L / 2.2))
    for k in range(n):
        t = (k + 1) / (n + 1)
        x = p0[0] + (p1[0] - p0[0]) * t; y = p0[1] + (p1[1] - p0[1]) * t
        zz = (z0 + z1) / 2 + h - 0.18 - 0.36 * math.sin(math.pi * t) * (1 - abs(2 * t - 1) * 0.4)
        w = r.uniform(0.5, 0.9); d = (p1[0] - p0[0]) / L * w / 2, (p1[1] - p0[1]) / L * w / 2
        drop = r.uniform(0.55, 0.8)
        m.quad("fabric", (x - d[0], y - d[1], zz), (x + d[0], y + d[1], zz),
               (x + d[0] * 0.7, y + d[1] * 0.7 + 0.06, zz - drop), (x - d[0] * 0.7, y - d[1] * 0.7 + 0.06, zz - drop),
               color=r.choice(FABRIC))


def _bed(m, cx, cy, ux, uy, L, W, r):
    """Raised vegetable bed: soil inside two low wooden boards."""
    c = math.cos(math.radians(ux)); s = math.sin(math.radians(uy))
    a = (cx - c * L / 2, cy - s * L / 2); b = (cx + c * L / 2, cy + s * L / 2)
    g = LineString([a, b]).buffer(W / 2, cap_style=1, join_style=1)
    m.drape("soil", g, SOIL_Z, 2, r.choice(SOILS))
    v = (-s * (W / 2 + 0.03), c * (W / 2 + 0.03))
    for sgn in (1, -1):
        p0 = (a[0] + v[0] * sgn, a[1] + v[1] * sgn); p1 = (b[0] + v[0] * sgn, b[1] + v[1] * sgn)
        z = ground(*p0)
        m.box("wood", ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, z + 0.09), (L + 0.1, 0.06, 0.18),
              math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0])), WOOD)
    if r.random() < 0.7:                                       # a few rows of low greens
        for k in range(4):
            t = (k + 0.5) / 4
            x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
            m.drape("grass", Point(x, y).buffer(0.28, resolution=4), SOIL_Z + 0.07, 2, "#5d7a44")


def _wire_fence(m, pts, r):
    """Low garden fence: thin posts and two wire tubes."""
    for i in range(len(pts) - 1):
        p, q = pts[i], pts[i + 1]
        L = math.dist(p, q); n = max(1, int(L / 2.2))
        for k in range(n + 1):
            t = k / n
            x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
            z = ground(x, y)
            m.box("metal", (x, y, z + 0.55), (0.05, 0.05, 1.1), 0, "#6d7073")
        for h in (1.05, 0.6):
            m.tube("rail", [(p[0], p[1], ground(*p) + h), (q[0], q[1], ground(*q) + h)], 0.008, 3, "#787b7e")


def build(cell, m, lod):
    if lod:
        return
    S = surfaces(cell); cb = _box(cell); r = rng(cell, "det")
    roads = _roads_near(cb)
    houses = [b for b in D.in_cell("buildings", cell) if b.kind in ("house", "yes", "apartments")]
    outs = [b for b in D.in_cell("buildings", cell) if b.kind in ("garage", "shed") or (b.kind == "yes" and b.height < 3.0)]

    # ---- worn slab paths from the front doors to the pavement
    for k, b in enumerate(houses):
        d = _door(b)
        if not d:
            continue
        dp, mp, n = d
        t = _toward(roads, dp)
        if not t or math.dist(dp, t) > 26:
            continue
        g = LineString([dp, t]).buffer(0.55, cap_style=1, join_style=1)
        g = _free(S, cb, g)
        if g:
            _ribbon(m, g, "paving_slab", SLAB_Z, 4, r.choice(TINTS), True, rng(b.id, "path"))

    # ---- gravel / dirt aprons in front of the garages and sheds
    for b in outs:
        g = shapely.Polygon(b.ring).buffer(1.3, join_style=2).difference(shapely.Polygon(b.ring).buffer(-0.2))
        g = _free(S, cb, g)
        if g:
            r2 = rng(b.id, "apron")
            grav = r2.random() < 0.78
            m.drape("gravel" if grav else "soil", g, GRAVEL_Z, 4, r2.choice(GRAVEL if grav else SOILS))

    # ---- concrete pad at the public building's door
    pub = next((b for b in D.in_cell("buildings", cell) if b.kind == "public"), None)
    if pub:
        d = _door(pub)
        if d:
            dp, mp, n = d
            t = (mp[0] + n[0] * 2.6, mp[1] + n[1] * 2.6)
            g = LineString([mp, t]).buffer(2.6, cap_style=1).intersection(cb)
            g = _free(S, cb, g)
            if g:
                m.drape("paving_slab", g, PAV, 2, "#c9c5bb")

    # ---- clothes lines and vegetable beds in the side and back yards of the single-family houses
    singles = [b for b in houses if b.kind == "house"]
    done = 0
    for b in singles:
        if done >= 14:
            break
        r2 = rng(b.id, "yard")
        if r2.random() > 0.30:
            continue
        d = _door(b)
        if not d:
            continue
        dp, mp, n = d
        side = (-n[1], n[0])
        sgn = 1.0 if r2.random() < 0.5 else -1.0
        cx = mp[0] + n[0] * r2.uniform(-1.0, 3.0) + side[0] * sgn * r2.uniform(4.0, 8.0)
        cy = mp[1] + n[1] * r2.uniform(-1.0, 3.0) + side[1] * sgn * r2.uniform(4.0, 8.0)
        if not _ok(cx, cy, S, cb, 1.0):
            continue
        if r2.random() < 0.5:                                   # clothes line
            ang = r2.uniform(0, math.pi)
            L = r2.uniform(5, 8)
            p0 = (cx - math.cos(ang) * L / 2, cy - math.sin(ang) * L / 2)
            p1 = (cx + math.cos(ang) * L / 2, cy + math.sin(ang) * L / 2)
            pm = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
            if not all(_ok(*p, S, cb, 0.8) for p in (p0, p1, pm)):
                continue
            _pole_line(m, p0, p1, 1.9, r2)
        else:                                                   # vegetable bed
            ang = r2.uniform(0, math.pi)
            L = r2.uniform(4, 6); W = 1.5
            c, s = math.cos(ang), math.sin(ang)
            corners = [(cx + c * L / 2 * u + -s * W / 2 * v, cy + s * L / 2 * u + c * W / 2 * v)
                       for u in (-1, 1) for v in (-1, 1)]
            if not all(_ok(*p, S, cb, 0.6) for p in corners):
                continue
            _bed(m, cx, cy, ang, ang, L, W, r2)
        done += 1

    # ---- two low wire garden fences at the corners of the big lots (single-family houses only)
    fences = 0
    for b in singles:
        if fences >= 2:
            break
        r2 = rng(b.id, "fence")
        if r2.random() > 0.15:
            continue
        d = _door(b)
        if not d:
            continue
        dp, mp, n = d
        side = (-n[1], n[0]); L = r2.uniform(10, 16)
        p0 = (mp[0] + side[0] * L / 2 + n[0] * 5.5, mp[1] + side[1] * L / 2 + n[1] * 5.5)
        p1 = (mp[0] - side[0] * L / 2 + n[0] * 5.5, mp[1] - side[1] * L / 2 + n[1] * 5.5)
        pts = [(p0[0] + (p1[0] - p0[0]) * k / 4, p0[1] + (p1[1] - p0[1]) * k / 4) for k in range(5)]
        if not all(_ok(*p, S, cb, 0.8) for p in pts):
            continue
        _wire_fence(m, pts, r2)
        fences += 1

    # ---- flowerbeds by the paths through the wood in the north
    wood = S.get("wood")
    if wood is not None and not wood.is_empty:
        for k in range(4):
            r2 = rng(cell, "bed", k)
            x = wood.centroid.x + r2.uniform(-28, 28); y = wood.centroid.y + r2.uniform(-18, 18)
            if not wood.contains(Point(x, y)) or R.in_lane(x, y, 1.5):
                continue
            g = Point(x, y).buffer(r2.uniform(1.4, 2.4), resolution=8)
            g = _free(S, cb, g)
            if g:
                m.drape("soil", g, 0.11, 2, r2.choice(SOILS))
                m.drape("grass", g.buffer(-0.35), 0.16, 2, "#5f7a44" if r2.random() < 0.5 else "#6f5f78")


def place(cell):
    """Extra furniture the map data does not name."""
    S = surfaces(cell); cb = _box(cell)
    z = lambda x, y: float(ground(x, y)) + (PAV if S.get("pavement") and S["pavement"].contains(Point(x, y)) else 0.0)

    def spot(x, y):
        """(x, y) out of the lanes and out of the buildings, or None."""
        p = R.push_out(x, y, 0.8)
        if p is None:
            return None
        x, y = p
        if not cb.contains(Point(x, y)) or S.get("building") and S["building"].buffer(0.5).contains(Point(x, y)):
            return None
        return x, y

    wood = S.get("wood")
    if wood is not None and not wood.is_empty:
        c = wood.centroid
        for name, dx, dy, rot in (("bench", -6, 4, 120), ("bench", 9, -6, 300), ("bin_steel", 2, 9, 0)):
            p = spot(c.x + dx, c.y + dy)
            if p:
                yield f"furniture/{name}", p[0], p[1], z(*p), rot, 1.0
    # bench by the crossing at the south end of Братя Станиславови
    p = spot(-1573.5, 5018.5)
    if p:
        yield "furniture/bench", p[0], p[1], z(*p), 20, 1.0
    # waste bins where the garage lane meets the street
    for i, (x, y) in enumerate(((-1524.0, 5147.0), (-1523.0, 5147.5))):
        p = spot(x, y)
        if p:
            yield "furniture/bin_steel", p[0], p[1], z(*p), i * 90, 1.0