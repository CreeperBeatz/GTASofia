"""c10_17 - Serdika south: the old plaster-house quarter of Mladezhka iskra and Osvobozhdenie,
the restaurant row by the tram, the SBRdTSP clinic, the Bulstrad office, the new 2000s flats in
the south and two garage colonies.

What this file adds on top of the shared modules:
  - worn gravel / slab paths from the pavement to every front door, with a slab apron
  - gravel driveways from the lanes to the garage doors, clothes lines behind the garages
  - tilled plots and dry-grass patches in the yards
  - parasol terraces for the three restaurants on the pavement in front of them
  - a paved entrance walk and two benches for the clinic, a price totem by the fuel canopy
  - fruit trees, thuja and shrubs of the private gardens; bike racks by the new flats
Nothing in the traffic lanes, nothing inside the buildings: every flat surface is draped
corner-by-corner on the ground, every tall thing is kept clear of ALL building footprints.
"""
import math, functools
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.strtree import STRtree
from shapely.ops import nearest_points
from ks import D, ground, rng, kit, surfaces
from ks import roads as R

CELL = "c10_17"
PATH_DZ = .09          # above the yard surface (0.06), below the pavement (0.13)
YARD_DZ = .075
GRAVEL, SLAB = "#b7ac97", "#b9b4a8"
CLOTH = ["#c8c2b4", "#8a97a0", "#a8524a", "#d9d2c0", "#5c6a72", "#7a8a6a", "#b08a5a"]
PARASOL = ["#a8524a", "#5c6a72", "#7a8a6a", "#b0805a"]
EAT = ("w371794420", "w371794422", "w371794427")


# ---------------------------------------------------------------- cached cell facts
@functools.lru_cache(None)
def _facts():
    bx = D.cells[CELL]["bounds"]
    box = SBox(*bx)
    near = box.buffer(30)
    RL = []
    for r in R.drivable():
        if not r.get("tunnel") and not r.get("bridge"):
            L = LineString([p[:2] for p in r["pts"]])
            if L.intersects(near): RL.append((L, r["width"] / 2))
    tree = STRtree([L for L, _ in RL])
    lane = shapely.union_all([L.buffer(w - .1, cap_style=2) for L, w in RL]) if RL else Point(1e9, 1e9)
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.in_cell("buildings", CELL)] +
                           [b.poly().buffer(-.3) for b in D.buildings if b["cell"] != CELL and Polygon(b["ring"]).intersects(near)])
    sf = surfaces(CELL) or {}
    pave = shapely.union_all([sf[k] for k in ("pavement", "path_paved") if sf.get(k) is not None])
    bed = sf.get("tram_bed") or Point(1e9, 1e9)
    shapely.prepare(lane); shapely.prepare(hs); shapely.prepare(pave); shapely.prepare(bed)
    recs = []
    for b in D.in_cell("buildings", CELL):
        P = Polygon(b["ring"])
        c = np.asarray(P.centroid.coords[0])
        i = int(np.ravel(tree.query_nearest(Point(c)))[0])
        L, hw = RL[i]
        pr = L.interpolate(L.project(Point(c)))
        rec = dict(b=b, P=P, c=c, road=L, hw=hw, rp=np.asarray([pr.x, pr.y]), dist=shapely.distance(L, P))
        recs.append(rec)
    return dict(box=box, lane=lane, hs=hs, pave=pave, bed=bed, recs=recs,
                roads=[L for L, _ in RL])


def _front(b, road=None):
    es = [e for e in (b.get("edges") or []) if e.get("party", 0) < .5] or b.get("edges") or []
    if not es: return None
    Rr = b["ring"]
    def mid_normal(e):
        i = e["i"]; p, q = np.asarray(Rr[i], float), np.asarray(Rr[(i + 1) % len(Rr)], float)
        n = np.asarray(e.get("normal") or [q[1] - p[1], p[0] - q[0]], float); n = n / (np.linalg.norm(n) or 1)
        return (p + q) / 2, n
    if road is not None:
        e = min(es, key=lambda e: road.distance(Point(*mid_normal(e)[0])) - .35 * e["len"])
    else:
        e = max(es, key=lambda e: e["len"] * (2.2 if e.get("road_dist", 99) < 20 else 1.4 if "road_dist" in e else 1))
    m, n = mid_normal(e)
    return m + n * .55, n


