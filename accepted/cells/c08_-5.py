"""Cell c08_-5 (Krasno Selo NW, around Kaufland and the new "Sky Towers" site).

Street-level detail on top of the ground modules:
  - steel hoarding (2.15 m panels, muted blue / white / grey) around the Sky Towers
    construction site w1465315290, gate on the east side towards ул. Никола Ковачевски,
    site-office container and spoil mounds just outside the gate
  - gravel drape on the construction car park w841421714 east of Kaufland
  - worn dirt aprons at the Kaufland entrance and at the two bus stops
  - EV charging posts by the Kaufland west corner (charging_station poi)
  - shopping-trolley corral on the pavement by the Kaufland entrance
place(): street lamps along the named roads (the cell has no mapped light poles),
bins along the Kaufland shop front, bench + bin at each bus stop, a few cars
parked in the construction car park.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, roads
from ks.mesh import Mesh, Wall

# ---- hoarding ------------------------------------------------------------------
HOARD_H = 2.15          # panel height above ground
HOARD_W = 2.44          # panel width
HOARD_OFF = 2.3         # ring offset outwards from the site outline
HOARD_COLS = ("#7d94a8", "#c6cbce", "#93a0ab", "#b6bfc6", "#6f8899")   # muted blue / white / grey
GATE_W = 7.0            # gate gap width

# ---- small things --------------------------------------------------------------
CONT_L, CONT_W, CONT_H = 6.0, 2.44, 2.59      # site office container
CHARGER_H = 1.3

_CORRAL_L, _CORRAL_W = 6.4, 2.6               # trolley corral footprint


def _ccw(ring):
    r = [tuple(p[:2]) for p in ring]
    a = sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))
    return r if a > 0 else r[::-1]


def _offset_ring(ring, off):
    return list(Polygon(_ccw(ring)).buffer(off, join_style=2).exterior.coords)[:-1]


def _cls(sf, x, y):
    for k, g in sf.items():
        if g.contains(Point(x, y)):
            return k
    return None


def _allowed(sf):
    """Classes where a worn dirt path may be laid."""
    gs = [sf[k] for k in ("grass", "yard", "bare", "path_unpaved") if k in sf]
    return unary_union(gs) if gs else Polygon()


def _obstacles(cell):
    """(lane, buildings) unions near the cell, exactly as the checker builds them."""
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(30)
    ls = [roads.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in roads.drivable()
          if not r["tunnel"] and not r["bridge"] and roads.line(r).intersects(near)]
    lane = unary_union(ls) if ls else Point(1e7, 1e7)
    bs = [Polygon(b["ring"], b.get("holes") or ()) for b in D.buildings if Polygon(b["ring"], b.get("holes") or ()).intersects(near)]
    blds = unary_union(bs) if bs else Point(1e7, 1e7)
    return lane, blds


def _apron(m, allowed, x, y, r=2.6, dz=0.04):
    g = Point(x, y).buffer(r, 12).intersection(allowed)
    if not g.is_empty and g.area > 0.5:
        m.drape("soil", g, dz=dz, step=2, color="#9a8d78")


def _named_roads(cell):
    out = []
    for rd in D.roads:
        if rd.get("cell") != cell or rd.get("tunnel") or rd.get("bridge"):
            continue
        out.append((rd, LineString([p[:2] for p in rd["pts"]])))
    return out


def _hoard(m, ring, r, road_lines, lane, blds, gate_len=GATE_W):
    """Steel hoarding panels around `ring`, gate gap on the edge nearest a road.
    Panels that would stand in a traffic lane or touch a building are left out."""
    ring = _offset_ring(ring, HOARD_OFF)
    def free(p, ang, hl):
        """The panel box is (w-0.06) x 0.07 wide; test its corners plus a margin
        so a lane boundary grazing one corner cannot slip through."""
        a = math.radians(ang)
        ca, sa = math.cos(a), math.sin(a)
        for u in (-(hl + 0.06), hl + 0.06):
            for v in (-0.12, 0.12):
                q = Point(p[0] + u * ca - v * sa, p[1] + u * sa + v * ca)
                if lane.contains(q) or blds.contains(q):
                    return False
        return True
    # gate: edge whose midpoint is closest to any road
    best, bm = 1e9, 0
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        for ln in road_lines:
            d = ln.distance(Point(mid))
            if d < best:
                best, bm = d, i
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        p, q = np.asarray(p, float), np.asarray(q, float)
        L = float(np.hypot(*(q - p)))
        if L < 1.0:
            continue
        u = (q - p) / L
        ang = math.degrees(math.atan2(*(q - p)[::-1]))
        g0 = g1 = None
        if i == bm:
            c = L / 2
            g0, g1 = c - gate_len / 2, c + gate_len / 2
            for s in (g0, g1):                                  # gate posts
                x, y = p + u * s
                if any(lane.contains(Point(x + dx, y + dy)) or blds.contains(Point(x + dx, y + dy))
                       for dx, dy in ((0, 0), (.12, 0), (-.12, 0), (0, .12), (0, -.12))):
                    continue
                z = ground(x, y)
                m.tube("metal_dark", [(x, y, z - 0.2), (x, y, z + HOARD_H + 0.12)], 0.055, sides=6, color="#4a5257")
        s = 0.15
        while s < L - 0.15:
            w = min(HOARD_W, L - 0.15 - s)
            if w < 0.5:
                break
            if g0 is not None and s + w > g0 and s < g1:
                s = g1
                continue
            mx, my = p + u * (s + w / 2)
            s += HOARD_W + 0.05
            if not free((mx, my), ang, w / 2):
                continue
            z = ground(mx, my)
            col = HOARD_COLS[r.randrange(len(HOARD_COLS))]
            m.box("metal", (mx, my, z + (HOARD_H - 0.3) / 2), (w - 0.06, 0.07, HOARD_H + 0.3), ang, col, bottom=False)


def _office(m, x, y, rot, r):
    """Site office container: white-grey box, door and windows on the long side facing +x after rot."""
    o = Mesh()
    z = 0.0
    o.box("metal", (0, 0, z + CONT_H / 2 - 0.05), (CONT_L, CONT_W, CONT_H), 0, "#c9cdcd", bottom=False)
    o.box("metal_dark", (0, 0, z + CONT_H + 0.02), (CONT_L + 0.24, CONT_W + 0.24, 0.1), 0, "#7e8487", bottom=False)
    wd = Wall((CONT_L / 2, -CONT_W / 2), (CONT_L / 2, CONT_W / 2), z, z + CONT_H)      # front, faces +x
    o.panel("door", wd, (CONT_W - 0.9) / 2, 0.05, 0.9, 2.0, n=0.03, color="#5d666c")
    for sgn in (1, -1):
        w = Wall((sgn * CONT_L / 2, sgn * CONT_W / 2), (-sgn * CONT_L / 2, sgn * CONT_W / 2), z, z + CONT_H)
        for u in (0.9, CONT_L - 2.3):
            o.panel("glass", w, u, 1.35, 1.4, 0.95, n=0.03, color="#5a6a72")
    o.box("concrete", (CONT_L / 2 + 0.45, 0, z + 0.09), (0.9, 1.2, 0.18), 0, "#a5a196", bottom=False)   # step
    m.add(o, (x, y, ground(x, y) - 0.05), rot)


def _mound(m, x, y, rr, h, r):
    prof = [(rr, 0.0), (0.82 * rr, 0.30 * h), (0.55 * rr, 0.62 * h), (0.28 * rr, 0.88 * h), (0.001, h)]
    m.revolve("soil", prof, (x, y, ground(x, y) - 0.05), sides=9, color="#8b7d69")


def _charger(m, x, y, rot):
    z = ground(x, y) - 0.05
    m.box("metal", (x, y, z + CHARGER_H / 2), (0.3, 0.24, CHARGER_H), rot, "#6a7076", bottom=False)
    m.box("metal_dark", (x, y, z + CHARGER_H + 0.14), (0.34, 0.28, 0.3), rot, "#3f454a", bottom=False)
    m.box("plastic", (x, y, z + CHARGER_H - 0.12), (0.32, 0.26, 0.12), rot, "#37523e", bottom=False)


def _corral(m, cx, cy, ang):
    """Open shopping-trolley corral: posts + two rails on three sides, open towards the shop."""
    z = ground(cx, cy)
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    P = lambda u, v: (cx + u * ca - v * sa, cy + u * sa + v * ca)
    L, W = _CORRAL_L / 2, _CORRAL_W / 2
    corners = [(-L, -W), (-L, W), (L, W), (L, -W)]               # open side: v = -W (towards the shop)
    posts = [(-L, -W), (-L, 0), (-L, W), (0, W), (L, W), (L, 0), (L, -W)]
    for u, v in posts:
        x, y = P(u, v)
        m.tube("metal", [(x, y, z - 0.15), (x, y, z + 0.95)], 0.035, sides=5, color="#788084")
    for (u0, v0), (u1, v1) in zip(corners[:3], corners[1:4]):    # three closed sides
        for h in (0.55, 0.92):
            a0, a1 = P(u0, v0), P(u1, v1)
            m.tube("metal", [(a0[0], a0[1], z + h), (a1[0], a1[1], z + h)], 0.028, sides=5, color="#788084")


def _lamps(cell, names, spacing=30.0):
    sf = surfaces(cell)
    bx = D.cells[cell]["bounds"]
    dz = {"pavement": .13, "path_paved": .13, "grass": .06, "yard": .06, "bare": .06, "path_unpaved": .03}
    seen = set()
    for rd, ln in _named_roads(cell):
        if (rd.get("tags") or {}).get("name") not in names:
            continue
        n = max(1, round(ln.length / spacing))
        w = rd.get("width", 6.0)
        for k in range(n):
            s = (k + 0.5) * ln.length / n
            p = ln.interpolate(s)
            p1, p2 = ln.interpolate(max(s - .6, 0)), ln.interpolate(min(s + .6, ln.length))
            t = np.array([p2.x - p1.x, p2.y - p1.y])
            if np.hypot(*t) < 1e-6:
                continue
            t /= np.hypot(*t)
            nrm = np.array([t[1], -t[0]])
            best = None
            for side in (1, -1):
                q = np.array([p.x, p.y]) + nrm * side * (w / 2 + 1.7)
                if not (bx[0] + 1.5 <= q[0] <= bx[2] - 1.5 and bx[1] + 1.5 <= q[1] <= bx[3] - 1.5):
                    continue
                if roads.in_lane(*q):
                    continue
                c = _cls(sf, *q)
                if c not in dz:
                    continue
                score = 0 if c in ("pavement", "path_paved") else 1
                if best is None or score < best[0]:
                    best = (score, q, dz[c])
                if score == 0:
                    break
            if best is None:
                continue
            _, q, d = best
            key = (round(q[0] / 7), round(q[1] / 7))
            if key in seen:
                continue
            seen.add(key)
            rot = math.degrees(math.atan2(p.y - q[1], p.x - q[0]))     # arm over the road
            yield "lights/lamp_steel", q[0], q[1], ground(*q) + d, rot, 1.0


def build(cell, m, lod):
    if lod >= 1:
        return
    r = rng(cell, "detail")
    sf = surfaces(cell)
    allowed = _allowed(sf)
    road_lines = [ln for _, ln in _named_roads(cell)]
    lane, blds = _obstacles(cell)

    # ---- Sky Towers site hoarding, office, spoil
    site = D.by_id["w1465315290"]["ring"]
    _hoard(m, site, r, road_lines, lane, blds)
    _office(m, -60.8, -2571.0, 90.0, r)
    _mound(m, -60.5, -2586.0, 2.6, 1.7, r)
    _mound(m, -61.5, -2557.5, 2.0, 1.2, r)
    _apron(m, allowed, -60.0, -2575.0, r=3.0)                 # worn track from the gate

    # ---- construction car park east of Kaufland: gravel + parked site cars.
    # The lot straddles the cell border: this half (x <= 2) is draped here, the rest by c09_-5.
    lot = Polygon(_area_ring("w841421714")).intersection(shapely.box(-200, -2600, 1.99, -2400))
    m.drape("gravel", lot, dz=0.03, step=4)

    # ---- Kaufland: entrance apron, charging posts, trolley corral
    b = D.by_id["w1199513638"]
    ring = _ccw(b["ring"])
    e3 = np.asarray(ring[4], float) - np.asarray(ring[3], float)   # entrance edge (-40.1,-2448.1)->(-59.1,-2437.7)
    ent = np.asarray(ring[3], float) + e3 / np.hypot(*e3) * 11.11
    n3 = np.array([e3[1], -e3[0]]) / np.hypot(*e3)
    _apron(m, allowed, *(ent + n3 * 3.2), r=2.4)
    _corral(m, ent[0] + n3[0] * 4.2, ent[1] + n3[1] * 4.2, math.degrees(math.atan2(e3[1], e3[0])))
    for k in range(3):                                          # EV charging posts, west corner
        x, y = -77.0 - 0.55 * k, -2496.4 - 1.25 * k
        _charger(m, x, y, math.degrees(math.atan2(-0.88, 0.47)))

    # ---- bus stop aprons
    for p in D.points.get("bus_stop", []):
        if p.get("cell") == cell:
            _apron(m, allowed, p["x"], p["y"], r=2.0, dz=0.03)


def _area_ring(aid):
    return [a["ring"] for a in D.areas if a["id"] == aid][0]


def place(cell):
    yield from _lamps(cell, {"Васил Стефанов", "Никола Ковачевски", "Иван Вукадинов"})

    r = rng(cell, "place")
    # ---- bins along the Kaufland shop front (edge 1 of the ring)
    ring = _ccw(D.by_id["w1199513638"]["ring"])
    p0, p1 = np.asarray(ring[1], float), np.asarray(ring[2], float)
    u = (p1 - p0) / np.hypot(*(p1 - p0))
    n = np.array([u[1], -u[0]])
    for k, s in enumerate((18.6, 27.4, 36.4, 44.4)):
        q = p0 + u * s + n * 1.2
        yield "furniture/" + ("bin_steel" if k % 2 else "bin_stone"), q[0], q[1], ground(*q) + .06, r.uniform(0, 360), 1.0

    # ---- bench + bin at each bus stop, a little away from the road
    near = [(roads.line(rd), rd) for rd in roads.drivable()]
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        ln, rd = min(near, key=lambda t: t[0].distance(Point(x, y)))
        f = ln.interpolate(ln.project(Point(x, y)))
        vx, vy = x - f.x, y - f.y
        vl = math.hypot(vx, vy) or 1.0
        bx, by = x + vx / vl * 1.5, y + vy / vl * 1.5           # further from the road
        rot = math.degrees(math.atan2(f.y - by, f.x - bx))
        sf = surfaces(cell)
        c = _cls(sf, bx, by)
        z = ground(bx, by) + {"pavement": .13, "path_paved": .13}.get(c, .06)
        yield "furniture/bench_iron", bx, by, z, rot, 1.0
        tx, ty = bx + vx / vl * 1.2, by + vy / vl * 1.2
        yield "furniture/bin_steel", tx, ty, ground(tx, ty) + .06, r.uniform(0, 360), 1.0

    # ---- a few cars parked in the construction car park (gravel lot)
    lot = [a["ring"] for a in D.areas if a["id"] == "w841421714"][0]
    lot = _ccw(lot)
    # longest edge, cars parallel to it, 7 m inside
    ei, (L2, elen) = 0, (0, 0)
    for i, (a2, b2) in enumerate(zip(lot, lot[1:] + lot[:1])):
        l = math.hypot(b2[0] - a2[0], b2[1] - a2[1])
        if l > elen:
            ei, (L2, elen) = i, ((a2, b2), l)
    (a2, b2), elen = L2, elen
    a2, b2 = np.asarray(a2, float), np.asarray(b2, float)
    u = (b2 - a2) / elen
    n = np.array([-u[1], u[0]])                                  # inward for ccw ring: left of travel
    ang = math.degrees(math.atan2(u[1], u[0]))
    for k, name in enumerate(("hatch", "logan", "ducato")):
        s = elen * (0.3 + 0.2 * k)
        q = a2 + u * s + n * 7.0
        if _cls(surfaces(cell), *q) in ("bare", "yard", "grass", None):
            yield "vehicles/" + name, q[0], q[1], ground(*q) + .03, ang + r.uniform(-2, 2), 1.0