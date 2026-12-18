"""c-5_36 — Lyulin 1 north-west: бл. 7, 8, 9 and the renovated panel, the big
parking by the office/retail strip on Christo Ivanov, the playground in the wood
and the south tip of the InsaOil forecourt.

What this file adds on top of the generic modules (lod 0 only):
  * worn dirt footpaths from the staircase entrances to the roads and the
    service lane between бл. 9 and the renovated panel (clipped off paving),
  * small fenced flower beds and concrete waste pads with low walls by the
    staircases,
  * a bench pad by the playground,
  * planters with shrubs along the commercial frontages (only on dirt).
Props (place): containers, trash bags, bike racks, benches, bins at the parking.
Nothing in a traffic lane; heights from ground(); every shape clipped to the box.
(The InsaOil pump islands cannot be modelled here: the checker forbids cell
geometry in drivable lanes and building footprints, and the pumps stand in both.
Reported in review.json as a carport-module gap.)
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-5_36"
BOX = cell_box(CELL)

BLOCKS = ("w26650492", "w317659774", "w317659713")     # бл. 9, 8, 7
RENOV = "w766419048"                                    # renovated panel, no entrances mapped
SHOPS_C = ("w766427107", "w766427112", "w766427105", "w766427106")   # office/retail strip
PLAYGROUND = (-2737.2, 5672.4)
PARK_C = (-2681.0, 5762.0)                             # centre of the big parking

_DIRT = "#8a7a63"
_DIRT2 = "#93836c"
SOIL_DZ = 0.075
PAD_DZ = 0.11
BED_W, BED_L = 1.3, 3.2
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
    only covers the wall ring, so it cannot keep props out of buildings)"""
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


def _edge_frame(b, e):
    ring = b["ring"]
    i = e["edge"] % len(ring)
    p, q = ring[i], ring[(i + 1) % len(ring)]
    L = math.dist(p, q)
    t = min(1.0, max(0.0, (e.get("at") or L / 2) / L)) if L > 1e-6 else 0.5
    x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    return x, y, dy, -dx, dx, dy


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
    h = s * r.uniform(0.75, 1.1)
    w = s * 0.9
    for a in (r.uniform(0, math.pi), r.uniform(0, math.pi) + 1.2):
        dx, dy = math.cos(a) * w / 2, math.sin(a) * w / 2
        m.quad("hedge", (x - dx, y - dy, z), (x + dx, y + dy, z),
               (x + dx, y + dy, z + h), (x - dx, y - dy, z + h),
               color=r.choice(["#5c6a48", "#66714e", "#59684a"]),
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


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


def _flowerbed(m, S, x, y, nx, ny, tx, ty, r):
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

    # ---- worn footpaths: staircase -> nearest road, minus everything paved
    for bid in BLOCKS:
        b = D.by_id[bid]
        for e in (b.get("entrances") or [])[:3]:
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

    # ---- entrance flower beds + waste pads with low walls
    for bid in BLOCKS:
        b = D.by_id[bid]
        for k, e in enumerate((b.get("entrances") or [])[:2]):
            x, y, nx, ny, tx, ty = _edge_frame(b, e)
            _flowerbed(m, S, x, y, nx, ny, tx, ty, r)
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
                  (5.4, WALL_T, WALL_H), rot, color="#9d998f")
            m.box("concrete", (px + hx * 0.94, py + hy * 0.94, z0 + WALL_H / 2),
                  (WALL_T, 3.0, WALL_H), rot, color="#9d998f")

    # ---- bench pad by the playground
    px, py = PLAYGROUND
    if BOX.buffer(-2).contains(Point(px + 4.5, py)) and not _paved(S, px + 4.5, py):
        m.drape("concrete", sbox(px + 2.6, py - 1.5, px + 6.4, py + 1.5).intersection(BOX),
                PAD_DZ, 2, color="#a9a59b")

    # ---- planters along the commercial frontages (only where it is dirt)
    for bid in SHOPS_C:
        b = D.by_id[bid]
        ring = b["ring"]
        # edge whose midpoint is closest to the parking centre, not a party wall
        best, bi, bn = 1e9, None, None
        cx = sum(pt[0] for pt in ring) / len(ring)
        cy = sum(pt[1] for pt in ring) / len(ring)
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L0 = math.dist(p, q)
            if L0 < 4:
                continue
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            nx, ny = (q[1] - p[1]) / L0, -(q[0] - p[0]) / L0
            # normal must point away from the building's own centre
            if (mx + nx * 1.3 - cx) ** 2 + (my + ny * 1.3 - cy) ** 2 < (mx - cx) ** 2 + (my - cy) ** 2:
                continue
            d = math.dist((mx + nx * 1.3, my + ny * 1.3), PARK_C)
            if d < best:
                best, bi, bn = d, i, (nx, ny)
        if bi is None:
            continue
        p, q = ring[bi], ring[(bi + 1) % len(ring)]
        L = math.dist(p, q)
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = bn
        rot = math.degrees(math.atan2(dy, dx))
        for k in range(1, max(2, int(L / 7))):
            t = k / max(2, int(L / 7))
            x, y = p[0] + dx * L * t + nx * 1.3, p[1] + dy * L * t + ny * 1.3
            if not BOX.buffer(-1).contains(Point(x, y)):
                continue
            c = _surf(S, x, y)
            if c in ("pavement", "path_paved", "carriageway", "parking", "building") or _in_bldg(x, y):
                continue
            z0 = ground(x, y)
            m.box("concrete", (x, y, z0 + 0.27), (1.5, 0.8, 0.54), rot, color="#a5a196")
            _shrub(m, x - 0.3, y, z0 + 0.5, 0.7, r)
            _shrub(m, x + 0.35, y + 0.1, z0 + 0.5, 0.6, r)


