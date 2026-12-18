"""c16_37: the west end of the quarter: two 1970s towers on Nikolay Dobrev, four
four-storey slab blocks along Traen Mir and Sv. Nikola Novi, the kindergarten with its
fenced yard, and the parking court behind the slabs.

Courtyard life the generic modules leave empty: the metal railing fence round the
kindergarten yard with a gate and a worn path to its door, a barrier and bollards at
the parking court, desire lines from every stair door of the towers and slabs.
"""
import math
import shapely
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces

BLOCK = ("carriageway", "pavement", "building", "parking", "playground", "steps", "tram_bed", "bare")
FENCE_SKIP = ("carriageway", "pavement", "path_paved", "parking", "building")

# slabs and towers whose stair doors get desire lines
SLABS = ("w166929593", "w70215530", "w70215532", "w70216307", "w70216313",
         "w70214461", "w70214460")
KINDERGARTEN = "w166924379"
RAIL = "#565b50"          # muted dark green-grey metal railing
POST = "#4a4f45"


def _sf(cell):
    return surfaces(cell)


def _blocked(sf, x, y, pad=0.0, keys=BLOCK):
    p = Point(x, y) if pad <= 0 else Point(x, y).buffer(pad, quad_segs=8)
    for k in keys:
        g = sf.get(k)
        if g is not None and (g.covers(Point(x, y)) if pad <= 0 else g.intersects(p)):
            return True
    return False


def _road_dir(cell, x, y):
    """direction (deg) of the nearest vehicle road at (x, y)"""
    best, bd = None, 1e18
    for r in D.in_cell("roads", cell):
        if len(r["pts"]) < 2:
            continue
        g = LineString(r["pts"])
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd = d
            loc = shapely.line_locate_point(g, q)
            a = shapely.line_interpolate_point(g, max(0, loc - 2))
            b = shapely.line_interpolate_point(g, min(g.length, loc + 2))
            best = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
    return best


def _stair_xy(b, e):
    """(x, y, outward normal deg) of a doorway at edge e['edge'], e['at'] metres along it"""
    R = b.ring
    i = e["edge"]
    p, q = R[i], R[(i + 1) % len(R)]
    L = math.dist(p, q)
    if L < 0.2:
        return None
    d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = (d[1], -d[0])                       # ring is ccw -> n points out
    x, y = p[0] + d[0] * e["at"], p[1] + d[1] * e["at"]
    return x, y, math.degrees(math.atan2(n[1], n[0]))


def _synth_stairs(b, sf):
    """stair doors on courtyard-facing edges: (x, y, outward deg), ~every 17 m of face"""
    out = []
    R = b.ring
    for i in range(len(R)):
        p, q = R[i], R[(i + 1) % len(R)]
        L = math.dist(p, q)
        if L < 9.0:
            continue
        d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        n = (d[1], -d[0])                        # ring is ccw -> n points out
        k = max(1, int(round(L / 17.0)))
        for j in range(k):
            t = (j + 0.5) * L / k
            wx, wy = p[0] + d[0] * t, p[1] + d[1] * t       # on the wall
            if _blocked(sf, wx + n[0] * 1.4, wy + n[1] * 1.4, 0.3):
                continue                                      # street face: no door there
            if _blocked(sf, wx + n[0] * 3.0, wy + n[1] * 3.0, 0.4):
                continue                                      # party wall / neighbour
            out.append((wx, wy, math.degrees(math.atan2(n[1], n[0]))))
    return out


def _walk(m, sf, B, x, y, ang, r):
    """one worn desire line from a stair door, wobbling across the grass"""
    a = math.radians(ang + r.uniform(-25, 25))
    pts = [(x + 0.5 * math.cos(a), y + 0.5 * math.sin(a))]
    for k in range(11):
        x += 1.3 * math.cos(a)
        y += 1.3 * math.sin(a)
        a += math.radians(r.uniform(-14, 14))
        if not (B.bounds[0] + 1 <= x <= B.bounds[2] - 1 and B.bounds[1] + 1 <= y <= B.bounds[3] - 1):
            return
        if _blocked(sf, x, y, 0.8):
            break
        pts.append((x, y))
    if len(pts) > 3:
        m.ribbon("soil", pts, 1.0 + r.uniform(-0.15, 0.3),
                 lambda xs, ys: ground(xs, ys) + 0.09)


def _railing(m, pts):
    """one continuous run of metal railing: posts, three rails, vertical bars"""
    if len(pts) < 2:
        return
    step = max(1, int(2.2 / 0.5))                            # posts every ~2.2 m
    for (x, y) in pts[::step]:
        z = float(ground(x, y))
        m.tube("metal", [(x, y, z - 0.15), (x, y, z + 1.85)], 0.04, sides=5, color=POST)
    for h, rr in ((0.18, 0.025), (0.95, 0.022), (1.8, 0.028)):
        zs = [(x, y, float(ground(x, y)) + h) for (x, y) in pts]
        m.tube("metal", zs, rr, sides=4, color=RAIL, caps=False)
    # vertical bars between the rails
    line = LineString(pts)
    L = line.length
    n = max(2, int(L / 0.45))
    for k in range(1, n):
        q = shapely.line_interpolate_point(line, L * k / n)
        z0 = float(ground(q.x, q.y))
        m.tube("metal", [(q.x, q.y, z0 + 0.18), (q.x, q.y, z0 + 1.8)], 0.011, sides=4,
               color=RAIL, caps=False)


