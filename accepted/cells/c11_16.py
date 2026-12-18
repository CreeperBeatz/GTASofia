"""c11_16 - Serdika west: panel estate blk.7/8/9 by bul Avstriya-Adjikaider, old Serdika
east along bul Geshov: plaster houses, the SKYY-96 cafe, the garage colony on Cani Ginchev,
the fuel station, the canal in the south-west and two mapped billboards nobody draws yet.

What this file adds on top of the shared modules:
  - worn gravel / slab paths from the pavement to every front door, with a slab apron
  - gravel driveways from the service lanes to the garage doors
  - clothes lines between the garages, tilled plots and dry-grass patches in the yards
  - two blank billboard frames at the mapped points, facing their road
  - a price totem by the fuel
  - fruit trees, thuja and shrubs of the private gardens (place); a bench by the canal,
    bike racks by the panel blocks (place)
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

CELL = "c11_16"
PATH_DZ = .09          # above the yard surface (0.06), below the pavement (0.13)
YARD_DZ = .075
GRAVEL, SLAB = "#b7ac97", "#b9b4a8"
CLOTH = ["#c8c2b4", "#8a97a0", "#a8524a", "#d9d2c0", "#5c6a72", "#7a8a6a", "#b08a5a"]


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
    water = sf.get("water") or Point(1e9, 1e9)
    shapely.prepare(lane); shapely.prepare(hs); shapely.prepare(pave); shapely.prepare(water)
    recs = []
    for b in D.in_cell("buildings", CELL):
        P = Polygon(b["ring"])
        c = np.asarray(P.centroid.coords[0])
        i = int(np.ravel(tree.query_nearest(Point(c)))[0])
        L, hw = RL[i]
        pr = L.interpolate(L.project(Point(c)))
        rec = dict(b=b, P=P, c=c, road=L, hw=hw, rp=np.asarray([pr.x, pr.y]), dist=shapely.distance(L, P))
        recs.append(rec)
    return dict(box=box, lane=lane, hs=hs, pave=pave, water=water, recs=recs,
                roads=[L for L, _ in RL])


def _front(b, road=None):
    """The edge that faces the street and the door point in front of it, with the outward normal."""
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
    """Flat strip of quads along a polyline, every corner draped on the ground + dz."""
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


def _free(x, y, box, lane, hs, pave, water, gap=.9, need_pave=False, lane_gap=None):
    """A standing spot: inside the cell, clear of lanes, buildings and the canal; on the
    pavement when need_pave. lane_gap relaxes the lane test (terrace tables stand on the
    pavement even where it hugs the kerb)."""
    p = Point(x, y)
    if not box.buffer(-2).contains(p): return False
    if lane.distance(p) < (gap if lane_gap is None else lane_gap) or shapely.distance(hs, p) < gap: return False
    if shapely.distance(water, p) < 1.2: return False
    if need_pave and not shapely.covers(pave, p): return False
    return True


def _face_road(x, y, roads):
    """degrees from (x, y) towards the nearest road line (any road, not only the ones
    tied to a building - a billboard faces the boulevard, not a service lane behind it)"""
    best, bd = None, 1e18
    for L in roads:
        q = nearest_points(Point(x, y), L)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd: bd, best = d, (q.x, q.y)
    if best is None: return 0.0
    return math.degrees(math.atan2(best[1] - y, best[0] - x))


# ---------------------------------------------------------------- small things
def _billboard(m, x, y, dth, r):
    """Blank roadside billboard at a mapped point: two posts, a panel and back ribs.
    dth = degrees towards the nearest road: the clean face looks at it, the ribs are behind.
    No brands - the maps do not say what was on it."""
    zg = ground(x, y)
    ang = dth + 90                                      # panel long axis, across the sight line
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    fx, fy = math.cos(math.radians(dth)), math.sin(math.radians(dth))
    col = r.choice(["#c9c5ba", "#b9bdba", "#c4c0b0"])
    for s in (-1, 1):                                   # posts along the panel width
        px, py = x + ca * 1.55 * s, y + sa * 1.55 * s
        m.box("metal_dark", (px, py, zg + 1.85), (.15, .15, 3.7), ang, "#565a5c", bottom=False)
    m.box("flat", (x, y, zg + 4.55), (3.5, .14, 1.95), ang, col)           # the panel
    for s in (-1.1, 0, 1.1):                            # ribs and walkway on the back
        m.box("metal_dark", (x + ca * s - fx * .4, y + sa * s - fy * .4, zg + 4.55), (.08, .5, 1.7), ang, "#565a5c", bottom=False)
    m.box("metal_dark", (x - fx * .35, y - fy * .35, zg + 3.42), (3.6, .3, .12), ang, "#565a5c", bottom=False)


def _totem(m, x, y, ang, r):
    """Fuel-station price totem: a slim post with a coloured head. No brand on it."""
    zg = ground(x, y)
    m.box("concrete", (x, y, zg + .06), (.5, .5, .12), ang, "#a5a199")
    m.box("metal_dark", (x, y, zg + 1.7), (.16, .16, 3.4), ang, "#565a5c", bottom=False)
    m.box("flat", (x, y, zg + 3.0), (1.15, .12, 1.5), ang, r.choice(["#b0563c", "#5c6a72", "#7a8a6a"]))
    m.box("flat", (x, y, zg + 3.0), (1.0, .16, 1.32), ang, "#d9d5c8", bottom=False)


def _clothesline(m, v, t, r, lod):
    """Two posts and a line with a few pieces of cloth."""
    if not _clear([v - t * 2.6, v + t * 2.6], _facts()["box"], _facts()["lane"], _facts()["hs"], .4): return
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
    F = _facts(); box, lane, hs, pave, water = F["box"], F["lane"], F["hs"], F["pave"], F["water"]
    billboards = [(p["x"], p["y"]) for p in D.points.get("billboard", [])
                  if box.buffer(2).covers(Point(p["x"], p["y"]))]
    for i, (bx_, by_) in enumerate(billboards):
        _billboard(m, bx_, by_, _face_road(bx_, by_, F["roads"]), rng(round(bx_ * 10), round(by_ * 10), "board"))
    for rec in F["recs"]:
        b, P, c = rec["b"], rec["P"], rec["c"]
        r = rng(b["id"], "yard")
        k = b.get("kind"); t = b.get("tags") or {}
        area = b["area"]
        garage = k in ("garage", "shed", "warehouse") or (k == "yes" and area < 90 and c[1] > 1735) \
            or b["id"] in ("w312217410", "m2056221779")
        fr = _front(b, rec["road"])
        if fr is None: continue
        door, nrm = fr
        door = np.asarray(door, float); nrm = np.asarray(nrm, float)
        tng = np.array([-nrm[1], nrm[0]])
        # ---- front path (houses, shops, kindergarten)
        if not garage and rec["hw"] + 1.6 < rec["dist"] < 30:
            dirn = door - rec["rp"]; dirn /= np.linalg.norm(dirn) or 1
            curb = rec["rp"] + dirn * (rec["hw"] + .3)
            lat = np.array([-dirn[1], dirn[0]])
            mid = (door + curb) / 2 + lat * r.uniform(-.9, .9)
            pts = [curb, mid, door]
            slab = r.random() < .35
            if _clear(pts, box, lane, hs, .7, lanes=False):
                mat, col = ("paving_slab", SLAB) if slab else ("gravel", GRAVEL)
                seg = 2.5 if lod else 2.0
                Ls = LineString(pts); s = np.r_[0, np.cumsum(np.hypot(*np.diff(np.asarray(Ls.coords), axis=0).T))]
                n = max(2, int(s[-1] / seg) + 1); ss = np.linspace(0, s[-1], n)
                PP = np.column_stack([np.interp(ss, s, np.asarray(Ls.coords)[:, 0]), np.interp(ss, s, np.asarray(Ls.coords)[:, 1])])
                _strip(m, PP, 1.25 if slab else 1.1, PATH_DZ, mat, col)
                za, zb = door - tng * .8 - nrm * .5, door + tng * .8 - nrm * .5
                zc, zd = door + tng * .8 + nrm * .6, door - tng * .8 + nrm * .6
                m.quad("paving_slab", (*tuple(za), ground(*za) + PATH_DZ + .02), (*tuple(zb), ground(*zb) + PATH_DZ + .02),
                       (*tuple(zc), ground(*zc) + PATH_DZ + .02), (*tuple(zd), ground(*zd) + PATH_DZ + .02), SLAB)
                if lod == 0 and r.random() < .5 and rec["dist"] > rec["hw"] + 3.1:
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
            if lod == 0 and area < 55 and r.random() < .5:          # clothes line behind the garage
                v = c - nrm * r.uniform(3.2, 5.0)
                _clothesline(m, v, tng, r, lod)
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
            _clothesline(m, v, tng, r, lod)
        # (no cafe terrace in front of SKYY-96: a mapped chain-link fence runs right up to
        # the storefront and the pavement left is inside the lane - see review.json)
        # ---- fuel station: price totem + bin at the kerb side
        if b["id"] == "w312223246" and lod == 0:
            dirn = c - rec["rp"]; dirn /= np.linalg.norm(dirn) or 1
            v = rec["rp"] + dirn * (rec["hw"] + 2.2) + tng * 3.4
            if _free(v[0], v[1], box, lane, hs, pave, water, gap=.7):
                _totem(m, v[0], v[1], _face_road(v[0], v[1], F["roads"]), rng(b["id"], "totem"))
            v2 = v + tng * -1.4 + dirn * 1.0
            if _free(v2[0], v2[1], box, lane, hs, pave, water, gap=.6):
                m.box("metal_dark", (v2[0], v2[1], ground(v2[0], v2[1]) + .35), (.42, .42, .7), 0, "#5c6a5e")


# ---------------------------------------------------------------- place
def place(cell):
    F = _facts(); box, lane, hs, pave, water = F["box"], F["lane"], F["hs"], F["pave"], F["water"]
    def ok(x, y, gap=1.2):
        p = Point(x, y)
        return box.buffer(-3).contains(p) and lane.distance(p) > 1.0 \
            and shapely.distance(hs, p) > gap and shapely.distance(water, p) > 1.5
    for rec in F["recs"]:
        b, c = rec["b"], rec["c"]
        r = rng(b["id"], "garden")
        k = b.get("kind"); area = b["area"]
        garage = k in ("garage", "shed", "warehouse") or (k == "yes" and area < 90 and c[1] > 1735) \
            or b["id"] in ("w312217410", "m2056221779")
        if garage: continue
        fr = _front(b, rec["road"]); nrm = np.asarray(fr[1], float) if fr else np.array([0.0, 1.0])
        away = -nrm; tng = np.array([-nrm[1], nrm[0]])
        big = area > 90 or k == "kindergarten"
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
    # a bench or two looking at the canal, and bike racks by the panel blocks
    rb = rng("c11_16", "waterseat")
    for (wx, wy) in ((491, 1748), (490.5, 1762), (491, 1776)):
        if ok(wx, wy, gap=1.6):
            rot = math.degrees(math.atan2(470 - wy, 460 - wx)) + rb.uniform(-6, 6)
            yield "furniture/bench", wx, wy, round(ground(wx, wy) + .13, 2), round(rot, 1), 1.0
    rk = rng("c11_16", "racks")
    for (rx, ry) in ((466, 1613), (462, 1701), (497, 1655)):
        x, y = round(rx + rk.uniform(-.6, .6), 2), round(ry + rk.uniform(-.6, .6), 2)
        if ok(x, y, gap=1.0):
            rot = _face_road(x, y, F["roads"]) + rk.uniform(-8, 8)
            yield "furniture/bike_rack", x, y, round(ground(x, y) + .13, 2), round(rot, 1), 1.0