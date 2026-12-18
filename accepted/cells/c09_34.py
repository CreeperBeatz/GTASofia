"""c09_34 - the east half of the village edge: villas and small houses along ul. "Цветан Витов",
two roadside kiosks at the bend, and south of the road a belt of warehouses, sheds and garages
with the Sofia-Bangya railway cutting diagonally through it.

What the generic modules leave empty, this fills (all heights from ground(x, y), everything
inside the cell box, nothing in a traffic lane or inside a building, nothing on the rails):
  - worn gravel paths from the pavement to each house gate (only where the walk is clear),
  - clothes lines in the backyards, one low wire fence between the back yards,
  - gravel aprons by the sheds and halls, cars parked on their quiet sides, a couple of
    cars along the industrial service roads, waste containers by the big hall,
  - paved frontages with a bin (and a bench between) at the two kiosks.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import build as KB

BOX = None                     # cell_box, set in build()
SF = {}                        # surfaces
BLS = {}                       # building polygons
ROADC = []                     # road (LineString, record) candidates
RAILS = None                   # union of the rail corridors, never build on them
ROADSURF = None                # carriageway + tram bed: no gravel aprons on the asphalt
TREES = []                     # tree trunks near the cell: keep wires and fences clear
DRIVE = ("residential", "service", "unclassified", "tertiary")


def _prep(cell):
    global BOX, SF, BLS, ROADC, RAILS, ROADSURF, TREES
    BOX = cell_box(cell).buffer(-1.0)
    SF = surfaces(cell)
    ROADSURF = shapely.union_all([SF[k] for k in ("carriageway", "tram_bed") if SF.get(k) is not None]
                                 or [shapely.Point(1e7, 1e7)])
    BLS = {b["id"]: Polygon(b["ring"]) for b in D.in_cell("buildings", cell)}
    bx = cell_box(cell).buffer(40)
    ROADC = []
    rails = []
    for r in D.roads:
        if len(r.get("pts") or []) < 2: continue
        ln = LineString([p[:2] for p in r["pts"]])
        if not ln.intersects(bx): continue
        if r["kind"].startswith("rail"): rails.append(ln.buffer(3.5))
        elif r["kind"] in DRIVE: ROADC.append((ln, r))
    RAILS = shapely.union_all(rails) if rails else Point(1e7, 1e7)
    TREES = [(p["x"], p["y"]) for p in D.points.get("tree") or []
             if bx.bounds[0] < p["x"] < bx.bounds[2] and bx.bounds[1] < p["y"] < bx.bounds[3]]


def _tree_near(x, y, margin):
    return any((x - tx) ** 2 + (y - ty) ** 2 < margin * margin for tx, ty in TREES)


def _blocked(x, y, margin=.0):
    """True where nothing may stand: inside a building, on the carriageway or the rails."""
    p = Point(x, y)
    if RAILS.buffer(margin).covers(p): return True
    for g in BLS.values():
        if g.buffer(margin).covers(p): return True
    for k in ("carriageway", "tram_bed", "water", "cut"):
        g = SF.get(k)
        if g is not None and g.buffer(margin).covers(p): return True
    return False


def _near_road(x, y):
    """(nearest point on the road centre line, direction from (x,y) to it, road record)."""
    best, bd = None, 1e18
    for ln, r in ROADC:
        q = ln.interpolate(ln.project(Point(x, y)))
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd: bd, best = d, (q, r)
    if best is None: return None
    q, r = best
    dx, dy = q.x - x, q.y - y
    n = math.hypot(dx, dy) or 1.0
    return q, (dx / n, dy / n), r


def worn_path(m, a, b, r, wd=.42):
    """A trodden gravel path a -> b, slightly bent, draping on the terrain."""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1.0
    off = r.uniform(-.18, .18) * n
    mid = (mx - dy / n * off, my + dx / n * off)
    g = LineString([a, mid, b]).buffer(wd, cap_style=2).difference(ROADSURF)
    m.drape("gravel", g.intersection(BOX), .03, 2.0, "#c2beb4")


def clothes_line(m, x, y, ang, length, r):
    """Two wooden posts and a sagging wire with a few clothes on it; skipped if the span hits anything."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for s in (0.0, 1.0):                                                 # both posts must stand clear
        px, py = x + ca * s * length, y + sa * s * length
        if not BOX.contains(Point(px, py)) or _blocked(px, py, 1.2) or _tree_near(px, py, 2.0): return
    z = float(ground(x, y))
    for s in (0.0, length):
        px, py = x + ca * s, y + sa * s
        m.tube("wood", [(px, py, z - .1), (px, py, z + 2.05)], .045, 5, "#8a7a68")
    sag = r.uniform(.10, .22)
    ts = np.linspace(0, 1, 6)
    pts = [(x + ca * s * length, y + sa * s * length, z + 2.0 - sag * math.sin(math.pi * s)) for s in ts]
    m.tube("metal_dark", pts, .012, 3)
    for _ in range(r.randint(2, 4)):                                       # clothes, hanging straight
        s = r.uniform(.12, .82); px, py = x + ca * s * length, y + sa * s * length
        if _blocked(px, py, .3) or _tree_near(px, py, 1.3): continue
        pz = z + 2.0 - sag * math.sin(math.pi * s)
        w = r.uniform(.42, .68); h = r.uniform(.55, .95)
        col = r.choice(["#e8e4da", "#d3dade", "#d9c8b0", "#b9c2b0", "#c9836f", "#8f9aa8"])
        ax, ay = -sa * w / 2, ca * w / 2
        m.quad("fabric", (px - ax, py - ay, pz - .03), (px + ax, py + ay, pz - .03),
               (px + ax * .9, py + ay * .9, pz - h), (px - ax * .9, py - ay * .9, pz - h), col)


