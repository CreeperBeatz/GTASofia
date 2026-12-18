"""c46_18 - Hristo Botev north-west: village-style yards on unpaved streets.
Worn dirt paths from every front door to the street, small fenced vegetable
plots, flower beds with shrubs, clothes lines, benches under the old trees,
waste containers by the garage co-op. Nothing in the traffic lanes."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c46_18"
PATH_W = 1.15          # worn path width, m
FENCE_H = 1.05         # low wire fence height
POST_GAP = 2.2         # fence post spacing


def _bs(cell):
    return [b for b in D.buildings if b.cell == cell]


def _roads(cell):
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in ("residential", "service", "unclassified", "footway", "path", "track") and len(r["pts"]) > 1:
            out.append((LineString([p[:2] for p in r["pts"]]), r))
    return out


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _z(sf, x, y):
    c = _cls(sf, x, y)
    return float(ground(x, y)) + (0.13 if c in ("pavement", "path_paved", "cycleway") else 0.06)


def _free(sf, hs, x, y, gap=0.8):
    """A spot on open ground: not in a lane, not in a building, not on water."""
    if R.in_lane(x, y, gap):
        return False
    p = Point(x, y)
    for g in hs:
        if g.contains(p):
            return False
    c = _cls(sf, x, y)
    return c in (None, "grass", "yard", "wood", "bare", "path_unpaved", "pavement", "path_paved")


def _spot(sf, hs, bx, x, y, gap=.6):
    """first free standing spot near (x, y), inside the cell"""
    for dx, dy in ((0, 0), (1.5, .5), (-1.5, .5), (.5, 1.5), (-.5, 1.5), (2.5, 1), (-2.5, 1), (1, 2.5), (-1, -2.5), (2.5, -1.5)):
        xx, yy = x + dx, y + dy
        if bx[0] <= xx <= bx[2] and bx[1] <= yy <= bx[3] and _free(sf, hs, xx, yy, gap):
            return xx, yy
    return None


def _door(b):
    """(point, outward normal) of the front door side: mapped entrance, else the
    street-facing edge."""
    ed = b.get("entrances") or []
    Rring = b.ring
    if ed:
        e = ed[0]
        i = e["edge"]
        p, q = Rring[i], Rring[(i + 1) % len(Rring)]
        t = min(0.9, max(0.1, float(e.get("at", 2)) / max(1e-6, LineString([p, q]).length)))
        n = _edge_normal(p, q)
        pt = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        return (pt[0] + n[0] * .4, pt[1] + n[1] * .4), n
    best = min((e for e in b.edges), key=lambda e: e.get("road_dist", 999))
    i = best["i"]
    p, q = Rring[i], Rring[(i + 1) % len(Rring)]
    n = _edge_normal(p, q)
    c = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    return (c[0] + n[0] * .4, c[1] + n[1] * .4), n


def _edge_normal(p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]
    l = math.hypot(dx, dy) or 1.0
    return (dy / l, -dx / l)          # outline is counter-clockwise -> outward


def _paths(cell, sf, hs, m, lod):
    """one worn ribbon per house, from the door to the street edge"""
    roads = _roads(cell)
    for b in _bs(cell):
        if b.kind not in ("house",) and not (b.kind == "yes" and b.area < 260) and not (b.kind == "apartments" and b.area < 800):
            continue
        r = rng(b.id, "path")
        (sx, sy), n = _door(b)
        # nearest street
        bd, gl = 1e18, None
        for line, rd in roads:
            d = line.distance(Point(sx, sy))
            if d < bd:
                bd, gl = d, (line, rd)
        if gl is None:
            continue
        line, rd = gl
        q = line.interpolate(line.project(Point(sx, sy)))
        dx, dy = sx - q.x, sy - q.y
        l = math.hypot(dx, dy)
        if l < 2.0:
            continue
        dx, dy = dx / l, dy / l
        stop = rd.get("width", 6) / 2 + .35
        ex, ey = q.x + dx * (l - stop), q.y + dy * (l - stop)
        # slight bend so the ribbon is not a ruler line
        mx, my = (sx + ex) / 2, (sy + ey) / 2
        mx += -dy * r.uniform(-1.2, 1.2)
        my += dx * r.uniform(-1.2, 1.2)
        poly = LineString([(sx, sy), (mx, my), (ex, ey)]).buffer(r.uniform(1.0, 1.5), cap_style=2)
        bx = D.cells[cell]["bounds"]
        poly = poly.intersection(sbox(bx[0] - 1, bx[1] - 1, bx[2] + 1, bx[3] + 1))
        if poly.is_empty:
            continue
        m.drape("gravel", poly, .09, step=2)   # above the grass layer (+.06), else it hides


def _fence(m, ring2d, r, gate_side=None):
    """low wire fence: concrete posts + two wire strands, gap for a gate"""
    ring2d = list(ring2d)
    if shapely.area(Polygon(ring2d)) < 0:
        ring2d = ring2d[::-1]
    pts = []
    for i in range(len(ring2d)):
        p, q = ring2d[i], ring2d[(i + 1) % len(ring2d)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        n = max(1, round(L / POST_GAP))
        for k in range(n):
            t = k / n
            pts.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, i, k, n))
    for x, y, i, k, n in pts:
        if gate_side is not None and i == gate_side[0] and k in gate_side[1]:
            continue
        z = float(ground(x, y))
        m.box("concrete", (x, y, z + FENCE_H / 2), (.07, .07, FENCE_H), color="#b0aca2", bottom=False)
    for i in range(len(ring2d)):
        p, q = ring2d[i], ring2d[(i + 1) % len(ring2d)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        n = max(1, round(L / POST_GAP))
        seq = []
        for k in range(n + 1):
            t = k / n
            seq.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        # split the side at gate gaps
        cuts = sorted(gate_side[1]) if gate_side is not None and i == gate_side[0] else []
        runs = []
        a, b = 0, n
        for c in cuts:
            if c > a:
                runs.append((a, c))
            a = c + 1
        if a <= n:
            runs.append((a, n))
        for a, b in runs:
            for zz in (FENCE_H - .12, FENCE_H - .55):
                pl = [(seq[k][0], seq[k][1], float(ground(*seq[k])) + zz) for k in range(a, b + 1)]
                m.tube("metal_dark", pl, .014, 4, caps=False)


def _garden(m, cell, sf, hs, r):
    """two small fenced vegetable plots on open ground between the houses"""
    placed = 0
    done = []
    bx = D.cells[cell]["bounds"]
    for gy in range(int(bx[1]) + 6, int(bx[3]) - 6, 4):
        for gx in range(int(bx[0]) + 6, int(bx[2]) - 6, 4):
            if placed >= 2:
                break
            if any(math.hypot(gx - dx, gy - dy) < 30 for dx, dy in done):
                continue
            w, h = r.uniform(9, 12), r.uniform(6, 7.5)
            ring = [(gx - w / 2, gy - h / 2), (gx + w / 2, gy - h / 2), (gx + w / 2, gy + h / 2), (gx - w / 2, gy + h / 2)]
            if not all(_free(sf, hs, x, y, .5) for x, y in ring):
                continue
            if any(g.contains(Polygon(ring).representative_point()) for g in hs):
                continue
            x0, y0 = gx, gy
            done.append((x0, y0))
            placed += 1
            # soil beds inside
            for k in range(3):
                by = y0 - h / 2 + 1.2 + k * (h - 2.4) / 2.2
                bed = sbox(x0 - w / 2 + 1.0, by - .45, x0 + w / 2 - 1.0, by + .45)
                m.drape("soil", bed, .10, step=2)
            _fence(m, ring, r, gate_side=(3, tuple(range(1, max(2, round(h / POST_GAP)) - 1))))


def _clothes(cell, m, sf, hs, r):
    """clothes line in side yards: two poles, one sagging wire"""
    spots = []
    for b in _bs(cell):
        if b.kind != "house" or b.area > 160:
            continue
        (sx, sy), n = _door(b)
        x, y = sx + n[0] * 4.5 + r.uniform(-1, 1), sy + n[1] * 4.5 + r.uniform(-1, 1)
        ax, ay = x + 2.2, y + 1.2
        bx2, by2 = x - 2.2, y - 1.2
        if all(_free(sf, hs, px, py, .4) for px, py in ((x, y), (ax, ay), (bx2, by2), ((x + ax + bx2) / 3, (y + ay + by2) / 3))):
            spots.append((x, y, ax, ay, bx2, by2))
        if len(spots) >= 4:
            break
    for x, y, ax, ay, bx, by in spots:
        za, zb, zc = float(ground(ax, ay)), float(ground(bx, by)), float(ground(x, y))
        m.tube("metal", [(ax, ay, za), (ax, ay, za + 2.3)], .035, 5)
        m.tube("metal", [(bx, by, zb), (bx, by, zb + 2.3)], .035, 5)
        m.tube("metal_dark", [(ax, ay, za + 2.25), (x, y, zc + 2.05), (bx, by, zb + 2.25)], .008, 4, caps=False)


def build(cell, m, lod):
    sf = surfaces(cell)
    hs = [b.poly() for b in _bs(cell)]
    r = rng(cell, "yard")
    _paths(cell, sf, hs, m, lod)
    if lod > 0:
        return
    _garden(m, cell, sf, hs, r)
    _clothes(cell, m, sf, hs, r)


# ------------------------------------------------------------------ props
def place(cell):
    sf = surfaces(cell)
    hs = [b.poly() for b in _bs(cell)]
    bx = D.cells[cell]["bounds"]
    r = rng(cell, "props")
    trees = [p for p in D.points.get("tree", []) if bx[0] <= p["x"] <= bx[2] and bx[1] <= p["y"] <= bx[3]]
    # benches in the shade of the big trees
    n = 0
    for p in trees:
        if n >= 6:
            break
        if (p.get("h") or p.get("crown") or 0) < 8:
            continue
        a = r.uniform(0, 2 * math.pi)
        x, y = p["x"] + math.cos(a) * 3.2, p["y"] + math.sin(a) * 3.2
        if not _free(sf, hs, x, y, .6):
            continue
        if not (bx[0] <= x <= bx[2] and bx[1] <= y <= bx[3]):
            continue
        rot = math.degrees(math.atan2(p["y"] - y, p["x"] - x))
        yield "furniture/bench", x, y, _z(sf, x, y), rot, 1.0
        n += 1
    # waste: groups by the garage co-op and by the house cluster on 528-ма
    for x0, y0 in ((7452, 2022), (7449, 2026), (7492, 2017), (7508, 2075)):
        sp = _spot(sf, hs, bx, x0, y0)
        if not sp:
            continue
        x, y = sp
        yield "furniture/container_green", x, y, _z(sf, x, y), r.uniform(0, 360), 1.0
        sp2 = _spot(sf, hs, bx, x + 1.6, y + .4)
        if sp2:
            yield "furniture/bin_steel", sp2[0], sp2[1], _z(sf, x, y), r.uniform(0, 360), 1.0
    # post boxes where paths meet the street
    for x, y in ((7546, 2062), (7520, 2071), (7579, 2111)):
        sp = _spot(sf, hs, bx, x, y)
        if sp:
            yield "furniture/postbox", sp[0], sp[1], _z(sf, x, y), r.uniform(0, 360), 1.0
    # shrubs in the front flower beds of a few houses
    k = 0
    for b in _bs(cell):
        if k >= 14:
            break
        if b.kind != "house" or b.area > 150:
            continue
        (sx, sy), nrm = _door(b)
        for s in (-1.6, 1.6):
            x, y = sx + nrm[0] * 1.6 + nrm[1] * s, sy + nrm[1] * 1.6 - nrm[0] * s
            if _free(sf, hs, x, y, .4):
                yield "trees/shrub" if r.random() < .7 else "trees/shrub_b", x, y, _z(sf, x, y), r.uniform(0, 360), r.uniform(.8, 1.3)
                k += 1