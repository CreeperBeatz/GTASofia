"""c-6_19: the upper Stubela slope - a gravel track climbing past scattered houses into the
wood; mapped dirt and paved paths already cross the middle of the cell.

build(): footpaths from the front doors to the track (houses near a mapped path keep it),
low plank and sheet-metal garden fences on the side and rear plot edges, vegetable beds and
clotheslines in the rear yards, small gravel working pads in front of the warehouse doors.
place(): street lamps along the track, fruit trees and shrubs in the yards, bins by the kerb,
a bench and a picnic table by the forest path, containers and bags by the warehouses, cars
parked in the gardens.
"""
import math
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import Point, Polygon, LineString, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as RO
from ks.build import arch_of

PATH_DZ, PATH_W = .11, .95          # footpath above terrain (mapped pavements sit at .13)
BED_DZ = .09
FENCE_OFF = .55                     # fence line stands this far out from the house wall
LANE_MARGIN = .35                   # extra clearance on top of the checker's lane buffer

FENCE_WOOD = ["#8a7a62", "#7d6f58", "#94836a", "#6f6250", "#877761"]
FENCE_SHEET = ["#5e6e64", "#66756c", "#7d6a58", "#5d666c", "#8a5f43", "#6a7a72"]
POST_WOOD, POST_METAL = "#57493a", "#4a4d50"
SOIL = "#574636"
CLOTH = ["#8a5a4a", "#4a5a6a", "#b8b0a0", "#6a7a52", "#7a7f84", "#9a8a6a", "#7a4a44"]
CARS = ["punto", "hatch", "logan", "saloon", "wagon", "suzuki", "compact", "vaz", "ducato", "merc", "tucson", "q7", "minivan", "hatch5"]


