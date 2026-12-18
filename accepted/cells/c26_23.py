"""Cell c26_23 (Centre, Oborishte NW): hand-made ground details.

The quarter north of бул. Сливница is old Sofia: narrow cobbled Панагюрище with a
row of 3-8 floor brick blocks on one side and detached garden houses (10-40 m deep
gardens) on the other, plus Дунав street, garage rows and the ПС Дунав substation.

What this module adds on top of the shared ground/props modules:
  - worn earth paths from every garden-house gate to the street (no footways here),
  - a few low wooden post-and-rail garden fences with a gate gap where the path crosses,
  - clothes lines and small vegetable patches in the deep gardens,
  - benches / a bin / a post box at the "пл. Сточна гара" bus stop (place()).

Sizes are in metres; colours muted. Everything deterministic via rng().
"""
import math
from shapely.geometry import Point, Polygon, LineString
from ks import D, Wall, ground, rng, surfaces

CELL = "c26_23"

# ------------------------------------------------------------------ tunables
PATH_W = 1.25          # worn earth path width
PATH_DZ = 0.09         # sits above grass/yard drapes (0.06), below pavement (0.13)
FENCE_H = 1.15         # garden fence post height
FENCE_SPAN = 11.0      # fence half-length along the street
GATE_W = 2.6           # gate gap width
POST_STEP = 2.6
RAIL_HS = (0.52, 0.95)
CL_LINE_L = 6.0        # clothes line length
CL_POLE_H = 2.2
PLOT_W, PLOT_L = 5.0, 8.0
FABRIC = ["#b9c4c9", "#c9c2b2", "#aebbb4", "#c4b3ab", "#d0cbb8"]
WOOD = "#8a6f52"
SOIL = "#7a6a52"


# ------------------------------------------------------------------ small helpers (copied, this file stands alone)
def _roads(cell):
    out = []
    for r in D.in_cell("roads", cell):
        pts = r.get("pts") or []
        if len(pts) < 2 or r.get("kind") in ("footway", "steps", "path"):
            continue
        out.append((LineString([p[:2] for p in pts]), r["width"] / 2.0, r))
    return out


def _nearest(roads, x, y):
    """(qx, qy, angle_deg, halfwidth) of the nearest road centreline point."""
    p = Point(x, y); best, bd = None, 1e18
    for g, hw, r in roads:
        q = g.interpolate(g.project(p))
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd, best = d, (q.x, q.y, g, hw)
    if best is None:
        return None
    return best[0], best[1], best[2], best[3]


def _house_fronts(cell, roads):
    """Garden houses: (building, edge_mid, outward normal, nearest road point + halfwidth)."""
    out = []
    for b in D.in_cell("buildings", cell):
        lv = b.get("levels") or 1
        if lv > 2 or b.get("kind") in ("garage", "garages", "shed", "retail", "service", "commercial"):
            continue
        ring = b["ring"]; cx = sum(p[0] for p in ring) / len(ring); cy = sum(p[1] for p in ring) / len(ring)
        near = _nearest(roads, cx, cy)
        if not near:
            continue
        qx, qy, _g, hw = near
        dist = math.hypot(qx - cx, qy - cy)
        if not (7.0 < dist < 48.0):
            continue
        # edge of the building nearest the road
        bi, bm, best = None, None, 1e18
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            d = (qx - mx) ** 2 + (qy - my) ** 2
            if d < best:
                best, bi, bm = d, i, (mx, my)
        e = (b.get("edges") or [None] * len(ring))[bi]
        nrm = (e or {}).get("normal") or [0, 0]
        out.append((b, bm, nrm, qx, qy, hw, dist))
    return out


def _box(m, mat, x, y, z, sx, sy, sz, rot=0.0, color=None):
    m.box(mat, (x, y, z), (sx, sy, sz), rot, color)


def _rail(m, x0, y0, z0, x1, y1, z1, r=0.035):
    m.tube("wood", [(x0, y0, z0), (x1, y1, z1)], r, sides=5, color=WOOD)