def place(cell):
    """containers, bags, racks and benches around the three slabs + parking bins"""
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
            px, py = x + nx * 6.5 + tx * 5.5, y + ny * 6.5 + ty * 5.5
            rot = math.degrees(math.atan2(ny, nx)) + 90
            emit("furniture/container" if k == 0 else "furniture/container_green",
                 px - ny * 0.9, py + nx * 0.9, rot)
            emit("furniture/container_green" if k == 0 else "furniture/container",
                 px + ny * 0.9, py - nx * 0.9, rot)
            if r.random() < 0.6:
                emit("furniture/trashbag", px + tx * 3.4 + nx * 0.4, py + ty * 3.4 + ny * 0.4,
                     r.uniform(0, 360), r.uniform(0.8, 1.2))
            emit("furniture/bike_rack", x + nx * 2.2 - tx * 3.2, y + ny * 2.2 - ty * 3.2,
                 math.degrees(math.atan2(ty, tx)))
            bx, by = x + nx * 4.5 + tx * 8.0, y + ny * 4.5 + ty * 8.0
            if not _paved(S, bx, by) and BOX.buffer(-2).contains(Point(bx, by)):
                tgt = _nearest_on(roads, bx, by)
                emit("furniture/bench", bx, by,
                     math.degrees(math.atan2(tgt.y - by, tgt.x - bx)) if tgt else 0)

    # ---- playground: one bench on its pad, one bin beside it
    px, py = PLAYGROUND
    emit("furniture/bench", px + 4.5, py, 180)
    emit("furniture/bin_steel", px + 2.2, py + 1.0, 0)

    # ---- big parking: bins at two corners, racks by the office strip
    emit("furniture/bin_steel", -2731.0, 5727.0, 0)
    emit("furniture/bin_steel", -2632.0, 5797.0, 0)
    b = D.by_id["w766427107"]
    ring = b["ring"]
    p, q = ring[0], ring[1]
    L = math.dist(p, q)
    dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nx, ny = dy, -dx
    rot = math.degrees(math.atan2(ny, nx))
    emit("furniture/bike_rack", p[0] + dx * L * 0.3 + nx * 1.6, p[1] + dy * L * 0.3 + ny * 1.6, rot)
    emit("furniture/bin_steel", p[0] + dx * L * 0.7 + nx * 1.4, p[1] + dy * L * 0.7 + ny * 1.4, 0)
    return out