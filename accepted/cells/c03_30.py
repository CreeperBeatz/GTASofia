"""c03_30 (_Moderno predgradie, the south-west corner by Сливница): the church of
св. Илия-ish quarter, the ДГ №95 „Омайниче“ yard, blk 170's courtyard.

The church record (kind "religious") is not dispatched to the church archetype, so
the override renders it as a plain two-floor gabled public hall; this file adds the
one thing that makes it read as a church from every street: an octagonal drum, a
verdigris dome and a cross standing on the ridge. Around it: the pale precast-panel
fence of the kindergarten with its two gates, worn tracks from the bus stop and the
 entrances to blk 170, and clothes lines in two house gardens.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, Mesh, ground, rng, roads, surfaces
from parts.roofs import pitched_roof
from signs import sign_uv

CELL = "c03_30"
CHURCH_ID = "w501073355"
CHURCH_H = 8.5          # the "height" override of w501073355 in gen/overrides/c03_30.json
COPPER = "#5d9484"
FENCE_COL = "#a9b0a1"   # faded sage of the precast kindergarten panels
FENCE_TINTS = ("#aab1a2", "#a2aa9c", "#b0b5a8", "#9ba396")
PATH_DZ = 0.09
LAUNDRY = ("#b9c0c6", "#c9c2b0", "#a8b2ae", "#c4b8a8", "#9fb0ba")


# ---------------------------------------------------------------- helpers (copied, cells stand alone)
def _edge_pt(b, ei, at=None, out=2.0):
    ring = [tuple(p[:2]) for p in b.ring]
    i = ei % len(ring); p = np.array(ring[i], float); q = np.array(ring[(i + 1) % len(ring)], float)
    d = q - p; L = float(np.hypot(*d))
    if L < 1e-6: return p + np.array([out, 0.0]), np.array([1.0, 0.0])
    n = np.array([d[1], -d[0]]) / L
    a = L / 2 if at is None else min(max(at, 0.6), L - 0.6)
    return p + d / L * a + n * out, d / L


def _road_spot(pt, rad=40.0):
    best = None
    p = Point(pt)
    for r in roads.drivable():
        L = roads.line(r)
        if not L.intersects(sbox(pt[0] - rad, pt[1] - rad, pt[0] + rad, pt[1] + rad)): continue
        d = L.distance(p)
        if d < rad and (best is None or d < best[0]): best = (d, L.interpolate(L.project(p)))
    return None if best is None else (best[1].x, best[1].y)


def _free(sf, bx):
    keys = ("building", "carriageway", "pavement", "path_paved", "path_unpaved", "parking",
            "playground", "water", "cut", "tram_bed", "pitch", "bare", "industrial", "wood")
    parts = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    g = shapely.union_all(parts) if parts else Point(1e9, 1e9)
    return g.intersection(sbox(bx[0] - 1.5, bx[1] - 1.5, bx[2] + 1.5, bx[3] + 1.5))


def _track(m, free, clip, pts, w, r):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1, quad_segs=3).difference(free).intersection(clip)
    for q in getattr(g, "geoms", [g]):
        if q.geom_type == "Polygon" and q.area > 0.6:
            m.drape("gravel", q, PATH_DZ, 2.0, "#d9d3c5")


# ---------------------------------------------------------------- the church on the ridge
def _church_dome(m):
    b = D.by_id[CHURCH_ID]
    poly = shapely.Polygon(b.ring)
    rc = np.array(poly.minimum_rotated_rectangle.exterior.coords)
    e0, e1 = rc[1] - rc[0], rc[2] - rc[1]
    dims = [float(np.hypot(*e0)), float(np.hypot(*e1))]
    zg, z1 = b.zg, b.zg + CHURCH_H
    # the same pitch the gabled roof of the override gets (gen/arch/public.py block())
    tol = max(6.5, .35 * CHURCH_H + 3.5)
    Dw = min(dims) / 2 + .45
    pitch = 30.0
    tmax = tol / (Dw * 4 / 3.4)
    if math.tan(math.radians(pitch)) > tmax:
        pitch = max(10.0, math.degrees(math.atan(tmax * .97)))

    class _Mass:                                   # what parts.roofs needs, nothing more
        ring, holes = list(b.ring), list(b.holes or [])
        box = dims

    probe = Mesh()
    ridge = pitched_roof(probe, _Mass(), z1, 0, rng(CHURCH_ID, "ridge"), "gabled", pitch, .45, "#7d8286")
    pr = np.array(rc[:-1]); u = e0 if dims[0] >= dims[1] else e1
    u = u / np.linalg.norm(u)
    if u[0] < 0: u = -u
    v = np.array([-u[1], u[0]])
    if v[1] < 0: v = -v
    c = pr.mean(0)
    cx, cy = float(c @ u * u[0] + c @ v * v[0]), float(c @ u * u[1] + c @ v * v[1])
    zr = float(ridge)

    R = 2.25                                                     # drum radius: reads over the 30 m ridge
    oct_ring = [(cx + R * math.cos(math.radians(22.5 + 45 * k)), cy + R * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    m.prism("plaster", oct_ring, zr - .9, zr + 1.9, color="#e6dfcb")
    # a tall window slit on every other drum face (face centres, not corners) so the cupola is not blank
    apo = R * math.cos(math.radians(22.5))
    for k in (0, 2, 4, 6):
        a = math.radians(45 + 45 * k)                              # outward normal of face k
        wx, wy = cx + (apo + .03) * math.cos(a), cy + (apo + .03) * math.sin(a)
        m.box("glass", (wx, wy, zr + .9), (.06, .55, 1.15), math.degrees(a), "#3d4c58")
    corn = [(cx + (R + .18) * math.cos(math.radians(22.5 + 45 * k)), cy + (R + .18) * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    m.prism("plaster", corn, zr + 1.9, zr + 2.1, color="#ded5bf")
    m.revolve("metal", [(2.42, 0), (2.36, .25), (2.16, .78), (1.86, 1.34), (1.42, 1.92), (.88, 2.42), (.42, 2.74), (0, 2.9)],
              (cx, cy, zr + 2.1), 16, COPPER)
    m.revolve("metal", [(.12, 2.9), (.16, 3.0), (.1, 3.12), (0, 3.2)], (cx, cy, zr + 2.1), 8, COPPER)
    m.tube("metal_dark", [(cx, cy, zr + 5.1), (cx, cy, zr + 6.35)], .035, 5, "#4c5054")
    m.tube("metal_dark", [(cx - .3 * v[0], cy - .3 * v[1], zr + 5.9), (cx + .3 * v[0], cy + .3 * v[1], zr + 5.9)], .03, 5, "#4c5054")


# ---------------------------------------------------------------- the kindergarten fence
def _kindergarten_fence(m):
    a = [x for x in D.areas if x["id"] == "w501073353"]
    if not a: return
    poly = shapely.Polygon(a[0]["ring"])
    ring = list(poly.exterior.coords)[:-1]
    per = poly.length
    n = max(8, round(per / 2.5))
    step = per / n
    # two gates: the closest fence points to the street side (east of the Динчев bend)
    # and to the east street by the modern block
    g1 = poly.exterior.interpolate(poly.exterior.project(Point(-1145, 4404)))
    g2 = poly.exterior.interpolate(poly.exterior.project(Point(-1081, 4470)))
    gates = [(Point(g1.x, g1.y), g1), (Point(g2.x, g2.y), g2)]
    posts = []
    for k in range(n):
        s = k * step
        p = poly.exterior.interpolate(s)
        if any(p.distance(g) < 1.7 for g, _ in gates): continue
        posts.append((s, p.x, p.y))
    r = rng("c03_30", "kdg fence")
    for i, (s0, x0, y0) in enumerate(posts):
        s1, x1, y1 = posts[(i + 1) % len(posts)]
        if (s1 - s0) % per > 3.6: continue                    # the gate gap: no panel across it
        L = math.hypot(x1 - x0, y1 - y0)
        if L < .4: continue
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        zg = ground(mx, my)
        rot = math.degrees(math.atan2(y1 - y0, x1 - x0))
        m.box("plaster", (mx, my, zg + .82), (L - .16, .07, 1.6), rot, r.choice(FENCE_TINTS))
    for s, x, y in posts:
        zg = ground(x, y)
        m.box("concrete", (x, y, zg + .88), (.16, .16, 1.96), 0.0, "#9d9a90")
    # the gate sign, hung across the first gap on the street side
    (g, gp), = gates[:1]
    s_g = poly.exterior.project(g)                                  # tangent at the gate
    pts = poly.exterior.interpolate(np.linspace(max(s_g - 4, 0), s_g + 4, 9))
    t = np.array([pts[-1].x - pts[0].x, pts[-1].y - pts[0].y]); t /= (np.linalg.norm(t) or 1)
    nrm = np.array([t[1], -t[0]])                              # outward (ring is counter-clockwise)
    if nrm @ np.array([g.x - poly.centroid.x, g.y - poly.centroid.y]) < 0: nrm = -nrm
    zg = ground(g.x, g.y)
    a0 = (g.x - t[0] * 1.15 + nrm[0] * .05, g.y - t[1] * 1.15 + nrm[1] * .05)
    a1 = (g.x + t[0] * 1.15 + nrm[0] * .05, g.y + t[1] * 1.15 + nrm[1] * .05)
    m.quad("plaster", (*a0, zg + 1.72), (*a1, zg + 1.72), (*a1, zg + 2.14), (*a0, zg + 2.14), "#e8e4da")
    uv = sign_uv("ДГ №95 „Омайниче“")
    m.quad("sign", (*a0, zg + 1.76), (*a1, zg + 1.76), (*a1, zg + 2.1), (*a0, zg + 2.1), uv=uv)
    for sgn in (-1, 1):
        x, y = g.x + t[0] * 1.3 * sgn, g.y + t[1] * 1.3 * sgn
        m.box("concrete", (x, y, ground(x, y) + 1.1), (.14, .14, 2.3), 0.0, "#9d9a90")


# ---------------------------------------------------------------- clothes lines
def _clothes_line(m, b, ei, r):
    ring = [tuple(p[:2]) for p in b.ring]
    i = ei % len(ring); p = np.array(ring[i], float); q = np.array(ring[(i + 1) % len(ring)], float)
    d = q - p; L = float(np.hypot(*d))
    if L < 4.0: return
    n = np.array([d[1], -d[0]]) / L
    a = p + d / L * min(1.2, L * .2) + n * (2.4 + .8 * r.random())
    bpt = a + d / L * min(L * .55, 6.5)
    if roads.in_lane(*a, .4) or roads.in_lane(*bpt, .4): return
    if b.poly().contains(Point(a)) or b.poly().contains(Point(bpt)): return
    za, zb = ground(*a), ground(*bpt)
    H = 2.05
    for pt, z in ((a, za), (bpt, zb)):
        m.tube("wood", [(pt[0], pt[1], z - .05), (pt[0], pt[1], z + H)], .05, 6, "#8a7050")
    for h in (1.9, 1.66):
        m.tube("metal_dark", [(a[0], a[1], za + h), (bpt[0], bpt[1], zb + h)], .016, 4, "#5a5e60")
    for k in range(r.randint(2, 4)):
        t = (k + .5 + r.uniform(-.2, .2)) / 3.5
        if not 0.05 < t < 0.95: continue
        x, y = a + (bpt - a) * t
        z = za + (zb - za) * t + 1.56
        m.box("plastic", (x, y, z), (.34 + .3 * r.random(), .03, .62),
              math.degrees(math.atan2(d[1], d[0])) + r.uniform(-6, 6), r.choice(LAUNDRY))


# ---------------------------------------------------------------- geometry
def build(cell, m, lod):
    if lod != 0: return
    sf = surfaces(cell)
    bx = D.cells[cell]["bounds"]
    clip = sbox(bx[0] - 1.5, bx[1] - 1.5, bx[2] + 1.5, bx[3] + 1.5)
    free = _free(sf, bx)
    r = rng(cell, "tracks")

    _church_dome(m)
    _kindergarten_fence(m)

    # ---- worn tracks: the kindergarten gate down to the Динчев kerb by the bus stop,
    #      entrances of blk 170 and of the church -> their street
    _track(m, free, clip, [(-1141.5, 4408.5), (-1152, 4412), (-1163, 4415.5), (-1172, 4417.5)], 1.6, r)
    b170 = D.by_id["w207578041"]
    for ei, at in ((2, 8.1), (2, 26.9), (2, 49.7), (11, 5.1), (11, 27.2)):
        pt, _d = _edge_pt(b170, ei, at, 2.0)
        s = _road_spot(pt, 30.0)
        if s and math.hypot(s[0] - pt[0], s[1] - pt[1]) > 3:
            mid = (pt + np.array(s)) / 2 + np.array([r.uniform(-1, 1), r.uniform(-1, 1)])
            _track(m, free, clip, [pt, mid, s], r.uniform(1.3, 1.7), r)
    ch = D.by_id[CHURCH_ID]
    pt, _d = _edge_pt(ch, ch.main_edge()["i"], out=2.0)
    s = _road_spot(pt, 35.0)
    if s: _track(m, free, clip, [pt, s], 1.8, r)

    for bid in ("w26672144", "w26666606"):
        b = D.by_id[bid]
        _clothes_line(m, b, b.main_edge()["i"], rng(bid, "line"))


# ---------------------------------------------------------------- props
def _bench_z(sf, x, y):
    for k in ("pavement", "path_paved"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return ground(x, y) + 0.13
    return ground(x, y) + 0.03


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "benches")
    for dx, dy, rot in ((2.6, 1.9, -144.0), (-2.6, -1.9, 36.0)):     # by the bus stop on Динчев
        x, y = -1176.0 + dx, 4418.0 + dy
        if not roads.in_lane(x, y, .3):
            yield "furniture/bench_iron" if r.random() < .5 else "furniture/bench", x, y, _bench_z(sf, x, y), rot + r.uniform(-3, 3), 1.0
    x, y = -1137.5, 4412.5                                           # inside the kindergarten gate
    yield "furniture/bench_iron_flat", x, y, _bench_z(sf, x, y), -133.0, 1.0
    yield "furniture/bin_steel", -1144.5, 4410.8, _bench_z(sf, -1144.5, 4410.8), 20.0, 1.0
    b170 = D.by_id["w207578041"]                                      # blk 170, middle entrance
    pt, d = _edge_pt(b170, 2, 26.9, 3.2)
    x, y = pt + d * 0 + np.array([-d[1], d[0]]) * 1.2
    yield "furniture/bench", x, y, _bench_z(sf, x, y), math.degrees(math.atan2(-d[0], -d[1])) + r.uniform(-4, 4), 1.0