"""Cell c57_-22 — Gorublyane south, the old village quarter below han Asparuh.

The data gives roads, yards and the garden fences the barriers module raises,
but no footways: people walk door-to-street over worn soil. What this file adds,
everything following ground(x, y) so nothing floats or sinks:

* worn footpaths (soil / gravel ribbons) from house entrances to the nearest
  named street, bent once, trimmed where they meet a garden fence run or one of
  the structures below;
* gravel aprons along the three garage service roads;
* clothes lines with laundry in the garage courts;
* a few fenced kitchen gardens with soil ridges and a water barrel;
* two transformer cabinets, concrete pads for two benches and the waste point.

The benches, bins, extra fruit trees, shrubs and the parked cars are props and
come from place(). lod 1 keeps only the flat surfaces (paths, aprons, pads).

Sizes are metres. Heights dz are above the terrain; the yard sheet itself lies
at +.045…+.06, so every overlay here sits >= .075 above it.
"""
import math
import functools

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon

from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO
from ks.build import arch_of

# ---------------------------------------------------------------- heights and sizes
PATH_DZ = .095        # worn footpaths over the yard sheet
APRON_DZ = .075       # gravel aprons and cabinet pads
PAD_DZ = .1           # concrete pads (bench, waste point)
FENCE_GAP = .55       # footpaths stop this far from a garden fence run
PATH_W = (.9, 1.5)    # footpath widths
APRON_W = 3.6         # gravel apron width beyond the service road edge
CLOTCH_L = (6.0, 9.0)     # clothes line length
CLOTCH_H = (1.95, 2.25)   # post heights
PLOT_H = 1.35         # kitchen-garden fence post height
HUT_WH = (2.4, 1.6, 2.2)      # transformer cabinet
BENCH_PAD = (2.8, 1.8)
WASTE_PAD = (3.6, 2.4)

CONCRETE = "#b5b1a8"
METAL_D = "#666c72"
WOOD = "#8b765e"
BARREL = "#6d5f4c"
CLOTH = ("#e6e3da", "#cfc4b0", "#9fb2bd", "#b98a80", "#b6b6b0", "#8fa3b8")


# ---------------------------------------------------------------- small helpers
def _resample(pts, step):
    """Polyline with every edge cut into <= step-metre pieces (endpoints kept)."""
    P = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        L = math.dist(a, b)
        n = max(1, int(math.ceil(L / step)))
        P += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
    return P