def _strip(m, pts, width, dz, mat, color):
    P = np.asarray(pts, float)
    w2 = width / 2
    for a, b in zip(P[:-1], P[1:]):
        d = b - a; l = np.hypot(*d)
        if l < .05: continue
        u = d / l; n = np.array([-u[1], u[0]]) * w2
        za, zb = ground(*(a - n)) + dz, ground(*(b - n)) + dz
        zc, zd = ground(*(b + n)) + dz, ground(*(a + n)) + dz
        m.quad(mat, (*tuple(a - n), za), (*tuple(b - n), zb), (*tuple(b + n), zc), (*tuple(a + n), zd), color)


def _blob(r, cx, cy, rad, n=9):
    a0 = r.random() * 6.28
    return [(cx + rad * (1 + .35 * (r.random() - .5)) * math.cos(a0 + 6.283 * k / n),
             cy + rad * (1 + .35 * (r.random() - .5)) * math.sin(a0 + 6.283 * k / n)) for k in range(n)]


def _clear(pts, box, lane, hs, gap, lanes=True, caps=2):
    g = LineString(pts).buffer(gap, cap_style=caps, join_style=2)
    if not box.buffer(-1.5).contains(g): return False
    if g.intersects(hs): return False
    return not (lanes and g.intersects(lane))


def _free(x, y, box, lane, hs, pave, bed, gap=.9, need_pave=False, lane_gap=None):
    p = Point(x, y)
    if not box.buffer(-2).contains(p): return False
    if lane.distance(p) < (gap if lane_gap is None else lane_gap) or shapely.distance(hs, p) < gap: return False
    if shapely.distance(bed, p) < 1.0: return False
    if need_pave and not shapely.covers(pave, p): return False
    return True


def _face_road(x, y, roads):
    best, bd = None, 1e18
    for L in roads:
        q = nearest_points(Point(x, y), L)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd: bd, best = d, (q.x, q.y)
    if best is None: return 0.0
    return math.degrees(math.atan2(best[1] - y, best[0] - x))


# ---------------------------------------------------------------- small things
def _parasol_set(m, x, y, ang, r):
    zg = ground(x, y)
    m.tube("metal_dark", [(x, y, zg), (x, y, zg + 2.45)], .035, 5, "#4c4f52")
    m.box("metal_dark", (x, y, zg + .02), (.42, .42, .04), ang, "#4c4f52")
    col = r.choice(PARASOL)
    for k in range(8):
        a0, a1 = 6.283 * k / 8, 6.283 * (k + 1) / 8
        m.tri("fabric", [x, y, zg + 2.52,
                         x + 1.35 * math.cos(a0), y + 1.35 * math.sin(a0), zg + 2.18,
                         x + 1.35 * math.cos(a1), y + 1.35 * math.sin(a1), zg + 2.18], color=col)
    m.box("wood", (x, y, zg + .74), (.72, .72, .04), ang, "#8a7355")
    m.tube("metal_dark", [(x, y, zg), (x, y, zg + .72)], .04, 5, "#4c4f52")
    for s in (-1, 1):
        cx, cy = x + math.cos(math.radians(ang)) * .78 * s, y + math.sin(math.radians(ang)) * .78 * s
        m.box("wood", (cx, cy, zg + .23), (.4, .4, .46), ang + 90 * s, r.choice(["#8a7355", "#6a6e6c"]))


