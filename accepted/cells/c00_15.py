"""c00_15 - the villa quarter of the numbered streets (301-ва ... 306-та, Метохия).

Old garden suburb: single-floor lime-wash houses with tile roofs, deep back gardens with
fruit trees and vegetable plots, garage colonies on service lanes. The generic modules give
lawn everywhere; this file adds what people actually made there:
  - worn gravel / slab paths from the pavement to every front door, with a slab apron
  - gravel driveways from the street to the garage doors
  - tilled vegetable plots (soil), dry-grass patches, vines of colour in the lawns
  - clothes lines in the back gardens, clipped hedges flanking the front paths
  - fruit trees, spruces and shrubs of the private gardens (place)
Nothing in the traffic lanes, nothing inside the buildings: every flat surface is draped
corner-by-corner on the ground (so it never stands more than a few cm above the terrain),
and every tall thing is kept clear of ALL building footprints.
"""
import math, functools
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.strtree import STRtree
from ks import D, ground, rng, kit, surfaces
from ks import roads as R

CELL = "c00_15"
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
    # drivable road lines near the cell, with half width
    RL = []
    for r in R.drivable():
        if not r.get("tunnel") and not r.get("bridge"):
            L = LineString([p[:2] for p in r["pts"]])
            if L.intersects(near): RL.append((L, r["width"] / 2))
    tree = STRtree([L for L, _ in RL])
    lane = shapely.union_all([L.buffer(w - .1, cap_style=2) for L, w in RL]) if RL else Point(1e9, 1e9)
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.in_cell("buildings", CELL)] +
                           [b.poly().buffer(-.3) for b in D.buildings if b["cell"] != CELL and Polygon(b["ring"]).intersects(near)])
    shapely.prepare(lane); shapely.prepare(hs)
    pav = surfaces(CELL).get("pavement")
    out = []
    for b in D.in_cell("buildings", CELL):
        P = Polygon(b["ring"])
        c = np.asarray(P.centroid.coords[0])
        i = int(np.ravel(tree.query_nearest(Point(c)))[0])
        L, hw = RL[i]
        pr = L.interpolate(L.project(Point(c)))            # point on the road centre line
        d = shapely.distance(L, P)
        rec = dict(b=b, P=P, c=c, road=L, hw=hw, rp=pr, dist=d)
        out.append(rec)
    return dict(box=box, lane=lane, hs=hs, pav=pav, recs=out)


def _front(b, road=None):
    """The edge that faces the street and the door point in front of it, with the outward normal.
    With a road line given, the closest edge wins (length as tie-break) - road_dist alone does not
    say which side of the house the road is on."""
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
    """Flat strip of quads along a polyline; every corner draped on the ground + dz, so the
    surface follows the terrain exactly and never stands above the 0.2 m 'in the way' line."""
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
    """Irregular little polygon around (cx, cy)."""
    a0 = r.random() * 6.28
    return [(cx + rad * (1 + .35 * (r.random() - .5)) * math.cos(a0 + 6.283 * k / n),
             cy + rad * (1 + .35 * (r.random() - .5)) * math.sin(a0 + 6.283 * k / n)) for k in range(n)]


