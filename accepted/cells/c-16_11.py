"""c-16_11 (Подлозище, streets Лозище / Дон): village plots along the lane.
Every house stands in its own big yard: a fence of faded sheet metal, planks or wire on
concrete posts, a gravel drive from the gate to the front door, a garden bed and a shed
behind the house, a clothes line, fruit trees. Heights from ground(); nothing in a lane."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c-16_11"

SHEET = ["#74787b", "#63686c", "#7e8083", "#5b6564", "#6e523d"]      # corrugated steel, sun-faded, one rusty
POST = "#8d887c"                                                     # concrete post
PLANK = ["#6f5c44", "#635238", "#7a684e", "#584a37"]                 # weathered planks
WIRE = "#6d7073"
GRAVEL = "#9a907f"
SOIL = "#6b5744"
CLOTH = ["#d8d4c8", "#b9c4cc", "#c9b8a0", "#8fa2b0"]

STEP = 2.4           # fence sample spacing, m
POST_EVERY = 1       # samples between posts
SHEET_H, PLANK_H, WIRE_H = 1.75, 1.55, 1.3
DRIVE_W = 3.2        # gravel drive width
BED = (7.0, 13.0)    # garden bed: across x along, m


def _near_roads(cb):
    out = []
    for r in D.roads:
        if len(r.get("pts") or []) > 1 and r["kind"] in ("residential", "unclassified", "service", "track", "living_street"):
            ln = LineString([p[:2] for p in r["pts"]])
            if ln.intersects(cb):
                out.append((r, ln))
    return out


def _plots():
    """[(building, footprint, road record, road line)] for the cell's buildings."""
    x0, y0, x1, y1 = D.cells[CELL]["bounds"]
    cb = sbox(x0 - 30, y0 - 30, x1 + 30, y1 + 30)
    roads = _near_roads(cb)
    out = []
    for b in D.in_cell("buildings", CELL):
        poly = b.poly()
        c = poly.centroid
        best = min(roads, key=lambda rl: rl[1].distance(c), default=None) if roads else None
        out.append([b, poly, best[0] if best else None, best[1] if best else None])
    return out


def _no_go():
    """Where no fence post may stand: road strips, tracks, pavement, carriageway."""
    x0, y0, x1, y1 = D.cells[CELL]["bounds"]
    cb = sbox(x0 - 30, y0 - 30, x1 + 30, y1 + 30)
    g = [ln.buffer(r["width"] / 2 + .8, cap_style=2) for r, ln in _near_roads(cb)]
    sf = surfaces(CELL)
    for k in ("pavement", "carriageway", "path_paved"):
        q = sf.get(k)
        if q is not None and not q.is_empty:
            g.append(q)
    u = shapely.union_all(g) if g else shapely.Polygon()
    shapely.prepare(u)
    return u


def _drive(b, poly, road, rln):
    """(door point, unit vector house->road, drive LineString) or (None, n, None)."""
    c = poly.centroid
    if rln is None:
        return None, np.array([1.0, 0.0]), None
    F = rln.interpolate(rln.project(c))
    n = np.array([c.x - F.x, c.y - F.y]); n = n / (np.hypot(*n) or 1)
    door = poly.exterior.interpolate(poly.exterior.project(Point(F)))
    edge = np.array([F.x, F.y]) + n * (road["width"] / 2 + .5)
    p0 = np.array([door.x, door.y]) + n * .25
    return door, n, LineString([p0, edge])