def _ctx(cell):
    """Roads, lane / building exclusion shapes, cell bounds, mapped path surfaces."""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    bx = SBox(x0, y0, x1, y1)
    near = bx.buffer(30)
    rs = [r for r in RO.drivable() if not r.get("tunnel") and not r.get("bridge") and RO.line(r).intersects(near)]
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in rs] or [Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    sf = surfaces(cell)
    old = shapely.union_all([g for g in (sf.get("path_paved"), sf.get("path_unpaved"), sf.get("pavement")) if g is not None and not g.is_empty]) if any(sf.get(k) is not None for k in ("path_paved", "path_unpaved", "pavement")) else None
    blines = [LineString(l["pts"]) for l in D.in_cell("lines", cell) if str(l.get("kind", "")).startswith("barrier")]
    return rs, lane, hs, (x0, y0, x1, y1), old, blines


def _ccw(ring):
    R = [tuple(p[:2]) for p in ring]
    a = sum(R[i][0] * R[(i + 1) % len(R)][1] - R[(i + 1) % len(R)][0]*R[i][1] for i in range(len(R)))
    return R if a > 0 else R[::-1]


def _front(b, rs):
    """The ring edge facing the nearest drivable road: (score, door, road_pt, half_width, outward n)."""
    R = _ccw(b.ring)
    poly = Polygon(R)
    best = None
    for r in rs:
        ln, w2 = RO.line(r), r["width"] / 2
        for i in range(len(R)):
            p, q = np.array(R[i]), np.array(R[(i + 1) % len(R)])
            L = float(np.hypot(*(q - p)))
            if L < 2.5: continue
            mid = (p + q) / 2
            d = ln.distance(Point(*mid)) - w2
            if best is not None and d >= best[0]: continue
            dv = (q - p) / L
            n = np.array([dv[1], -dv[0]])
            if poly.contains(Point(*(mid + n * .5))): n = -n          # safety: outward
            door = mid + n * .45
            rp = ln.interpolate(ln.project(Point(*door)))
            best = (d, door, np.array([rp.x, rp.y]), w2, n, p, q, L)
    return best


def _free(x, y, lane_b, hs, bx, pad=0.0):
    if not (bx[0] - pad <= x <= bx[2] + pad and bx[1] - pad <= y <= bx[3] + pad): return False
    return not lane_b.contains(Point(x, y)) and not hs.contains(Point(x, y))


def _path(m, b, front, old, lane_b, hs, bx, r):
    """Worn footpath: door -> road edge. Skipped where a mapped path already is."""
    _, door, rp, w2, n, p, q, L = front
    u = door - rp
    lu = float(np.hypot(*u))
    if lu < 1e-6: return
    u /= lu
    end = rp + u * (w2 + .35)
    lp = float(np.hypot(*(door - end)))
    if lp < 1.2 or lp > 45: return                                    # only short, local trips
    for x, y in (door, end):                                          # keep it inside the cell
        if not (bx[0] + 1.0 <= x <= bx[2] - 1.0 and bx[1] + 1.0 <= y <= bx[3] - 1.0): return
    a = np.array([p[0], p[1]]) + n * .15                              # start hard by the wall
    pts = [a, door, end]
    if old is not None and old.buffer(1.5).contains(Point(*pts[1])): return
    for t in np.linspace(.2, .8, 4):                                  # never through a neighbour
        s = door + (end - door) * t
        if hs.contains(Point(*s)): return
    mat = r.choice(["gravel", "gravel", "gravel", "paving", "paving_slab"])
    m.ribbon(mat, pts, PATH_W * (.85 + r.random() * .35), lambda xs, ys: ground(xs, ys) + PATH_DZ)


def _fences(m, b, front, rs, lane_b, hs, bx, blines, lod, r):
    """Low plank / sheet fences on every plot edge that is clear of roads, cars and neighbours.
    The road-facing edge stays open (that is where the gate is)."""
    R = _ccw(b.ring)
    poly = Polygon(R)
    front_i = None
    if front is not None:
        fp, fq = front[5], front[6]
        for i in range(len(R)):
            if np.allclose(R[i], fp[:2]) and np.allclose(R[(i + 1) % len(R)], fq[:2]): front_i = i
    for i in range(len(R)):
        p, q = np.array(R[i]), np.array(R[(i + 1) % len(R)])
        L = float(np.hypot(*(q - p)))
        if L < 3.0 or i == front_i: continue
        dv = (q - p) / L
        n = np.array([dv[1], -dv[0]])
        if poly.contains(Point(*(p + q) / 2 + n * .5)): n = -n
        fp, fq = p + n * FENCE_OFF, q + n * FENCE_OFF
        k = max(2, int(L / 1.2) + 1)
        s = [fp + (fq - fp) * t for t in np.linspace(0, 1, k)]
        if not all(_free(x[0], x[1], lane_b, hs, bx, 1.0) for x in s): continue
        if hs.contains(Point(*((p + q) / 2 + n * 2.2))): continue     # narrow alley: keep it open
        if any(LineString([fp, fq]).distance(ml) < 1.5 for ml in blines): continue
        t = r.random()
        if t < .12: continue                                          # some yards stay open
        wood = t < .62
        h = .95 if wood else 1.25
        col = r.choice(FENCE_WOOD) if wood else r.choice(FENCE_SHEET)
        gz = ground(np.array([x[0] for x in s]), np.array([x[1] for x in s]))
        z0, z1 = gz.min() - .25, gz.max() + h
        ang = math.degrees(math.atan2(*(q - p)[::-1]))
        m.box("wood" if wood else "metal", ((fp[0] + fq[0]) / 2, (fp[1] + fq[1]) / 2, (z0 + z1) / 2),
              (L, .07 if wood else .04, z1 - z0), rot=ang, color=col, bottom=False)
        m.box("wood", ((fp[0] + fq[0]) / 2, (fp[1] + fq[1]) / 2, z1 + .03), (L + .05, .14, .06),
              rot=ang, color=POST_WOOD if wood else "#4a4d50", bottom=False)   # capping rail
        if lod == 0:                                                  # posts on the detailed level
            npost = max(2, int(L / 2.6) + 1)
            for t2 in np.linspace(.03, .97, npost):
                x = fp + (fq - fp) * t2
                m.tube("metal_dark" if not wood else "wood", [(x[0], x[1], gz.min() - .3), (x[0], x[1], ground(x[0], x[1]) + h + .07)], .045, 4,
                       color=POST_METAL if not wood else POST_WOOD)


def _garden(m, b, front, rs, lane_b, hs, bx, lod, r):
    """Rear yard: a few vegetable beds and, sometimes, a clothesline."""
    R = _ccw(b.ring)
    poly = Polygon(R)
    fi = None
    if front is not None:
        fp, fq = front[5], front[6]
        for i in range(len(R)):
            if np.allclose(R[i], tuple(np.round(fp[:2], 6))) and np.allclose(R[(i + 1) % len(R)], tuple(np.round(fq[:2], 6))): fi = i
    best, bi = -1, None
    for i in range(len(R)):
        if i == fi: continue
        p, q = np.array(R[i]), np.array(R[(i + 1) % len(R)])
        L = float(np.hypot(*(q - p)))
        if L < 4: continue
        mid = (p + q) / 2
        d = min((RO.line(rr).distance(Point(*mid)) for rr in rs), default=99)
        if d > best: best, bi = d, i
    if bi is None or best < 7: return
    p, q = np.array(R[bi]), np.array(R[(bi + 1) % len(R)])
    L = float(np.hypot(*(q - p)))
    dv = (q - p) / L
    n = np.array([dv[1], -dv[0]])
    if poly.contains(Point(*(p + q) / 2 + n * .5)): n = -n
    off = 2.2 + r.random() * 1.6
    c = (p + q) / 2 + n * off
    if not _free(c[0], c[1], lane_b, hs, bx, 1.0): return
    ang = math.degrees(math.atan2(dv[1], dv[0]))
    if r.random() < .72:                                              # vegetable beds
        nb = 2 + int(r.random() * 2)
        for j in range(nb):
            bc = c + dv * ((j - (nb - 1) / 2) * 1.8)
            if not all(_free(bc[0] + sx, bc[1] + sy, lane_b, hs, bx, .5) for sx, sy in ((1.2, .5), (-1.2, .5), (1.2, -.5), (-1.2, -.5))): continue
            z = ground(bc[0], bc[1]) + BED_DZ
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            cor = [bc + np.array([ca * sx - sa * sy, sa * sx + ca * sy]) for sx, sy in ((1.2, .5), (-1.2, .5), (-1.2, -.5), (1.2, -.5))]
            m.quad("soil", (*cor[0], z), (*cor[1], z), (*cor[2], z), (*cor[3], z), color=SOIL)
            if lod == 0:                                              # a low green row in each bed
                ce = (cor[0] + cor[1] + cor[2] + cor[3]) / 4
                g = [ce + (q - ce) * .6 for q in cor]
                m.quad("grass", (*g[0], z + .06), (*g[1], z + .06), (*g[2], z + .06), (*g[3], z + .06), color="#5a6e46")
    if r.random() < .45:                                              # clothesline
        lc = c + n * 1.2
        a, bpt = lc - dv * 1.6, lc + dv * 1.6
        if all(_free(x[0], x[1], lane_b, hs, bx, .5) for x in (a, bpt)):
            za, zb = ground(*a), ground(*bpt)
            for x, z in ((a, za), (bpt, zb)):
                m.box("wood", (x[0], x[1], z + 1.0), (.07, .07, 2.3), color=POST_WOOD, bottom=False)
            m.box("metal_dark", ((a[0] + bpt[0]) / 2, (a[1] + bpt[1]) / 2, (za + zb) / 2 + 2.05), (3.2, .025, .025),
                  rot=ang, color="#6a6d70", bottom=False)
            for j in range(2 + int(r.random() * 2)):
                t = .25 + j * .3
                x = a + (bpt - a) * t
                z = za + (zb - za) * t + 2.0
                w = .45 + r.random() * .2
                m.box("fabric", (x[0], x[1], z - .3), (w, .02, .6), rot=ang, color=r.choice(CLOTH), bottom=False)


def _pads(m, rs, lane_b, hs, bx, lod):
    """Gravel working pads in front of the warehouse / industrial doors."""
    for b in D.in_cell("buildings", "c-6_19"):
        if arch_of(b) != "utility" or b.area < 60: continue
        r = rng(b.id, "pad")
        cx, cy = float(np.mean([p[0] for p in b.ring])), float(np.mean([p[1] for p in b.ring]))
        if not rs: continue
        road = min(rs, key=lambda rr: RO.line(rr).distance(Point(cx, cy)))
        ln = RO.line(road)
        rp = ln.interpolate(ln.project(Point(cx, cy)))
        u = np.array([cx - rp.x, cy - rp.y])
        lu = float(np.hypot(*u))
        if lu < 4: continue
        u /= lu
        c = np.array([cx, cy]) - u * min(lu * .55, 9)                 # between building and road
        if not all(_free(c[0] + sx, c[1] + sy, lane_b, hs, bx, 0) for sx, sy in ((8, 6), (-8, 6), (8, -6), (-8, -6))): continue
        g = affinity.rotate(SBox(-8, -6, 8, 6), math.degrees(math.atan2(u[1], u[0])), origin=(0, 0))
        g = affinity.translate(g, c[0], c[1])
        m.drape("gravel", g, .06, 4)


def build(cell, m, lod):
    rs, lane, hs, bx, old, blines = _ctx(cell)
    lane_b = lane.buffer(LANE_MARGIN)
    for b in D.in_cell("buildings", cell):
        if arch_of(b) != "house": continue
        r = rng(b.id, "yard")
        front = _front(b, rs)
        if front is not None and r.random() < .88:
            _path(m, b, front, old, lane_b, hs, bx, r)
        _fences(m, b, front, rs, lane_b, hs, bx, blines, lod, r)
        _garden(m, b, front, rs, lane_b, hs, bx, lod, r)
    _pads(m, rs, lane_b, hs, bx, lod)


def place(cell):
    rs, lane, hs, bx, old, blines = _ctx(cell)
    lane_b = lane.buffer(.3)
    houses = [b for b in D.in_cell("buildings", cell) if arch_of(b) == "house"]
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    out = []

    # street lamps: every ~55 m along each road, arm turned towards the carriageway
    for road in rs:
        ln, w2 = RO.line(road), road["width"] / 2
        for i in range(int(ln.length // 55) + 1):
            t = min(i * 55 + 17, ln.length - 2)
            p = ln.interpolate(t)
            if not (bx[0] + 3 <= p.x <= bx[2] - 3 and bx[1] + 3 <= p.y <= bx[3] - 3): continue
            if any(RO.line(r2).distance(p) < r2["width"] / 2 + 7 for r2 in rs if r2 is not road): continue
            d = np.array([ln.interpolate(min(t + .5, ln.length)).x - p.x, ln.interpolate(min(t + .5, ln.length)).y - p.y])
            if float(np.hypot(*d)) < 1e-6: continue
            d /= float(np.hypot(*d))
            n = np.array([d[1], -d[0]])
            side = 1 if i % 2 == 0 else -1
            for s in (side, -side):
                c = np.array([p.x, p.y]) + n * s * (w2 + 1.3)
                if _free(c[0], c[1], lane_b, hs, bx, 0):
                    out.append(("lights/lamp_steel", c[0], c[1], ground(c[0], c[1]),
                                math.degrees(math.atan2(p.y - c[1], p.x - c[0])), 1.0))
                    break

    for b in houses:
        r = rng(b.id, "lot")
        front = _front(b, rs)
        if front is None: continue
        _, door, rp, w2, n, p, q, L = front
        if r.random() < .5:                                           # fruit tree in the rear yard
            R = _ccw(b.ring)
            poly = Polygon(R)
            fi = None
            fp, fq = front[5], front[6]
            for i in range(len(R)):
                if np.allclose(R[i], fp[:2]) and np.allclose(R[(i + 1) % len(R)], fq[:2]): fi = i
            best, bi = -1, None
            for i in range(len(R)):
                if i == fi: continue
                pp, qq = np.array(R[i]), np.array(R[(i + 1) % len(R)])
                if float(np.hypot(*(qq - pp))) < 4: continue
                mid = (pp + qq) / 2
                d = min((RO.line(rr).distance(Point(*mid)) for rr in rs), default=99)
                if d > best: best, bi = d, i
            if bi is not None and best >= 8:
                pp, qq = np.array(R[bi]), np.array(R[(bi + 1) % len(R)])
                dv = (qq - pp) / float(np.hypot(*(qq - pp)))
                nn = np.array([dv[1], -dv[0]])
                if poly.contains(Point(*(pp + qq) / 2 + nn * .5)): nn = -nn
                c = (pp + qq) / 2 + nn * (2.6 + r.random() * 1.5)
                if _free(c[0], c[1], lane_b, hs, bx, 0) and all(float(np.hypot(c[0] - t["x"], c[1] - t["y"])) > 4.5 for t in trees):
                    h = 3.2 + r.random() * 1.4
                    out.append(("trees/fruit", c[0], c[1], ground(c[0], c[1]), r.random() * 360, h / 5.5))
        if r.random() < .3:                                           # a car parked in the garden
            u = door - rp
            lu = float(np.hypot(*u))
            if lu > 1e-6:
                u /= lu
                side = np.array([-u[1], u[0]]) * (2.2 + r.random() * 2.5) * (1 if r.random() < .5 else -1)
                c = door + side
                if _free(c[0], c[1], lane_b, hs, bx, 0):
                    end = rp + u * (w2 + .35)
                    seg = LineString([door, end])
                    if seg.distance(Point(*c)) > 1.6:
                        out.append(("vehicles/" + r.choice(CARS), c[0], c[1], ground(c[0], c[1]),
                                    math.degrees(math.atan2(rp[1] - c[1], rp[0] - c[0])) + (r.random() - .5) * 30, 1.0))
        if r.random() < .12:                                          # bin by the gate
            c = door + np.array([-n[1], n[0]]) * (1.6 + r.random()) * (1 if r.random() < .5 else -1)
            if _free(c[0], c[1], lane_b, hs, bx, 0):
                out.append(("furniture/bin_steel", c[0], c[1], ground(c[0], c[1]), r.random() * 360, 1.0))

    # the forest path gets a bench and a picnic table
    sf = surfaces(cell)
    gp = sf.get("path_paved")
    if gp is not None and not gp.is_empty:
        c0 = gp.centroid
        for k, (dx, dy, name) in enumerate(((-6, -14, "furniture/bench"), (5, 12, "furniture/bench"), (-4, 30, "furniture/picnic_table"))):
            x, y = c0.x + dx, c0.y + dy
            if _free(x, y, lane_b, hs, bx, 0):
                out.append((name, x, y, ground(x, y), math.degrees(math.atan2(c0.y - y, c0.x - x)), 1.0))

    # warehouses: containers and trash bags where the doors are
    for b in D.in_cell("buildings", cell):
        if arch_of(b) != "utility" or b.area < 90: continue
        r = rng(b.id, "site")
        cx, cy = float(np.mean([p[0] for p in b.ring])), float(np.mean([p[1] for p in b.ring]))
        road = min(rs, key=lambda rr: RO.line(rr).distance(Point(cx, cy)), default=None) if rs else None
        if road is None: continue
        rp = RO.line(road).interpolate(RO.line(road).project(Point(cx, cy)))
        u = np.array([cx - rp.x, cy - rp.y])
        lu = float(np.hypot(*u))
        if lu < 1e-6: continue
        u /= lu
        w2 = road["width"] / 2
        for k in range(3):
            c = np.array([cx, cy]) - u * (lu - w2 - 1.5 - k * 1.6) + np.array([-u[1], u[0]]) * (r.random() - .5) * 3
            if not _free(c[0], c[1], lane_b, hs, bx, 0): continue
            if k < 2 and r.random() < .8:
                out.append(("furniture/" + ("container" if r.random() < .7 else "container_green"), c[0], c[1], ground(c[0], c[1]),
                            math.degrees(math.atan2(u[1], u[0])) + (r.random() - .5) * 25, 1.0))
            else:
                for j in range(2):
                    t = c + np.array([r.random() - .5, r.random() - .5]) * 1.6
                    if _free(t[0], t[1], lane_b, hs, bx, 0):
                        out.append(("furniture/trashbag", t[0], t[1], ground(t[0], t[1]), r.random() * 360, .8 + r.random() * .5))

    # one hydrant per cell, near a road
    if rs:
        road = max(rs, key=lambda rr: RO.line(rr).length)
        ln, w2 = RO.line(road), road["width"] / 2
        p = ln.interpolate(ln.length * .35)
        for s in (1, -1):
            d = np.array([ln.interpolate(min(ln.length * .35 + .5, ln.length)).x - p.x, ln.interpolate(min(ln.length * .35 + .5, ln.length)).y - p.y])
            d = d / (float(np.hypot(*d)) or 1)
            c = np.array([p.x, p.y]) + np.array([d[1], -d[0]]) * s * (w2 + .9)
            if _free(c[0], c[1], lane_b, hs, bx, 0):
                out.append(("furniture/hydrant", c[0], c[1], ground(c[0], c[1]), 0, 1.0))
                break
    return out