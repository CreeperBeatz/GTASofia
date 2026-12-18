"""c-18_19 - the garden plots of the old Suhodol village centre, Sofia.

The map data gives the houses, the garages and the yard plots, but no fences, gates or
worn paths. This file puts the everyday layer back: low wire / plank / plot-wall fences
around every yard with a gate where the dirt path meets it, worn paths from the gate to
the front door, concrete aprons in front of the garage rows, clothes lines and small
flower beds in the side yards. All heights come from ground(x, y); every fence piece is
tested against the traffic lanes and the building footprints before it is drawn, so
nothing stands in the way of a car. lod 0 = fences and everything, lod 1 = paths and
aprons only.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng
from ks import roads as RO

WIRE, PLANK, PLOTWALL = 0, 1, 2
FENCE_STYLES = [WIRE, PLANK, PLOTWALL]
POST_STEP = 3.4                       # metres between fence posts
PIECE = 1.6                           # yard boundary cut into pieces this long, each tested
CLEAR = 0.12                          # fence stays this far out of lanes / buildings
GATE_HALF = 1.0                       # half width of the gate gap in the fence
WIRE_H = (0.5, 1.05)                  # heights of the two wires
PLANK_H = (0.55, 1.15)                # two horizontal boards
WALL_H = 0.95                         # low plot wall
METAL = "#7e8285"                     # weathered galvanised wire / rail
POST_WOOD = "#8a7a68"
POST_CONC = "#b0aca3"
PLANK_WOOD = "#9a8a70"
WALL_CONC = "#b3aea2"
WALL_COLS = ["#cfc9bc", "#b3aea2", "#c2b49a", "#adb0a4", "#c9c4b4"]   # sun-faded lime washes
PLANK_COLS = ["#9a8a70", "#8a7a68", "#a09884", "#8f8272"]             # weathered boards
CLOTH = ["#a5484a", "#4a6a8a", "#d8d4c6", "#7a8a5a", "#8a5a44"]


def _parts(g):
    if g is None:
        return []
    return [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 1.0]


def _sub(p, q, step=PIECE):
    """One boundary edge cut into <= step metre pieces, as [(a, b), ...]."""
    L = math.dist(p, q)
    n = max(1, math.ceil(L / step))
    return [(p[0] + (q[0] - p[0]) * t / n, p[1] + (q[1] - p[1]) * t / n) for t in range(n + 1)]


def _merge(pieces):
    """Consecutive pieces that share an endpoint become one run (one long tube, fewer posts)."""
    runs, cur = [], []
    for p, q in pieces:
        if cur and math.dist(cur[-1][1], p) < .05:
            cur.append((p, q))
        else:
            if cur:
                runs.append(cur)
            cur = [(p, q)]
    if cur:
        runs.append(cur)
    return runs


def _yard_of(poly, yards, ytree):
    """The real yard plot a house stands in (the plot polygons have holes where the houses
    are, so the query must run around the building, not its centroid)."""
    if not (yards and ytree):
        return None
    hits = ytree.query(poly.buffer(2.5), predicate="intersects")
    best = max((yards[i] for i in hits), key=lambda q: q.intersection(poly.buffer(1.5)).area, default=None)
    return best if best is not None and best.area > 20 else None


def _fence_run(m, run, style, seen_post, gate=None, col=None):
    """One straight fence run of consecutive pieces [(p, q)]; fills m."""
    pts = [np.asarray(run[0][0], float)] + [np.asarray(q, float) for _, q in run]
    zs = [ground(p[0], p[1]) for p in pts]
    if style == WIRE:
        for h in WIRE_H:
            m.tube("rail", [[p[0], p[1], z + h] for p, z in zip(pts, zs)], 0.016, 3, METAL)
    elif style == PLANK:
        wood = col or PLANK_WOOD
        for i in range(len(pts) - 1):
            p, q, zp, zq = pts[i], pts[i + 1], zs[i], zs[i + 1]
            for h in PLANK_H:
                a, b = [p[0], p[1], zp + h - .11], [q[0], q[1], zq + h - .11]
                c, d = [q[0], q[1], zq + h + .11], [p[0], p[1], zp + h + .11]
                m.quad("wood", a, b, c, d, wood)
                m.quad("wood", d, c, b, a, wood)
    else:
        wall = col or WALL_CONC
        for i in range(len(pts) - 1):
            p, q, zp, zq = pts[i], pts[i + 1], zs[i], zs[i + 1]
            m.quad("concrete", [p[0], p[1], zp], [q[0], q[1], zq],
                   [q[0], q[1], zq + WALL_H], [p[0], p[1], zp + WALL_H], wall)
            m.quad("concrete", [p[0], p[1], zp + WALL_H], [q[0], q[1], zq + WALL_H],
                   [q[0], q[1], zq], [p[0], p[1], zp], wall)
            m.quad("concrete", [p[0], p[1], zp + WALL_H], [q[0], q[1], zq + WALL_H],
                   [q[0], q[1], zq + WALL_H + .06], [p[0], p[1], zp + WALL_H + .06], "#c0bbb0")
    # posts every POST_STEP metres along the run, never at the gate
    acc, last = 0.0, -1e9
    for i, p in enumerate(pts):
        if i:
            acc += math.dist(pts[i - 1][:2], p[:2])
        end = i == len(pts) - 1
        if acc - last < POST_STEP and not (end and acc - last >= POST_STEP * .55):
            continue
        if gate and math.dist(p[:2], gate) < 1.2:
            continue
        last = acc
        k = (int(round(p[0] * 1.25)), int(round(p[1] * 1.25)))
        if k in seen_post:
            continue
        seen_post.add(k)
        z = zs[i]
        h = 1.5 if style != PLOTWALL else WALL_H + .15
        pw = .14 if style == PLOTWALL else .10
        pc = "#a19b8e" if style == PLOTWALL else POST_WOOD if style != WIRE else POST_CONC
        m.box("wood" if style == PLANK else "concrete", (float(p[0]), float(p[1]), z + h / 2 - .05),
              (pw, pw, h), 0, pc, bottom=False)


def build(cell, m, lod):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    cellbox = shapely.box(x0, y0, x1, y1)
    from ks import surfaces
    sur = surfaces(cell)
    pavement = unary_union(_parts(sur.get("pavement"))) if sur.get("pavement") is not None else None
    # every drivable road near the cell; the keep-out is the checker's lane + building footprints
    near = cellbox.buffer(30)
    rlines = [(RO.line(r), float(r.get("width") or 6.0)) for r in RO.drivable()
              if not r.get("tunnel") and not r.get("bridge") and RO.line(r).intersects(near)]
    lane = unary_union([l.buffer(w / 2 - .1, cap_style=2) for l, w in rlines]) if rlines else None
    hs = unary_union([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])
    keep = unary_union([g for g in (lane, hs, pavement) if g is not None]) if (lane or hs) else None
    shapely.prepare(keep) if keep is not None else None

    blds = D.in_cell("buildings", cell)
    houses = [b for b in blds if b["kind"] in ("house", "yes", "apartments") and b["area"] >= 45]
    garages = [b for b in blds if b["kind"] in ("garage", "garages")]
    yards = _parts(sur.get("yard"))
    ytree = shapely.STRtree(yards) if yards else None

    # ---------------- concrete aprons in front of the garage rows (also keep-out for fences)
    aprons = []
    gkeep = []
    for b in garages:
        poly = b.poly()
        if not rlines or not poly.intersects(cellbox):
            continue
        gkeep.append(poly.buffer(3.0))
        rl = min(rlines, key=lambda t: t[0].distance(poly.centroid))[0]
        coords = list(poly.exterior.coords)
        front = min(((p, q) for p, q in zip(coords[:-1], coords[1:])),
                    key=lambda pq: rl.distance(LineString([pq[0], pq[1]])))
        fm = ((front[0][0] + front[1][0]) / 2, (front[0][1] + front[1][1]) / 2)
        d = np.array(rl.interpolate(rl.project(Point(fm))).coords[0]) - np.array(fm)
        d /= max(np.linalg.norm(d), 1e-6)
        c = np.array(fm) + d * 1.5
        if not cellbox.buffer(-1.2).contains(Point(float(c[0]), float(c[1]))):
            continue
        ang = math.radians(math.atan2(d[1], d[0]))
        ring = [(float(c[0]) + u * math.cos(ang) - v * math.sin(ang),
                 float(c[1]) + u * math.sin(ang) + v * math.cos(ang))
                for u, v in ((-1.7, -1.3), (1.7, -1.3), (1.7, 1.3), (-1.7, 1.3))]
        aprons.append(Polygon(ring))
        z = ground(c[0], c[1])
        m.box("concrete", (float(c[0]), float(c[1]), z - .02), (3.4, 2.6, .12),
              math.degrees(math.atan2(d[1], d[0])), "#b5b1a8")
    if aprons or gkeep:
        keep = unary_union([g for g in (keep, unary_union(aprons) if aprons else None,
                                       unary_union(gkeep) if gkeep else None) if g is not None])
        shapely.prepare(keep)

    # ---------------- worn paths, gates, fences, per house
    seen_post = set()
    seen_seg = set()
    for b in houses:
        poly = b.poly()
        if not poly.intersects(cellbox):
            continue
        cen = poly.centroid
        best = _yard_of(poly, yards, ytree)
        yard = best if best is not None else poly.buffer(4.0).intersection(cellbox)
        if yard.is_empty or yard.area < 12:
            continue
        # door: the edge that faces the nearest named road
        ed = [e for e in b["edges"] if e.get("road")]
        e = min(ed, key=lambda e: e.get("road_dist") or 99) if ed else (b.main_edge() or {"i": 0})
        R = list(b["ring"])
        i = e["i"]
        door = ((R[i][0] + R[(i + 1) % len(R)][0]) / 2, (R[i][1] + R[(i + 1) % len(R)][1]) / 2)
        # nearest road line and the gate on the yard boundary towards it
        if rlines:
            rl = min(rlines, key=lambda t: t[0].distance(cen))[0]
            target = rl.interpolate(rl.project(Point(door)))
            cross = yard.boundary.intersection(LineString([door, (target.x, target.y)]))
            if cross.is_empty:
                gate = yard.boundary.interpolate(yard.boundary.project(Point(target.x, target.y)))
            elif cross.geom_type == "MultiPoint":
                gate = max(cross.geoms, key=lambda p: math.dist(p.coords[0], door))
            else:
                gate = cross
            gate = (float(gate.x), float(gate.y))
            if not cellbox.buffer(-.5).contains(Point(gate)):
                gate = None
        else:
            gate = None
        if lod == 0:
            # fence around the yard: every <=0.9 m piece must miss lanes, buildings, pavement
            style = rng(b["id"], "fence").choices(FENCE_STYLES, [.5, .3, .2])[0]
            if style == PLOTWALL:
                col = rng(b["id"], "wallcol").choices(WALL_COLS)[0]
            elif style == PLANK:
                col = rng(b["id"], "plankcol").choices(PLANK_COLS)[0]
            else:
                col = None
            coords = list(yard.exterior.coords)
            pieces = []
            for p, q in zip(coords[:-1], coords[1:]):
                pp = _sub(p, q)
                for a, c2 in zip(pp[:-1], pp[1:]):
                    mid = ((a[0] + c2[0]) / 2, (a[1] + c2[1]) / 2)
                    if not (x0 + .4 < mid[0] < x1 - .4 and y0 + .4 < mid[1] < y1 - .4):
                        continue
                    if keep is not None and keep.intersects(LineString([a, c2]).buffer(CLEAR)):
                        continue
                    if poly.buffer(.25).contains(Point(mid)):
                        continue
                    if gate and math.dist(mid, gate) < GATE_HALF + .3:
                        continue
                    k = (int(round(mid[0] * 2)), int(round(mid[1] * 2)))
                    if k in seen_seg:
                        continue
                    seen_seg.add(k)
                    pieces.append((a, c2))
            for run in _merge(pieces):
                _fence_run(m, run, style, seen_post, gate, col)
            if gate:
                d = np.array(gate) - np.array(door)
                L = np.linalg.norm(d)
                if L > 1.5:
                    pts = [np.array(door, float) + d * t for t in np.linspace(0, 1, 4)]
                    m.ribbon("soil", pts, 1.05, lambda xs, ys: ground(xs, ys) + .03)
                    # two gate posts, if they too stay out of the way
                    n = np.array([-d[1], d[0]]) / L
                    for s in (-1, 1):
                        g = np.array(gate) + n * s * (GATE_HALF * .62)
                        if keep is not None and keep.intersects(Point(float(g[0]), float(g[1])).buffer(.12)):
                            continue
                        z = ground(g[0], g[1])
                        m.box("concrete", (float(g[0]), float(g[1]), z + .7), (.14, .14, 1.5), 0, POST_CONC, bottom=False)
        else:
            if gate and math.dist(gate, door) > 1.5:
                pts = [np.array(door, float) + (np.array(gate) - np.array(door)) * t for t in np.linspace(0, 1, 3)]
                m.ribbon("soil", pts, 1.05, lambda xs, ys: ground(xs, ys) + .03)

    if lod:
        return
    # ---------------- clothes lines and little flower beds in the side yards
    n_line = n_bed = 0
    for b in houses:
        poly = b.poly()
        cen = poly.centroid
        yard = _yard_of(poly, yards, ytree)
        if yard is None or yard.area < 40:
            continue
        rr = rng(b["id"], "yardkit")
        if n_line < 8 and rr.random() < .30:
            # two free spots inside the yard, opposite sides of the house
            cands = []
            for t in np.linspace(0, 2 * math.pi, 10, endpoint=False):
                p = (cen.x + math.cos(t) * 6.5, cen.y + math.sin(t) * 6.5)
                if yard.contains(Point(p)) and not poly.buffer(1.2).contains(Point(p)) \
                   and (keep is None or not keep.intersects(Point(p).buffer(.15))):
                    cands.append(p)
            if len(cands) >= 2:
                a, c2 = cands[0], cands[len(cands) // 2]
                za, zc = ground(*a), ground(*c2)
                h = 2.0
                m.tube("metal", [[a[0], a[1], za], [a[0], a[1], za + h]], .03, 4, METAL)
                m.tube("metal", [[c2[0], c2[1], zc], [c2[0], c2[1], zc + h]], .03, 4, METAL)
                m.tube("rail", [[a[0], a[1], za + h], [c2[0], c2[1], zc + h]], .006, 3, "#c9c9c9")
                for k in range(3):
                    t = .25 + .25 * k
                    p = (a[0] + (c2[0] - a[0]) * t, a[1] + (c2[1] - a[1]) * t)
                    if keep is not None and keep.intersects(Point(p[0], p[1]).buffer(.6)):
                        continue
                    z = ground(*p)
                    col = rr.choice(CLOTH)
                    m.quad("fabric", [p[0] - .5, p[1], z + h - .1], [p[0] + .5, p[1], z + h - .1],
                           [p[0] + .5, p[1], z + h - 1.3], [p[0] - .5, p[1], z + h - 1.3], col)
                    m.quad("fabric", [p[0] + .5, p[1], z + h - 1.3], [p[0] - .5, p[1], z + h - 1.3],
                           [p[0] - .5, p[1], z + h - .1], [p[0] + .5, p[1], z + h - .1], col)
                n_line += 1
        if n_bed < 12 and rr.random() < .35:
            # small fenced flower bed by the front door
            ed = [e for e in b["edges"] if e.get("road")]
            if ed:
                e = min(ed, key=lambda e2: e2.get("road_dist") or 99)
                R = list(b["ring"])
                i = e["i"]
                dp = ((R[i][0] + R[(i + 1) % len(R)][0]) / 2, (R[i][1] + R[(i + 1) % len(R)][1]) / 2)
                nrm = np.array(e.get("normal") or [0, 1])
                nrm = nrm / max(np.linalg.norm(nrm), 1e-6)
                c = np.array(dp) + nrm * 1.6
                if yard.contains(Point(c)) and not poly.buffer(.6).contains(Point(c)) \
                   and (keep is None or not keep.intersects(Point(c).buffer(1.2))):
                    wdt, dep = 2.2, .9
                    ang = math.degrees(math.atan2(nrm[1], nrm[0])) - 90
                    ring = [(c[0] + u * math.cos(math.radians(ang)) - v * math.sin(math.radians(ang)),
                             c[1] + u * math.sin(math.radians(ang)) + v * math.cos(math.radians(ang)))
                            for u, v in ((-wdt / 2, -dep / 2), (wdt / 2, -dep / 2), (wdt / 2, dep / 2), (-wdt / 2, dep / 2))]
                    m.shape("soil", Polygon(ring), z=ground(c[0], c[1]) + .04)
                    for k in range(3):
                        u = -wdt / 2 + .4 + k * (wdt - .8) / 2
                        p = (c[0] + u * math.cos(math.radians(ang)), c[1] + u * math.sin(math.radians(ang)))
                        zz = ground(*p)
                        m.box("hedge", (p[0], p[1], zz + .22), (.6, .5, .45), ang, "#5d7a4a", bottom=False)
                    n_bed += 1


def place(cell):
    """A few benches under the big street trees and waste points where the whole street
    uses them; everything else the props modules place from the map data."""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    cellbox = shapely.box(x0, y0, x1, y1)
    near = cellbox.buffer(30)
    roads = [r for r in D.in_cell("roads", cell) if r["kind"] in ("residential", "service", "unclassified") and len(r["pts"]) > 1]
    rlines = [LineString([p[:2] for p in r["pts"]]) for r in roads]
    hs = unary_union([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])
    out = []

    def free(x, y):
        return (x0 < x < x1 and y0 < y < y1 and not RO.in_lane(x, y, .3) and not hs.contains(Point(x, y)))
    trees = [p for p in D.points["tree"] if p.get("cell") == cell and (p.get("crown") or 0) >= 13 and rlines
             and min(rl.distance(Point(p["x"], p["y"])) for rl in rlines) < 16]
    for p in trees[::7][:4]:
        x, y = p["x"], p["y"]
        rl = min(rlines, key=lambda rl: rl.distance(Point(x, y)))
        t = rl.project(Point(x, y))
        rp = rl.interpolate(t)
        d = np.array([rp.x - x, rp.y - y])
        L = max(np.linalg.norm(d), 1e-6)
        bx = by = None
        for off in (1.4, 2.0, 2.6, -1.6):
            cx, cy = x + d[0] / L * off, y + d[1] / L * off
            if not free(cx, cy):
                q = RO.push_out(cx, cy, .6)
                if q is None or not free(*q):
                    continue
                cx, cy = q
            bx, by = cx, cy
            break
        if bx is None:
            continue
        rot = math.degrees(math.atan2(d[1], d[0]))
        out.append(("furniture/bench", bx, by, ground(bx, by) + .02, rot, 1.0))
    # waste points: one steel bin and one container group at the two busiest corners
    for (px, py), name in (((-5231, 2244), "furniture/bin_steel"), ((-5305, 2300), "furniture/container")):
        if not rlines:
            continue
        rl = min(rlines, key=lambda rl: rl.distance(Point(px, py)))
        rp = rl.interpolate(rl.project(Point(px, py)))
        d = np.array([rp.x - px, rp.y - py])
        L = max(np.linalg.norm(d), 1e-6)
        bx = by = None
        for off in (1.2, 1.8, 2.4, 3.0, -1.5):
            cx, cy = px + d[0] / L * off, py + d[1] / L * off
            if free(cx, cy):
                bx, by = cx, cy
                break
            q = RO.push_out(cx, cy, .6)
            if q is not None and free(*q):
                bx, by = q
                break
        if bx is None:
            continue
        out.append((name, bx, by, ground(bx, by) + .02, math.degrees(math.atan2(d[1], d[0])), 1.0))
    yield from out