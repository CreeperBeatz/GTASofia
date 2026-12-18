"""c03_35 — villa quarter NW of Moderno predgradie: small houses 1888-2006, garage rows,
big garden trees. The houses are mapped but stand in bare grass: this file adds the
everyday layer — front paths from each door to the pavement, low garden fences with
gate gaps, gravel driveways in front of the garages, and back-yard life (clotheslines,
kitchen gardens). place() puts the shared props where people actually need them:
waste containers and parked cars at the garage clusters, benches under the big trees.

Nothing here moves a mapped object; every height comes from ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box

DRIVE = set("motorway trunk primary secondary tertiary unclassified residential living_street service motorway_link trunk_link primary_link secondary_link tertiary_link busway road".split())

PAV_DZ = .13                      # same as the ground modules lay pavement at
WALL_COL = ["#e6e0d0", "#ddd6c4", "#e9e4d6", "#d8d2c2", "#e2ddcd"]     # lime-washed garden walls
COPING = ["#8a5a48", "#7d5343", "#94604c"]                             # tile caps, sun-faded
METAL = "#5c635e"
CLOTH = ["#c8c2b4", "#aeb6ba", "#c2ae9e", "#b6bda9", "#cfc7b6"]
TIRES = ["#3a3a3c", "#c9c4b6", "#4a4438"]


def _ccw(ring):
    r = [tuple(p[:2]) for p in ring]
    a = sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))
    return r if a > 0 else r[::-1]


class _Ctx:
    """Everything the cell needs, computed once: roads+lanes, neighbours, trees, surfaces."""

    def __init__(self, cell):
        self.cell = cell
        self.box = cell_box(cell)
        bx = self.box.bounds
        self.inner = sbox(bx[0] + 1.6, bx[1] + 1.6, bx[2] - 1.6, bx[3] - 1.6)
        near = self.box.buffer(30)
        self.roads = []
        lanes = []
        for r in D.roads:
            if r["kind"] not in DRIVE or len(r["pts"]) < 2 or r.get("tunnel") or r.get("bridge"):
                continue
            ln = LineString([p[:2] for p in r["pts"]])
            if not ln.intersects(near):
                continue
            w = r.get("width") or 5
            lane = ln.buffer(w / 2 - .1, cap_style=2)
            self.roads.append({"ln": ln, "w": w, "lane": lane, "name": (r.get("tags") or {}).get("name", "")})
            lanes.append(lane)
        self.lane = shapely.union_all(lanes) if lanes else Point(1e9, 1e9)
        shapely.prepare(self.lane)
        # neighbours: buildings, pavement, trees
        self.blds = []                                            # (poly, own?)
        for b in D.buildings:
            p = Polygon(_ccw(b["ring"]))
            if p.intersects(near):
                self.blds.append((p, b["cell"] == cell))
        self.hs = shapely.union_all([p.buffer(.3) for p, _ in self.blds])
        shapely.prepare(self.hs)
        pav = []
        from ks.data import cell_xy
        cc, rr = cell_xy(cell)
        for dc, dr in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            try:
                sf = surfaces(f"c{cc + dc:02d}_{rr + dr:02d}")
            except Exception:
                continue
            if sf.get("pavement") is not None:
                pav.append(sf["pavement"])
        self.pav = shapely.union_all(pav) if pav else Point(1e9, 1e9)
        shapely.prepare(self.pav)
        self.sf = surfaces(cell)
        self.dzs = [(self.sf[k], d) for k, d in (("pavement", PAV_DZ), ("path_paved", PAV_DZ), ("yard", .06), ("grass", .06), ("bare", .03)) if k in self.sf]
        cx0, cy0 = self.box.centroid.x, self.box.centroid.y
        self.trees = [(p["x"], p["y"], p.get("crown") or 8) for p in D.points.get("tree", [])
                      if abs(p["x"] - cx0) < 130 and abs(p["y"] - cy0) < 130]
        self.trunks = shapely.union_all([Point(x, y).buffer(.55) for x, y, _ in self.trees]) if self.trees else Point(1e9, 1e9)
        shapely.prepare(self.trunks)

    def road_near(self, x, y, lim=45):
        best, bd = None, lim
        for r in self.roads:
            d = r["ln"].distance(Point(x, y))
            if d < bd:
                best, bd = r, d
        return best, bd

    def dz(self, x, y):
        p = Point(x, y)
        for g, d in self.dzs:
            if g.contains(p):
                return d
        return .03

    def free(self, p, buf=0.0, own=None):
        """A spot for people/car geometry: out of the lane, out of buildings, clear of trunks, inside the cell."""
        if not self.inner.contains(p):
            return False
        q = p.buffer(buf) if buf else p
        if self.lane.intersects(q) or self.hs.intersects(q) or self.trunks.intersects(q):
            return False
        return True

    def clear(self, p, trunk=.8):
        """Like free() but with a direct distance to trunks: for thin posts."""
        if not self.inner.contains(p) or self.lane.contains(p) or self.hs.contains(p):
            return False
        return shapely.distance(p, self.trunks) > trunk


_CACHE = {}


def _ctx(cell):
    if cell not in _CACHE:
        _CACHE[cell] = _Ctx(cell)
    return _CACHE[cell]


def _door(b):
    """World position and outward normal of the front door, as gen/arch/house.py places it."""
    R = _ccw(b["ring"])
    ed = b.get("entrances") or []
    i = ed[0]["edge"] if ed else (b.main_edge() or {}).get("i")
    if i is None or i >= len(R):
        return None
    p, q = np.array(R[i]), np.array(R[(i + 1) % len(R)])
    d = q - p
    L = float(np.hypot(*d))
    if L < 1e-6:
        return None
    u = d / L
    n = np.array([u[1], -u[0]])
    area = Polygon(R).area
    nb = max(1, round(L / (3.4 + .8 * min(1, max(0, (area - 160) / 120)))))
    if nb < 3:
        return None
    e = next((e for e in b.get("edges", []) if e["i"] == i), None)
    if e and e.get("party", 0) > .5:
        return None
    s = L / nb
    du = (nb // 2) * s + (s - 1.0) / 2
    pos = p + u * (du + .5)
    return Point(pos), pos, n, u


def _front_path(C, m, b, r):
    """A slab path from the front door to the road edge, bending around trees."""
    dm = _door(b)
    if dm is None:
        return
    dp, door, nrm, u = dm
    rd, dist = C.road_near(dp.x, dp.y, 30)
    if rd is None:
        return
    ln = rd["ln"]
    t = ln.project(dp)
    foot = np.array(ln.interpolate(t).coords[0])
    tan = np.array(ln.interpolate(min(t + .5, ln.length)).coords[0])
    tan0 = np.array(ln.interpolate(max(t - .5, 0)).coords[0])
    tv = np.array([tan[0] - tan0[0], tan[1] - tan0[1]])
    tv = tv / (np.hypot(*tv) or 1)
    start = door + nrm * .9
    side = (door - foot) / (dist or 1)
    off = rd["w"] / 2 + .6                                   # stop at the gate line, not on the pavement
    while off < rd["w"] / 2 + 4.6 and C.pav.contains(Point(*(foot + side * off))):
        off += .25
    end0 = foot + side * (off + .2)
    own = Polygon(_ccw(b["ring"])).buffer(.15)
    for off in (0, 1.6, -1.6, 3.2, -3.2):
        end = np.array([end0[0], end0[1]]) + tv * off
        seg = LineString([tuple(start), tuple(end)])
        seg = seg.intersection(C.inner)
        if seg.is_empty or seg.geom_type != "LineString" or seg.length < 1.2:
            continue
        hit = False
        for p, _ in C.blds:
            if p is not own and p.buffer(.2).intersects(seg):
                hit = True
                break
        if not hit and C.trunks.intersects(seg.buffer(.3)):
            hit = True
        if hit:
            continue
        kind = r.random()
        mat, col = ("paving_slab", None) if kind < .6 else (("concrete", "#b6b2a9") if kind < .85 else ("gravel", "#c4b9a5"))
        m.ribbon(mat, list(seg.coords), 1.15 + r.random() * .2, lambda xs, ys: ground(xs, ys) + .16, col)
        return


def _fence_run(C, m, pts, kind, r):
    """One unbroken piece of garden fence along pts (2D), built to follow the ground."""
    if len(pts) < 2 or shapely.length(LineString(pts)) < 1.0:
        return
    if kind == "wall":
        h = .72 + r.random() * .22
        prof = [(-.11, -.08), (.11, -.08), (.11, h), (-.11, h)]
        m.sweep("plaster", prof, pts, z=lambda xs, ys: ground(xs, ys), color=r.choice(WALL_COL))
        prof = [(-.17, h - .02), (.17, h - .02), (.17, h + .07), (-.17, h + .07)]
        m.sweep("roof_tile", prof, pts, z=lambda xs, ys: ground(xs, ys), color=r.choice(COPING))
    elif kind == "hedge":
        from ks import kit
        h = 1.15 + r.random() * .3
        kit.hedge(m, np.array(pts), np.array([ground(x, y) for x, y in pts]), h, 0, r)
    else:                                                                   # metal posts + two rails
        col = r.choice([METAL, "#6a6257", "#525a52"])
        acc = 0
        for a, bq in zip(pts[:-1], pts[1:]):
            d = np.array(bq) - np.array(a)
            L = float(np.hypot(*d))
            acc += L
            if acc > 2.1:
                acc = 0
                z = ground(*a)
                m.box("metal_dark", (a[0], a[1], z + .68), (.07, .07, 1.5), math.degrees(math.atan2(d[1], d[0])), col)
        for hgt in (.5, 1.28):
            m.tube("metal_dark", [(*p, ground(*p) + hgt) for p in pts], .024, 5, col)


def _garden_fence(C, m, b, r):
    """Low fence along the road in front of the house, gate gap at the door."""
    dm = _door(b)
    if dm is None:
        return
    dp, door, nrm, u = dm
    rd, dist = C.road_near(dp.x, dp.y, 26)
    if rd is None or dist > 22:
        return
    ln = rd["ln"]
    t = ln.project(dp)
    foot = np.array(ln.interpolate(t).coords[0])
    todoor = door - foot
    dn = np.hypot(*todoor)
    if dn < rd["w"] / 2 + 2.5:
        return
    side = todoor / dn
    # fence sits just outside the pavement if there is one, else a metre into the yard
    off = rd["w"] / 2 + .8
    probe = Point(foot + side * off)
    step = .25
    while off < rd["w"] / 2 + 4.5 and C.pav.contains(Point(foot + side * off)):
        off += step
        probe = Point(foot + side * off)
    off += .45
    tan = np.array([-side[1], side[0]])                                 # along the road
    poly = Polygon(_ccw(b["ring"]))
    pr = [np.dot(np.array(c) - foot, tan) for c in poly.exterior.coords]
    a0, a1 = min(pr) - 1.2, max(pr) + 1.2
    bx = C.inner.bounds
    cs = [np.dot(np.array(c) - foot, tan) for c in C.inner.exterior.coords]
    a0, a1 = max(a0, min(cs)), min(a1, max(cs))
    if a1 - a0 < 2.5:
        return
    gate = np.dot(door - foot, tan)
    kind = r.choice(["wall", "wall", "wall", "hedge", "metal"])
    run = []
    s = a0
    while s < a1:
        p = foot + tan * s + side * off
        q = p + tan * min(.8, a1 - s)
        mid = Point((p + q) / 2)
        if (C.lane.contains(mid) or C.hs.contains(mid) or C.trunks.contains(mid)
                or not C.inner.contains(mid) or gate - .95 < s + .4 < gate + .95):
            if len(run) > 1:
                _fence_run(C, m, run, kind, r)
            run = []
        else:
            run.append(tuple(p))
            run.append(tuple(q))
        s += .8
    if len(run) > 1:
        _fence_run(C, m, run, kind, r)


def _yard_life(C, m, b, r):
    """Behind the house: a kitchen garden or a clothesline, if the yard is big enough."""
    dm = _door(b)
    if dm is None:
        return
    dp, door, nrm, u = dm
    poly = Polygon(_ccw(b["ring"]))
    cx, cy = poly.centroid.x, poly.centroid.y
    back = -nrm
    ray = LineString([(cx, cy), (cx + back[0] * 18, cy + back[1] * 18)])
    lo = 0.0                                                              # own house: how far back its wall reaches
    q = ray.intersection(poly)
    if not q.is_empty:
        lo = ray.project(Point(shapely.get_coordinates(q)[0])) + 1.2
    hi = 18.0                                                             # nearest neighbour or lane
    for p, own in C.blds:
        if own:
            continue
        q = ray.intersection(p.buffer(.8))
        if not q.is_empty:
            hi = min(hi, ray.project(Point(shapely.get_coordinates(q)[0])))
    q = ray.intersection(C.lane)
    if not q.is_empty:
        hi = min(hi, ray.project(Point(shapely.get_coordinates(q)[0])))
    far = hi - 1.2
    if far - lo < 3.5:
        return
    mid = np.array([cx, cy]) + back * ((lo + far) / 2)
    dep = min(4.5, (far - lo) * .8)
    wdt = min(6.5, dep * 1.6)
    rect = Polygon([(mid[0] + u[0] * a + back[0] * c_, mid[1] + u[1] * a + back[1] * c_)
                    for a, c_ in ((-wdt / 2, -dep / 2), (wdt / 2, -dep / 2), (wdt / 2, dep / 2), (-wdt / 2, dep / 2))])
    if not C.inner.contains(rect) or rect.area < 8:
        return
    for p, own in C.blds:
        if not own and p.buffer(.3).intersects(rect):
            return
    if C.lane.intersects(rect) or C.trunks.intersects(rect):
        return
    pick = r.random()
    if pick < .22:                                                       # kitchen garden
        m.drape("soil", rect, .1, 2.)
        for k in range(4):
            c_ = -dep / 2 + dep * (k + .5) / 4
            a = (mid[0] + u[0] * (-wdt / 2 + .4) + back[0] * c_, mid[1] + u[1] * (-wdt / 2 + .4) + back[1] * c_)
            bq = (mid[0] + u[0] * (wdt / 2 - .4) + back[0] * c_, mid[1] + u[1] * (wdt / 2 - .4) + back[1] * c_)
            m.ribbon("soil", [a, bq], .5, lambda xs, ys: ground(xs, ys) + .17, "#cfc4b0")
        if r.random() < .6:                                              # a tyre or two as planters
            for k in range(r.randint(1, 2)):
                tx = mid[0] + u[0] * r.uniform(-2, 2) + back[0] * r.uniform(-1.5, 1.5)
                ty = mid[1] + u[1] * r.uniform(-2, 2) + back[1] * r.uniform(-1.5, 1.5)
                m.revolve("rubber", [(.14, 0), (.33, .03), (.35, .13), (.14, .16)], (tx, ty, ground(tx, ty) + .08), 10, r.choice(TIRES))
    elif pick < .55 and all(C.clear(Point(*p), .3) for p in
                            (np.array([cx, cy]) + back * (lo + (far - lo) * .5) + u * -2.4,
                             np.array([cx, cy]) + back * (lo + (far - lo) * .5) + u * 2.4)):   # clothesline
        p0 = np.array([cx, cy]) + back * (lo + (far - lo) * .5) + u * -2.4
        p1 = np.array([cx, cy]) + back * (lo + (far - lo) * .5) + u * 2.4
        z0, z1 = ground(*p0), ground(*p1)
        for p, z in ((p0, z0), (p1, z1)):
            m.tube("metal_dark", [(*p, z - .05), (*p, z + 1.75)], .035, 6, "#6b6558")
        pts = []
        for k in range(7):
            f = k / 6
            p = p0 + (p1 - p0) * f
            pts.append((p[0], p[1], z0 + (z1 - z0) * f + 1.7 - .22 * math.sin(math.pi * f)))
        m.tube("metal", pts, .011, 4, "#8b8778")
        for k in (1, 3):                                                 # two sheets on the line
            a = np.array(pts[k][:2])
            b2 = np.array(pts[k + 1][:2])
            za, zb = pts[k][2] - .02, pts[k + 1][2] - .02
            col = r.choice(CLOTH)
            m.quad("fabric", (a[0], a[1], za), (b2[0], b2[1], zb),
                   (b2[0], b2[1], min(za, zb) - .8), (a[0], a[1], min(za, zb) - .8), col)


def _driveway(C, m, b, r):
    """Gravel or concrete apron from a garage/shed door to the road it faces."""
    poly = Polygon(_ccw(b["ring"]))
    c = poly.centroid
    rd, dist = C.road_near(c.x, c.y, 40)
    if rd is None or dist > 35:
        return
    foot = np.array(rd["ln"].interpolate(rd["ln"].project(c)).coords[0])
    v = np.array([c.x, c.y]) - foot
    dn = np.hypot(*v)
    if dn < 1:
        return
    u = v / dn
    edge = nearest_points(poly, Point(foot))[0]
    p0 = np.array([edge.x, edge.y])
    L0 = np.hypot(*(p0 - foot))
    reach = rd["w"] / 2 + .3
    if L0 - reach < .8 or L0 - reach > 26:
        return
    p1 = foot + u * reach
    seg = LineString([tuple(p0), tuple(p1)])
    if not C.inner.contains(seg):
        return
    for p, own in C.blds:
        if not own and p.buffer(.25).intersects(seg):
            return
    mat, col = ("gravel", None) if r.random() < .65 else ("concrete", "#c6c2b8")
    m.ribbon(mat, [tuple(p0), tuple(p1)], 2.3 + r.random() * .5, lambda xs, ys: ground(xs, ys) + .09, col)


def build(cell, m, lod):
    C = _ctx(cell)
    from ks import build as B
    for b in D.in_cell("buildings", cell):
        r = rng(b["id"], "cell35")
        try:
            arch = B._arch_of(b["id"])
        except Exception:
            arch = "house"
        if arch == "house":
            _front_path(C, m, b, r)
            if lod == 0:
                if r.random() < .62:
                    _garden_fence(C, m, b, rng(b["id"], "fence"))
                if r.random() < .3:
                    _yard_life(C, m, b, rng(b["id"], "yard"))
        elif lod == 0 and arch == "utility" and (b.get("area") or 0) < 130:
            _driveway(C, m, b, r)


# ------------------------------------------------------------------ place()
def place(cell):
    C = _ctx(cell)
    from ks import build as B
    gar = []
    for b in D.in_cell("buildings", cell):
        try:
            if B._arch_of(b["id"]) != "utility":
                continue
        except Exception:
            continue
        p = Polygon(_ccw(b["ring"]))
        gar.append((b, p, p.centroid))
    # cluster garages within 45 m
    clusters, used = [], set()
    for i, (b, p, c) in enumerate(gar):
        if i in used:
            continue
        grp = [i]
        used.add(i)
        for j, (b2, p2, c2) in enumerate(gar):
            if j not in used and math.dist((c.x, c.y), (c2.x, c2.y)) < 45:
                grp.append(j)
                used.add(j)
        if len(grp) >= 3:
            clusters.append(grp)
    for grp in clusters:
        r = rng(cell, "garage", min(grp))
        cs = [gar[i][2] for i in grp]
        cx = sum(c.x for c in cs) / len(cs)
        cy = sum(c.y for c in cs) / len(cs)
        rd, _ = C.road_near(cx, cy, 60)
        ang = 0
        if rd is not None:
            t = rd["ln"].project(Point(cx, cy))
            a = rd["ln"].interpolate(max(t - 1, 0))
            bq = rd["ln"].interpolate(min(t + 1, rd["ln"].length))
            ang = math.degrees(math.atan2(bq.y - a.y, bq.x - a.x))
        # waste container + bags on a free spot near the cluster
        for k in range(24):
            aa = math.radians(ang + k * 37)
            for dd in (7, 10, 13):
                x, y = cx + math.cos(aa) * dd, cy + math.sin(aa) * dd
                if C.free(Point(x, y), 1.4):
                    yield "furniture/container" if r.random() < .6 else "furniture/container_green", x, y, ground(x, y) + C.dz(x, y), ang + (90 if r.random() < .3 else 0), 1.0
                    for kb in range(r.randint(2, 4)):
                        bx2 = x + r.uniform(-2.2, 2.2)
                        by2 = y + r.uniform(-2.2, 2.2)
                        if C.free(Point(bx2, by2), .6):
                            yield "furniture/trashbag", bx2, by2, ground(bx2, by2) + C.dz(bx2, by2), r.uniform(0, 360), r.uniform(.85, 1.1)
                    break
            else:
                continue
            break
        # cars nose-in front of up to four garages
        ncar = 0
        for i in sorted(grp, key=lambda i: -gar[i][1].area)[:4]:
            b, p, c = gar[i]
            rd2, _ = C.road_near(c.x, c.y, 40)
            if rd2 is None:
                continue
            foot = np.array(rd2["ln"].interpolate(rd2["ln"].project(c)).coords[0])
            v = foot - np.array([c.x, c.y])
            dn = np.hypot(*v)
            if dn < 3:
                continue
            u = v / dn
            edge = nearest_points(p, Point(foot))[0]
            off = math.dist((edge.x, edge.y), (c.x, c.y)) + 2.6
            x, y = c.x + u[0] * off, c.y + u[1] * off
            if not C.free(Point(x, y), 1.3):
                continue
            ncar += 1
            yield "vehicles/" + r.choice(["punto", "hatch", "logan", "saloon", "wagon", "tucson", "vaz", "compact", "hatch5"]), \
                x, y, ground(x, y) + C.dz(x, y), math.degrees(math.atan2(u[1], u[0])) + r.uniform(-4, 4), 1.0
            if ncar >= 4:
                break
    # benches under the biggest mapped trees
    big = sorted([t for t in C.trees if t[2] >= 13], key=lambda t: -t[2])
    nb = 0
    for x, y, crown in big:
        if nb >= 3:
            break
        r = rng(round(x, 1), round(y, 1), "bench35")
        for k in range(8):
            aa = math.radians(k * 45 + r.uniform(-15, 15))
            bx2, by2 = x + math.cos(aa) * 2.6, y + math.sin(aa) * 2.6
            if not C.free(Point(bx2, by2), .7):
                continue
            rd, _ = C.road_near(bx2, by2, 60)
            rot = 0
            if rd is not None:
                f = rd["ln"].interpolate(rd["ln"].project(Point(bx2, by2)))
                rot = math.degrees(math.atan2(f.y - by2, f.x - bx2)) + 90
            yield "furniture/bench" if r.random() < .6 else "furniture/bench_iron", bx2, by2, ground(bx2, by2) + C.dz(bx2, by2), rot, 1.0
            nb += 1
            break