# ------------------------------------------------------------------ ПС Дунав substation street walls
def _ps_wall(m):
    """The utility module only dresses the one wall nearest a road: the substation's two
    long street walls (36 m and 29 m) stay blank. Add plinth, high vent grilles, weathering
    and a gravel apron, 2-3 cm clear of the shared wall."""
    b = D.by_id.get("w166921187")
    if not b:
        return
    r = rng("w166921187", "pswall")
    ring, E = b["ring"], {e["i"]: e for e in b.get("edges") or []}
    v0 = b.zg - b.z0
    for i in (4, 5):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        w = Wall(p, q, b.z0, b.z1)
        if w.L < 5:
            continue
        nrm = (E.get(i) or {}).get("normal") or [0, 0]
        m.block("concrete", w, 0, v0, w.L, 0.9, 0.02, 0.05, "#9b978d")           # plinth band
        for k in range(max(2, int(w.L / 7))):                                     # high vent grilles
            u = min(max((k + 0.5) * w.L / max(2, int(w.L / 7)) - 0.57 + r.uniform(-0.5, 0.5), 0.4), w.L - 1.7)
            m.block("concrete", w, u - 0.07, w.H - 1.55, 1.14, 0.45, 0.02, 0.09, "#9b978d")
            m.panel("metal_dark", w, u, w.H - 1.47, 1.0, 0.3, 0.095, "#45433d")
            for j in range(3):
                m.block("metal", w, u + 0.03, w.H - 1.41 + j * 0.09, 0.94, 0.03, 0.10, 0.14, "#77756c")
        for k in range(int(w.L / 4)):                                             # sun-faded plaster patches
            pw, ph = r.uniform(0.8, 2.4), r.uniform(0.5, 1.5)
            pu = r.uniform(0.3, max(0.4, w.L - pw - 0.3))
            pv = r.uniform(v0 + 1.1, max(v0 + 1.2, w.H - ph - 1.8))
            m.panel("plaster", w, pu, pv, pw, ph, 0.02, r.choice(["#a9aba1", "#b1b3a9", "#a0a29a", "#b6b8ae"]))
        a, c = w.at(0.4, 0, 0.0), w.at(w.L - 0.4, 0, 0.0)
        apron = Polygon([(a[0], a[1]), (c[0], c[1]),
                        (c[0] + nrm[0] * 2.3, c[1] + nrm[1] * 2.3), (a[0] + nrm[0] * 2.3, a[1] + nrm[1] * 2.3)])
        m.drape("gravel", apron, 0.11, 1.5)                                        # maintenance apron to the kerb


# ------------------------------------------------------------------ collisions
def _obstacles(cell):
    """Union of the buildings around this cell (neighbours included), shrunk 30 cm like
    the checker does - paths, fences, lines and plots must keep clear of them."""
    import shapely
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    polys = []
    for b in D.buildings:
        p = b.poly()
        if p is not None and p.intersects(near):
            polys.append(p.buffer(-0.3))
    hs = shapely.union_all(polys) if polys else None
    if hs is not None:
        shapely.prepare(hs)
    return hs


