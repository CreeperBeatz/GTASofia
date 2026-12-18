"""c-1_17: the village edge on Tumba - small houses with gardens, garages, two shop clusters.

What the generic modules leave empty here:
- worn gravel paths and driveways from every gate/door to the road it faces (yards are bare dirt otherwise),
- dry-grass and soil mottling on the 13 000 m2 of yard, so it is not one flat brown,
- a few fenced vegetable plots with clothes poles beside the street houses,
- gravel aprons in front of the garage doors,
- a footpath loop across the grass plot by the old tower (west side),
- extra fruit trees in the gardens, shrubs at the walls, street trees on Tumba (the map has 29 trees only).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_W = 2.0             # worn gravel path to a gate, m
PATH_DZ = 0.085          # above the yard (.06), under the pavement (.13)
DRIVE_W = 3.0            # apron in front of a garage door
GARDEN = (5.5, 4.2)      # fenced vegetable plot, m
FENCE_H = 1.0
CLOTH_H = 2.2
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "flowerbed": .06,
       "playground": .06, "pitch": .06, "parking": .0}

_C = {}


def _ctx(cell):
    if cell in _C: return _C[cell]
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    near = sbox(x0 - 30, y0 - 30, x1 + 30, y1 + 30)
    lanes = unary_union([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                        for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)])
    houses = unary_union([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])
    shapely.prepare(lanes); shapely.prepare(houses)
    try: sf = surfaces(cell)
    except Exception: sf = {}
    _C[cell] = (lanes, houses, sf, sbox(x0 + 1, y0 + 1, x1 - 1, y1 - 1))
    return _C[cell]


def _surf(sf, p):
    q = Point(p)
    for k, g in sf.items():
        if g.contains(q): return k
    return "?"


def _free(p, lanes, houses, gap=0.0):
    q = Point(p)
    if lanes.contains(q) or houses.contains(q): return False
    return gap <= 0 or not lanes.buffer(gap).contains(q)


def _path(m, pts, width, mat, dz, step, lanes, houses, clip=None, tint=None):
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=2).difference(lanes).difference(houses)
    if clip is not None: g = g.intersection(clip)
    if g.is_empty or g.area < .8: return
    m.drape(mat, g, dz, step, tint)


def _post(m, x, y, z0, h, s=.08, mat="wood"):
    r = s / 2
    m.prism(mat, [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)], z0, z0 + h)


def _fence(m, ring, lanes, houses, h=FENCE_H):
    """Low wooden plot fence: posts every 2 m + two boards, cut where a road runs through."""
    line = LineString(list(ring) + [ring[0]])
    for piece in R.clear(list(line.coords), margin=.3):
        pl = LineString(piece)
        if pl.length < .6: continue
        n = max(1, int(round(pl.length / 2.0)))
        top = []
        for i in range(n + 1):
            p = pl.interpolate(pl.length * i / n)
            if not _free((p.x, p.y), lanes, houses): continue
            z = ground(p.x, p.y)
            _post(m, p.x, p.y, z, h + .05)
            top.append((p.x, p.y, z))
        for j in range(len(top) - 1):
            (x0, y0, z0), (x1, y1, z1) = top[j], top[j + 1]
            L = math.hypot(x1 - x0, y1 - y0) or 1e-9
            nx, ny = -(y1 - y0) / L * .015, (x1 - x0) / L * .015
            for hz in (.48, .9):
                for sx in (1, -1):
                    a = (x0 + sx * nx, y0 + sx * ny, z0 + hz); b = (x1 + sx * nx, y1 + sx * ny, z1 + hz)
                    m.quad("wood", a, b, (b[0], b[1], b[2] + .14), (a[0], a[1], a[2] + .14),
                           color=(.44, .36, .27) if sx > 0 else (.37, .30, .23))


def _clothline(m, a, b, lanes, houses):
    za, zb = ground(*a), ground(*b)
    if not (_free(a, lanes, houses) and _free(b, lanes, houses)): return
    for p, z in ((a, za), (b, zb)):
        _post(m, p[0], p[1], z, CLOTH_H, s=.08, mat="metal")
    n = 6; prev = None
    for i in range(n + 1):
        t = i / n
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + CLOTH_H - .1 - .22 * math.sin(math.pi * t)
        if prev: m.quad("metal", (prev[0], prev[1], prev[2]), (x, y, z), (x, y, z + .004), (prev[0], prev[1], prev[2] + .004))
        prev = (x, y, z)


def _road_near(b, roads):
    """(point on the road line, outward dir from road to building, distance) for a building."""
    ring = LineString(list(b["ring"]) + [b["ring"][0]])
    best = None
    for rd in roads:
        ln = R.line(rd)
        d = ln.distance(ring)
        if best is None or d < best[0]:
            p = ln.project(shapely.centroid(ring)); q = ln.interpolate(p)
            c = nearest_points(ring, q)[0]
            best = (d, (q.x, q.y), (c.x, c.y))
    return best


def build(cell, m, lod):
    lanes, houses, sf, clip = _ctx(cell)
    r = rng(cell, "village")
    step = 8 if lod == 0 else 16
    bs = D.in_cell("buildings", cell)
    roads = [q for q in D.in_cell("roads", cell) if q["kind"] in ("tertiary", "residential", "service")]
    by_id = {b["id"]: b for b in bs}

    if lod == 0:
        # ---- worn gravel paths: gate/door of every street house to the road it faces ----
        for b in bs:
            if b is by_id.get(b["id"]) and (b.get("levels") or 1) > 1 and b["area"] > 130: continue
            rn = _road_near(b, roads)
            if rn is None: continue
            d, rp, cp = rn
            if d > 26 or d < 1.0: continue
            # start a little out from the wall nearest the road, at the door if the data has one
            ed = b.get("entrances") or []
            if ed:
                e = ed[0]; ring = b["ring"]; i = e["edge"] % len(ring)
                p0, p1 = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
                t = min(1.0, max(0.0, e.get("at", 0) / (np.hypot(*(p1 - p0)) or 1)))
                a = p0 + (p1 - p0) * t
            else:
                a = np.asarray(nearest_points(LineString(list(b["ring"]) + [b["ring"][0]]), Point(rp))[0].coords[0])
            n = np.asarray(rp, float) - a; L = float(np.hypot(*n)) or 1.0
            a2 = tuple(a + n / L * 1.2); b2 = tuple(np.asarray(rp, float) + n / L * .0)
            k = r.random()
            _path(m, [a2, b2], PATH_W * (.8 + .4 * k), "gravel" if k < .6 else "soil", PATH_DZ - .02 * k, step, lanes, houses, clip,
                  None if k < .6 else "#b0a48c")
        # ---- gravel aprons in front of the garage / shed doors ----
        for b in bs:
            if b.get("kind") not in ("yes", "shed", "garage", "garages", "service"): continue
            rn = _road_near(b, roads)
            if rn is None or rn[0] > 14: continue
            d, rp, cp = rn
            n = np.asarray(cp, float) - np.asarray(rp, float); L = float(np.hypot(*n)) or 1.0
            if L < .5: continue
            a = tuple(np.asarray(cp, float) + n / L * .4)
            _path(m, [a, tuple(np.asarray(cp, float) + n / L * min(3.4, d))], DRIVE_W, "gravel", .07, step, lanes, houses, clip)
        # ---- dry-grass mottling on the bare yard dirt ----
        for _ in range(130):
            x, y = r.uniform(clip.bounds[0], clip.bounds[2]), r.uniform(clip.bounds[1], clip.bounds[3])
            if _surf(sf, (x, y)) not in ("bare", "yard"): continue
            if not _free((x, y), lanes, houses, gap=.6): continue
            m.drape("grass_dry", Point(x, y).buffer(r.uniform(1.6, 3.8), resolution=5), .075, 2)
        # ---- fenced vegetable plots beside a few street houses ----
        plots = 0
        for b in sorted(bs, key=lambda q: q["id"]):
            if plots >= 11: break
            if b.get("kind") != "house" or (b.get("levels") or 1) > 2: continue
            rn = _road_near(b, roads)
            if rn is None or not (3 < rn[0] < 16): continue
            if r.random() > .3: continue
            d, rp, cp = rn
            ang = math.atan2(cp[1] - rp[1], cp[0] - rp[0])
            cx = cp[0] + math.cos(ang) * (d * .55 + 1.0); cy = cp[1] + math.sin(ang) * (d * .55 + 1.0)
            w, h = GARDEN[0] * r.uniform(.85, 1.25), GARDEN[1] * r.uniform(.85, 1.2)
            ca, sa = math.cos(ang), math.sin(ang)
            ring = [(cx + u * w / 2 * ca - v * h / 2 * sa, cy + u * w / 2 * sa + v * h / 2 * ca) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            g = shapely.Polygon(ring)
            if lanes.intersects(g) or houses.intersects(g) or not clip.contains(g): continue
            if _surf(sf, (cx, cy)) not in ("yard", "grass", "bare"): continue
            m.drape("soil", g, .10, 4)
            _fence(m, ring, lanes, houses)
            # worn strip along the plot gate, and a clothes pole pair now and then
            gate = (cp[0] + math.cos(ang) * (d - .5), cp[1] + math.sin(ang) * (d - .5))
            _path(m, [gate, (cx - math.cos(ang) * w / 2 * .3, cy - math.sin(ang) * w / 2 * .3)], 1.1, "soil", .08, step, lanes, houses, clip, "#b0a48c")
            if plots % 3 == 0:
                pa = (cx + math.cos(ang + math.pi / 2) * (w / 2 + 1.6), cy + math.sin(ang + math.pi / 2) * (w / 2 + 1.6))
                pb = (cx - math.cos(ang + math.pi / 2) * (w / 2 + 1.6), cy - math.sin(ang + math.pi / 2) * (w / 2 + 1.6))
                _clothline(m, pa, pb, lanes, houses)
            plots += 1
        # ---- footpath loop across the grass plot by the tower (west side) ----
        gg = sf.get("grass")
        if gg is not None:
            parts = [q for q in (gg.geoms if gg.geom_type.startswith("Multi") else [gg]) if q.area > 300 and q.bounds[2] < -1830]
            for q in parts[:1]:
                cx, cy = q.centroid.x, q.centroid.y
                rx, ry = math.sqrt(q.area / math.pi) * .92, math.sqrt(q.area / math.pi) * .62
                ring = [(cx + rx * math.cos(t), cy + ry * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 26)]
                loop = LineString(ring).buffer(.75, join_style=2).difference(lanes).difference(houses).intersection(clip.buffer(2))
                if not loop.is_empty and loop.area > 4: m.drape("soil", loop, .05, step, "#b0a48c")
                # spur from the loop to the nearest road
                ln = None
                for rd in roads:
                    l2 = R.line(rd)
                    if ln is None or l2.distance(Point(cx, cy)) < ln.distance(Point(cx, cy)): ln = l2
                if ln is not None:
                    p = ln.interpolate(ln.project(Point(cx, cy)))
                    _path(m, [(cx + rx * .9, cy), (p.x, p.y)], 1.4, "soil", .05, step, lanes, houses, clip, "#b0a48c")

    elif lod == 1:
        # far view: just the two shop clusters get a hint of worn ground in front
        for cx, cy in ((-1812, 1951), (-1858, 1877)):
            g = sbox(cx - 16, cy - 8, cx + 16, cy + 8).difference(lanes).difference(houses).intersection(clip)
            if not g.is_empty and g.area > 4: m.drape("gravel", g, .05, 16)


def place(cell):
    lanes, houses, sf, clip = _ctx(cell)
    r = rng(cell, "props")
    out = []
    bs = D.in_cell("buildings", cell)
    roads = [q for q in D.in_cell("roads", cell) if q["kind"] in ("tertiary", "residential", "service")]
    trees = [p for p in D.points["tree"] if p.get("cell") == cell]

    def ok(p, gap=.8):
        if not clip.buffer(2).contains(Point(p)): return False
        return _free(p, lanes, houses) and not lanes.buffer(gap).contains(Point(*p))

    def z_of(p, extra=.06):
        k = _surf(sf, p)
        return round(ground(*p) + _DZ.get(k, extra), 2)

    # ---- street trees on Tumba first: poplars and limes where the carriageway has none ----
    for rd in roads:
        if rd["kind"] != "tertiary": continue
        ln = R.line(rd)
        for t in np.arange(20, ln.length - 15, 30):
            p = ln.interpolate(float(t))
            if not any(math.dist((p.x, p.y), (q["x"], q["y"])) < 26 for q in trees): continue
            a, c = ln.interpolate(max(0, float(t) - 2)), ln.interpolate(min(ln.length, float(t) + 2))
            d = np.array([c.x - a.x, c.y - a.y]); d /= float(np.hypot(*d)) or 1
            for sgn in (1, -1):
                nrm = np.array([d[1], -d[0]]) * sgn
                placed = False
                # onto the pavement edge / grass strip first, then deeper into the yard
                for off in (r.uniform(6.0, 8.0), r.uniform(9.0, 12.0)):
                    q = np.array([p.x, p.y]) + nrm * off
                    if not ok(tuple(q), 1.2): continue
                    if _surf(sf, tuple(q)) not in ("grass", "yard", "bare", "pavement"): continue
                    if any(math.dist(tuple(q), (o[1], o[2])) < 14 for o in out if o[0].startswith("trees/")): continue
                    sp = "poplar" if r.random() < .5 else ("lime" if r.random() < .6 else "ash")
                    out.append((f"trees/{sp}", round(q[0], 1), round(q[1], 1), z_of(q, .05), round(r.uniform(0, 360)), round(r.uniform(.8, 1.05), 2)))
                    placed = True
                    break
                if placed: break
    # ---- fruit trees in the gardens of the street houses (the map trees are only on the fringe) ----
    n = 0
    for b in sorted(bs, key=lambda q: q["id"]):
        if n >= 34: break
        if b.get("kind") != "house": continue
        rn = _road_near(b, roads)
        if rn is None or not (2 < rn[0] < 20): continue
        if r.random() > .5: continue
        d, rp, cp = rn
        ang = math.atan2(cp[1] - rp[1], cp[0] - rp[0]) + r.uniform(-.9, .9)
        for k in range(r.randint(1, 2)):
            a2 = ang + r.uniform(-.7, .7)
            p = (cp[0] + math.cos(a2) * r.uniform(4.0, 10.0), cp[1] + math.sin(a2) * r.uniform(4.0, 10.0))
            if not ok(p, 1.2) or houses.buffer(1.0).contains(Point(p)): continue
            if _surf(sf, p) not in ("yard", "grass", "bare"): continue
            if any(math.dist(p, (t["x"], t["y"])) < 5 for t in trees): continue
            out.append(("trees/fruit", round(p[0], 1), round(p[1], 1), z_of(p), round(r.uniform(0, 360)), round(r.uniform(.8, 1.15), 2)))
            n += 1
            break
    # ---- shrubs along the walls of some houses ----
    for b in sorted(bs, key=lambda q: q["id"]):
        if b.get("kind") not in ("house", "yes"): continue
        if r.random() > .4: continue
        ring = list(b["ring"])
        i = r.randrange(len(ring))
        p0, p1 = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        L = float(np.hypot(*(p1 - p0)))
        if L < 4: continue
        d = (p1 - p0) / L; nrm = np.array([d[1], -d[0]])
        # ccw ring: outward normal
        c = shapely.Polygon(b["ring"]).centroid
        if np.dot(nrm, np.asarray(b["centre"], float) - (p0 + p1) / 2) > 0: nrm = -nrm
        for t in np.arange(.2, .95, .3):
            if r.random() > .6: continue
            q = p0 + (p1 - p0) * t + nrm * r.uniform(1.1, 1.9)
            if not ok(tuple(q), .6): continue
            if _surf(sf, tuple(q)) not in ("yard", "grass", "bare", "path_unpaved"): continue
            sp = "shrub" if r.random() < .7 else "shrub_b"
            out.append((f"trees/{sp}", round(q[0], 1), round(q[1], 1), z_of(q, .05), round(r.uniform(0, 360)), round(r.uniform(.65, 1.1), 2)))
    # ---- benches and bins: the grass plot by the tower, the two shop clusters ----
    for p, rot in (((-1880, 1826), 20), ((-1845, 1818), 200)):
        if ok(p, 1.0) and _surf(sf, p) in ("grass", "yard", "path_unpaved"):
            out.append(("furniture/bench_iron", p[0], p[1], z_of(p), rot, 1))
    # ---- bins at the two shop clusters, on the pavement by the road-facing wall ----
    for ccx, ccy in ((-1815, 1951), (-1853, 1872)):
        got = 0
        for b in sorted(bs, key=lambda q: q["id"]):
            if got >= 2: break
            if math.hypot(b["centre"][0] - ccx, b["centre"][1] - ccy) > 30: continue
            es = [e for e in b["edges"] if e.get("road")]
            if not es: continue
            e = min(es, key=lambda q: q.get("road_dist", 99))
            ring = b["ring"]; i = e["i"] % len(ring)
            p0, p1 = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
            dd = p1 - p0; L = float(np.hypot(*dd)) or 1.0
            nrm = np.array([dd[1], -dd[0]]) / L
            if float(np.dot(nrm, np.asarray(b["centre"], float) - (p0 + p1) / 2)) > 0: nrm = -nrm
            for t in (.3, .6, .8):
                if got >= 2: break
                q = p0 + dd * t + nrm * 1.2
                if not ok(tuple(q), .8): continue
                if _surf(sf, tuple(q)) not in ("pavement", "path_paved", "yard"): continue
                if any(math.dist(tuple(q), (o[1], o[2])) < 6 for o in out if o[0] == "furniture/bin_steel"): continue
                out.append(("furniture/bin_steel", round(q[0], 1), round(q[1], 1), z_of(q, .1), round(r.uniform(0, 360)), 1))
                got += 1
    return out