def _gate_leaf(m, hinge, tip):
    """one half of the yard gate: two rails and bars, drawn slightly ajar"""
    for h in (0.25, 1.0, 1.72):
        zs = [(hinge[0], hinge[1], float(ground(*hinge)) + h),
              (tip[0], tip[1], float(ground(*tip)) + h)]
        m.tube("metal", zs, 0.022, sides=4, color=RAIL)
    n = max(3, int(math.dist(hinge, tip) / 0.3))
    for k in range(1, n):
        t = k / n
        x = hinge[0] + (tip[0] - hinge[0]) * t
        y = hinge[1] + (tip[1] - hinge[1]) * t
        z0 = float(ground(x, y))
        m.tube("metal", [(x, y, z0 + 0.25), (x, y, z0 + 1.72)], 0.011, sides=4,
               color=RAIL, caps=False)


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])

    # ---- worn desire lines: real stair data where the map has it, else synthesised
    for b in D.buildings:
        if b.cell != cell or b.id not in SLABS:
            continue
        r = rng(b.id, "paths")
        doors = []
        for e in b.entrances:
            if e.get("kind") != "staircase":
                continue
            s = _stair_xy(b, e)
            if s:
                doors.append(s)
        if not doors:
            doors = _synth_stairs(b, sf)
        for (x, y, ang) in doors:
            _walk(m, sf, B, x, y, ang, r)

    # ---- the kindergarten yard: railing fence round the mapped area, gate by its door
    kind = None
    for a in D.in_cell("areas", cell):
        if a["kind"] == "amenity=kindergarten":
            kind = Polygon(a["ring"])
    kb = D.by_id.get(KINDERGARTEN)
    if kind is not None and kb is not None:
        yard = kind.intersection(B)
        if not yard.is_empty:
            ring = list(yard.exterior.coords)[:-1]
            # sample the fence line every 0.5 m; remember which samples are open
            line = LineString(ring + [ring[0]])
            L = line.length
            n = int(L / 0.5)
            pts, oks = [], []
            for k in range(n):
                q = shapely.line_interpolate_point(line, L * k / n)
                pts.append((q.x, q.y))
                oks.append(not _blocked(sf, q.x, q.y, 0.35, FENCE_SKIP))
            # the gate: nearest open sample to the kindergarten's longest facade
            R = kb.ring
            bi, bl, tgt = 0, 0.0, None
            for i in range(len(R)):
                p, q = R[i], R[(i + 1) % len(R)]
                l = math.dist(p, q)
                if l > bl:
                    bi, bl = i, l
            p, q = R[bi], R[(bi + 1) % len(R)]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            d = ((q[0] - p[0]) / bl, (q[1] - p[1]) / bl)
            nrm = (d[1], -d[0])
            tgt = (mx + nrm[0] * 1.2, my + nrm[1] * 1.2)      # a step out from the facade
            cand = [i for i in range(n) if oks[i]]
            gi = min(cand, key=lambda i: (pts[i][0] - tgt[0]) ** 2 + (pts[i][1] - tgt[1]) ** 2) if cand else None
            if gi is not None:
                gx, gy = pts[gi]
                # drop 3.5 m of fence each side for the gate
                gap = int(3.5 / 0.5)
                for k in range(-gap, gap + 1):
                    oks[(gi + k) % n] = False
            # build the runs and the railing
            run = []
            for i in range(n + 1):
                j = i % n
                if oks[j]:
                    run.append(pts[j] if i < n else pts[0])
                else:
                    if len(run) > 3:
                        _railing(m, run)
                    run = []
            if len(run) > 3:
                _railing(m, run)
            # gate posts and two leaves standing ajar
            if gi is not None:
                c = yard.centroid
                inx, iny = c.x - gx, c.y - gy
                il = math.hypot(inx, iny) or 1.0
                inx, iny = inx / il, iny / il                  # towards the yard
                for sgn in (-1, 1):
                    k = (gi + sgn * gap) % n
                    k2 = (gi + sgn * (gap - 1)) % n
                    px, py = pts[k]
                    z = float(ground(px, py))
                    m.tube("metal", [(px, py, z - 0.2), (px, py, z + 1.95)], 0.055, sides=6, color=POST)
                    # leaf from the post towards the middle of the gap, swung into the yard
                    ox, oy = pts[k2]
                    vx, vy = gx - ox, gy - oy
                    vl = math.hypot(vx, vy) or 1.0
                    vx, vy = vx / vl * 1.6, vy / vl * 1.6
                    th = math.radians(30) * (1 if (vx * iny - vy * inx) > 0 else -1)
                    ca, sa = math.cos(th), math.sin(th)
                    tx, ty = px + vx * ca - vy * sa, py + vx * sa + vy * ca
                    _gate_leaf(m, (px, py), (tx, ty))
                # worn path from the gate to the kindergarten door
                pp = sf.get("path_paved")
                if pp is None or not pp.covers(Point((gx + tgt[0]) / 2, (gy + tgt[1]) / 2)):
                    m.ribbon("soil", [(gx, gy), tgt], 1.6,
                             lambda xs, ys: ground(xs, ys) + 0.09)

    # ---- the parking court: barrier at its street entrance, bollards along that edge
    park = None
    for a in D.in_cell("areas", cell):
        if a["kind"] == "amenity=parking":
            park = Polygon(a["ring"])
    cw = sf.get("carriageway")
    if park is not None and cw is not None:
        pline = LineString(list(park.exterior.coords))
        best, bq = 1e18, None
        for k in range(int(pline.length / 0.5)):
            q = shapely.line_interpolate_point(pline, pline.length * k / int(pline.length / 0.5))
            d = cw.exterior.distance(q) if cw.geom_type == "Polygon" else min(
                g.exterior.distance(q) for g in cw.geoms)
            if d < best:
                best, bq = d, q
        if bq is not None and best < 6.0:
            c = park.centroid
            ix, iy = c.x - bq.x, c.y - bq.y
            il = math.hypot(ix, iy) or 1.0
            ix, iy = ix / il, iy / il                          # into the court
            ex, ey = -iy, ix                                   # along the court edge
            # barrier pedestal just inside the entrance
            px, py = bq.x + ix * 1.6, bq.y + iy * 1.6
            if not _blocked(sf, px, py, 0.3):
                z = float(ground(px, py))
                m.box("concrete", (px, py, z + 0.5), (0.35, 0.35, 1.0),
                      rot=math.degrees(math.atan2(ey, ex)), color="#b8b4aa")
                arm = 3.4
                for k in range(1, 9):
                    if _blocked(sf, px + ex * arm * k / 8, py + ey * arm * k / 8):
                        arm = arm * (k - 1) / 8
                        break
                if arm > 1.0:
                    ang = math.degrees(math.atan2(ey, ex))
                    m.box("metal", (px + ex * arm / 2, py + ey * arm / 2, z + 1.02),
                          (arm, 0.1, 0.1), rot=ang, color="#d9d5cc")
                    m.box("metal", (px + ex * (arm - 0.3), py + ey * (arm - 0.3), z + 1.02),
                          (0.5, 0.11, 0.11), rot=ang, color="#b04a3a")
            # bollards along the street-facing edge of the court
            cnt = 0
            last = None
            for k in range(int(pline.length / 1.0)):
                q = shapely.line_interpolate_point(pline, pline.length * k / int(pline.length / 1.0))
                d = cw.exterior.distance(q) if cw.geom_type == "Polygon" else min(
                    g.exterior.distance(q) for g in cw.geoms)
                if d > 2.5:
                    continue
                bx, by = q.x + ix * 0.5, q.y + iy * 0.5
                if last is not None and math.dist((bx, by), last) < 2.4:
                    continue
                if _blocked(sf, bx, by, 0.2):
                    continue
                zb = float(ground(bx, by))
                m.tube("metal", [(bx, by, zb - 0.1), (bx, by, zb + 0.85)], 0.07, sides=6,
                       color="#8a8f93")
                last = (bx, by)
                cnt += 1
                if cnt >= 14:
                    break


def place(cell):
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])
    z = lambda x, y, dz=0.06: float(ground(x, y)) + dz

    def ok(x, y):
        return B.covers(Point(x, y).buffer(1.2)) and not _blocked(sf, x, y)

    # a bench and a bin beside the playground by Nikolay Dobrev
    for (x, y) in ((1425, 5974),):
        for dx, dy in ((2.5, 1.5), (-2.5, 1.5), (2.0, -2.0)):
            if ok(x + dx, y + dy):
                yield "furniture/bench", x + dx, y + dy, z(x + dx, y + dy), 30, 1.0
                break
        if ok(x - 2.0, y - 2.0):
            yield "furniture/bin_steel", x - 2.0, y - 2.0, z(x - 2.0, y - 2.0), 0, 1.0
    # bike rack at the first stair door of the north tower
    b = D.by_id["w70214461"]
    for (x, y, ang) in _synth_stairs(b, sf):
        bx, by = x + 2.4 * math.cos(math.radians(ang)), y + 2.4 * math.sin(math.radians(ang))
        if ok(bx, by):
            yield "furniture/bike_rack", bx, by, z(bx, by), ang, 1.0
            break