def _totem(m, x, y, ang, r):
    zg = ground(x, y)
    m.box("concrete", (x, y, zg + .06), (.5, .5, .12), ang, "#a5a199")
    m.box("metal_dark", (x, y, zg + 1.7), (.16, .16, 3.4), ang, "#565a5c", bottom=False)
    m.box("flat", (x, y, zg + 3.0), (1.15, .12, 1.5), ang, r.choice(["#b0563c", "#5c6a72", "#7a8a6a"]))
    m.box("flat", (x, y, zg + 3.0), (1.0, .16, 1.32), ang, "#d9d5c8", bottom=False)


def _clothesline(m, v, t, r):
    F = _facts()
    if not _clear([v - t * 2.6, v + t * 2.6], F["box"], F["lane"], F["hs"], .4): return
    zg = ground(*v)
    for sg in (-1, 1):
        p = v + t * sg * 2.4
        m.box("wood", (p[0], p[1], zg + 1.15), (.08, .08, 2.3), 0, "#7a6248")
    zt = zg + 2.22
    m.tube("metal_dark", [(*(v - t * 2.4), zt), (*(v + t * 2.4), zt)], .012, 3)
    for k2 in range(r.randint(2, 4)):
        u = r.uniform(-1.8, 1.8); hh = r.uniform(.9, 1.3); wd = r.uniform(.55, .85)
        col = CLOTH[r.randrange(len(CLOTH))]
        p0, p1 = v + t * u, v + t * (u + wd)
        m.quad("fabric", (*p0, zt - .03), (*p1, zt - .03), (*p1, zt - .03 - hh), (*p0, zt - .03 - hh), col)
        m.quad("fabric", (*p1, zt - .03), (*p0, zt - .03), (*p0, zt - .03 - hh), (*p1, zt - .03 - hh), col)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    F = _facts(); box, lane, hs, pave, bed = F["box"], F["lane"], F["hs"], F["pave"], F["bed"]
    for rec in F["recs"]:
        b, P, c = rec["b"], rec["P"], rec["c"]
        r = rng(b["id"], "yard")
        k = b.get("kind"); area = b["area"]
        garage = k in ("garage", "shed", "warehouse")
        fr = _front(b, rec["road"])
        if fr is None: continue
        door, nrm = fr
        door = np.asarray(door, float); nrm = np.asarray(nrm, float)
        tng = np.array([-nrm[1], nrm[0]])
        # ---- front path (houses, shops, clinic)
        if not garage and rec["hw"] + 1.6 < rec["dist"] < 30:
            dirn = door - rec["rp"]; dirn /= np.linalg.norm(dirn) or 1
            curb = rec["rp"] + dirn * (rec["hw"] + .3)
            lat = np.array([-dirn[1], dirn[0]])
            mid = (door + curb) / 2 + lat * r.uniform(-.9, .9)
            pts = [curb, mid, door]
            clinic = b["id"] == "w167325078"
            slab = clinic or r.random() < .35
            wid = 1.7 if clinic else (1.25 if slab else 1.1)
            if _clear(pts, box, lane, hs, wid * .6, lanes=False):
                mat, col = ("paving_slab", SLAB) if slab else ("gravel", GRAVEL)
                seg = 2.5 if lod else 2.0
                Ls = LineString(pts); s = np.r_[0, np.cumsum(np.hypot(*np.diff(np.asarray(Ls.coords), axis=0).T))]
                n = max(2, int(s[-1] / seg) + 1); ss = np.linspace(0, s[-1], n)
                PP = np.column_stack([np.interp(ss, s, np.asarray(Ls.coords)[:, 0]), np.interp(ss, s, np.asarray(Ls.coords)[:, 1])])
                _strip(m, PP, wid, PATH_DZ, mat, col)
                if not clinic:
                    za, zb = door - tng * .8 - nrm * .5, door + tng * .8 - nrm * .5
                    zc, zd = door + tng * .8 + nrm * .6, door - tng * .8 + nrm * .6
                    m.quad("paving_slab", (*tuple(za), ground(*za) + PATH_DZ + .02), (*tuple(zb), ground(*zb) + PATH_DZ + .02),
                           (*tuple(zc), ground(*zc) + PATH_DZ + .02), (*tuple(zd), ground(*zd) + PATH_DZ + .02), SLAB)
                if lod == 0 and not clinic and r.random() < .5 and rec["dist"] > rec["hw"] + 3.1:
                    base = curb + dirn * r.uniform(.9, 1.5)
                    for sg in (-1, 1):
                        if r.random() < .3: continue
                        p0 = base + tng * sg * 1.15; p1 = base + tng * sg * r.uniform(2.6, 4.2)
                        pp = [p0 + dirn * r.uniform(-.25, .25), p1]
                        if not _clear(pp, box, lane, hs, 1.0, caps=1): continue
                        zz = [ground(*p) + .05 for p in pp]
                        kit.hedge(m, np.array(pp), zz, r.uniform(.8, 1.05), lod, rng(b["id"], "hedge", sg))
        # ---- driveway to garages
        elif garage and rec["dist"] < 26:
            dirn = c - rec["rp"]; dirn /= np.linalg.norm(dirn) or 1
            curb = rec["rp"] + dirn * (rec["hw"] + .3)
            inter = P.exterior.intersection(LineString([tuple(c), tuple(rec["rp"])]))
            pts_ = [tuple(g.coords[0]) for g in shapely.get_parts(inter)] if not inter.is_empty else []
            stop = min(pts_, key=lambda p: np.hypot(p[0] - rec["rp"][0], p[1] - rec["rp"][1])) if pts_ else c - dirn * 4
            stop = np.asarray(stop, float) - dirn * 1.4
            pts = [curb, (curb + stop) / 2 + np.array([-dirn[1], dirn[0]]) * r.uniform(-.8, .8), stop]
            if _clear(pts, box, lane, hs, 1.55, lanes=False):
                _strip(m, pts, 3.0, .08, "gravel", GRAVEL)
            if lod == 0 and r.random() < .5:
                v = c - nrm * r.uniform(3.2, 5.0)
                _clothesline(m, v, tng, r)
        # ---- garden colour
        away = -nrm
        if not garage and r.random() < .2 and area > 60:
            v = c + away * r.uniform(7, 13) + tng * r.uniform(-5, 5)
            g = Polygon(_blob(r, v[0], v[1], r.uniform(2.4, 3.8))) & box.buffer(-2)
            if g.area > 6 and not g.intersects(hs) and not g.intersects(lane) and shapely.distance(g, rec["road"]) > rec["hw"] + 1:
                m.shape("soil", g, ground(*v) + YARD_DZ, "#6d5844" if r.random() < .5 else "#7a6248")
        if r.random() < .3:
            v = c + away * r.uniform(4, 12) + tng * r.uniform(-6, 6)
            g = Polygon(_blob(r, v[0], v[1], r.uniform(1.6, 3.2), 8)) & box.buffer(-2)
            if g.area > 3 and not g.intersects(hs) and not g.intersects(lane):
                m.shape("grass_dry", g, ground(*v) + YARD_DZ, "#c9bd8a" if r.random() < .5 else "#bfae7e")
        # ---- clothes line in the back garden of a house
        if lod == 0 and not garage and r.random() < .25 and area > 60:
            v = c + away * r.uniform(6, 11)
            _clothesline(m, v, tng, r)
        # ---- restaurant terraces on the pavement in front
        if b["id"] in EAT and lod == 0:
            rt = rng(b["id"], "terrace")
            for off in (1.6, 2.6, 3.6, 4.8):            # first paved spot clear of the lane
                v = door + nrm * off
                if not _free(v[0], v[1], box, lane, hs, pave, bed, gap=.6, need_pave=True, lane_gap=.1): continue
                for s in (-1.7, 0, 1.7):
                    w2 = v + tng * (s + rt.uniform(-.3, .3))
                    if _free(w2[0], w2[1], box, lane, hs, pave, bed, gap=.6, need_pave=True, lane_gap=.1):
                        _parasol_set(m, w2[0], w2[1], math.degrees(math.atan2(nrm[1], nrm[0])), rt)
                break
        # ---- fuel canopy: price totem + bin at the kerb side
        if b["id"] == "w167325055" and lod == 0:
            dirn = c - rec["rp"]; dirn /= np.linalg.norm(dirn) or 1
            v = rec["rp"] + dirn * (rec["hw"] + 2.2) + tng * 3.6
            if _free(v[0], v[1], box, lane, hs, pave, bed, gap=.7):
                _totem(m, v[0], v[1], _face_road(v[0], v[1], F["roads"]), rng(b["id"], "totem"))
            v2 = v + tng * -1.5 + dirn * 1.0
            if _free(v2[0], v2[1], box, lane, hs, pave, bed, gap=.6):
                m.box("metal_dark", (v2[0], v2[1], ground(v2[0], v2[1]) + .35), (.42, .42, .7), 0, "#5c6a5e")


