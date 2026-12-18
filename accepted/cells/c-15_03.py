"""c-15_03 - the villa streets (Люлински поток, Росна китка, 744-та, Пладнище) at ground level.
What the map does not carry: the garden frontage (clipped hedge / low plaster wall / metal tube
fence per plot, with gate gaps), the concrete or gravel drives from the kerb to each house, the
worn earth path from the gate to the front door, clothes lines in the back yards.
Benches under the trees, waste containers by the garages and picnic tables come from place().
lod 1 keeps only the drives and paths (the strips still read from the air); no hedges, no fences."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, kit
from ks import roads as R

WALL_H, HEDGE_H = 1.55, (1.05, 1.45)          # garden wall height, hedge height range
FRONT_OFF = 1.6                               # frontage line fallback where there is no pavement
_CACHE = {}


def _ctx(cell):
    """Surfaces, buildings and roads of the cell, prepared once."""
    if cell in _CACHE:
        return _CACHE[cell]
    bx = D.cells[cell]["bounds"]
    near = sbox(*bx).buffer(40)
    c = dict(bx=bx, near=near, sf=surfaces(cell))
    c["blds"] = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    c["carri"] = c["sf"].get("carriageway")
    c["pave"] = c["sf"].get("pavement")
    c["hard"] = shapely.union_all([c["sf"][k] for k in ("pavement", "path_paved", "path_unpaved", "parking", "water", "cut", "tram_bed", "wood")
                                   if c["sf"].get(k) is not None])
    c["roads"] = [(R.line(r), r["width"]) for r in R.drivable() if R.line(r).intersects(near)]
    for k in ("blds", "carri", "pave", "hard"):
        if c[k] is not None:
            shapely.prepare(c[k])
    _CACHE[cell] = c
    return c


def _in_box(c, x, y, m=1.0):
    bx = c["bx"]
    return bx[0] + m <= x <= bx[2] - m and bx[1] + m <= y <= bx[3] - m


def _zfun(c, lift=.09):
    """ground + lift, +6 cm more where pavement already lies .13 high."""
    def f(xs, ys):
        z = np.asarray(ground(xs, ys), float)
        if c["pave"] is not None:
            z = np.where(shapely.contains(c["pave"], shapely.points(np.ravel(xs), np.ravel(ys))), z + .06, z)
        return z
    return f


def _resample(pts, step=2.5):
    """Points of a polyline every ~step metres, ends included."""
    p = np.asarray(pts, float)
    if len(p) < 2:
        return p
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = max(1, int(s[-1] / step))
    t = np.linspace(0, s[-1], n + 1)
    return np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1)


def _houses(cell):
    return [b for b in D.buildings if b["cell"] == cell and b["kind"] in ("house", "yes")
            and (b["area"] or 0) >= 60 and (b["levels"] or 1) <= 3]


def _cent(b):
    p = Polygon(b["ring"])
    return p.centroid


def _drives(c, cell):
    """One drive per house: kerb -> house wall. Also the two gate gaps (drive, path) per frontage line."""
    out = []
    for b in _houses(cell):
        r = rng(b["id"], "drive")
        if r.random() < .25:
            continue
        p = _cent(b)
        poly = Polygon(b["ring"])
        best = None
        for ri, (line, w) in enumerate(c["roads"]):
            roadpt = np.asarray(line.interpolate(line.project(p)).coords[0])
            d = np.asarray([p.x, p.y]) - roadpt
            L = float(np.hypot(*d)) or 1e-9
            if not 4.0 < L < 32.0:
                continue
            dirv = d / L
            S = roadpt + dirv * (w / 2 + .05)
            if not _in_box(c, S[0], S[1], .5):
                continue
            ls = LineString([S, (p.x, p.y)])
            inter = ls.intersection(poly)
            E = None
            if inter.geom_type in ("Point",):
                E = np.asarray([inter.x, inter.y])
            elif inter.geom_type in ("MultiPoint", "LineString", "GeometryCollection"):
                pts = [np.asarray(q[:2]) for q in shapely.get_coordinates(inter)]
                if pts:
                    E = pts[0]
            if E is None:
                continue
            mid = (S + E) / 2
            if c["blds"].contains(Point(mid)) and not poly.buffer(.3).contains(Point(mid)):
                continue                                             # drive through a neighbour's garden
            best = (ri, S, E, dirv)
            break
        if best is None:
            continue
        ri, S, E, dirv = best
        line, w = c["roads"][ri]
        t = line.project(Point(S[0], S[1]))
        side = 1 if float(np.dot(_normal(line, t)[:2], dirv)) > 0 else -1
        gate1 = gate2 = None
        fl = _front_line(c, cell, ri, side)
        fl = fl[~np.isnan(fl[:, 0])]
        if len(fl) > 1:
            inter = LineString([S, E]).intersection(LineString(fl))
            if not inter.is_empty:
                gate1 = np.asarray(shapely.get_coordinates(inter)[0])
                t2 = line.project(Point(gate1[0], gate1[1]))
                gate2 = _front_pt(c, line, w, side, min(t2 + 2.8, line.length))
        out.append(dict(b=b, ri=ri, S=S, E=E, dirv=dirv, side=side, gate1=gate1, gate2=gate2,
                        mat="paving" if rng(b["id"], "dmat").random() < .6 else "gravel"))
    return out


def _hedge(m, s, gz, h, r):
    """Clipped box hedge: one closed prism per segment in the plain 'flat' material.
    kit.hedge's leaf texture reads as vertical slats in sunlight on big faces, so the
    frontage keeps its own hedge."""
    for i in range(len(s) - 1):
        a, b = s[i], s[i + 1]
        d = b - a
        L = float(np.hypot(*d)) or 1e-9
        nrm = np.array([-d[1] / L, d[0] / L])
        w = .30
        shade = .85 + .3 * r.random()
        col = (.36 * shade, .47 * shade, .29 * shade)
        ring = [(a[0] - nrm[0] * w, a[1] - nrm[1] * w), (b[0] - nrm[0] * w, b[1] - nrm[1] * w),
                (b[0] + nrm[0] * w, b[1] + nrm[1] * w), (a[0] + nrm[0] * w, a[1] + nrm[1] * w)]
        z0 = min(gz[i], gz[i + 1]) - .15
        z1 = max(gz[i], gz[i + 1]) + h * r.uniform(.96, 1.04)
        m.prism("flat", ring, z0, z1, top=True, color=col)


def _door(b):
    """Front door: midpoint of the main edge."""
    ed = b.main_edge()
    ring = b["ring"]
    i0 = ed["i"] if ed else 0
    return np.asarray([(ring[i0][0] + ring[(i0 + 1) % len(ring)][0]) / 2,
                       (ring[i0][1] + ring[(i0 + 1) % len(ring)][1]) / 2])


def _pedgates(c, cell, drives):
    """Pedestrian gate and worn path for the plots whose drive never reached the frontage -
    otherwise those gardens get a wall with no opening at all."""
    have = {d["b"]["id"] for d in drives}
    out = []
    for b in _houses(cell):
        if b["id"] in have:
            continue
        p = _cent(b)
        ri, (line, w) = min(enumerate(c["roads"]), key=lambda t: t[1][0].distance(Point(p.x, p.y)))
        t = line.project(p)
        roadpt = np.asarray(line.interpolate(t).coords[0])
        d = np.asarray([p.x, p.y]) - roadpt
        L = float(np.hypot(*d)) or 1e-9
        if L > 60:
            continue
        side = 1 if float(np.dot(_normal(line, t)[:2], d / L)) > 0 else -1
        fl = _front_line(c, cell, ri, side)
        fl = fl[~np.isnan(fl[:, 0])]
        if len(fl) < 2:
            continue
        i = int(np.argmin(np.hypot(fl[:, 0] - p.x, fl[:, 1] - p.y)))
        gp = np.asarray(fl[i], float)
        t2 = line.project(Point(gp[0], gp[1]))
        g2 = _front_pt(c, line, w, side, min(t2 + 2.2, line.length))
        if g2 is None:
            g2 = gp
        out.append(dict(b=b, ri=ri, side=side, gp=gp, g2=np.asarray(g2, float), door=_door(b)))
    return out


def _frontage(c, cell, m, lod, drives, ped):
    """Hedge / wall / fence along the back of the pavement, gate gaps where the drives and paths cross."""
    if lod:
        return
    gaps = {}
    for d in drives:
        if d["gate1"] is None:
            continue
        gaps.setdefault((d["ri"], d["side"]), []).extend([d["gate1"], d["gate2"]])
    for p_ in ped:
        gaps.setdefault((p_["ri"], p_["side"]), []).extend([p_["gp"], p_["g2"]])
    for ri, (line, w) in enumerate(c["roads"]):
        for side in (1, -1):
            pts = _front_line(c, cell, ri, side)
            pts = pts[~np.isnan(pts[:, 0])]
            keep = []
            for p in pts:
                x, y = p[0], p[1]
                if not _in_box(c, x, y, .8):
                    continue
                pt = Point(x, y)
                if c["blds"].buffer(.25).contains(pt) or (c["carri"] is not None and c["carri"].contains(pt)):
                    continue
                if c["hard"].contains(pt):
                    continue                                             # on the pavement or in a junction: no garden line here
                if any(np.hypot(x - g[0], y - g[1]) < 2.0 for g in gaps.get((ri, side), [])):
                    continue
                keep.append(p)
            seg = _runs(keep, 2.5)
            for s in seg:
                if len(s) < 2 or np.hypot(*(s[-1] - s[0])) < 3.5:
                    continue
                s = _resample(s, 2.5)
                r = rng(cell, "front", round(s[0][0], 1), round(s[0][1], 1), side)
                u = r.random()
                gz = ground(s[:, 0], s[:, 1])
                if u < .52:
                    _hedge(m, s, gz, r.uniform(*HEDGE_H), r)
                elif u < .78:
                    _wall(m, s, gz, WALL_H, r)
                else:
                    _fence(m, s, gz, r)


def _normal(line, t):
    p = np.asarray(line.interpolate(t).coords[0])
    q = np.asarray(line.interpolate(min(t + .5, line.length)).coords[0])
    d = q - p
    L = float(np.hypot(*d)) or 1e-9
    return np.array([-d[1] / L, d[0] / L, 0.0])


def _edge_off(c, p, n, side, w):
    """Distance from the road centreline to the garden line on one side: the pavement edge
    where there is a pavement (these streets have wide paved verges), else FRONT_OFF."""
    base = w / 2
    q0 = Point(p[0] + n[0] * side * (base + .3), p[1] + n[1] * side * (base + .3))
    paved = c["pave"] is not None and c["pave"].contains(q0)
    for t in np.arange(base + .3, base + 7.0, .4):
        q = Point(p[0] + n[0] * side * t, p[1] + n[1] * side * t)
        if c["carri"] is not None and c["carri"].contains(q):
            continue
        if c["pave"] is not None and c["pave"].contains(q):
            continue
        return t if paved else base + FRONT_OFF
    return None


def _front_pt(c, line, w, side, t):
    p = np.asarray(line.interpolate(t).coords[0])
    n = _normal(line, t)
    off = _edge_off(c, p, n, side, w)
    if off is None:
        return None
    return np.array([p[0] + n[0] * side * off, p[1] + n[1] * side * off])


def _front_line(c, cell, ri, side):
    """The garden-frontage polyline of one road side, cached."""
    key = ("fl", ri, side)
    if key in _CACHE[cell]:
        return _CACHE[cell][key]
    line, w = c["roads"][ri]
    out = []
    for t in np.arange(0, line.length, 2.0):
        p = _front_pt(c, line, w, side, float(t))
        out.append(p if p is not None else [np.nan, np.nan])
    p = _front_pt(c, line, w, side, line.length - .25)
    out.append(p if p is not None else [np.nan, np.nan])
    a = np.asarray(out)
    _CACHE[cell][key] = a
    return a


def _runs(pts, gap):
    """Consecutive points, joining across short gaps."""
    out = []
    for p in pts:
        if out and np.hypot(*(p - out[-1][-1])) <= gap:
            out[-1].append(p)
        else:
            out.append([p])
    return [np.asarray(s) for s in out]


def _wall(m, s, gz, h, r):
    """Low plaster garden wall, .22 thick, top and skirt follow the ground."""
    for i in range(len(s) - 1):
        a, b = s[i], s[i + 1]
        d = b - a
        L = float(np.hypot(*d)) or 1e-9
        nrm = np.array([-d[1] / L, d[0] / L])
        za, zb = gz[i] - .15, gz[i + 1] - .15
        for sgn in (1, -1):
            o = nrm * .11 * sgn
            m.quad("plaster", (a[0] + o[0], a[1] + o[1], za), (b[0] + o[0], b[1] + o[1], zb),
                   (b[0] + o[0], b[1] + o[1], gz[i + 1] + h), (a[0] + o[0], a[1] + o[1], gz[i] + h),
                   color="#cfc8b8" if sgn > 0 else "#c4bdae")
        m.quad("plaster", (a[0] + nrm[0] * .11, a[1] + nrm[1] * .11, gz[i] + h), (b[0] + nrm[0] * .11, b[1] + nrm[1] * .11, gz[i + 1] + h),
               (b[0] - nrm[0] * .11, b[1] - nrm[1] * .11, gz[i + 1] + h), (a[0] - nrm[0] * .11, a[1] - nrm[1] * .11, gz[i] + h), color="#d8d2c4")


def _fence(m, s, gz, r):
    """Metal tube fence: one post every ~4 m, two rails."""
    if len(s) < 2:
        return
    for i in range(0, len(s), 2):
        x, y = s[i]
        m.tube("metal_dark", [[x, y, gz[i] - .1], [x, y, gz[i] + 1.1]], .03, 5)
    for h in (1.05, .6):
        m.tube("metal_dark", [[p[0], p[1], gz[i] + h] for i, p in enumerate(s)], .022, 4)


def _paths(c, cell, m, lod, drives, ped):
    """Worn earth path: footpath gate -> front door."""
    zf = _zfun(c)
    for d in drives:
        b = d["b"]
        if d["gate2"] is None:
            continue
        g2 = d["gate2"]
        door = _door(b)
        mid = (g2 + door) / 2
        L = float(np.hypot(*(door - g2)))
        if L < 2.5 or L > 26 or not _in_box(c, g2[0], g2[1], .3):
            continue
        if c["blds"].buffer(-.2).contains(Point(mid)) and not Polygon(b["ring"]).buffer(.3).contains(Point(mid)):
            continue
        m.ribbon("soil", [g2, mid, door], 1.1, zf)
    for p_ in ped:
        g2, door = p_["g2"], p_["door"]
        mid = (g2 + door) / 2
        L = float(np.hypot(*(door - g2)))
        if L < 2.5 or L > 40 or not _in_box(c, g2[0], g2[1], .3):
            continue
        b = p_["b"]
        if c["blds"].buffer(-.2).contains(Point(mid)) and not Polygon(b["ring"]).buffer(.3).contains(Point(mid)):
            continue
        m.ribbon("soil", [g2, mid, door], 1.0, zf)


def _clothes(c, cell, m, lod):
    """Clothes lines in the back yards: two poles and a wire."""
    if lod:
        return
    r = rng(cell, "cl")
    n = 0
    for b in _houses(cell):
        if n >= 5:
            break
        if r.random() < .6:
            continue
        p = _cent(b)
        line, w = min(((l, wd) for l, wd in c["roads"]), key=lambda t: t[0].distance(Point(p.x, p.y)))
        t = line.project(p)
        roadpt = np.asarray(line.interpolate(t).coords[0])
        d = np.asarray([p.x, p.y]) - roadpt
        L = float(np.hypot(*d)) or 1e-9
        dirv = d / L
        q = np.asarray([p.x, p.y]) + dirv * r.uniform(7.0, 11.0)
        if not _in_box(c, q[0], q[1], 2.0) or c["hard"].contains(Point(q)) or c["blds"].buffer(1.0).contains(Point(q)):
            continue
        if R.in_lane(q[0], q[1]):
            continue
        per = np.array([-dirv[1], dirv[0]])
        a, bb = q - per * 1.6, q + per * 1.6
        za, zb = ground(a[0], a[1]), ground(bb[0], bb[1])
        for (px, py, pz) in ((a[0], a[1], za), (bb[0], bb[1], zb)):
            m.tube("metal", [[px, py, pz - .1], [px, py, pz + 2.2]], .035, 5)
        m.tube("metal_dark", [[a[0], a[1], za + 2.15], [bb[0], bb[1], zb + 2.15]], .008, 3)
        n += 1


def build(cell, m, lod):
    c = _ctx(cell)
    drives = _drives(c, cell)
    ped = _pedgates(c, cell, drives)
    zf = _zfun(c)
    for d in drives:                                                 # concrete or gravel drives
        m.ribbon(d["mat"], [d["S"], (d["S"] + d["E"]) / 2, d["E"]], 3.0, zf)
    _frontage(c, cell, m, lod, drives, ped)
    _paths(c, cell, m, lod, drives, ped)
    _clothes(c, cell, m, lod)


def place(cell):
    """Benches under the trees, waste containers by the garages, picnic tables in the big yards."""
    c = _ctx(cell)
    r = rng(cell, "place")

    def z(x, y):
        return float(ground(x, y)) + (.13 if c["pave"] is not None and c["pave"].contains(Point(x, y)) else .06)

    def ok(x, y, gap=1.5):
        if not _in_box(c, x, y, 1.0):
            return False
        p = Point(x, y)
        if c["blds"].buffer(gap).contains(p) or R.in_lane(x, y):
            return False
        wood = c["sf"].get("wood")
        if wood is not None and wood.contains(p):
            return False
        return True

    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell and _in_box(c, p["x"], p["y"])]
    nb = 0
    for p in trees:
        if nb >= 6:
            break
        if r.random() < .8:
            continue
        x, y = p["x"] + r.uniform(-3, 3), p["y"] + r.uniform(-3, 3)
        if not ok(x, y, 2.0):
            continue
        tx, ty = p["x"], p["y"]
        rot = math.degrees(math.atan2(ty - y, tx - x))
        yield "furniture/bench", x, y, z(x, y), rot, 1.0
        nb += 1
    gar = [b for b in D.buildings if b["cell"] == cell and b["kind"] in ("garages", "garage", "shed")]
    for b in gar[:3]:
        p = _cent(b)
        line, w = min(((l, wd) for l, wd in c["roads"]), key=lambda t: t[0].distance(p))
        t = line.project(p)
        n = _normal(line, t)
        roadpt = np.asarray(line.interpolate(t).coords[0])
        d = np.asarray([p.x, p.y]) - roadpt
        L = float(np.hypot(*d)) or 1e-9
        dirv = d / L
        x, y = roadpt[0] + dirv[0] * (w / 2 + 2.6), roadpt[1] + dirv[1] * (w / 2 + 2.6)
        if ok(x, y, .5):
            yield "furniture/container", x, y, z(x, y), r.uniform(0, 360), 1.0
    big = [b for b in _houses(cell) if (b["area"] or 0) >= 150]
    for b in big[:2]:
        p = _cent(b)
        x, y = p.x + r.uniform(-6, 6), p.y + r.uniform(-6, 6)
        if ok(x, y, 3.0):
            yield "furniture/picnic_table", x, y, z(x, y), r.uniform(0, 360), 1.0