def _strip(m, mat, a, b, z, h, t, color):
    """One solid fence strip from a to b (2D), z..z+h, thickness t."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < .05: return
    u = np.array([d[0], d[1]]) / L * t / 2
    ring = [(a[0] - u[1], a[1] + u[0]), (b[0] - u[1], b[1] + u[0]), (b[0] + u[1], b[1] - u[0]), (a[0] + u[1], a[1] - u[0])]
    m.prism(mat, ring, z - .05, z + h, top=True, bottom=False, color=color)


def _fence(m, ring, no_go, gate, r):
    """Fence around one plot ring: densify, drop points on roads or in the gate, build runs."""
    line = LineString(list(ring) + [ring[0]])
    n = max(4, int(round(line.length / STEP)))
    pts = [line.interpolate(i * line.length / n) for i in range(n)]
    keep = [None if (no_go.contains(p) or R.in_lane(p.x, p.y, .5)) else (p.x, p.y) for p in pts]
    if all(k is None for k in keep): return
    runs, run = [], []
    for p in keep + [keep[0]]:
        if p is None or (gate is not None and gate.distance(Point(p)) < 2.0):
            if len(run) > 1: runs.append(run)
            run = []
        else:
            run.append(p)
    if len(run) > 1 and runs and math.dist(run[0], runs[-1][-1]) < STEP * 1.6:
        runs[-1] = run + runs[-1]                       # close the loop across the sample seam
    elif len(run) > 1:
        runs.append(run)
    kind = r.choices(["sheet", "plank", "wire"], [.42, .23, .35])[0]
    col = r.choice(SHEET) if kind == "sheet" else r.choice(PLANK)
    for run in runs:
        h = {"sheet": SHEET_H, "plank": PLANK_H, "wire": WIRE_H}[kind]
        for a, b in zip(run, run[1:]):
            za = min(ground(*a), ground(*b))
            if kind == "wire":
                for vh in (.45, .85, WIRE_H - .05):
                    m.tube("rail", [[a[0], a[1], za + vh], [b[0], b[1], za + vh]], .014, 4, WIRE)
            else:
                c2 = _darker(col, r.uniform(.78, 1.0))       # patchwork: panels fade differently
                _strip(m, "metal" if kind == "sheet" else "wood", a, b, za, h * r.uniform(.97, 1.02), .05 if kind == "sheet" else .04, c2)
        for i, p in enumerate(run):
            if i % POST_EVERY == 0 or i == len(run) - 1:
                m.box("concrete", (p[0], p[1], ground(*p) + h / 2), (.12, .12, h + .35), 0, POST)


def _darker(hexcol, f):
    n = int(hexcol[1:], 16)
    return "#%02x%02x%02x" % tuple(int(((n >> s) & 255) * f) for s in (16, 8, 0))


def _shed(m, c, ang, r):
    """Small plank shed with a lean-to sheet roof behind the house."""
    w, d, h = 2.6, 2.0, 2.1
    ca, sa = math.cos(ang), math.sin(ang)
    P = lambda u, v, z=0.0: (c[0] + u * ca - v * sa, c[1] + u * sa + v * ca, z)
    z = ground(c[0], c[1])
    ring = [P(-w / 2, -d / 2)[:2], P(w / 2, -d / 2)[:2], P(w / 2, d / 2)[:2], P(-w / 2, d / 2)[:2]]
    m.prism("wood", ring, z - .05, z + h - .25, top=False, color=r.choice(PLANK))
    m.quad("roof_metal", P(-w / 2 - .15, -d / 2 - .25, z + h - .3), P(w / 2 + .15, -d / 2 - .25, z + h - .3),
           P(w / 2 + .15, d / 2 + .1, z + h), P(-w / 2 - .15, d / 2 + .1, z + h), r.choice(SHEET))


def _clothes(m, a, b, r):
    """Two posts and a wire with a cloth between them."""
    za, zb = ground(*a), ground(*b)
    for p, z in ((a, za), (b, zb)):
        m.tube("concrete", [[p[0], p[1], z - .1], [p[0], p[1], z + 1.9]], .045, 6, "#b0aba0")
    m.tube("rail", [[a[0], a[1], za + 1.82], [b[0], b[1], zb + 1.82]], .008, 4, WIRE)
    if r.random() < .75:
        t = r.uniform(.25, .6); L = math.dist(a, b)
        if L < 1.5: return
        p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        z = ground(*p) + 1.8
        w = min(1.1, L * .3)
        dx = (b[0] - a[0]) / L * w / 2; dy = (b[1] - a[1]) / L * w / 2
        m.quad("fabric", (p[0] - dx, p[1] - dy, z), (p[0] + dx, p[1] + dy, z),
               (p[0] + dx, p[1] + dy, z - .85), (p[0] - dx, p[1] - dy, z - .85), r.choice(CLOTH))


def build(cell, m, lod):
    if cell != CELL: return
    x0, y0, x1, y1 = D.cells[CELL]["bounds"]
    inner = sbox(x0 + 2.5, y0 + 2.5, x1 - 2.5, y1 - 2.5)
    no_go = _no_go()
    plots = _plots()
    blocked = shapely.union_all([poly for b, poly, _, _ in plots]).buffer(.5)   # some houses overhang the cell edge
    shapely.prepare(blocked)
    fno = shapely.union_all([no_go, blocked])
    drives = []
    for b, poly, road, rln in plots:
        door, n, drive = _drive(b, poly, road, rln)
        drives.append(drive)
        if lod == 0 and drive is not None:
            paved = road["kind"] in ("residential", "unclassified", "service", "living_street")
            g = drive.buffer(DRIVE_W / 2, cap_style=2).intersection(inner).difference(blocked)
            if not g.is_empty:
                m.drape("gravel", g, .16 if paved else .06, 2.0, GRAVEL)
    # plot rings: house buffered, trimmed against neighbours and the cell box
    rings = []
    for i, (b, poly, road, rln) in enumerate(plots):
        r = rng(b.id, "plot")
        depth = 7.5 + r.random() * 2.5
        plot = poly.buffer(depth, join_style=2, quad_segs=2).intersection(inner)
        for j, (b2, poly2, _, _) in enumerate(plots):
            if i != j:
                plot = plot.difference(poly2.buffer(depth * .75, join_style=2, quad_segs=2))
        plot = plot.difference(blocked).difference(no_go)   # the yard stays on the house side of road and pavement
        rings.append(plot)
    for i, (b, poly, road, rln) in enumerate(plots):
        r = rng(b.id, "yard")
        plot = rings[i]
        if plot.is_empty: continue
        c = poly.centroid
        door, n, drive = _drive(b, poly, road, rln)
        if lod == 0:
            for g in shapely.get_parts(plot) if plot.geom_type.startswith("Multi") else [plot]:
                if g.geom_type != "Polygon" or g.area < 30: continue
                _fence(m, list(g.exterior.coords)[:-1], fno, drive, r)
        if lod: continue
        # behind the house: garden bed, shed, clothes line
        back = -n
        bc = np.array([c.x, c.y]) + back * 10.5
        ang = math.atan2(back[1], back[0])
        bw, bl = BED
        ca, sa = math.cos(ang), math.sin(ang)
        bed = Polygon([(bc[0] + u * ca - v * sa, bc[1] + u * sa + v * ca) for u, v in
                       ((-bl / 2, -bw / 2), (bl / 2, -bw / 2), (bl / 2, bw / 2), (-bl / 2, bw / 2))])
        bed = bed.intersection(inner).difference(poly.buffer(.6))
        if not bed.is_empty and bed.area > 20:
            m.drape("soil", bed, .05, 2.0, SOIL)
        side = np.array([-n[1], n[0]])
        sc = np.array([c.x, c.y]) + back * 6.0 + side * r.uniform(-3.5, 3.5)
        if not no_go.contains(Point(sc)) and blocked.distance(Point(sc)) > 2.2 and inner.contains(Point(sc)):
            _shed(m, sc, ang + math.pi / 2, r)
        la = np.array([c.x, c.y]) + back * 4.5 + side * 2.8
        lb = np.array([c.x, c.y]) + back * 4.5 - side * 2.8
        if r.random() < .55 and all(inner.contains(Point(p)) and not no_go.contains(Point(p)) and blocked.distance(Point(p)) > .7 for p in (la, lb)):
            _clothes(m, la, lb, r)


def place(cell):
    if cell != CELL: return
    x0, y0, x1, y1 = D.cells[CELL]["bounds"]
    inner = sbox(x0 + 8, y0 + 8, x1 - 8, y1 - 8)
    no_go = _no_go()
    plots = _plots()
    allp = [p for _, p, _, _ in plots]
    for b, poly, road, rln in plots:
        r = rng(b.id, "props")
        c = poly.centroid
        door, n, drive = _drive(b, poly, road, rln)
        free = lambda p, gap=2.5: inner.contains(p) and not no_go.contains(p) \
            and all(bp.distance(p) > gap for bp in allp) \
            and (drive is None or drive.distance(p) > DRIVE_W / 2 + 1.2)
        # fruit trees and shrubs in the yard, none right at the front door
        for _ in range(r.randint(1, 3)):
            for _ in range(10):
                p = Point(c.x + r.uniform(-15, 15), c.y + r.uniform(-15, 15))
                if free(p) and (door is None or math.hypot(p.x - door.x, p.y - door.y) > 3.5): break
            else: continue
            yield "trees/fruit", p.x, p.y, ground(p.x, p.y), r.uniform(0, 360), r.uniform(.85, 1.15)
        for _ in range(r.randint(1, 3)):
            p = Point(c.x + r.uniform(-13, 13), c.y + r.uniform(-13, 13))
            if free(p, 2.0):
                yield "trees/shrub", p.x, p.y, ground(p.x, p.y), r.uniform(0, 360), r.uniform(.8, 1.3)
        # one car parked by the gate, on the yard side
        if drive is not None and r.random() < .8:
            p0 = np.array(drive.coords[0]); p1 = np.array(drive.coords[-1])
            off = np.array([-(p1 - p0)[1], (p1 - p0)[0]]) / np.hypot(*(p1 - p0))
            p = Point(p0 + (p1 - p0) * .25 + off * r.choice([-1, 1]) * r.uniform(2.9, 4.3))
            if free(p, 1.6):
                deg = math.degrees(math.atan2(-n[1], -n[0]))   # nose toward the house
                ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
                z = max(ground(p.x + u * 1.7 * ca - v * .9 * sa, p.y + u * 1.7 * sa + v * .9 * ca)
                        for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))) - .08   # stand on the high corner, never sink
                yield r.choice(["vehicles/hatch", "vehicles/logan", "vehicles/saloon", "vehicles/vaz", "vehicles/compact"]), \
                    p.x, p.y, z, deg, 1.0