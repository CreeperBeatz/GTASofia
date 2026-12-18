"""c-9_-8: Belovodski road through the Belovoditsa villa gardens.
Street furniture the shared modules leave empty: low wire fences along the road frontages
with a gap for the drive, worn gravel paths gate-to-door, clothes lines, a row of tyres as
flower pots, the fenced construction plot with its site hut and pipe stack, a bench at the
bus stop on Меча поляна. All heights from ground(x, y); nothing in the traffic lane."""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng, surfaces

CELL = "c-9_-8"
POST_H, POST_STEP = 1.05, 2.4          # garden wire fence
WIRE_R = .012
GAP_W = 3.0                            # drive gap in the fence
PATH_W = 1.15
CLOTH = ["#cfd4d6", "#b8c4cc", "#d6c8b8", "#a8b0a0", "#c2a8a8"]
METAL = "#8f9295"


def _road(cell, name):
    for r in D.in_cell("roads", cell):
        if (r.get("tags") or {}).get("name") == name:
            return LineString([p[:2] for p in r["pts"]])
    return None


def _class_at(sf, q):
    q = q if isinstance(q, Point) else Point(*q)
    for k, g in sf.items():
        if k in ("building", "cut"): continue
        try:
            if g.contains(q): return k
        except Exception: pass
    return None


def _open(sf, q, ok=("yard", "grass", "bare")):
    c = _class_at(sf, q)
    return c in ok


def _lane_zone(cell, pad=.3):
    """Union of the traffic lanes of every drivable road near the cell, like the checker."""
    import shapely
    from ks import roads as RO
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    geoms = []
    for r in RO.drivable():
        if r.get("tunnel") or r.get("bridge"): continue
        L = RO.line(r)
        if L.intersects(near): geoms.append(L.buffer(r["width"] / 2 + pad, cap_style=2))
    return shapely.union_all(geoms) if geoms else shapely.Point(1e9, 1e9)


def _fence(m, a, b, z0, h=POST_H, gate=False, posts=True, exc=None):
    """One run of posts + 3 wires from a to b (2D). Posts stand on the local ground;
    posts that would land in a traffic lane or a building are left out. With gate=True
    the end posts are heavier (they frame the drive gap)."""
    L = math.dist(a, b)
    if L < .5: return
    t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    n = max(1, round(L / POST_STEP))
    prev = None
    for k in range(n + 1):
        u = L * k / n
        p = (a[0] + t[0] * u, a[1] + t[1] * u)
        if exc is not None and exc.contains(Point(*p)):
            prev = None; continue
        z = ground(*p)
        end = gate and k in (0, n)
        wdt = .09 if end else .06
        if posts:
            m.box("metal", (p[0], p[1], z + (h + (.1 if end else 0)) / 2), (wdt, wdt, h + (.1 if end else 0)),
                  math.degrees(math.atan2(t[1], t[0])), "#7c7f82" if end else METAL)
        if prev is not None:
            for hv, rr in ((h, .02), (h * .62, WIRE_R), (h * .3, WIRE_R)):
                m.tube("metal", [[prev[0], prev[1], ground(*prev) + hv], [p[0], p[1], z + hv]], rr, 4, METAL)
        prev = p


def _garden_front(m, sf, bel, bid, exc, bexc, tyre=False, line=False):
    """Wire fence parallel to Belovodski road in front of a house, drive gap, worn path to the door."""
    b = D.by_id[bid]; c = Point(b["centre"])
    s = bel.project(c); rp = np.array(bel.interpolate(s).coords[0]); tang = bel.coords
    # direction along the road, normal towards the house
    p0 = np.array(bel.interpolate(max(0.0, s - 2.0)).coords[0])
    p1 = np.array(bel.interpolate(min(bel.length, s + 2.0)).coords[0])
    t = (p1 - p0) / (np.linalg.norm(p1 - p0) or 1)
    nrm = np.array([-t[1], t[0]])
    if np.dot(nrm, np.array(c.coords[0]) - rp) < 0: nrm = -nrm
    # fence offset: first probe that lands on garden ground, clear of drive and buildings
    off = None
    for o in np.arange(5.0, 17.0, .5):
        q = np.array(rp) + nrm * o
        if not _open(sf, Point(*q)): continue
        if any(g.covers(Point(*q)) for g in (sf.get("path_paved"), sf.get("pavement"), sf.get("carriageway")) if g is not None): continue
        off = o; break
    if off is None: return
    # width of the frontage from the building extent
    ring = np.array(b["ring"])
    us = (ring - rp) @ t
    umid = (us.min() + us.max()) / 2
    hw = min(9.5, max(4.5, (us.max() - us.min()) / 2 + 1.2))
    zf = ground(*(np.array(rp) + nrm * off))
    P = lambda u: (float(rp[0] + t[0] * (umid + u) + nrm[0] * off), float(rp[1] + t[1] * (umid + u) + nrm[1] * off))
    a_, b_ = P(-hw), P(-GAP_W / 2)
    c_, d_ = P(GAP_W / 2), P(hw)
    _fence(m, a_, b_, zf, gate=True, exc=exc)
    _fence(m, c_, d_, zf, gate=True, exc=exc)
    # worn gravel path from the gap to the house wall
    qm = Point(*P(0))
    tgt = min(b["ring"], key=lambda p: math.dist(p, qm.coords[0]))
    L = math.dist(qm.coords[0], tgt)
    if 2.5 < L < 16:
        dd = np.array(tgt) - np.array(qm.coords[0]); dd = dd / np.linalg.norm(dd)
        end = np.array(qm.coords[0]) + dd * (L - .6)
        mid = (np.array(qm.coords[0]) + end) / 2 + np.array([-dd[1], dd[0]]) * rng(bid, "wig").uniform(-.8, .8)
        m.ribbon("gravel", [qm.coords[0], mid, tuple(end)], PATH_W, lambda xs, ys: ground(xs, ys) + .02)
    if line:                                        # clothes line deeper in the garden
        base = np.array(rp) + nrm * (off - 3.6) + t * umid
        if _open(sf, Point(*base)):
            ends = (base - np.array(t) * 2.9, base + np.array(t) * 2.9)
            if not any(bexc.contains(Point(*p)) for p in (base, *ends)):
                _clothes_line(m, base, t, rng(bid, "cl"))
    if tyre:                                        # painted-tyre flower pots by the fence
        for k, u in enumerate(np.linspace(umid + hw - 3.2, umid + hw - .8, 4)):
            q = np.array(rp) + nrm * (off - .7) + t * u
            if not _open(sf, Point(*q)): continue
            z = ground(*q)
            m.revolve("rubber", [(.17, 0), (.36, .07), (.37, .17), (.17, .24)], (float(q[0]), float(q[1]), z), sides=10, smooth=False)