def _clear(pts, box, lane, hs, gap, lanes=True, caps=2):
    """True if a buffer of half-width gap along pts stays inside the box, out of the traffic
    lanes and out of EVERY building footprint (the checker tests against all of them)."""
    g = LineString(pts).buffer(gap, cap_style=caps, join_style=2)
    if not box.buffer(-1.5).contains(g): return False
    if g.intersects(hs): return False
    return not (lanes and g.intersects(lane))


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    F = _facts(); box, lane, hs, pav = F["box"], F["lane"], F["hs"], F["pav"]
    for rec in F["recs"]:
        b, P, c = rec["b"], rec["P"], rec["c"]
        r = rng(b["id"], "yard")
        k = b.get("kind"); ut = k in ("garage", "shed", "warehouse") or (k == "yes" and b["area"] < 40)
        fr = _front(b, rec["road"])
        if fr is None: continue
        door, nrm = fr
        door = np.asarray(door, float)
        # ---- path from the kerb to the front door (only with room for it in front)
        if not ut and rec["hw"] + 1.6 < rec["dist"] < 30:
            rp = np.asarray([rec["rp"].x, rec["rp"].y])
            dirn = door - rp; dirn /= np.linalg.norm(dirn) or 1
            curb = rp + dirn * (rec["hw"] + .3)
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
                # slab apron at the door, 2 cm above the path and 2 cm below the pavement
                t = np.array([-nrm[1], nrm[0]])
                za, zb = door - t * .8 - nrm * .5, door + t * .8 - nrm * .5
                zc, zd = door + t * .8 + nrm * .6, door - t * .8 + nrm * .6
                m.quad("paving_slab", (*tuple(za), ground(*za) + PATH_DZ + .02), (*tuple(zb), ground(*zb) + PATH_DZ + .02),
                       (*tuple(zc), ground(*zc) + PATH_DZ + .02), (*tuple(zd), ground(*zd) + PATH_DZ + .02), SLAB)
                # clipped hedges flanking the path, set back behind the pavement on the plot
                if lod == 0 and r.random() < .55 and rec["dist"] > rec["hw"] + 4.3:
                    base = curb + dirn * r.uniform(2.7, 3.5)
                    for sg in (-1, 1):
                        if r.random() < .25: continue
                        p0 = base + t * sg * 1.25; p1 = base + t * sg * r.uniform(2.8, 4.6)
                        pp = [p0 + dirn * r.uniform(-.25, .25), p1]
                        if not _clear(pp, box, lane, hs, 1.0, caps=1): continue
                        g = LineString(pp).buffer(.45, cap_style=1)
                        if pav is not None and g.intersects(pav): continue
                        if LineString(pts).buffer(.75).intersects(g): continue
                        zz = [ground(*p) + .05 for p in pp]
                        kit.hedge(m, np.array(pp), zz, r.uniform(.8, 1.1), lod, rng(b["id"], "hedge", sg))
        # ---- driveway to garages and sheds
        elif ut and rec["dist"] < 26:
            rp = np.asarray([rec["rp"].x, rec["rp"].y])
            dirn = c - rp; dirn /= np.linalg.norm(dirn) or 1
            curb = rp + dirn * (rec["hw"] + .3)
            inter = P.exterior.intersection(LineString([tuple(c), tuple(rp)]))
            pts_ = [tuple(g.coords[0]) for g in shapely.get_parts(inter)] if not inter.is_empty else []
            stop = min(pts_, key=lambda p: np.hypot(p[0] - rp[0], p[1] - rp[1])) if pts_ else c - dirn * 4
            stop = np.asarray(stop, float) - dirn * 1.4            # stop short of the wall
            pts = [curb, (curb + stop) / 2 + np.array([-dirn[1], dirn[0]]) * r.uniform(-.8, .8), stop]
            if _clear(pts, box, lane, hs, 1.55, lanes=False):
                _strip(m, pts, 3.0, .08, "gravel", GRAVEL)
        # ---- garden colour: vegetable plot behind, dry grass patch anywhere
        away = -nrm
        if r.random() < .32 and b["area"] > 60:
            v = c + away * r.uniform(7, 13) + np.array([-nrm[1], nrm[0]]) * r.uniform(-5, 5)
            rad = r.uniform(2.4, 3.8)
            g = Polygon(_blob(r, v[0], v[1], rad)) & box.buffer(-2)
            if g.area > 6 and not g.intersects(hs) and not g.intersects(lane) and shapely.distance(g, rec["road"]) > rec["hw"] + 1:
                m.shape("soil", g, ground(*v) + YARD_DZ, "#6d5844" if r.random() < .5 else "#7a6248")
        if r.random() < .45:
            v = c + away * r.uniform(4, 12) + np.array([-nrm[1], nrm[0]]) * r.uniform(-6, 6)
            g = Polygon(_blob(r, v[0], v[1], r.uniform(1.6, 3.2), 8)) & box.buffer(-2)
            if g.area > 3 and not g.intersects(hs) and not g.intersects(lane):
                m.shape("grass_dry", g, ground(*v) + YARD_DZ, "#c9bd8a" if r.random() < .5 else "#bfae7e")
        # ---- clothes line in the back garden
        if lod == 0 and not ut and r.random() < .22 and b["area"] > 60:
            v = c + away * r.uniform(6, 11)
            t = np.array([-nrm[1], nrm[0]])
            if not _clear([v - t * 2.6, v + t * 2.6], box, lane, hs, .4): continue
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


# ---------------------------------------------------------------- place
def place(cell):
    F = _facts(); box, lane, hs = F["box"], F["lane"], F["hs"]
    def ok(x, y):
        """The exact point the checker will test (already rounded): inside the cell margin,
        and a safe metre away from lanes and from every building."""
        p = Point(x, y)
        return box.buffer(-3).contains(p) and lane.distance(p) > 1.0 and shapely.distance(hs, p) > 1.2
    for rec in F["recs"]:
        b, c = rec["b"], rec["c"]
        r = rng(b["id"], "garden")
        ut = b.get("kind") in ("garage", "shed", "warehouse") or (b.get("kind") == "yes" and b["area"] < 40)
        if ut: continue
        fr = _front(b, rec["road"]); nrm = np.asarray(fr[1], float) if fr else np.array([0.0, 1.0])
        away = -nrm; t = np.array([-nrm[1], nrm[0]])
        n = r.choices([0, 1, 2], [.4, .45, .15])[0]
        for k in range(n):
            v = c + away * r.uniform(5, 14) + t * r.uniform(-7, 7)
            x, y = round(float(v[0]), 2), round(float(v[1]), 2)
            if not ok(x, y): continue
            h = r.uniform(3.2, 5.4)
            yield "trees/fruit", x, y, round(ground(x, y) + .06, 2), round(r.random() * 360), round(h / 5.5, 2)
        if r.random() < .22:
            v = c + away * r.uniform(6, 14) + t * r.uniform(-8, 8)
            x, y = round(float(v[0]), 2), round(float(v[1]), 2)
            if ok(x, y):
                yield "trees/thuja", x, y, round(ground(x, y) + .06, 2), round(r.random() * 360), round(r.uniform(.8, 1.2), 2)
        if r.random() < .15:
            v = c + away * r.uniform(4, 10) + t * r.uniform(-6, 6)
            x, y = round(float(v[0]), 2), round(float(v[1]), 2)
            if ok(x, y):
                yield "trees/shrub", x, y, round(ground(x, y) + .06, 2), round(r.random() * 360), round(r.uniform(.8, 1.3), 2)