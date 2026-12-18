"""c-20_03 (Gorna banya, SW villa district, Obzor / Kalishte hillside) - street-level life around the mapped plots:
yard fences with gate gaps, gravel drives from the doors to the road, clotheslines in
side yards, garden shrubs and fruit trees. The hillside here is mostly bare eroded soil
(ground.terrain); the few fenced plots below it get the same treatment as the rest.

Standalone file: every helper is copied here, nothing is imported from other cell files.
All sizes in metres, z-up. Geometry stays inside the cell box, out of traffic lanes and
out of buildings; nothing is placed where no car may pass.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import nearest_points, unary_union

from ks import D, ground, surfaces, rng
from ks import roads as RO

CELL = "c-20_03"

# ---- sizes (metres) ---------------------------------------------------------
FENCE_H = 1.25          # wire fence on posts, village height
POST = 0.13             # square concrete post section
WIRE_R = 0.014          # fence wire radius
WIRE_Z = (0.42, 0.78, 1.12)
POST_STEP = 2.6         # post spacing along a fence line
GATE_HALF = 1.7         # fence opening half-width where a drive crosses
DRIVE_W = 3.0           # gravel drive width
DRIVE_DZ = 0.12         # above yard patches (.035-.06) and apron (.08), below pavement (.13)
EDGE_KEEP = 0.6         # no fences this close to the cell box edge (the neighbour agent fences too)
YARD_MIN = 110.0        # m2: plots smaller than this stay open
POST_COL = "#b1ada3"
WOOD_COL = "#7a5c3e"
WIRE_COL = "#8f9294"
DRIVE_COLS = ("#a2937c", "#9c8f78", "#a89a82")


def _prep(cell):
    """Everything the cell details must know, computed once."""
    S = surfaces(cell)
    bx = D.cells[cell]["bounds"]
    cellpoly = sbox(bx[0], bx[1], bx[2], bx[3])
    inner = sbox(bx[0] + EDGE_KEEP, bx[1] + EDGE_KEEP, bx[2] - EDGE_KEEP, bx[3] - EDGE_KEEP)
    near = cellpoly.buffer(30)
    lane = unary_union([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                       for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                       and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
    bs = [b for b in D.buildings if b.poly().intersects(near)]
    houses = unary_union([b.poly().buffer(-.3) for b in bs])
    raw_houses = unary_union([b.poly() for b in bs])
    hard = unary_union([S[k] for k in ("carriageway", "pavement", "path_paved", "parking",
                                      "steps", "cycleway", "tram_bed", "water", "cut")
                        if S.get(k) is not None and not S[k].is_empty] or [Point(1e7, 1e7)])
    roads = [(RO.line(r), r) for r in D.in_cell("roads", cell)
             if r["kind"] not in ("footway", "steps", "cycleway") and r.get("width", 0) >= 2.5
             and len(r["pts"]) > 1]
    return S, cellpoly, inner, lane, houses, raw_houses, hard, roads


def _parts(g):
    if g is None or g.is_empty:
        return []
    return [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and not p.is_empty]


def _door(b):
    """Point just outside the wall at the main (street facing) edge, plus its outward normal."""
    ring = b.ring
    e = b.main_edge()
    i = e["i"] % len(ring)
    p0, p1 = ring[i], ring[(i + 1) % len(ring)]
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    nx, ny = e.get("normal") or (0.0, 0.0)
    cx = sum(q[0] for q in ring) / len(ring)
    cy = sum(q[1] for q in ring) / len(ring)
    if nx * (mid[0] - cx) + ny * (mid[1] - cy) < 0:
        nx, ny = -nx, -ny
    L = math.hypot(nx, ny) or 1.0
    return (mid[0] + nx / L * .4, mid[1] + ny / L * .4), (nx / L, ny / L)


def _drives(cell, P):
    """Gravel drives from each house door to the nearest road. Returns (polys, centrelines)."""
    S, cellpoly, inner, lane, houses, raw_houses, hard, roads = P
    polys, lines = [], []
    yard = S.get("yard")
    yzone = yard.buffer(2.5) if yard is not None and not yard.is_empty else raw_houses.buffer(5.0)
    free = yzone.difference(hard).difference(lane).difference(raw_houses)
    for b in D.in_cell("buildings", cell):
        if b.area < 40:
            continue                                   # sheds and garages get no drive
        if roads and yard is not None and not yard.is_empty and yard.distance(b.poly()) > 18:
            continue                                   # nothing near a yard: no drive
        (dx, dy), _n = _door(b)
        best, bd = None, 1e18
        for g, r in roads:
            q = nearest_points(Point(dx, dy), g)[1]
            d = (q.x - dx) ** 2 + (q.y - dy) ** 2
            if d < bd:
                bd, best = d, (q.x, q.y)
        if best is None or bd > 900:
            continue
        line = LineString([(dx, dy), best])
        strip = line.buffer(DRIVE_W / 2, cap_style=2).intersection(free)
        strip = strip if not strip.is_empty else Point(1e7, 1e7)
        keep = [p for p in _parts(strip) if p.area > 6]
        if not keep:
            continue
        polys.extend(keep)
        lines.append(line)
    return polys, lines


def _par(a, b):
    """Are two segments collinear-parallel (same fence line seen from two plots)?"""
    (x0, y0), (x1, y1) = a
    (u0, v0), (u1, v1) = b
    la = math.hypot(x1 - x0, y1 - y0) or 1.0
    lb = math.hypot(u1 - u0, v1 - v0) or 1.0
    dx, dy = (x1 - x0) / la, (y1 - y0) / la
    ex, ey = (u1 - u0) / lb, (v1 - v0) / lb
    return abs(dx * ey - dy * ex) < .3 and abs(dx * ex + dy * ey) > .9


def _fence_segments(cell, P, lines):
    """Fence segments along every plot edge, minus gates, lanes, houses and cell borders,
    deduplicated where two plots share the same mapped boundary (the bigger plot wins)."""
    S, cellpoly, inner, lane, houses, raw_houses, hard, roads = P
    yard = S.get("yard")
    segs = []
    for part in _parts(yard):
        if part.area < YARD_MIN or part.buffer(-1.5).is_empty:
            continue                                   # slivers along a road are no man's plots
        ring = shapely.segmentize(shapely.geometry.polygon.orient(part, 1.0).exterior, POST_STEP)
        pts = list(ring.coords)
        if len(pts) < 4:
            continue
        for k in range(len(pts) - 1):
            a, bnd = pts[k], pts[k + 1]
            if math.dist(a, bnd) < .8:
                continue                               # duplicated ring vertex: no segment here
            mid = ((a[0] + bnd[0]) / 2, (a[1] + bnd[1]) / 2)
            if not inner.contains(Point(mid)):
                continue
            if houses.contains(Point(mid)) or houses.contains(Point(a)) or houses.contains(Point(bnd)):
                continue
            if lane.buffer(.15).contains(Point(mid)):
                continue
            if any(line.distance(Point(mid)) < GATE_HALF for line in lines):
                continue                               # the drive passes through here
            segs.append((-part.area, mid, a, bnd))
    segs.sort(key=lambda s: (s[0], round(s[1][0], 1), round(s[1][1], 1)))
    kept = []
    for _area, mid, a, bnd in segs:
        dup = False
        for kmid, ka, kb in kept:
            if math.dist(mid, kmid) < 1.5 and _par((a, bnd), (ka, kb)):
                dup = True
                break
        if not dup:
            kept.append((mid, a, bnd))
    return kept


def _draw_fence(m, cell, kept):
    posts = {}
    S, cellpoly, inner, lane, houses, raw_houses, hard, roads = _prep(cell)
    spots = {}
    for mid, a, bnd in kept:
        for p in (a, bnd):
            key = (round(p[0], 1), round(p[1], 1))
            if key in spots:
                continue
            if not inner.contains(Point(p)) or lane.buffer(.25).contains(Point(p)) or houses.contains(Point(p)):
                continue                               # a post may not stand in the lane or a house
            gz = float(ground(p[0], p[1]))
            style = rng(cell, "fence", round(p[0] / 12), round(p[1] / 12)).random()
            spots[key] = (p, gz, "wood" if style < .3 else "concrete")
    wired = set()
    for mid, a, bnd in kept:
        ka = (round(a[0], 1), round(a[1], 1))
        kb = (round(bnd[0], 1), round(bnd[1], 1))
        if ka == kb or ka not in spots or kb not in spots:
            continue                                   # a post was refused: leave the gap
        wired.add(ka); wired.add(kb)
    for key in list(spots):
        if key not in wired:
            del spots[key]                             # no lone posts standing in the open
    for mid, a, bnd in kept:
        ka = (round(a[0], 1), round(a[1], 1))
        kb = (round(bnd[0], 1), round(bnd[1], 1))
        if ka == kb or ka not in spots or kb not in spots:
            continue
        (pa, gza, wa), (pb, gzb, wb) = spots[ka], spots[kb]
        for wz in WIRE_Z:
            m.tube("rail", [[pa[0], pa[1], gza + wz], [pb[0], pb[1], gzb + wz]], WIRE_R, 4, WIRE_COL)
    for key, (p, gz, style) in spots.items():
        if style == "wood":
            m.tube("wood", [[p[0], p[1], gz - .1], [p[0], p[1], gz + FENCE_H - .05]], .055, 6, WOOD_COL)
        else:
            m.box("concrete", (p[0], p[1], gz + FENCE_H / 2 - .06), (POST, POST, FENCE_H + .12), 0, POST_COL)


def _clotheslines(m, cell, P, lines):
    """Two wooden poles and a wire in the side yard of some houses."""
    S, cellpoly, inner, lane, houses, raw_houses, hard, roads = P
    yard = S.get("yard")
    for part in _parts(yard):
        if not 150 <= part.area <= 900:
            continue
        if rng(cell, "line", round(part.centroid.x, 1), round(part.centroid.y, 1)).random() > .35:
            continue
        c = part.centroid
        near_b = min((b for b in D.in_cell("buildings", cell) if b.poly().distance(c) < 25),
                     key=lambda b: b.poly().distance(c), default=None)
        if near_b is None:
            continue
        bc = near_b.poly().centroid
        r = rng(cell, "line", round(bc.x, 1), round(bc.y, 1), "dir")
        ang = r.uniform(0, 2 * math.pi)
        rad = math.hypot(bc.x - c.x, bc.y - c.y) + 6.0
        cx, cy = bc.x + math.cos(ang) * rad, bc.y + math.sin(ang) * rad
        if not (part.buffer(-1.5).contains(Point(cx, cy)) and not houses.contains(Point(cx, cy))
                and not lane.contains(Point(cx, cy)) and inner.contains(Point(cx, cy))
                and all(l.distance(Point(cx, cy)) > 1.8 for l in lines)):
            continue
        u = (math.cos(ang + math.pi / 2), math.sin(ang + math.pi / 2))
        poles = []
        for s in (-2.2, 2.2):
            px, py = cx + u[0] * s, cy + u[1] * s
            if not (part.buffer(-1.2).contains(Point(px, py)) and not houses.contains(Point(px, py))
                    and not lane.contains(Point(px, py)) and inner.contains(Point(px, py))):
                poles = []
                break
            poles.append((px, py, float(ground(px, py))))
        if len(poles) != 2:
            continue
        for px, py, gz in poles:
            m.tube("wood", [[px, py, gz - .08], [px, py, gz + 1.9]], .05, 6, WOOD_COL)
        m.tube("rail", [[poles[0][0], poles[0][1], poles[0][2] + 1.82],
                        [poles[1][0], poles[1][1], poles[1][2] + 1.82]], .008, 4, WIRE_COL)
        m.tube("rail", [[poles[0][0], poles[0][1], poles[0][2] + 1.55],
                        [poles[1][0], poles[1][1], poles[1][2] + 1.55]], .008, 4, WIRE_COL)


def build(cell, m, lod):
    if lod != 0 or cell != CELL:
        return
    P = _prep(cell)
    drives, lines = _drives(cell, P)
    for i, g in enumerate(drives):
        col = DRIVE_COLS[rng(cell, "drive", i).randrange(len(DRIVE_COLS))]
        m.drape("gravel", g, DRIVE_DZ, 3.0, col)
    _draw_fence(m, cell, _fence_segments(cell, P, lines))
    _clotheslines(m, cell, P, lines)


def place(cell):
    """Garden shrubs, thujas and one fruit tree per plot - inside the yards, off the drives."""
    if cell != CELL:
        return
    P = _prep(cell)
    S, cellpoly, inner, lane, houses, raw_houses, hard, roads = P
    _drives_p, lines = _drives(cell, P)
    yard = S.get("yard")
    out = []
    for part in _parts(yard):
        if part.area < YARD_MIN or part.buffer(-1.5).is_empty:
            continue
        zone = part.difference(raw_houses.buffer(1.2)).difference(lane)
        if zone.is_empty:
            continue
        r = rng(cell, "garden", round(part.centroid.x, 1), round(part.centroid.y, 1))
        n = max(3, min(8, round(part.area / 220)))
        taken = []
        tries = 0
        while len(taken) < n and tries < 60:
            tries += 1
            x, y = r.uniform(*zone.bounds[0::2]), r.uniform(*zone.bounds[1::2])
            pt = Point(x, y)
            if not zone.contains(pt):
                continue
            if any(l.distance(pt) < 1.8 for l in lines):
                continue
            if any(math.dist((x, y), t) < 2.0 for t in taken):
                continue
            taken.append((x, y))
            u = r.random()
            kind = "trees/shrub" if u < .45 else "trees/shrub_b" if u < .65 else "trees/thuja" if u < .85 else "trees/fruit"
            sc = r.uniform(.8, 1.15) if kind != "trees/thuja" else r.uniform(.85, 1.1)
            out.append((kind, x, y, float(ground(x, y)) + .05, r.uniform(0, 360), round(sc, 2)))
    return out