def _guard(cell, hs):
    """ok(x, y, margin): may a small object stand at x, y - inside the cell (with the
    given slack, the mesh limit is 2 m) and not inside any building."""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]

    def ok(x, y, m=1.5):
        if x < x0 - m or x > x1 + m or y < y0 - m or y > y1 + m:
            return False
        return hs is None or not hs.contains(Point(x, y))

    return ok


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    r = rng(cell, "details")
    roads = _roads(cell)
    ok = _guard(cell, _obstacles(cell))
    fronts = _house_fronts(cell, roads)
    if lod == 0:
        _ps_wall(m)

    # sort: houses closest to the street first; the first ones get the garden furniture
    fronts.sort(key=lambda t: t[6])

    for k, (b, bm, nrm, qx, qy, hw, dist) in enumerate(fronts):
        # direction from road centre to the house front
        dx, dy = bm[0] - qx, bm[1] - qy
        L = math.hypot(dx, dy)                 # road centre -> facade
        if L < 1e-3:
            continue
        ux, uy = dx / L, dy / L                 # towards the house
        tx, ty = -uy, ux                        # along the street
        sx, sy = bm[0] + nrm[0] * 0.4, bm[1] + nrm[1] * 0.4       # path start at the gate
        ex, ey = qx + ux * (hw + 1.1), qy + uy * (hw + 1.1)       # path end at the kerb
        if math.hypot(ex - sx, ey - sy) < 2.5:
            continue
        # a gentle jog so paths are not rulers-straight
        jx, jy = r.uniform(-1.2, 1.2), r.uniform(-1.2, 1.2)
        mx, my = (sx + ex) / 2 + jx * uy, (sy + ey) / 2 - jx * ux
        if not all(ok(x, y, 1.2) for x, y in
                   ((sx, sy), (mx, my), ((mx + ex) / 2, (my + ey) / 2), (ex, ey))):
            continue                     # would run through a neighbour or out of the cell
        path = LineString([(sx, sy), (mx, my), (ex, ey)]).buffer(PATH_W / 2, cap_style=2)
        m.drape("soil", path, PATH_DZ, 2.0 if lod == 0 else 5.0)

        if lod == 0:
            if k < 6 and L >= hw + 3.4:        # only where a front garden really fits
                _fence(m, qx, qy, ux, uy, tx, ty, L - 1.0, ok)
            elif 6 <= k < 10:
                _clothes_line(m, qx, qy, ux, uy, tx, ty, L, ok, r)
        if lod == 0 and k < 8:
            _plot(m, qx, qy, ux, uy, tx, ty, L, ok, roads, r)


def _fence(m, qx, qy, ux, uy, tx, ty, o, ok):
    """Low wooden post-and-rail fence across the front of a garden, gate gap at the path.
    o = distance from the road centre to the fence line. Posts that would stand in a
    neighbour or outside the cell are dropped (and so are the rails beside them)."""
    bx, by = qx + ux * o, qy + uy * o    # gate point on the boundary line
    ang = math.degrees(math.atan2(ty, tx))
    posts = []
    u = -FENCE_SPAN
    while u <= FENCE_SPAN + 1e-6:
        if abs(u) > GATE_W / 2:
            x, y = bx + tx * u, by + ty * u
            if ok(x, y):
                gz = ground(x, y)
                _box(m, "wood", x, y, gz + FENCE_H / 2, 0.09, 0.09, FENCE_H, ang, WOOD)
                posts.append((x, y, gz, u))
        u += POST_STEP
    # rails between consecutive kept posts, following the ground
    for i in range(len(posts) - 1):
        x0, y0, z0, u0 = posts[i]; x1, y1, z1, u1 = posts[i + 1]
        if u1 - u0 > POST_STEP * 1.6:
            continue                     # the gate gap or a dropped post
        for h in RAIL_HS:
            _rail(m, x0, y0, z0 + h, x1, y1, z1 + h)


def _clothes_line(m, qx, qy, ux, uy, tx, ty, L, ok, r):
    """Two poles and a sagging line with laundry, beside the house; skipped when it
    would stand in a neighbour or outside the cell."""
    o = L + r.uniform(2.0, 7.0)                    # alongside, a little past the facade
    lat = r.choice((-1, 1)) * r.uniform(6.5, 13.0)  # clear of the house itself
    x, y = qx + ux * o + tx * lat, qy + uy * o + ty * lat
    a = math.degrees(math.atan2(ty, tx))
    hx, hy = tx * CL_LINE_L / 2, ty * CL_LINE_L / 2
    ends = [(x + hx * s, y + hy * s) for s in (-1, 1)]
    if not ok(x, y) or not all(ok(px, py) for px, py in ends):
        return
    gz = ground(x, y)
    for px, py in ends:
        _box(m, "wood", px, py, ground(px, py) + CL_POLE_H / 2, 0.07, 0.07, CL_POLE_H, a, WOOD)
    z0 = gz + CL_POLE_H - 0.05
    m.tube("metal", [(ends[0][0], ends[0][1], z0), (x + hx * 0.02, y + hy * 0.02, z0 - 0.12),
                     (ends[1][0], ends[1][1], z0)], 0.012, sides=4, color="#77756c")
    for s in (-1, 1):
        if r.random() < 0.75:
            cxx, cyy = x + hx * s * 0.55, y + hy * s * 0.55
            ww, hh = r.uniform(0.9, 1.5), r.uniform(0.7, 1.0)
            _box(m, "fabric", cxx, cyy, ground(cxx, cyy) + CL_POLE_H - 0.15 - hh / 2, 0.03, ww, hh, a, r.choice(FABRIC))


