"""c-5_35 — the heart of Lyulin 1: four 1975-77 panel slabs (бл. 15, 16, 29, 30),
a row of shop pavilions on Ген. Васил Кутинчев, two transformer huts, a garage and
the big grass court between them.

What the generic modules leave empty and this file adds (lod 0 only):
  * worn dirt footpaths from every staircase to the pavement (the cross-curtyard
    desire lines people actually walk, clipped off the paving),
  * small fenced flower beds by the staircases,
  * concrete waste pads with low side walls beside each entrance,
  * planters and a bin/bench/rack set on the shop forecourt,
  * a bench and a bin by the playground.
Props (place): benches, waste containers, trash bags, bike racks.
Nothing is put in a traffic lane or inside a building; heights come from ground().
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-5_35"
BOX = cell_box(CELL)

# ---- the four slab blocks and their staircases ---------------------------------
BLOCKS = ("w26669304", "w317659987", "w317660106", "w317659939")   # бл. 29, 30, 16, 15
SHOPS = "w766839927"                                               # shop pavilion row
PLAYGROUND = (-2660.4, 5418.8)

_DIRT = "#8a7a63"          # worn bare earth, dusty
_DIRT2 = "#93836c"
SOIL_DZ = 0.075            # a hair above grass (0.06), below pavement (0.13)
PAD_DZ = 0.11
BED_W, BED_L = 1.3, 3.2    # entrance flower bed
WALL_H, WALL_T = 1.15, 0.16


def _surf(S, x, y):
    for cls, g in S.items():
        if g.contains(Point(x, y)):
            return cls
    return None


def _paved(S, x, y):
    return _surf(S, x, y) in ("pavement", "path_paved", "parking", "carriageway")


_BLS = None


def _bpolys():
    """unary union of the real building footprints in this cell (surfaces 'building'
    only covers the wall ring, so it cannot be used to keep props out of buildings)"""
    global _BLS
    if _BLS is None:
        ps = [Polygon(b["ring"]) for b in D.buildings if b.get("cell") == CELL]
        u = None
        for p in ps:
            u = p if u is None else u.union(p)
        _BLS = u
    return _BLS


def _in_bldg(x, y):
    u = _bpolys()
    return u is not None and u.contains(Point(x, y))


def _outward(rg, i):
    """unit along-edge + outward normal of ring edge i, normal away from centroid"""
    p, q = rg[i], rg[(i + 1) % len(rg)]
    L = math.dist(p, q)
    dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nx, ny = dy, -dx
    cx = sum(pp[0] for pp in rg) / len(rg)
    cy = sum(pp[1] for pp in rg) / len(rg)
    if nx * (cx - (p[0] + q[0]) / 2) + ny * (cy - (p[1] + q[1]) / 2) > 0:
        nx, ny = -nx, -ny
    return dx, dy, nx, ny, L


def _edge_frame(b, e):
    """point on the facade + outward normal + along-edge direction for an entrance"""
    ring = b["ring"]
    i = e["edge"] % len(ring)
    p, q = ring[i], ring[(i + 1) % len(ring)]
    L = math.dist(p, q)
    t = min(1.0, max(0.0, (e.get("at") or L / 2) / L)) if L > 1e-6 else 0.5
    x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    return x, y, dy, -dx, dx, dy            # nx, ny (outward), tx, ty (along)


def _road_line():
    pts = []
    for r in D.in_cell("roads", CELL):
        if r["kind"] in ("residential", "service", "primary"):
            pts.append(LineString(r["pts"]))
    return pts


def _nearest_on(lines, x, y):
    best, bp = 1e9, None
    for ln in lines:
        d = ln.distance(Point(x, y))
        if d < best:
            best, bp = d, ln.interpolate(ln.project(Point(x, y)))
    return bp


def _shrub(m, x, y, z, s, r):
    """two crossed leaf cards, a small bush"""
    h = s * r.uniform(0.75, 1.1)
    w = s * 0.9
    for a in (r.uniform(0, math.pi), r.uniform(0, math.pi) + 1.2):
        dx, dy = math.cos(a) * w / 2, math.sin(a) * w / 2
        m.quad("hedge", (x - dx, y - dy, z), (x + dx, y + dy, z),
               (x + dx, y + dy, z + h), (x - dx, y - dy, z + h),
               color=r.choice(["#5c6a48", "#66714e", "#59684a"]),
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def _flowerbed(m, S, x, y, nx, ny, tx, ty, r):
    """a small planted bed on the grass beside a staircase"""
    cx, cy = x + nx * 3.6 + tx * 2.6, y + ny * 3.6 + ty * 2.6
    if not BOX.buffer(-1).contains(Point(cx, cy)) or _paved(S, cx, cy) or _in_bldg(cx, cy):
        return
    hx, hy = (tx * BED_L / 2, ty * BED_L / 2)
    ax, ay = nx * BED_W / 2, ny * BED_W / 2
    ring = [(cx - hx - ax, cy - hy - ay), (cx + hx - ax, cy + hy - ay),
            (cx + hx + ax, cy + hy + ay), (cx - hx + ax, cy - hy + ay)]
    g = Polygon(ring).intersection(BOX)
    if g.is_empty:
        return
    m.drape("soil", g, SOIL_DZ + 0.03, 2, color=_DIRT)
    for k in range(r.randint(3, 5)):
        u, v = r.uniform(-0.38, 0.38), r.uniform(-0.35, 0.35)
        _shrub(m, cx + tx * BED_L * u + nx * BED_W * v, cy + ty * BED_L * u + ny * BED_W * v,
               ground(cx, cy) + SOIL_DZ + 0.02, r.uniform(0.55, 0.8), r)


def build(cell, m, lod):
    if lod:
        return
    S = surfaces(cell)
    roads = _road_line()
    r = rng(CELL, "court")

    # ---- worn footpaths: staircase -> nearest road, minus everything paved
    hard = [g for cls, g in S.items()
            if cls in ("building", "pavement", "path_paved", "carriageway", "parking", "playground")]
    u0 = _bpolys()
    if u0 is not None:
        hard.append(u0)
    if len(hard) > 1:
        u = hard[0]
        for g in hard[1:]:
            u = u.union(g)
        hard = u
    else:
        hard = hard[0] if hard else None
    for bid in BLOCKS:
        b = D.by_id[bid]
        for e in (b.get("entrances") or [])[:2]:
            x, y, nx, ny, tx, ty = _edge_frame(b, e)
            tgt = _nearest_on(roads, x + nx * 10, y + ny * 10)
            if tgt is None:
                continue
            ln = LineString([(x + nx * 1.0, y + ny * 1.0), (tgt.x, tgt.y)])
            g = ln.buffer(0.85, cap_style=2).intersection(BOX)
            if hard is not None:
                g = g.difference(hard)
            if g.is_empty or g.area < 3:
                continue
            m.drape("soil", g, SOIL_DZ, 2, color=r.choice([_DIRT, _DIRT2]))

    # ---- entrance flower beds, waste pads with low walls
    for bid in BLOCKS:
        b = D.by_id[bid]
        ents = b.get("entrances") or []
        for k, e in enumerate(ents[:2]):
            x, y, nx, ny, tx, ty = _edge_frame(b, e)
            _flowerbed(m, S, x, y, nx, ny, tx, ty, r)
            # waste pad: 6 m out from the wall, 5 m along the facade
            px, py = x + nx * 6.5 + tx * 5.5, y + ny * 6.5 + ty * 5.5
            if not BOX.buffer(-2).contains(Point(px, py)) or _paved(S, px, py) or _in_bldg(px, py):
                continue
            hx, hy = tx * 2.7, ty * 2.7
            ax, ay = nx * 1.5, ny * 1.5
            pad = Polygon([
                (px - hx - ax, py - hy - ay), (px + hx - ax, py + hy - ay),
                (px + hx + ax, py + hy + ay), (px - hx + ax, py - hy + ay)]).intersection(BOX)
            m.drape("concrete", pad, PAD_DZ, 2, color="#a9a59b")
            z0 = ground(px, py) + PAD_DZ
            rot = math.degrees(math.atan2(ty, tx))
            m.box("concrete", (px - nx * 1.5, py - ny * 1.5, z0 + WALL_H / 2),
                  (5.4, WALL_T, WALL_H), rot, color="#9d998f")           # back wall
            m.box("concrete", (px + hx * 0.94, py + hy * 0.94, z0 + WALL_H / 2),
                  (WALL_T, 3.0, WALL_H), rot, color="#9d998f")           # one side wall

    # ---- shop forecourt: planters along the kerb
    b = D.by_id[SHOPS]
    ring = b["ring"]
    # longest edge faces the road
    ei = max(range(len(ring)), key=lambda i: math.dist(ring[i], ring[(i + 1) % len(ring)]))
    dx, dy, nx, ny, L = _outward(ring, ei)
    p = ring[ei]
    for k in range(1, 7):
        t = k / 7.0
        x, y = p[0] + dx * L * t + nx * 1.1, p[1] + dy * L * t + ny * 1.1
        if not BOX.buffer(-1).contains(Point(x, y)) or _paved(S, x, y) or _in_bldg(x, y):
            continue
        z0 = ground(x, y)
        m.box("concrete", (x, y, z0 + 0.26), (0.95, 0.95, 0.52),
              math.degrees(math.atan2(dy, dx)), color="#a5a196")
        _shrub(m, x, y, z0 + 0.5, 0.75, r)

    # ---- one bench pad + bin by the playground
    px, py = PLAYGROUND
    if not _paved(S, px + 7, py):
        m.drape("concrete", sbox(px + 5.4, py - 1.6, px + 9.4, py + 1.6).intersection(BOX),
                PAD_DZ, 2, color="#a9a59b")


def place(cell):
    """benches, waste containers, trash bags, bike racks around the slabs"""
    S = surfaces(cell)
    roads = _road_line()
    r = rng(CELL, "props")
    out = []

    def z_at(x, y):
        return ground(x, y) + (0.13 if _paved(S, x, y) else 0.02)

    def emit(name, x, y, rot, sc=1.0):
        if not BOX.buffer(-1).contains(Point(x, y)):
            return
        if _in_bldg(x, y):
            return
        if R.in_lane(x, y, 0.25):
            q = R.push_out(x, y, 0.55)
            if q is None or math.dist(q, (x, y)) > 4:
                return
            x, y = q
        out.append((name, round(x, 2), round(y, 2), round(z_at(x, y), 2), round(rot, 1), round(sc, 3)))

    for bid in BLOCKS:
        b = D.by_id[bid]
        for k, e in enumerate((b.get("entrances") or [])[:2]):
            x, y, nx, ny, tx, ty = _edge_frame(b, e)
            # waste containers stand on the pad, back to the wall
            px, py = x + nx * 6.5 + tx * 5.5, y + ny * 6.5 + ty * 5.5
            rot = math.degrees(math.atan2(ny, nx)) + 90
            emit("furniture/container" if k == 0 else "furniture/container_green",
                 px - ny * 0.9, py + nx * 0.9, rot)
            emit("furniture/container_green" if k == 0 else "furniture/container",
                 px + ny * 0.9, py - nx * 0.9, rot)
            if r.random() < 0.6:
                emit("furniture/trashbag", px + tx * 3.4 + nx * 0.4, py + ty * 3.4 + ny * 0.4,
                     r.uniform(0, 360), r.uniform(0.8, 1.2))
            # bike rack by the staircase
            emit("furniture/bike_rack", x + nx * 2.2 - tx * 3.2, y + ny * 2.2 - ty * 3.2,
                 math.degrees(math.atan2(ty, tx)))
            # a bench facing the road, a few metres along the facade
            bx, by = x + nx * 4.5 + tx * 8.0, y + ny * 4.5 + ty * 8.0
            if not _paved(S, bx, by) and BOX.buffer(-2).contains(Point(bx, by)):
                tgt = _nearest_on(roads, bx, by)
                emit("furniture/bench", bx, by,
                     math.degrees(math.atan2(tgt.y - by, tgt.x - bx)) if tgt else 0)

    # ---- shop forecourt: benches, bins, racks
    b = D.by_id[SHOPS]
    ring = b["ring"]
    ei = max(range(len(ring)), key=lambda i: math.dist(ring[i], ring[(i + 1) % len(ring)]))
    dx, dy, nx, ny, L = _outward(ring, ei)
    p = ring[ei]
    rot = math.degrees(math.atan2(ny, nx))
    for t in (0.22, 0.55, 0.85):
        emit("furniture/bench", p[0] + dx * L * t + nx * 2.6, p[1] + dy * L * t + ny * 2.6, rot + 180)
    for t in (0.35, 0.7):
        emit("furniture/bin_steel", p[0] + dx * L * t + nx * 1.8, p[1] + dy * L * t + ny * 1.8, 0)
    emit("furniture/bike_rack", p[0] + dx * L * 0.12 + nx * 2.2, p[1] + dy * L * 0.12 + ny * 2.2, rot)
    emit("furniture/bike_rack", p[0] + dx * L * 0.92 + nx * 2.2, p[1] + dy * L * 0.92 + ny * 2.2, rot)

    # ---- playground edge
    px, py = PLAYGROUND
    emit("furniture/bench", px + 7.4, py, 180)
    emit("furniture/bin_steel", px + 5.6, py + 1.0, 0)
    return out