"""Village street detail for the Boyana West cells (written for c-7_-9; the same
data-driven code is copied verbatim into c-8_-10.py and c-7_-10.py, the cell arrives
as the build() argument).

Worn front paths from every house to the pavement, gravel and old-asphalt driveways to
the garages, low concrete-post fences with two wires between and a gate gap where the
path crosses, clotheslines, firewood stacks, letter boxes beside the path, benches under
the trees and a few cars in the yards. Lod 1 keeps only the flat paths and driveways.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox

from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- sizes, metres ---------------------------------------------------------------
PATH_W, DRIVE_W = 1.0, 2.8            # worn footpath, driveway to a garage
PATH_DZ, DRIVE_DZ, PAVE_DZ = .09, .07, .135   # above yard grass (.06); above pavement (.13) where they cross
FENCE_H, POST_W, POST_STEP = 1.05, .13, 2.6   # concrete posts of the low front fence
WIRE_R, GATE_W = .013, 1.7            # two wires, gate gap where the path crosses
CLOTH_H = 1.75                        # clothesline poles
BOX_H = .95                           # letter box on its post
PATH_MATS = ("paving_slab", "gravel", "soil", "paving")
DRIVE_MATS = ("gravel", "gravel", "asphalt_old")
CAR_NAMES = ("hatch", "logan", "saloon", "wagon", "compact", "punto", "vaz",
             "suzuki", "tucson", "merc", "minivan", "ducato")


def _unit(v):
    v = np.asarray(v, float)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-9 else v


def _closed(ring):
    return list(ring) + [ring[0]]


def _angle(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def _site(cell):
    """Everything the details of one cell need to know, computed once."""
    bx = SBox(*cell_box(cell).bounds)
    keep = bx.buffer(1.9)                                  # geometry may reach 2 m past the cell
    sf = surfaces(cell)
    pave = shapely.union_all([sf[c] for c in ("pavement", "path_paved")
                              if sf.get(c) is not None and not sf[c].is_empty] or [Polygon()])
    shapely.prepare(pave)
    near = bx.buffer(30)
    blds = [b for b in D.buildings if b.poly().intersects(near)]
    hs = shapely.union_all([b.poly().buffer(-.3) for b in blds])        # the checker's "inside a building"
    shapely.prepare(hs)
    walls = shapely.union_all([b.poly().buffer(.35) for b in blds])     # no detail may stand on a house
    shapely.prepare(walls)
    byname = {}
    for r in D.roads:
        nm = (r.get("tags") or {}).get("name")
        if nm:
            byname.setdefault(nm, []).append(r)
    return bx, keep, pave, hs, walls, blds, byname


def _zfn(pave, dz):
    """z(x, y) callable for m.ribbon: ground + dz, or PAVE_DZ where the pavement is."""
    def f(x, y):
        x = np.asarray(x, float); y = np.asarray(y, float)
        on = shapely.contains(pave, shapely.points(x, y))
        return ground(x, y) + np.where(on, PAVE_DZ, dz)
    return f


def _free(x, y, hs, walls, pave):
    """A point for posts, poles, boxes and cars: out of lanes, out of buildings, off the pavement."""
    p = Point(float(x), float(y))
    return (not R.in_lane(float(x), float(y), .3)) and not hs.contains(p) \
        and not walls.contains(p) and not pave.contains(p)


def _densify(ln, step):
    n = max(2, int(ln.length / step) + 1)
    return [tuple(ln.interpolate(i / (n - 1), normalized=True).coords[0]) for i in range(n)]


def _front(b, byname):
    """The edge that really faces its street: (road line, width, mid, n, u, c, p0, p1) or None.
    u points from the house towards the road; the kerb point is c - u*(width/2 + .25)."""
    ring = _closed(b["ring"]); ctr = np.asarray(b["centre"], float)
    best = None
    for e in b["edges"]:
        if not e.get("road") or e["party"] >= .5:
            continue
        p0, p1 = ring[e["i"]], ring[e["i"] + 1]
        seg = LineString([p0, p1]); mid = np.array(seg.interpolate(.5, normalized=True).coords[0])
        n = np.asarray(e["normal"], float)
        if float(np.dot(mid - ctr, n)) < 0:
            n = -n
        cands = byname.get(e["road"], [])
        if not cands:                                    # "service" etc.: unnamed roads nearby
            cands = [r for r in R.drivable() if R.line(r).distance(seg) < 25]
        for r in cands:
            L = R.line(r)
            d = seg.distance(L)
            if d > 45:
                continue
            if best is None or d < best[0]:
                best = (d, L, float(r["width"]), mid, n, p0, p1)
    if best is None:
        return None
    d, L, w, mid, n, p0, p1 = best
    c = np.array(L.interpolate(L.project(Point(mid))).coords[0])
    u = _unit(c - mid)                                   # from the house towards the road
    if float(np.dot(u, n)) < .15:
        return None                                     # the road lies to the side, not in front
    return L, w, mid, n, u, c, p0, p1


def _path(m, b, mid, n, end, keep, pave, walls, width, mats, zf, step):
    """A worn path from the house to the kerb; returns the drawn line or None."""
    r = rng(b.id, "path")
    start = mid + n * .85
    ln = LineString([tuple(start), tuple(end)]).intersection(keep)
    parts = [q for q in getattr(ln, "geoms", [ln]) if q.geom_type == "LineString" and q.length >= 1.0]
    if not parts:
        return None
    q = max(parts, key=lambda q: q.length)
    a, c = np.array(q.coords[0]), np.array(q.coords[-1])
    t = _unit(c - a); s = np.array([-t[1], t[0]])
    bend = np.array(q.interpolate(.55, normalized=True).coords[0]) + s * r.uniform(-.5, .5)
    pts = _densify(LineString([tuple(a), tuple(bend), tuple(c)]), step)
    m.ribbon(r.choice(mats), pts, width, zf)
    return LineString(pts)


POST_TINT = "#a49b8c"                     # sun-grey concrete, never the white of fresh cement


def _posts(m, a, b, r):
    """Concrete posts with two slightly sagging wires between, from a to b (Points)."""
    a = np.array(a.coords[0], float); b = np.array(b.coords[0], float)
    L = float(np.linalg.norm(b - a))
    if L < .5:
        return
    rot = _angle(a, b)
    n = max(2, int(round(L / POST_STEP)) + 1)
    tops = []
    for i in range(n):
        p = a + (b - a) * (i / (n - 1))
        gz = float(ground(p[0], p[1]))
        h = FENCE_H * r.uniform(.95, 1.05)                    # posts are never all the same height
        m.box("concrete", (p[0], p[1], gz + h / 2 - .04), (POST_W, POST_W, h), rot, POST_TINT)
        tops.append((p[0], p[1], gz + .55 * h / FENCE_H, gz + .95 * h / FENCE_H))
    for i in range(len(tops) - 1):
        x0, y0, z0, z1 = tops[i]; x1, y1, z2, z3 = tops[i + 1]
        xm, ym = (x0 + x1) / 2, (y0 + y1) / 2                 # the wires sag a little between posts
        m.tube("metal_dark", [(x0, y0, z0), (xm, ym, (z0 + z2) / 2 - .03), (x1, y1, z2)], WIRE_R, 4)
        m.tube("metal_dark", [(x0, y0, z1), (xm, ym, (z1 + z3) / 2 - .03), (x1, y1, z3)], WIRE_R, 4)


def _fence(m, b, p0, p1, n, deep, walls, keep, pave, pathln, r):
    """Low post-and-wire fence parallel to the front edge, gate gap where the path crosses."""
    off = min(deep - 1.8, 3.2)
    if off < 1.4:
        return
    n = np.asarray(n, float)
    ln = LineString([tuple(np.asarray(p0) + n * off), tuple(np.asarray(p1) + n * off)])
    ln = ln.intersection(keep).difference(walls)         # never through a neighbour or out of the cell
    parts = [q for q in getattr(ln, "geoms", [ln]) if q.geom_type == "LineString" and q.length >= 1.5]
    for q in parts:                                       # never a fence standing on the pavement
        xs, ys = zip(*[q.interpolate(s, normalized=True).coords[0] for s in np.linspace(0, 1, 7)])
        if any(pave.contains(Point(x, y)) for x, y in zip(xs, ys)):
            return
    segs = []
    for q in parts:
        segs += [LineString(c) for c in R.clear(q.coords, .4) if LineString(c).length >= 1.2]
    for q in segs:                                        # split around the gate
        cuts = []
        if pathln is not None:
            hit = q.intersection(pathln)
            cuts = sorted(q.project(Point(g.coords[0])) for g in getattr(hit, "geoms", [hit])
                          if g.geom_type == "Point" and .2 < q.project(Point(g.coords[0])) < q.length - .2)
        iv, prev = [], 0.0
        for s in cuts:
            if s - GATE_W / 2 - prev > .8:
                iv.append((prev, s - GATE_W / 2))
            prev = s + GATE_W / 2
        if q.length - prev > .8:
            iv.append((prev, q.length))
        for s0, s1 in iv:
            _posts(m, q.interpolate(s0), q.interpolate(s1), r)


def _clutter(m, b, mid, n, walls, keep, pave, hs, r):
    """Letter box beside the path, firewood against a side wall, a clothesline in the yard."""
    ring = _closed(b["ring"]); ctr = np.asarray(b["centre"], float)
    def _in(p):
        return keep.contains(Point(float(p[0]), float(p[1])))
    if r.random() < .45:                                  # letter box
        t = np.array([-n[1], n[0]])
        p = mid + n * 1.15 + t * r.choice((1.0, -1.0)) * .95
        if _in(p) and _free(p[0], p[1], hs, walls, pave):
            gz = float(ground(p[0], p[1]))
            m.tube("metal_dark", [(p[0], p[1], gz), (p[0], p[1], gz + BOX_H)], .022, 5)
            m.box("plaster", (p[0], p[1], gz + BOX_H + .12), (.3, .2, .22), _angle((0, 0), t), "#dcd6c8")
    sides = []
    for e in b["edges"]:
        if e["party"] >= .5:
            continue
        p0, p1 = ring[e["i"]], ring[e["i"] + 1]
        n_e = np.asarray(e["normal"], float)
        mid_e = (np.asarray(p0) + np.asarray(p1)) / 2
        if float(np.dot(mid_e - ctr, n_e)) < 0:
            n_e = -n_e
        if float(np.dot(n_e, n)) > .7:
            continue                                      # not the front wall
        sides.append((mid_e, n_e, _unit(np.asarray(p1) - np.asarray(p0))))
    r.shuffle(sides)
    if r.random() < .55 and sides:                        # firewood against a side wall
        mid_e, n_e, t_e = sides[0]
        p = mid_e + n_e * .8 + t_e * r.uniform(-.3, .3) * 4
        if _in(p) and _free(p[0], p[1], hs, walls, pave):
            gz = float(ground(p[0], p[1])); rot = _angle((0, 0), t_e)
            m.box("wood", (p[0], p[1], gz + .25), (.9, .65, .5), rot, "#7d5f43")
            if r.random() < .6:
                q = p + t_e * 1.05
                if _in(q) and _free(q[0], q[1], hs, walls, pave):
                    m.box("wood", (q[0], q[1], float(ground(q[0], q[1])) + .18), (.5, .5, .36), rot, "#8a6a48")
    if r.random() < .4 and sides:                         # clothesline in the yard
        for mid_e, n_e, t_e in sides:
            p = mid_e + n_e * r.uniform(2.2, 3.4)
            if not (_in(p) and _free(p[0], p[1], hs, walls, pave)):
                continue
            q1, q2 = p - t_e * 1.6, p + t_e * 1.6
            if not (_in(q1) and _in(q2) and _free(q1[0], q1[1], hs, walls, pave) and _free(q2[0], q2[1], hs, walls, pave)):
                continue
            g1, g2 = float(ground(q1[0], q1[1])), float(ground(q2[0], q2[1]))
            for q, gz in ((q1, g1), (q2, g2)):
                m.tube("metal", [(q[0], q[1], gz - .02), (q[0], q[1], gz + CLOTH_H)], .03, 5)
            zm = min(g1, g2) + CLOTH_H - .1
            m.tube("metal_dark", [(q1[0], q1[1], g1 + CLOTH_H), (p[0], p[1], zm), (q2[0], q2[1], g2 + CLOTH_H)], .006, 4)
            break


def _drive(m, g, blds, walls, keep, zf, step, lod):
    """Driveway from the nearest house to a garage; returns (x, y, angle) for a car or None."""
    gc = np.asarray(g["centre"], float)
    cands = [b for b in blds if b is not g and b.poly().area >= 45 and b.kind != "garage"
             and float(np.linalg.norm(np.asarray(b["centre"], float) - gc)) < 45]
    if not cands:
        return None
    h = min(cands, key=lambda b: float(np.linalg.norm(np.asarray(b["centre"], float) - gc)))
    ln = LineString([tuple(gc), tuple(np.asarray(h["centre"], float))])
    if ln.intersection(walls).length > 3:
        return None                                       # something stands between house and garage
    ext = LineString(_closed(h["ring"]))
    a = np.array(ext.interpolate(ext.project(Point(gc))).coords[0])
    a2 = a + _unit(gc - a) * .7
    gext = LineString(_closed(g["ring"]))
    t = np.array(gext.interpolate(gext.project(Point(a2))).coords[0])
    ln = LineString([tuple(a2), tuple(t)]).intersection(keep).difference(walls)
    parts = [q for q in getattr(ln, "geoms", [ln]) if q.geom_type == "LineString" and q.length >= 1.5]
    if not parts:
        return None
    q = max(parts, key=lambda q: q.length)
    r = rng(g.id, "drive")
    m.ribbon(r.choice(DRIVE_MATS), _densify(q, step), DRIVE_W, zf)
    p = np.array(q.interpolate(r.uniform(.4, .6), normalized=True).coords[0])
    return p[0], p[1], _angle(q.coords[0], q.coords[-1])


def build(cell, m, lod):
    bx, keep, pave, hs, walls, blds, byname = _site(cell)
    zf_path, zf_drive = _zfn(pave, PATH_DZ), _zfn(pave, DRIVE_DZ)
    step = 1.2 if lod == 0 else 2.5

    for b in D.in_cell("buildings", cell):
        r = rng(b.id, "yard")
        if b.poly().area < 35:
            continue
        f = _front(b, byname)
        if f is None:
            continue
        L, w, mid, n, u, c, p0, p1 = f
        end = c - u * (w / 2 + .25)                      # kerb side, just off the carriageway
        deep = float(np.linalg.norm(mid - end))
        if deep < 1.5:
            continue
        pathln = _path(m, b, mid, n, end, keep, pave, walls, PATH_W, PATH_MATS, zf_path, step)
        if lod > 0:
            continue
        if pathln is not None and deep >= 4.5 and r.random() < .7:
            _fence(m, b, p0, p1, n, deep, walls, keep, pave, pathln, r)
        _clutter(m, b, mid, n, walls, keep, pave, hs, r)

    for g in D.in_cell("buildings", cell):                # driveways to the garages and sheds
        if g.kind != "garage" and not (g.poly().area < 45 and g.height < 3.2):
            continue
        _drive(m, g, blds, walls, keep, zf_drive, step, lod)


def _driveway_spot(g, blds, walls, r):
    gc = np.asarray(g["centre"], float)
    cands = [b for b in blds if b is not g and b.poly().area >= 45 and b.kind != "garage"
             and float(np.linalg.norm(np.asarray(b["centre"], float) - gc)) < 45]
    if not cands:
        return None
    h = min(cands, key=lambda b: float(np.linalg.norm(np.asarray(b["centre"], float) - gc)))
    ln = LineString([tuple(gc), tuple(np.asarray(h["centre"], float))])
    if ln.intersection(walls).length > 3:
        return None
    ext = LineString(_closed(h["ring"]))
    a = np.array(ext.interpolate(ext.project(Point(gc))).coords[0])
    a2 = a + _unit(gc - a) * .7
    gext = LineString(_closed(g["ring"]))
    t = np.array(gext.interpolate(gext.project(Point(a2))).coords[0])
    p = a2 + (t - a2) * r.uniform(.4, .6)
    return p[0], p[1], _angle(a2, t)


def place(cell):
    bx, keep, pave, hs, walls, blds, byname = _site(cell)
    r = rng(cell, "props")
    out = []

    trees = [p for p in D.points.get("tree", []) if bx.contains(Point(p["x"], p["y"]))]
    for p in trees:                                       # benches under the trees
        if len(out) >= 6 or r.random() > .05:
            continue
        x, y = float(p["x"]), float(p["y"])
        cands = [b for b in blds if float(np.linalg.norm(np.asarray(b["centre"], float) - (x, y))) < 22]
        if not cands:
            continue
        h = min(cands, key=lambda b: float(np.linalg.norm(np.asarray(b["centre"], float) - (x, y))))
        d = _unit(np.asarray(h["centre"], float) - (x, y))
        px, py = x + d[0] * 1.2, y + d[1] * 1.2
        if not _free(px, py, hs, walls, pave):
            continue
        z = float(ground(px, py)) + (.13 if pave.contains(Point(px, py)) else .06)
        out.append(("furniture/bench", px, py, z, _angle((px, py), (x, y)) + r.uniform(-8, 8), r.uniform(.92, 1.05)))

    for p in D.points.get("drinking_water", []):          # a table and a bench by the water pump
        x, y = float(p["x"]), float(p["y"])
        if not bx.contains(Point(x, y)):
            continue
        for k in range(3):
            a = r.uniform(0, 2 * math.pi); dist = r.uniform(2.2, 3.6)
            px, py = x + math.cos(a) * dist, y + math.sin(a) * dist
            if not _free(px, py, hs, walls, pave):
                continue
            z = float(ground(px, py)) + (.13 if pave.contains(Point(px, py)) else .06)
            out.append(("furniture/picnic_table" if k == 0 else "furniture/bench",
                        px, py, z, r.uniform(0, 360), 1.0))
            break

    for g in D.in_cell("buildings", cell):                # cars on the driveways
        if g.kind != "garage" and not (g.poly().area < 45 and g.height < 3.2):
            continue
        if r.random() < .35:
            continue
        spot = _driveway_spot(g, blds, walls, r)
        if spot is None or not _free(spot[0], spot[1], hs, walls, pave):
            continue
        x, y, ang = spot
        z = float(ground(x, y)) + (.135 if pave.contains(Point(x, y)) else .07)
        out.append(("vehicles/" + r.choice(CAR_NAMES), x, y, z, ang + r.uniform(-5, 5), 1.0))

    for b in D.in_cell("buildings", cell):                # cars in some front yards
        if b.poly().area < 45 or r.random() > .3:
            continue
        f = _front(b, byname)
        if f is None:
            continue
        L, w, mid, n, u, c, p0, p1 = f
        deep = float(np.linalg.norm(mid - (c - u * (w / 2 + .25))))
        if not 3.0 <= deep <= 9:
            continue
        t = np.array([-n[1], n[0]])
        p = mid + n * (deep * .5) + t * r.uniform(-2.5, 2.5)
        if not _free(p[0], p[1], hs, walls, pave):
            continue
        z = float(ground(p[0], p[1])) + (.135 if pave.contains(Point(p[0], p[1])) else .06)
        out.append(("vehicles/" + r.choice(CAR_NAMES), p[0], p[1], z, _angle(mid, c) + r.uniform(-10, 10), 1.0))

    yield from out