def _plot(m, qx, qy, ux, uy, tx, ty, L, ok, roads, r):
    """A small vegetable plot beside the house: soil bed + three ridges. Every corner
    and ridge end is checked, so the bed never grows into a neighbour or the road."""
    if r.random() < 0.4:
        return
    o = L + r.uniform(3.0, 10.0)
    lat = r.choice((-1, 1)) * r.uniform(7.0, 15.0)
    x, y = qx + ux * o + tx * lat, qy + uy * o + ty * lat
    for g, hw, _rr in roads:
        if g.distance(Point(x, y)) < hw + PLOT_L / 2 + 1.0:
            return
    a = math.degrees(math.atan2(ty, tx))
    hl, hw_ = (PLOT_L - 0.6) / 2, PLOT_W / 2
    pts = [(x + tx * PLOT_L / 2 * su - ty * hw_ * sv, y + ty * PLOT_L / 2 * su + tx * hw_ * sv)
           for su in (-1, 1) for sv in (-1, 1)]
    for s in (-1.4, 0.0, 1.4):
        rx, ry = x - ty * s, y + tx * s
        pts += [(rx - tx * hl, ry - ty * hl), (rx + tx * hl, ry + ty * hl)]
    if not all(ok(px, py) for px, py in pts):
        return
    bed = LineString([(x - tx * PLOT_L / 2, y - ty * PLOT_L / 2), (x + tx * PLOT_L / 2, y + ty * PLOT_L / 2)])
    m.drape("soil", bed.buffer(hw_, cap_style=2), 0.10, 3.0)
    for s in (-1.4, 0.0, 1.4):
        rx, ry = x - ty * s, y + tx * s
        _box(m, "soil", rx, ry, ground(rx, ry) + 0.16, PLOT_L - 0.6, 0.28, 0.14, a, "#6e5c44")


# ------------------------------------------------------------------ place: props this cell adds
def place(cell):
    roads = _roads(cell)
    sf = surfaces(cell)

    def z_of(x, y):
        pt = Point(x, y)
        for k in ("pavement", "path_paved", "cycleway"):
            g = sf.get(k)
            if g is not None and g.covers(pt):
                return ground(x, y) + 0.13
        return ground(x, y)

    def facing_road(x, y):
        n = _nearest(roads, x, y)
        if not n:
            return 0.0
        return math.degrees(math.atan2(n[1] - y, n[0] - x))

    # "пл. Сточна гара" bus stop (3477.4, 3062.3): bench, bin, post box on the pavement
    bx, by = 3479.3, 3065.5
    yield "furniture/bench_iron", bx, by, z_of(bx, by), facing_road(bx, by) + 180.0, 1.0
    bx, by = 3480.0, 3065.9
    yield "furniture/bin_steel", bx, by, z_of(bx, by), 105.0, 1.0
    bx, by = 3478.3, 3065.0
    yield "furniture/postbox", bx, by, z_of(bx, by), facing_road(bx, by), 1.0
    # a bench by the container group on Панагюрище (3533.5, 3163.9)
    bx, by = 3530.2, 3163.8
    yield "furniture/bench_iron_flat", bx, by, z_of(bx, by), facing_road(bx, by) + 180.0, 1.0