def _rect(x, y, ang, w, d):
    """Corner points of a rectangle centred on (x, y), rotated ang degrees."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return [(x + u * c - v * s, y + u * s + v * c) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]


def _polys(g):
    if g is None: return []
    if g.geom_type == "Polygon": return [g]
    out = []
    for q in getattr(g, "geoms", []): out += _polys(q)
    return out


def _chain(segs):
    """Chain (p, q) segments into polylines by shared endpoints (as in ground/barriers)."""
    ends = {}
    for i, (a, b) in enumerate(segs):
        ends.setdefault(a, []).append((i, b))
        ends.setdefault(b, []).append((i, a))
    used = [False] * len(segs)
    runs = []
    for i, (a, b) in enumerate(segs):
        if used[i]: continue
        used[i] = True; run = [a, b]
        for which in (1, 0):
            while True:
                p = run[-1] if which else run[0]; step = None
                for j, q in ends.get(p, ()):
                    if not used[j]: step = (j, q); break
                if step is None: break
                j, q = step; used[j] = True
                if which: run.append(q)
                else: run.insert(0, q)
        runs.append(run)
    return runs


# ---------------------------------------------------------------- context of the cell
@functools.lru_cache(None)
def _ctx(cell):
    """Everything the details need to know about one cell, computed once."""
    sf = surfaces(cell)
    fences = _fence_runs(cell)
    near = cell_box(cell).buffer(30)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                              and RO.line(r).intersects(near)] or [Point(1e9, 1e9)])
    shapely.prepare(lane)
    blds = [b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
    hs = shapely.union_all(blds or [Point(1e9, 1e9)])
    shapely.prepare(hs)
    ygc = shapely.union_all([sf[k] for k in ("yard", "grass") if sf.get(k) is not None and not sf[k].is_empty])
    shapely.prepare(ygc)
    utils = [(sum(p[0] for p in b["ring"]) / len(b["ring"]), sum(p[1] for p in b["ring"]) / len(b["ring"]))
             for b in D.in_cell("buildings", cell) if arch_of(b) == "utility"]
    return dict(sf=sf, fences=fences, lane=lane, hs=hs, blds=blds, ygc=ygc, utils=utils,
                trees=[(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell],
                poles=[(p["x"], p["y"]) for p in D.points.get("light_pole", []) if p["cell"] == cell],
                box=cell_box(cell))


def _fence_runs(cell):
    """The garden-fence runs the barriers module will raise along the pavement-side
    yard edges (same test as ground/barriers._gardens), so paths and plots can stay clear."""
    sf = surfaces(cell)
    yards, pav = sf.get("yard"), sf.get("pavement")
    if yards is None or pav is None: return []
    houses = [b for b in D.in_cell("buildings", cell) if arch_of(b) == "house"]
    if not houses: return []
    hp = [Polygon(b.ring) for b in houses]
    pb = pav.buffer(0.9)
    mapped = [LineString(l["pts"]) for l in D.in_cell("lines", cell) if l["kind"].startswith("barrier")]
    accepted = []
    for y in _polys(yards):
        if y.geom_type != "Polygon" or y.area < 60: continue
        if not any(y.distance(h) < 14 for h in hp): continue
        segs = []
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString": continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0: segs.append((p, q))
        if not segs: continue
        for run in _chain(segs):
            ls = LineString(run)
            if ls.length < 3: continue
            if any(ls.distance(mp) < 1.3 for mp in mapped): continue
            if any(ls.distance(acc) < 1.2 for acc in accepted): continue
            accepted.append(ls)
    return accepted


def _clear(x, y, c, min_lane, min_house, min_fence, min_tree=0., min_pole=0.):
    """A point free of lanes, buildings, fences, trees and lamp poles."""
    p = Point(x, y)
    if c["lane"].distance(p) < min_lane or c["hs"].distance(p) < min_house: return False
    if min_fence and any(f.distance(p) < min_fence for f in c["fences"]): return False
    if min_tree and any(math.hypot(x - t[0], y - t[1]) < min_tree for t in c["trees"]): return False
    if min_pole and any(math.hypot(x - p_[0], y - p_[1]) < min_pole for p_ in c["poles"]): return False
    return True


def _scatter(r, c, n, min_lane, min_house, min_fence, min_tree, min_pole, sep, inset=5.5, pref=None, tries=5000):
    """n points inside yard/grass, clear of everything, `sep` m apart, best `pref` first."""
    bx = c["box"].bounds
    cands = []
    for _ in range(tries):
        if len(cands) > n * 40: break
        x = r.uniform(bx[0] + inset, bx[2] - inset); y = r.uniform(bx[1] + inset, bx[3] - inset)
        if not c["ygc"].contains(Point(x, y)): continue
        if not _clear(x, y, c, min_lane, min_house, min_fence, min_tree, min_pole): continue
        cands.append((pref(x, y) if pref else 0.0, x, y))
    cands.sort(key=lambda t: -t[0])
    out = []
    for _, x, y in cands:
        if all(math.hypot(x - q[0], y - q[1]) >= sep for q in out): out.append((x, y))
        if len(out) == n: break
    return out


# ---------------------------------------------------------------- the fixed spots of this cell
@functools.lru_cache(None)
def _spots(cell):
    """Every structure and prop position, computed once and shared by build() and place()."""
    c = _ctx(cell)
    r = rng(cell, "spots")
    bx = c["box"].bounds
    utils, houses = c["utils"], c["blds"]

    def near_utility(x, y):
        return -min((math.hypot(x - u[0], y - u[1]) for u in utils), default=50.0)

    def near_pavement(x, y):
        pav = c["sf"].get("pavement")
        return -pav.distance(Point(x, y)) if pav is not None else 0.0

    def near_house(x, y):
        return -min((h.distance(Point(x, y)) for h in houses), default=50.0)

    # clothes lines in the garage courts (the whole line must stay clear: posts, wire, laundry)
    lines = []
    for _ in range(500):
        if len(lines) == 4: break
        x = r.uniform(bx[0] + 5.5, bx[2] - 5.5); y = r.uniform(bx[1] + 5.5, bx[3] - 5.5)
        if not c["ygc"].contains(Point(x, y)): continue
        if not _clear(x, y, c, 3.2, 1.6, .9, 2.0, 1.2): continue
        if any(math.hypot(x - q["x"], y - q["y"]) < 12 for q in lines): continue
        ang = r.uniform(0, 180); L = r.uniform(*CLOTCH_L)
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        posts = [(x + s * L / 2 * dx, y + s * L / 2 * dy) for s in (-1, 0, 1)] if r.random() < .5 else \
                [(x - L / 2 * dx, y - L / 2 * dy), (x + L / 2 * dx, y + L / 2 * dy)]
        if not all(_clear(px, py, c, 2.0, 1.2, .7, 1.6, 1.0) for px, py in posts): continue
        lines.append(dict(x=x, y=y, ang=ang, L=L, posts=posts, hs=[r.uniform(*CLOTCH_H) for _ in posts],
                          cloth=[(r.uniform(.1, .72), r.uniform(.55, 1.0), r.uniform(.7, 1.2), r.choice(CLOTH)) for _ in range(r.randint(2, 4))]))

    # kitchen gardens (the whole fenced rectangle must stay clear)
    plots = []
    for _ in range(800):
        if len(plots) == 5: break
        x = r.uniform(bx[0] + 6, bx[2] - 6); y = r.uniform(bx[1] + 6, bx[3] - 6)
        if not c["ygc"].contains(Point(x, y)): continue
        if not _clear(x, y, c, 3.0, 1.8, 1.2, 3.0, 1.5): continue
        if any(math.hypot(x - q["x"], y - q["y"]) < 15 for q in plots): continue
        w, d = r.uniform(5.0, 7.5), r.uniform(6.5, 9.5)
        ang = r.uniform(0, 180)
        rect = Polygon(_rect(x, y, ang, w, d))
        if not c["ygc"].covers(rect): continue
        if c["lane"].distance(rect) < .3 or c["hs"].distance(rect) < .3: continue
        if any(f.distance(rect) < .5 for f in c["fences"]): continue
        if not all(_clear(*p, c, 2.0, 1.0, .6, 2.0, 1.0) for p in rect.exterior.coords): continue
        plots.append(dict(x=x, y=y, ang=ang, w=w, d=d,
                          ridges=[(k, r.uniform(.55, .75)) for k in range(r.randint(2, 3))],
                          barrel=r.random() < .5))

    # transformer cabinets, door side facing the cell centre
    huts = []
    for x, y in _scatter(r, c, 6, 2.6, 2.0, 1.2, 2.5, 1.5, 30.0):
        ang = math.degrees(math.atan2(c["box"].centroid.y - y, c["box"].centroid.x - x)) - 90  # door (local +y) to the centre
        rect = Polygon(_rect(x, y, ang, *HUT_WH[:2]))
        if not c["ygc"].covers(rect) or c["lane"].distance(rect) < .4 or c["hs"].distance(rect) < .5: continue
        huts.append((x, y, ang))
        if len(huts) == 2: break

    # bench pads beside the pavement, waste point near a service road
    benches = []
    for x, y in _scatter(r, c, 2, 2.4, 1.2, .8, 2.0, 1.5, 40.0, pref=near_pavement):
        benches.append((x, y, _face_street(x, y)))
    waste = []
    for x, y in _scatter(r, c, 2, 2.6, 2.0, 1.0, 2.0, 1.5, 60.0, pref=near_utility):
        waste.append((x, y, _face_street(x, y)))

    # extra greenery and cars in the courts
    fruit = [(x, y, r.uniform(.85, 1.1)) for x, y in _scatter(r, c, 5, 2.6, 1.8, 1.2, 4.0, 1.5, 9.0)]
    shrub = [(x, y, r.uniform(.7, 1.35)) for x, y in _scatter(r, c, 8, 2.3, 1.3, 1.0, 2.2, 1.2, 3.5, pref=near_house)]
    thuja = [(x, y, r.uniform(.85, 1.1)) for x, y in _scatter(r, c, 2, 2.6, 2.0, 1.2, 3.0, 1.5, 12.0, pref=near_house)]
    cars = []
    for _ in range(500):
        if len(cars) == 3: break
        x = r.uniform(bx[0] + 5.5, bx[2] - 5.5); y = r.uniform(bx[1] + 5.5, bx[3] - 5.5)
        if not c["ygc"].contains(Point(x, y)): continue
        if not _clear(x, y, c, 2.8, 1.8, 1.2, 1.6, 1.5): continue
        if any(math.hypot(x - q[1], y - q[2]) < 14 for q in cars): continue
        ang = r.uniform(0, 360)
        rect = Polygon(_rect(x, y, ang, 4.5, 1.9))
        if c["lane"].distance(rect) < .2 or c["hs"].distance(rect) < .4: continue
        if any(f.distance(rect) < .7 for f in c["fences"]): continue
        cars.append((r.choice(("hatch", "saloon", "logan", "wagon", "punto")), x, y, ang))
    return dict(lines=lines, plots=plots, huts=huts, benches=benches, waste=waste,
                fruit=fruit, shrub=shrub, thuja=thuja, cars=cars)


def _face_street(x, y):
    """Rotation (deg) so that +x points at the nearest drivable road."""
    best, bd = 0.0, 1e9
    for rd in RO.drivable():
        ln = RO.line(rd)
        d = ln.distance(Point(x, y))
        if d < bd:
            bd = d
            p = ln.interpolate(ln.project(Point(x, y)))
            best = math.degrees(math.atan2(p.y - y, p.x - x))
    return best


# ---------------------------------------------------------------- ground details
def _paths(cell, m, r, c, keepout):
    """Worn footpaths from house entrances to the nearest named street."""
    names = {}
    for rd in RO.drivable():
        nm = (rd.get("tags") or {}).get("name") or rd["kind"]      # unnamed roads key on their kind
        if nm: names.setdefault(nm, []).append((RO.line(rd), rd["width"]))
    box = c["box"]
    for b in sorted(D.in_cell("buildings", cell), key=lambda b: b["id"]):
        if arch_of(b) not in ("house", "brick", "retail"): continue
        cands = [e for e in b["edges"] if e.get("road") and e.get("party", 1) < .5 and 3.5 <= e.get("road_dist", 99) <= 16]
        if not cands: continue
        e = min(cands, key=lambda e: e["road_dist"])
        ring = b["ring"]; i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        ent = [t for t in (b.get("entrances") or []) if t.get("edge") == i]
        if ent:
            u = min(float(ent[0].get("at", 0) or 0), e["len"]); L = math.dist(p, q) or 1
            px, py = p[0] + (q[0] - p[0]) / L * u, p[1] + (q[1] - p[1]) / L * u
        else:
            px, py = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        n = e["normal"]; px += n[0] * .5; py += n[1] * .5
        lns = names.get(e["road"]) or []
        if not lns: continue
        ln, w = min(lns, key=lambda t: t[0].distance(Point(px, py)))
        if ln.distance(Point(px, py)) > 40: continue
        cp = ln.interpolate(ln.project(Point(px, py)))
        vx, vy = px - cp.x, py - cp.y; dist = math.hypot(vx, vy)
        if dist < 1.5: continue
        ux, uy = vx / dist, vy / dist
        ex, ey = cp.x + ux * (w / 2 + .5), cp.y + uy * (w / 2 + .5)
        if not box.buffer(1.5).contains(Point(ex, ey)): continue
        mx, my = (px + ex) / 2, (py + ey) / 2; bend = r.uniform(-1.2, 1.2)
        pts = _resample([(px, py), (mx - uy * bend, my + ux * bend), (ex, ey)], 1.6)
        pts = _trim(pts, c["fences"], keepout)
        if pts is None or LineString(pts).length < 2.5: continue
        m.ribbon("soil" if r.random() < .72 else "gravel", pts, r.uniform(*PATH_W),
                 z=lambda xs, ys: ground(xs, ys) + PATH_DZ)


def _trim(pts, fences, keepout):
    """The longest stretch of a polyline that stays clear of fences and of the structures."""
    pts = _resample(pts, .25)
    run, best = [], []
    for p in pts:
        pt = Point(p)
        ok = not keepout.contains(pt) and all(f.distance(pt) >= FENCE_GAP for f in fences)
        if ok:
            run.append(p)
        else:
            if len(run) > len(best): best = run
            run = []
    if len(run) > len(best): best = run
    return _resample(best, 1.6) if len(best) >= 10 else None


def _aprons(cell, m, c):
    """Gravel aprons along the garage service roads, clear of asphalt, pavement and walls."""
    sf = c["sf"]
    sub = shapely.union_all([sf[k] for k in ("carriageway", "pavement", "building") if sf.get(k) is not None] or [Polygon()])
    for rd in RO.drivable():
        if rd["kind"] != "service": continue
        ln = RO.line(rd)
        if not ln.intersects(c["box"]): continue
        strip = ln.buffer(rd["width"] / 2 + APRON_W, cap_style=2).difference(ln.buffer(rd["width"] / 2 + .15, cap_style=2))
        strip = strip.difference(sub).intersection(c["box"])
        if strip.is_empty or strip.area < 8: continue
        m.drape("gravel", strip, APRON_DZ, step=2)


def _clothesline(m, s):
    x, y = s["x"], s["y"]
    z0 = ground(x, y)
    tops = []
    for (px, py), h in zip(s["posts"], s["hs"]):
        m.tube("wood", [(px, py, ground(px, py) - .05), (px, py, ground(px, py) + h)], .045, 6, WOOD)
        tops.append((px, py, ground(px, py) + h))
    (x0, y0, zt), (x1, y1, zt1) = tops[0], tops[-1]
    sag = .14
    wire = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, zt + (zt1 - zt) * t - sag * math.sin(math.pi * t))
            for t in (0, .25, .5, .75, 1)]
    m.tube("metal_dark", wire, .012, 4, METAL_D)
    for t0, wq, hq, col in s["cloth"]:
        t1 = min(t0 + wq / max(1e-6, math.dist((x0, y0), (x1, y1))), .98)
        za = zt + (zt1 - zt) * t0 - sag * math.sin(math.pi * t0) - .03
        zb = zt + (zt1 - zt) * t1 - sag * math.sin(math.pi * t1) - .03
        xa, ya = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0
        xb, yb = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1
        m.quad("fabric", (xa, ya, za), (xb, yb, zb), (xb, yb, zb - hq), (xa, ya, za - hq), color=col)


def _plot(m, s):
    x, y, ang = s["x"], s["y"], s["ang"]
    w, d = s["w"], s["d"]
    corners = _rect(x, y, ang, w, d)
    ring = corners + [corners[0]]
    # posts every ~2.2 m and two wire strands
    P = _resample(ring, 2.2)
    for px, py in P[:-1]:
        m.box("wood", (px, py, ground(px, py) + PLOT_H / 2 - .05), (.07, .07, PLOT_H), ang, WOOD)
    for hz in (.5, .95):
        m.tube("metal_dark", [(px, py, ground(px, py) + hz) for px, py in P], .009, 4, METAL_D, caps=False)
    # soil ridges across the plot
    c, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    n = len(s["ridges"])
    for k, lnf in s["ridges"]:
        off = (k - (n - 1) / 2) * 1.6
        rx, ry = x - s_ * off, y + c * off
        ll = w * lnf
        m.box("soil", (rx, ry, ground(rx, ry) + .05), (.5, ll, .17), ang + 90)
    if s["barrel"]:
        bx, by = x + c * w * .3, y + s_ * w * .3
        m.revolve("wood", [(0, 0), (.27, 0), (.3, .06), (.3, .82), (.26, .9), (0, .9)], (bx, by, ground(bx, by) - .02), 10, BARREL)


def _hut(m, x, y, ang):
    z = ground(x, y)
    pad = Polygon(_rect(x, y, ang, HUT_WH[0] + 1.8, HUT_WH[1] + 1.6))
    m.polygon("gravel", list(pad.exterior.coords)[:-1], z=lambda xs, ys: ground(xs, ys) + APRON_DZ)
    m.box("concrete", (x, y, z + HUT_WH[2] / 2 - .06), HUT_WH, ang, CONCRETE)
    m.box("concrete", (x, y, z + HUT_WH[2] + .04), (HUT_WH[0] + .3, HUT_WH[1] + .3, .12), ang, "#a9a59c")
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    u = HUT_WH[1] / 2 + .02                                     # door on the long side, 2 cm proud
    dx, dy = -s, c
    a = (x + dx * u - c * .35, y + dy * u - s * .35)
    b = (x + dx * u + c * .35, y + dy * u + s * .35)
    m.quad("metal_dark", (*a, z + .05), (*b, z + .05), (*b, z + 1.85), (*a, z + 1.85), color=METAL_D)


def _pad(m, x, y, ang, wh, mat="concrete"):
    m.polygon(mat, _rect(x, y, ang, *wh), z=lambda xs, ys: ground(xs, ys) + PAD_DZ)


# ---------------------------------------------------------------- entry points
def build(cell, m, lod):
    c = _ctx(cell)
    s = _spots(cell)
    r = rng(cell, "build")
    keepout = shapely.union_all(
        [Polygon(_rect(p["x"], p["y"], p["ang"], p["w"] + .5, p["d"] + .5)) for p in s["plots"]] +
        [Point(h[0], h[1]).buffer(2.0) for h in s["huts"]] +
        [Point(q[0], q[1]).buffer(.5) for ln in s["lines"] for q in ln["posts"]] +
        [Polygon(_rect(w_[0], w_[1], w_[2], WASTE_PAD[0] + .6, WASTE_PAD[1] + .6)) for w_ in s["waste"]])
    shapely.prepare(keepout)
    _paths(cell, m, r, c, keepout)
    _aprons(cell, m, c)
    for x, y, ang in s["benches"]: _pad(m, x, y, ang, BENCH_PAD)
    for x, y, ang in s["waste"]: _pad(m, x, y, ang, WASTE_PAD)
    if lod: return
    for ln in s["lines"]: _clothesline(m, ln)
    for p in s["plots"]: _plot(m, p)
    for x, y, ang in s["huts"]: _hut(m, x, y, ang)


def place(cell):
    s = _spots(cell)
    for x, y, rot in s["benches"]:
        yield "furniture/bench", x, y, ground(x, y) + PAD_DZ, rot, 1.0
    for x, y, rot in s["waste"]:
        yield "furniture/container", x, y, ground(x, y) + PAD_DZ, rot, 1.0
        c, s_ = math.cos(math.radians(rot + 90)), math.sin(math.radians(rot + 90))
        for k in (-1, 1):
            bx, by = x + c * k * .85, y + s_ * k * .85
            yield "furniture/bin_steel", bx, by, ground(bx, by) + PAD_DZ, rot, .95
    for x, y, k in s["fruit"]:
        yield "trees/fruit", x, y, ground(x, y), rng(x, y, "rot").uniform(0, 360), k
    for x, y, k in s["shrub"]:
        yield "trees/shrub", x, y, ground(x, y), rng(x, y, "rot").uniform(0, 360), k
    for x, y, k in s["thuja"]:
        yield "trees/thuja", x, y, ground(x, y), rng(x, y, "rot").uniform(0, 360), k
    for name, x, y, rot in s["cars"]:
        yield f"vehicles/{name}", x, y, ground(x, y) + .02, rot, 1.0