def wire_fence(m, pts, r):
    """Low farm fence: square posts every 2.5 m, three wires between."""
    ln = LineString(pts)
    n = max(2, int(ln.length / 2.5))
    P = [ln.interpolate(t / n) for t in range(n + 1)]
    if any(_blocked(p.x, p.y, .4) or _tree_near(p.x, p.y, 1.4) for p in P): return
    zs = [float(ground(p.x, p.y)) for p in P]
    for p, z in zip(P, zs):
        m.box("concrete", (p.x, p.y, z + .55), (.09, .09, 1.25), 0, "#a8a49a")
    for h in (.45, .8, 1.1):
        m.tube("metal_dark", [(p.x, p.y, z + h) for p, z in zip(P, zs)], .012, 3)


CARS = []                                                              # filled by build(), used by place()


def build(cell, m, lod):
    if lod > 0: return                                                   # far away the empty yards read fine
    CARS.clear()
    _prep(cell)
    r = rng(cell, "details")
    houses = [b for b in D.in_cell("buildings", cell)
              if b["kind"] in ("house", "yes") and (b.get("levels") or 1) <= 2
              and 50 <= b["area"] < 220 and KB.arch_of(b) != "utility"]
    for b in houses:
        rr = rng(b["id"], "yard")
        poly = BLS[b["id"]]
        c = poly.centroid
        nr = _near_road(c.x, c.y)
        if nr is None: continue
        q, d, rec = nr
        dist = math.hypot(q.x - c.x, q.y - c.y)
        if not 6 < dist < 45: continue
        # ---- worn path from the pavement to the gate
        if rr.random() < .8:
            walk = LineString([(c.x, c.y), (q.x, q.y)])
            inter = walk.intersection(poly.boundary)
            s = None
            if inter.is_empty:
                s = None
            elif inter.geom_type == "Point":
                s = (inter.x, inter.y)
            elif hasattr(inter, "geoms"):
                ps = [g for g in inter.geoms if g.geom_type == "Point"]
                if ps:
                    ps.sort(key=lambda p: math.hypot(p.x - c.x, p.y - c.y))
                    s = (ps[-1].x, ps[-1].y)
            if s:
                e = (q.x - d[0] * 2.0, q.y - d[1] * 2.0)
                seg = LineString([s, e])
                clear = all(not g.intersects(seg.buffer(.5)) for k, g in BLS.items() if k != b["id"])
                onrail = clear and not RAILS.intersects(seg) and all(
                    not g.intersects(seg) for k, g in SF.items() if k in ("carriageway", "tram_bed", "water") and g is not None)
                if onrail:
                    worn_path(m, s, e, rr)
        # ---- clothes line in the back yard
        if rr.random() < .45:
            ext = max(abs(poly.bounds[2] - poly.bounds[0]), abs(poly.bounds[3] - poly.bounds[1])) / 2
            bx, by = c.x - d[0] * (ext + 5.5), c.y - d[1] * (ext + 5.5)
            if BOX.contains(Point(bx, by)) and not _blocked(bx, by, 1.0):
                clothes_line(m, bx, by, rr.uniform(0, 180), rr.uniform(6, 10), rr)
    # ---- the two kiosks by the bend: small paved frontages
    for bid in ("w427396431", "w427396389"):
        k = D.by_id.get(bid)
        if not k: continue
        poly = Polygon(k["ring"])
        nr = _near_road(*poly.centroid.coords[0])
        if not nr: continue
        q, d, rec = nr
        e = (q.x - d[0] * 2.2, q.y - d[1] * 2.2)
        g = LineString([poly.centroid.coords[0], e]).buffer(1.6)
        m.drape("paving_slab", g.intersection(BOX), .15, 2.0, "#c8c4bc")
    # ---- sheds, halls and garages: gravel aprons toward the road, cars on the quiet side
    inds = [b for b in D.in_cell("buildings", cell) if KB.arch_of(b) == "utility"]
    for b in inds:
        rr = rng(b["id"], "apron")
        poly = BLS[b["id"]]
        nr = _near_road(*poly.centroid.coords[0])
        if not nr: continue
        q, d, rec = nr
        E = [e for e in (b.get("edges") or []) if e["len"] > 5 and (e.get("road_dist") or 99) < 80]
        if not E: continue
        e = min(E, key=lambda e: e.get("road_dist", 99))
        ring = b["ring"]; i = e["i"]
        p, qq = np.array(ring[i], float), np.array(ring[(i + 1) % len(ring)], float)
        dd = (qq - p) / (np.linalg.norm(qq - p) or 1)
        nor = np.array([dd[1], -dd[0]])
        pad = Polygon([tuple(p), tuple(qq), tuple(qq + nor * 7), tuple(p + nor * 7)])
        m.drape("gravel", pad.difference(ROADSURF).intersection(BOX), .03, 4.0, "#c6c2b8")
        # cars nose-in along a long edge that is away from the road (the trucks work the road side)
        E2 = [e for e in (b.get("edges") or []) if e["len"] > 12 and (e.get("road_dist") or 0) >= 8]
        if not E2 or rr.random() >= .85: continue
        e2 = max(E2, key=lambda e: e.get("road_dist", 99))
        j = e2["i"]
        p2, q2 = np.array(ring[j], float), np.array(ring[(j + 1) % len(ring)], float)
        dd2 = (q2 - p2) / (np.linalg.norm(q2 - p2) or 1)
        nor2 = np.array([dd2[1], -dd2[0]])
        L2 = float(np.linalg.norm(q2 - p2))
        a = math.degrees(math.atan2(dd2[1], dd2[0]))
        for k in range(int(L2 // 6)):
            u = (k + .5) * 6 / L2
            cx, cy = p2 + dd2 * (u * L2) + nor2 * 3.4
            if not BOX.contains(Point(cx, cy)) or _blocked(cx, cy, 1.2): continue
            if rr.random() < .5:
                CARS.append((float(cx), float(cy), a + (180 if rr.random() < .4 else 0),
                             rr.choice(["punto", "logan", "hatch", "wagon", "compact"])))
    # ---- a few cars on the shoulders of the industrial service roads (south of the village)
    for ln, rec in ROADC:
        if rec["kind"] != "service": continue
        ys = [p[1] for p in rec["pts"]]
        if not all(y < 5312 for y in ys): continue
        rr = rng(rec.get("cell", "c09"), rec["kind"] + str(round(ys[0])))
        L = ln.length
        for i in range(max(1, int(L // 14))):
            t = (i + .5) / max(1, int(L // 14))
            q = ln.interpolate(min(.98, t))
            q2 = ln.interpolate(min(.99, t + .02))
            dx, dy = q2.x - q.x, q2.y - q.y
            n = math.hypot(dx, dy) or 1.0
            dx, dy = dx / n, dy / n
            a = math.degrees(math.atan2(dy, dx))
            for side in (1, -1):
                if rr.random() >= .4: continue
                cx, cy = q.x - dy * side * 3.7, q.y + dx * side * 3.7
                if not BOX.contains(Point(cx, cy)) or _blocked(cx, cy, 1.0): continue
                CARS.append((cx, cy, a + (180 if rr.random() < .35 else 0),
                             rr.choice(["punto", "logan", "hatch", "wagon", "compact", "ducato"])))
    # ---- one low wire fence between two back yards (the village edge)
    fx, fy = 132.0, 5350.0
    if not _blocked(fx, fy, .5):
        wire_fence(m, [(fx, fy), (fx + 3.2, fy + 5.6), (fx + 6.5, fy + 11.3)], r)


def place(cell):
    _prep(cell)
    for x, y, a, name in CARS:
        yield "vehicles/" + name, x, y, float(ground(x, y)) + .02, a, 1.0
    # bins at the two kiosks, one bench between them on the shared frontage
    yield "furniture/bin_steel", 159.7, 5368.1, float(ground(159.7, 5368.1)) + .13, 215.0, 1.0
    yield "furniture/bin_steel", 154.6, 5371.5, float(ground(154.6, 5371.5)) + .13, 35.0, 1.0
    yield "furniture/bench", 156.4, 5371.4, float(ground(156.4, 5371.4)) + .13, 56.0, 1.0
    # waste containers by the south wall of the big hall
    for (x, y, a) in ((131.0, 5281.0, 0.0), (132.4, 5281.2, 0.0)):
        if not _blocked(x, y, .5):
            yield "furniture/container", x, y, float(ground(x, y)) + .02, a, 1.0