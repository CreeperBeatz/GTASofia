"""Courtyard life for c11_-9 (villa quarter: Арам Хачадурян, Петко Наумов, Свети
Йоан Богослов, Сойка, Околовръстен път): worn paths from every front door to the
kerb, clothes lines, small fenced vegetable patches, shrubs along front walls,
waste containers by the garages, the bus stop at кв. Киноцентър (no shelter, only
a sign and a bench) and a small parking pad with a few cars by the office at
Околовръстен път 18 (Баня+ / Next Level).

Heights: paths/soil at dz .09 sit above the terrain's worn yard patches
(.045-.06) and the concrete apron (.08). Everything is guarded: inside the
cell box, out of traffic lanes, out of building footprints.

Standalone module: helpers live here, never imported from another cell file.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng, cell_box, surfaces
from ks import roads as RO

try:
    from ks.classify import arch as _arch
except Exception:                                        # keep working without the classifier
    def _arch(b):
        return "utility" if (b.get("kind") or "") in ("garage", "garages", "shed", "roof") else "house"

PATH_DZ, SOIL_DZ, CROP_DZ, PAD_DZ = .09, .09, .13, .09
MARGIN = 1.4                                             # keep geometry this far inside the cell box (limit is 2)
SOIL_TINT, GRAVEL_TINT, SLAB_TINT = "#9fb3c6", "#d2d0c9", "#cfccc2"
CLOTHES = ["#b9c0c4", "#c9c2b0", "#8f9aa5", "#b0a494", "#9aa8a0", "#c4b8b0"]
SHRUB = ["trees/shrub", "trees/shrub_b"]
CARS = ["vehicles/hatch", "vehicles/logan", "vehicles/suzuki", "vehicles/saloon",
        "vehicles/wagon", "vehicles/tucson", "vehicles/merc", "vehicles/punto",
        "vehicles/compact", "vehicles/hatch5"]
TRIM = ("building", "pavement", "path_paved", "path_unpaved", "parking", "water", "flowerbed",
        "pitch", "playground", "tram_bed", "steps", "cycleway", "industrial", "carriageway")
_cache = {}


def _guards(cell):
    """(lane polygon, nearby building polygons, cell box) — the same shapes ks check --cell uses."""
    g = _cache.get(cell)
    if g is None:
        near = cell_box(cell).buffer(30)
        lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                  for r in RO.drivable() if not r.get("tunnel") and not r.get("bridge")
                                  and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
        polys = [b.poly() for b in D.buildings if b.poly().intersects(near)]
        g = _cache[cell] = (lane, polys, cell_box(cell))
    return g


def _in_box(cell, pt, margin=MARGIN):
    x0, y0, x1, y1 = cell_box(cell).bounds
    return x0 + margin <= pt[0] <= x1 - margin and y0 + margin <= pt[1] <= y1 - margin


def _free(cell, lane, polys, x, y, mb=.4):
    """True where something may stand: inside the box, out of the lane, out of buildings.
    The building test is stricter than ks check (buffer -.15 vs -.3)."""
    if not _in_box(cell, (x, y)): return False
    P = Point(x, y)
    if lane.contains(P) or RO.in_lane(x, y, mb): return False
    for g in polys:
        if g.buffer(-.15).contains(P): return False
    return True


def _is_house(b):
    try:
        return _arch(b) == "house"
    except Exception:
        return (b.get("kind") or "house") not in ("garage", "garages", "shed", "roof", "industrial", "commercial")


def _roads_within(cell, rad=60):
    bx = cell_box(cell).buffer(rad)
    return [(r, RO.line(r)) for r in RO.drivable()
            if not r.get("tunnel") and not r.get("bridge") and RO.line(r).intersects(bx)]


def _nearest(pt, roads):
    best = None
    P = Point(pt)
    for r, ln in roads:
        d = ln.distance(P)
        if best is None or d < best[0]: best = (d, r, ln)
    return best


def _door(b):
    """(door centre xy, outward normal, wall length, wall direction, u of door centre).
    Replicates gen/arch/house.py's middle-bay formula so paths meet the real door."""
    ring = b.ring
    ed = b.get("entrances") or []
    di = ed[0]["edge"] if ed else (b.main_edge() or {}).get("i")
    if di is None or not (0 <= di < len(ring)): return None
    p = np.asarray(ring[di], float); q = np.asarray(ring[(di + 1) % len(ring)], float)
    L = float(np.hypot(*(q - p)))
    if L < 2.2: return None
    e = next((e for e in (b.edges or []) if e.get("i") == di), None)
    if e and e.get("party", 0) > .5: return None
    area = Polygon(ring).area
    n = max(1, round(L / (3.4 + .8 * min(1, max(0, (area - 160) / 120)))))
    if n < 3: return None
    s = L / n; du = (n // 2) * s + (s - 1.0) / 2
    d = (q - p) / L; nrm = np.array([d[1], -d[0]])
    return p + d * (du + .5), nrm, L, d, du


def _tangent(ln, s):
    p0 = ln.interpolate(max(0, s - 1)); p1 = ln.interpolate(min(ln.length, s + 1))
    return math.degrees(math.atan2(p1.y - p0.y, p1.x - p0.x))


def _paths(cell, m, bs, sf, roads):
    for b in bs:
        if b.get("parts") or not _is_house(b): continue
        r = rng(b.id, "path")
        if r.random() < .22: continue                    # not every yard has a worn path
        door = _door(b)
        if door is None: continue
        (dx, dy), nrm, L, d, du = door
        near = _nearest((dx, dy), roads)
        if near is None or near[0] > 42: continue
        _, road, ln = near
        s = ln.project(Point(dx, dy)); rp = ln.interpolate(s)
        w = float(road.get("width") or 6)
        t = np.array([dx, dy]) - np.array([rp.x, rp.y]); t = t / (np.hypot(*t) or 1)
        end = np.array([rp.x, rp.y]) + t * (w / 2 + .3)
        start = np.array([dx, dy]) + nrm * .9
        mid = (start + end) / 2 + np.array([-nrm[1], nrm[0]]) * r.uniform(-1.1, 1.1)
        ln2 = LineString([tuple(start), tuple(mid), tuple(end)])
        for k in TRIM:
            g = sf.get(k)
            if g is None or g.is_empty or not ln2.intersects(g): continue
            rest = ln2.difference(g)
            parts = [q for q in shapely.get_parts(rest) if q.geom_type == "LineString" and q.length > 1]
            if not parts: break
            ln2 = min(parts, key=lambda q: q.distance(Point(start)))
        pts = list(ln2.coords)
        if len(pts) < 2 or not all(_in_box(cell, q, 1.8) for q in pts): continue
        wd = r.uniform(.9, 1.35)
        mat, col = r.choices([("gravel", GRAVEL_TINT), ("paving_slab", SLAB_TINT), ("soil", SOIL_TINT)], [.5, .32, .18])[0]
        m.ribbon(mat, pts, wd, lambda xs, ys: ground(xs, ys) + PATH_DZ, col)


def _clotheslines(cell, m, bs, lane, polys, n_max=6):
    made = 0
    for b in bs:
        if made >= n_max or not _is_house(b): continue
        r = rng(b.id, "line")
        if r.random() > .3: continue
        ring = b.ring; party = {e.get("i"): e for e in (b.edges or [])}
        cands = []
        for i in range(len(ring)):
            p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
            L = float(np.hypot(*(q - p)))
            e = party.get(i)
            if L >= 6 and not (e and e.get("party", 0) > .5):
                dd = (q - p) / L
                cands.append((p, dd, np.array([dd[1], -dd[0]]), L))
        if not cands: continue
        p, dd, nrm, L = r.choice(cands)
        a = p + dd * r.uniform(.3, .7) * L
        pole = a + nrm * r.uniform(4.5, 7.5) + dd * r.uniform(-1.5, 1.5)
        if not _free(cell, lane, polys, pole[0], pole[1], .6): continue
        za = b.zg + r.uniform(1.8, 2.05)
        gp = float(ground(pole[0], pole[1])); zp = gp + r.uniform(2.0, 2.25)
        wire = [(a[0], a[1], za),
                ((a[0] + pole[0]) / 2, (a[1] + pole[1]) / 2, min(za, zp) - r.uniform(.18, .32)),
                (pole[0], pole[1], zp)]
        if any(lane.contains(Point(q[0], q[1])) for q in wire): continue
        if not all(_in_box(cell, q, 1.0) for q in (a, pole)): continue
        if any(g.buffer(-.15).contains(Point(q[0], q[1])) for g in polys
               for q in [((wire[0][0] + wire[1][0]) / 2, (wire[0][1] + wire[1][1]) / 2),
                         ((wire[1][0] + wire[2][0]) / 2, (wire[1][1] + wire[2][1]) / 2),
                         (wire[1][0], wire[1][1])]): continue
        m.tube("metal_dark", [(pole[0], pole[1], gp - .06), (pole[0], pole[1], zp)], .05, 5, "#6b675e")
        m.tube("metal", wire, .012, 4, "#59564f")
        if r.random() < .65:                             # a sheet or two on the line
            for t in r.sample([.22, .38, .55, .72], r.randint(1, 3)):
                q0, q1 = (wire[0], wire[1]) if t < .5 else (wire[1], wire[2])
                f = t * 2 if t < .5 else (t - .5) * 2
                px, py = q0[0] + (q1[0] - q0[0]) * f, q0[1] + (q1[1] - q0[1]) * f
                pz = q0[2] + (q1[2] - q0[2]) * f
                hx, hy = q1[0] - q0[0], q1[1] - q0[1]; hl = math.hypot(hx, hy) or 1
                ax, ay = hx / hl * .28, hy / hl * .28; h = r.uniform(.55, .8)
                m.quad("fabric", (px - ax, py - ay, pz), (px + ax, py + ay, pz),
                       (px + ax, py + ay, pz - h), (px - ax, py - ay, pz - h), r.choice(CLOTHES))
        made += 1


def _vegpatches(cell, m, bs, sf, lane, polys, n_max=5):
    made = 0
    for b in bs:
        if made >= n_max or not _is_house(b) or (b.height or 0) > 10: continue
        r = rng(b.id, "veg")
        if r.random() > .3: continue
        c = np.asarray(Polygon(b.ring).centroid.coords[0])
        ang = r.uniform(0, math.tau); dist = r.uniform(7.5, 13)
        cx, cy = c[0] + math.cos(ang) * dist, c[1] + math.sin(ang) * dist
        L, W = r.uniform(5, 8.5), r.uniform(3.5, 5.5)
        a = r.uniform(0, math.pi); ca, sa = math.cos(a), math.sin(a)
        C = [(cx + u * ca - v * sa, cy + u * sa + v * ca)
             for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
        rect = Polygon(C)
        if not all(_in_box(cell, q, 1.2) for q in C): continue
        if lane.intersects(rect.buffer(.5)) or any(RO.in_lane(q[0], q[1], .5) for q in C + [(cx, cy)]): continue
        if any(g.buffer(.6).intersects(rect) for g in polys): continue
        if any((sf.get(k) is not None and not sf[k].is_empty and sf[k].intersects(rect))
               for k in ("pavement", "path_paved", "path_unpaved", "building", "parking", "carriageway",
                         "water", "flowerbed", "pitch", "playground", "wood")): continue
        m.drape("soil", rect, dz=SOIL_DZ, step=2, color=SOIL_TINT)
        nr = max(2, int((W - 1) / 1.15))                 # crop rows along the long axis
        for k in range(nr):
            v = -W / 2 + .8 + k * (W - 1.6) / (nr - 1)
            p0 = (cx + (-L / 2 + .7) * ca - v * sa, cy + (-L / 2 + .7) * sa + v * ca)
            p1 = (cx + (L / 2 - .7) * ca - v * sa, cy + (L / 2 - .7) * sa + v * ca)
            m.ribbon("grass", [p0, p1], .42, lambda xs, ys: ground(xs, ys) + CROP_DZ, "#e2e6da")
        posts = list(C) + [((C[0][0] + C[1][0]) / 2, (C[0][1] + C[1][1]) / 2),
                           ((C[2][0] + C[3][0]) / 2, (C[2][1] + C[3][1]) / 2)]
        h = r.uniform(.95, 1.15)                         # wooden posts, two wires
        for px, py in posts:
            gz = float(ground(px, py))
            m.tube("wood", [(px, py, gz - .05), (px, py, gz + h)], .04, 5, "#7d6d57")
        for hgt in (.42, .82):
            loop = [(px, py, float(ground(px, py)) + hgt) for px, py in C]
            loop.append((C[0][0], C[0][1], float(ground(*C[0])) + hgt))
            m.tube("metal_dark", loop, .011, 4, "#68655e")
        made += 1


def _office(cell, m, bs, sf, lane, polys, roads):
    """Concrete parking pad between the office at Околовръстен път 18 and the road."""
    b = next((b for b in bs if not _is_house(b) and (b.height or 0) > 11), None)
    if b is None: return None
    c = np.asarray(Polygon(b.ring).centroid.coords[0])
    near = _nearest((c[0], c[1]), roads)
    if near is None or near[0] > 26: return None
    _, road, ln = near
    s = ln.project(Point(c)); rp = ln.interpolate(s)
    w = float(road.get("width") or 6)
    t = np.array([c[0], c[1]]) - np.array([rp.x, rp.y]); t = t / (np.hypot(*t) or 1)
    tang = np.array([-t[1], t[0]])
    centre = np.array([rp.x, rp.y]) + t * (w / 2 + 3.8)
    Lp, Wp = 17.0, 6.0
    C = [tuple(centre + tang * u + t * v)
         for u, v in ((-Lp / 2, -Wp / 2), (Lp / 2, -Wp / 2), (Lp / 2, Wp / 2), (-Lp / 2, Wp / 2))]
    rect = Polygon(C)
    if not all(_in_box(cell, q, 1.2) for q in C): return None
    if lane.intersects(rect.buffer(.4)): return None
    if any(g.buffer(.5).intersects(rect) for g in polys): return None
    m.drape("concrete", rect, dz=PAD_DZ, step=2, color="#8f8c86")
    return centre, math.radians(_tangent(ln, s)), C


def place(cell):
    lane, polys, _ = _guards(cell)
    sf = surfaces(cell)
    bs = D.in_cell("buildings", cell)
    roads = _roads_within(cell)
    houses = [b for b in bs if _is_house(b) and not b.get("parts")]

    # ---- shrubs along front walls
    for b in houses:
        r = rng(b.id, "shrub")
        if r.random() > .5: continue
        door = _door(b)
        if door is None: continue
        (dx, dy), nrm, L, d, du = door
        for k in range(r.randint(2, 4)):
            u = du + r.choice([-1, 1]) * (1.7 + 1.7 * k + r.uniform(0, .8))
            if u < .3 or u > L - .3: continue
            off = r.uniform(1.1, 1.8)
            x, y = dx + d[0] * (u - du - .5) + nrm[0] * off, dy + d[1] * (u - du - .5) + nrm[1] * off
            if not _free(cell, lane, polys, x, y, .35): continue
            z = float(ground(x, y))
            if sf.get("pavement") is not None and sf["pavement"].contains(Point(x, y)): z += .13
            yield r.choice(SHRUB), x, y, z, r.uniform(0, 360), r.uniform(.8, 1.25)

    # ---- one bench for a house with a path, facing the street
    cand = [b for b in houses if _door(b) and rng(b.id, "path").random() >= .22]
    if cand:
        rb = rng(cell, "bench")
        b = rb.choice(cand)
        (dx, dy), nrm, L, d, du = _door(b)
        x, y = dx + nrm[0] * 3.4 + d[0] * 1.6, dy + nrm[1] * 3.4 + d[1] * 1.6
        if _free(cell, lane, polys, x, y, .5):
            near = _nearest((x, y), roads)
            rot = 0.0
            if near:
                rp = near[2].interpolate(near[2].project(Point(x, y)))
                rot = math.degrees(math.atan2(rp.y - y, rp.x - x))
            z = float(ground(x, y))
            if sf.get("pavement") is not None and sf["pavement"].contains(Point(x, y)): z += .13
            yield "furniture/bench_iron", x, y, z, rot, rb.uniform(.95, 1.05)

    # ---- waste containers and bags by the garages / sheds
    util = [b for b in bs if not _is_house(b) and (b.area or 0) > 20]
    for b in util[:2]:
        r = rng(b.id, "bins")
        c = np.asarray(Polygon(b.ring).centroid.coords[0])
        near = _nearest((c[0], c[1]), roads)
        if near is None: continue
        _, road, ln = near
        s = ln.project(Point(c)); rp = ln.interpolate(s)
        t = np.array([c[0], c[1]]) - np.array([rp.x, rp.y]); t = t / (np.hypot(*t) or 1)
        base = np.array([rp.x, rp.y]) + t * (float(road.get("width") or 6) / 2 + 2.3)
        ang = _tangent(ln, s)
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for i in range(1 if r.random() < .5 else 2):
            x, y = base[0] + ca * 1.7 * i, base[1] + sa * 1.7 * i
            if not _free(cell, lane, polys, x, y, .5): continue
            yield ("furniture/container_green" if r.random() < .3 else "furniture/container"), \
                x, y, float(ground(x, y)), ang + r.uniform(-5, 5), 1.0
        for i in range(r.randint(0, 2)):                 # bags that did not fit in
            x = base[0] + ca * r.uniform(-1.5, 1.5) - sa * r.choice([-1, 1]) * r.uniform(.7, 1.1)
            y = base[1] + sa * r.uniform(-1.5, 1.5) + ca * r.choice([-1, 1]) * r.uniform(.7, 1.1)
            if _free(cell, lane, polys, x, y, .4):
                yield "furniture/trashbag", x, y, float(ground(x, y)), r.uniform(0, 360), r.uniform(.8, 1.15)

    # ---- bus stop кв. Киноцентър: sign + bench on the pavement side
    stop = next((p for p in D.points.get("bus_stop", ()) if p.get("cell") == cell), None)
    if stop is not None:
        near = _nearest((stop["x"], stop["y"]), roads)
        if near is not None:
            _, road, ln = near
            s = ln.project(Point(stop["x"], stop["y"])); rp = ln.interpolate(s)
            w = float(road.get("width") or 6)
            t = np.array([stop["x"], stop["y"]]) - np.array([rp.x, rp.y]); t = t / (np.hypot(*t) or 1)
            ang = _tangent(ln, s)
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            for sgn in (1, -1):                         # prefer the side the stop is on
                x = rp.x + t[0] * (w / 2 + 1.1) + ca * 2.6 * sgn
                y = rp.y + t[1] * (w / 2 + 1.1) + sa * 2.6 * sgn
                if not _free(cell, lane, polys, x, y, .35): continue
                z = float(ground(x, y))
                if sf.get("pavement") is not None and sf["pavement"].contains(Point(x, y)): z += .13
                yield "furniture/bus_sign", x, y, z, math.degrees(math.atan2(-t[1], -t[0])), 1.0
                bx, by = x + ca * 2.2 * sgn, y + sa * 2.2 * sgn
                if _free(cell, lane, polys, bx, by, .35):
                    yield "furniture/bench_iron", bx, by, float(ground(bx, by)), \
                        math.degrees(math.atan2(-t[1], -t[0])), 1.0
                break

    # ---- a few cars on the office parking pad
    office = next((b for b in bs if not _is_house(b) and (b.height or 0) > 11), None)
    if office is not None:
        r = rng(office.id, "park")
        c = np.asarray(Polygon(office.ring).centroid.coords[0])
        near = _nearest((c[0], c[1]), roads)
        if near is not None and near[0] <= 26:
            _, road, ln = near
            s = ln.project(Point(c)); rp = ln.interpolate(s)
            w = float(road.get("width") or 6)
            t = np.array([c[0], c[1]]) - np.array([rp.x, rp.y]); t = t / (np.hypot(*t) or 1)
            tang = np.array([-t[1], t[0]])
            centre = np.array([rp.x, rp.y]) + t * (w / 2 + 3.8)
            ang = math.degrees(math.atan2(tang[1], tang[0]))
            for u in r.sample([-6.0, -2.0, 2.0, 6.0], r.randint(2, 3)):
                v = r.choice([-1.5, 1.5])
                x, y = centre[0] + tang[0] * u + t[0] * v, centre[1] + tang[1] * u + t[1] * v
                if not _free(cell, lane, polys, x, y, .35): continue
                yield r.choice(CARS), x, y, float(ground(x, y)) + PAD_DZ, ang + r.uniform(-6, 6), 1.0


def build(cell, m, lod):
    if lod > 1: return
    lane, polys, _ = _guards(cell)
    sf = surfaces(cell)
    bs = D.in_cell("buildings", cell)
    roads = _roads_within(cell)
    _paths(cell, m, bs, sf, roads)
    if lod == 0:
        _clotheslines(cell, m, bs, lane, polys)
        _vegpatches(cell, m, bs, sf, lane, polys)
        _office(cell, m, bs, sf, lane, polys, roads)