def _clothes_line(m, base, t, r):
    """Two steel poles, a sagging wire, a few pieces of laundry."""
    h = 2.1
    p1 = base - np.array(t) * 2.9; p2 = base + np.array(t) * 2.9
    for p in (p1, p2):
        z = ground(*p)
        m.tube("metal", [[p[0], p[1], z], [p[0], p[1], z + h]], .028, 5, METAL)
    z1, z2 = ground(*p1) + h, ground(*p2) + h
    mid = [(p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, min(z1, z2) - .14]
    m.tube("metal", [[p1[0], p1[1], z1], mid, [p2[0], p2[1], z2]], .007, 4, "#6a6d70")
    for k in range(r.randint(2, 4)):
        u = r.uniform(-2.2, 2.2)
        q = base + np.array(t) * u
        top = min(z1, z2) - .1 + (abs(u) / 2.9) * .0 - .14 * (1 - (u / 2.9) ** 2)
        wdt, hgt = r.uniform(.75, 1.05), r.uniform(.95, 1.35)
        side = np.array([-t[1], t[0]]) * .02
        col = CLOTH[r.randrange(len(CLOTH))]
        zb = top - hgt
        m.quad("fabric", [q[0] - side[0] - t[0] * wdt / 2, q[1] - side[1] - t[1] * wdt / 2, top],
               [q[0] - side[0] + t[0] * wdt / 2, q[1] - side[1] + t[1] * wdt / 2, top],
               [q[0] + side[0] + t[0] * wdt / 2, q[1] + side[1] + t[1] * wdt / 2, zb],
               [q[0] + side[0] - t[0] * wdt / 2, q[1] + side[1] - t[1] * wdt / 2, zb], color=col)
        m.quad("fabric", [q[0] + side[0] - t[0] * wdt / 2, q[1] + side[1] - t[1] * wdt / 2, top],
               [q[0] + side[0] + t[0] * wdt / 2, q[1] + side[1] + t[1] * wdt / 2, top],
               [q[0] + side[0] + t[0] * wdt / 2, q[1] + side[1] + t[1] * wdt / 2, zb],
               [q[0] + side[0] - t[0] * wdt / 2, q[1] + side[1] - t[1] * wdt / 2, zb], color=col)


def _construction(m, sf, ring, exc):
    """Fenced construction plot: mesh-panel fence with a gate gap, site hut, pipe stack, sand heap."""
    R = [tuple(p) for p in ring]
    gap_at = 1                                          # gap on the west edge, by the service road
    h = 1.85
    for i in range(len(R)):
        a, b = np.array(R[i]), np.array(R[(i + 1) % len(R)])
        L = np.linalg.norm(b - a); t = (b - a) / L
        n = max(1, round(L / 2.5))
        for k in range(n):
            u0, u1 = k * L / n, (k + 1) * L / n
            if i == gap_at and k == n // 2: continue
            p, q = a + t * u0, a + t * u1
            if exc.contains(Point(*p)) or exc.contains(Point(*q)): continue
            za, zb = ground(*p), ground(*q)
            m.quad("metal", [p[0], p[1], za + .1], [q[0], q[1], zb + .1], [q[0], q[1], zb + h], [p[0], p[1], za + h], color="#9a9da0")
            m.quad("metal", [q[0], q[1], za + .1], [p[0], p[1], zb + .1], [p[0], p[1], zb + h], [q[0], q[1], za + h], color="#9a9da0")
            m.tube("metal", [[p[0], p[1], za], [p[0], p[1], za + h + .05]], .03, 5, METAL)
            m.tube("metal", [[p[0], p[1], za + h], [q[0], q[1], zb + h]], .02, 4, METAL)
    # inside: site hut, a pyramid of pipes, a sand heap
    cx = sum(p[0] for p in R) / len(R); cy = sum(p[1] for p in R) / len(R)
    hut = (cx - 6, cy - 6)
    if _open(sf, Point(*hut)):
        zh = ground(*hut); ang = 12.0
        m.box("plaster", (hut[0], hut[1], zh + 1.3), (3.1, 2.2, 2.6), ang, "#8fa8b8")
        m.box("roof_metal", (hut[0], hut[1], zh + 2.68), (3.4, 2.5, .12), ang, "#7d8288")
    pile = (cx + 5, cy + 4)
    if _open(sf, Point(*pile)):
        zp = ground(*pile)
        for k, (dx, dz) in enumerate(((-.18, .09), (.18, .09), (0, .09 + .31))):
            m.tube("metal", [[pile[0] - 3, pile[1] + dx, zp + dz], [pile[0] + 3, pile[1] + dx, zp + dz]], .15, 8, "#a9a59b")
    heap = None
    for dx, dy in ((2, -8), (-2, -6), (4, -4), (0, -10), (6, -9), (-6, 2)):
        q = (cx + dx, cy + dy)
        if _open(sf, Point(*q)): heap = q; break
    if heap:
        m.revolve("gravel", [(0, 0), (1.7, .02), (1.0, .75), (0, .82)], (heap[0], heap[1], ground(*heap)), sides=10, smooth=False)


def build(cell, m, lod):
    if lod: return                                          # garden details: near view only
    import shapely
    sf = surfaces(cell)
    exc = _lane_zone(cell)
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    bexc = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    exc = shapely.union_all([exc, bexc])
    bel = _road(cell, "Беловодски път")
    if bel is not None:
        _garden_front(m, sf, bel, "w494024952", exc, bexc, line=True)
        _garden_front(m, sf, bel, "w494024887", exc, bexc, tyre=True)
        _garden_front(m, sf, bel, "w494024919", exc, bexc, line=True)
        _garden_front(m, sf, bel, "w169801271", exc, bexc)
        _garden_front(m, sf, bel, "w494024943", exc, bexc)
        _garden_front(m, sf, bel, "w1458060909", exc, bexc)            # north side of the road
    for a in D.in_cell("areas", cell):
        if a["kind"] == "landuse=construction":
            _construction(m, sf, a["ring"], exc)


def _roadside(cell, p):
    """(road point, tangent, width, left normal) for a point on a road centreline."""
    best = None
    for r in D.in_cell("roads", cell):
        L = LineString([q[:2] for q in r["pts"]])
        d = L.distance(Point(p["x"], p["y"]))
        if best is None or d < best[0]: best = (d, L, r)
    if best is None: return None
    d, L, r = best
    sp = L.project(Point(p["x"], p["y"])); rp = np.array(L.interpolate(sp).coords[0])
    p0 = np.array(L.interpolate(max(0.0, sp - 2.0)).coords[0])
    p1 = np.array(L.interpolate(min(L.length, sp + 2.0)).coords[0])
    t = (p1 - p0) / (np.linalg.norm(p1 - p0) or 1)
    n = np.array([-t[1], t[0]])
    return rp, t, r.get("width", 6.0), n


def place(cell):
    sf = surfaces(cell)
    # benches behind the two bus stops on Belovodski road (Меча поляна), facing the road
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell: continue
        rs = _roadside(cell, p)
        if rs is None: continue
        rp, t, w, n = rs
        side = 1.0 if np.dot(np.array([p["x"], p["y"]]) - rp, n) >= 0 else -1.0   # the stop's own side
        for off in np.arange(w / 2 + .9, w / 2 + 5.5, .7):     # 3 m along: clear of the sign and bin
            q = rp + n * side * off + t * 3.0
            c = _class_at(sf, q)
            if c not in ("yard", "grass", "bare", "pavement", "path_paved"): continue
            x, y = float(q[0]), float(q[1])
            rz = .13 if c in ("pavement", "path_paved") else .06
            rot = math.degrees(math.atan2(p["y"] - y, p["x"] - x))   # bench +x faces the road
            yield "furniture/bench", x, y, ground(x, y) + rz, rot, 1.0
            break
    # hedges softening a few fence lines and the apartment corner
    r = rng(cell, "hedge")
    for bid in ("w494024952", "w494024919", "w169801271", "w494024905"):
        b = D.by_id[bid]
        for k in range(3):
            ang = r.uniform(0, 2 * math.pi); d = r.uniform(9, 14)
            x = b["centre"][0] + math.cos(ang) * d; y = b["centre"][1] + math.sin(ang) * d
            if not _open(sf, (x, y)): continue
            yield "trees/shrub", x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.85, 1.25)