# ---------------------------------------------------------------- place
def place(cell):
    F = _facts(); box, lane, hs, pave, bed = F["box"], F["lane"], F["hs"], F["pave"], F["bed"]
    def ok(x, y, gap=1.2):
        p = Point(x, y)
        return box.buffer(-3).contains(p) and lane.distance(p) > 1.0 \
            and shapely.distance(hs, p) > gap and shapely.distance(bed, p) > 1.0
    for rec in F["recs"]:
        b, c = rec["b"], rec["c"]
        r = rng(b["id"], "garden")
        k = b.get("kind"); area = b["area"]
        if k in ("garage", "shed", "warehouse"): continue
        fr = _front(b, rec["road"]); nrm = np.asarray(fr[1], float) if fr else np.array([0.0, 1.0])
        away = -nrm; tng = np.array([-nrm[1], nrm[0]])
        big = area > 90
        n = r.choices([0, 1, 2], [.5, .38, .12])[0] if big else r.choices([0, 1], [.7, .3])[0]
        for _ in range(n):
            v = c + away * r.uniform(5, 14) + tng * r.uniform(-7, 7)
            x, y = round(float(v[0]), 2), round(float(v[1]), 2)
            if not ok(x, y): continue
            yield "trees/fruit", x, y, round(ground(x, y) + .06, 2), round(r.random() * 360), round(r.uniform(3.4, 5.2) / 5.5, 2)
        if big and r.random() < .3:
            v = c + away * r.uniform(6, 14) + tng * r.uniform(-8, 8)
            x, y = round(float(v[0]), 2), round(float(v[1]), 2)
            if ok(x, y):
                yield "trees/thuja", x, y, round(ground(x, y) + .06, 2), round(r.random() * 360), round(r.uniform(.8, 1.2), 2)
        if r.random() < .18:
            v = c + away * r.uniform(4, 10) + tng * r.uniform(-6, 6)
            x, y = round(float(v[0]), 2), round(float(v[1]), 2)
            if ok(x, y):
                yield "trees/shrub", x, y, round(ground(x, y) + .06, 2), round(r.random() * 360), round(r.uniform(.8, 1.3), 2)
    # benches for the clinic entrance, bike racks by the office and the new flats
    rb = rng("c10_17", "clinic")
    for (cx_, cy_) in ((318, 1824), (331, 1823)):
        if ok(cx_, cy_, gap=1.5):
            rot = _face_road(cx_, cy_, F["roads"]) + rb.uniform(-8, 8)
            yield "furniture/bench", cx_, cy_, round(ground(cx_, cy_) + .13, 2), round(rot, 1), 1.0
    rk = rng("c10_17", "racks")
    for (rx, ry) in ((317, 1924), (266, 1980), (301, 1983)):
        x, y = round(rx + rk.uniform(-.6, .6), 2), round(ry + rk.uniform(-.6, .6), 2)
        if ok(x, y, gap=1.0):
            rot = _face_road(x, y, F["roads"]) + rk.uniform(-8, 8)
            yield "furniture/bike_rack", x, y, round(ground(x, y) + .13, 2), round(rot, 1), 1.0