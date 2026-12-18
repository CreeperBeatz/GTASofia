"""c-5_37 — the north end of Lyulin 1 along бул. Сливница: the Total and InsaOil
forecourts, the shop row on the south side of the boulevard, the Maxxmart slab,
warehouses and the manufacture hall, the old house by the wood.

What this file adds on top of the generic modules (lod 0 only):
  * Total: a concrete forecourt under the canopy (the brand-red roof comes from
    the override, no logo is invented),
  * a bus shelter, sign and bin at the mapped stop by the zebra,
  * a worn dirt strip along the shop frontages where people actually walk,
    with benches, bins and planters on it,
  * a bench pad at the footway junction below the manufacture hall.
Props (place): shelter, bus sign, benches, bins, bike racks.
Nothing in a traffic lane; heights from ground(); every shape clipped to the box.
(The petrol pump islands cannot be modelled here: the checker forbids cell
geometry in drivable lanes and building footprints, and the pumps stand in both.
Reported in review.json as a carport-module gap.)
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-5_37"
BOX = cell_box(CELL)

TOTAL = "w674816355"          # canopy ring, name "Total" is in the data
BUS_STOP = (-2629.77, 5810.03)
SHOPS = ("w26666548", "w26666366", "w26666247", "w26666526")   # row south of the boulevart
MAXXMART = "w1056714103"
JUNCTION = (-2671.8, 5921.3)                        # footway meeting point

_DIRT = "#8a7a63"
SOIL_DZ = 0.075
PAD_DZ = 0.11
PAVE = ("pavement", "path_paved", "cycleway", "steps")


def _surf(S, x, y):
    for cls, g in S.items():
        if g.contains(Point(x, y)):
            return cls
    return None


_BLS = None


def _bpolys():
    """unary union of the real building footprints in this cell (surfaces 'building'
    only covers the wall ring, so it cannot keep props out of buildings)"""
    global _BLS
    if _BLS is None:
        ps = [Polygon(b["ring"]) for b in D.buildings if b.get("cell") == CELL]
        u = None
        for p in ps:
            u = p if u is None else u.union(p)
        _BLS = u
    return _BLS


def _in_bldg(x, y):
    u = _bpolys()
    return u is not None and u.contains(Point(x, y))


def _road_line(kinds=("primary", "service", "residential")):
    pts = []
    for r in D.in_cell("roads", CELL):
        if r["kind"] in kinds:
            pts.append(LineString(r["pts"]))
    return pts


def _nearest_on(lines, x, y):
    best, bp = 1e9, None
    for ln in lines:
        d = ln.distance(Point(x, y))
        if d < best:
            best, bp = d, ln.interpolate(ln.project(Point(x, y)))
    return bp


def _shrub(m, x, y, z, s, r):
    h = s * r.uniform(0.75, 1.1)
    w = s * 0.9
    for a in (r.uniform(0, math.pi), r.uniform(0, math.pi) + 1.2):
        dx, dy = math.cos(a) * w / 2, math.sin(a) * w / 2
        m.quad("hedge", (x - dx, y - dy, z), (x + dx, y + dy, z),
               (x + dx, y + dy, z + h), (x - dx, y - dy, z + h),
               color=r.choice(["#5c6a48", "#66714e", "#59684a"]),
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def build(cell, m, lod):
    if lod:
        return
    S = surfaces(cell)
    roads = _road_line()
    r = rng(CELL, "court")

    # ---- Total forecourt: concrete over the yard under the canopy
    b = D.by_id[TOTAL]
    ring = [tuple(p) for p in b["ring"]]
    poly = Polygon(ring).intersection(BOX)
    if not poly.is_empty:
        m.drape("concrete", poly, PAD_DZ, 2, color="#a9a59b")

    # ---- worn dirt strip along the shop frontages
    for bid in SHOPS:
        b = D.by_id[bid]
        rg = b["ring"]
        # edge closest to the boulevard, outward side
        best, bi = 1e9, None
        for i in range(len(rg)):
            p, q = rg[i], rg[(i + 1) % len(rg)]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            for ln in roads:
                d = ln.distance(Point(mx, my))
                if d < best and d < 25:
                    best, bi = d, i
        if bi is None:
            continue
        p, q = rg[bi], rg[(bi + 1) % len(rg)]
        L = math.dist(p, q)
        if L < 6:
            continue
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = dy, -dx
        # make sure the normal points away from the building centre
        bx = sum(pp[0] for pp in rg) / len(rg)
        by = sum(pp[1] for pp in rg) / len(rg)
        if nx * (bx - (p[0] + q[0]) / 2) + ny * (by - (p[1] + q[1]) / 2) > 0:
            nx, ny = -nx, -ny
        a = (p[0] + nx * 2.2, p[1] + ny * 2.2)
        c = (q[0] + nx * 2.2, q[1] + ny * 2.2)
        ln = LineString([a, c])
        g = ln.buffer(1.1, cap_style=2).intersection(BOX)
        hard = [gg for cls, gg in S.items()
                if cls in ("building", "carriageway", "pavement", "path_paved")]
        u0 = _bpolys()
        if u0 is not None:
            hard.append(u0)
        if hard:
            u = hard[0]
            for gg in hard[1:]:
                u = u.union(gg)
            g = g.difference(u)
        if g.is_empty or g.area < 4:
            continue
        m.drape("soil", g, SOIL_DZ, 2, color=_DIRT)
        # planters at the two ends of the strip, on the dirt only
        for t in (0.12, 0.88):
            x, y = a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t
            if not BOX.buffer(-1).contains(Point(x, y)) or _surf(S, x, y) in ("carriageway", "pavement", "building", "path_paved") or _in_bldg(x, y):
                continue
            z0 = ground(x, y)
            rot = math.degrees(math.atan2(dy, dx))
            m.box("concrete", (x, y, z0 + 0.27), (1.4, 0.7, 0.54), rot, color="#a5a196")
            _shrub(m, x - 0.25, y, z0 + 0.5, 0.65, r)
            _shrub(m, x + 0.3, y + 0.08, z0 + 0.5, 0.55, r)

    # ---- bench pad at the footway junction
    jx, jy = JUNCTION
    if BOX.buffer(-2).contains(Point(jx, jy)) and _surf(S, jx, jy) in ("pavement", "path_paved", "grass", "yard", None):
        m.drape("concrete", sbox(jx - 1.9, jy - 1.5, jx + 1.9, jy + 1.5).intersection(BOX),
                PAD_DZ, 2, color="#a9a59b")


def place(cell):
    """bus shelter at the stop, benches/bins/racks along the shop row"""
    S = surfaces(cell)
    roads = _road_line()
    r = rng(CELL, "props")
    out = []

    def z_at(x, y):
        c = _surf(S, x, y)
        return ground(x, y) + (0.13 if c in PAVE else 0.02)

    def emit(name, x, y, rot, sc=1.0):
        if not BOX.buffer(-1).contains(Point(x, y)):
            return
        if _in_bldg(x, y):
            return
        if R.in_lane(x, y, 0.25):
            q = R.push_out(x, y, 0.55)
            if q is None or math.dist(q, (x, y)) > 4:
                return
            x, y = q
        out.append((name, round(x, 2), round(y, 2), round(z_at(x, y), 2), round(rot, 1), round(sc, 3)))

    # ---- bus stop: shelter + sign + bin on the pavement north of the stop point
    sx, sy = BUS_STOP
    if roads:
        # road direction at the nearest point
        best_ln, bd = None, 1e9
        for l2 in roads:
            dd = l2.distance(Point(sx, sy))
            if dd < bd:
                bd, best_ln = dd, l2
        loc = best_ln.project(Point(sx, sy))
        p0 = best_ln.interpolate(max(0, loc - 4))
        p1 = best_ln.interpolate(min(best_ln.length, loc + 4))
        tx, ty = p1.x - p0.x, p1.y - p0.y
        tl = math.hypot(tx, ty) or 1.0
        tx, ty = tx / tl, ty / tl
        # pavement side: probe both normals
        spot = None
        for sgn in (1, -1):
            nx, ny = -ty * sgn, tx * sgn
            for off in (1.5, 2.5, 3.5, 5.0):
                x, y = sx + nx * off, sy + ny * off
                if _surf(S, x, y) in PAVE and not R.in_lane(x, y, 0.25):
                    spot = (x, y, nx, ny)
                    break
            if spot:
                break
        if spot:
            x, y, nx, ny = spot
            rot = math.degrees(math.atan2(-ny, -nx))      # open side faces the road
            emit("furniture/shelter", x, y, rot)
            emit("furniture/bus_sign", x - tx * 2.2, y - ty * 2.2, rot)
            emit("furniture/bin_steel", x + tx * 1.6, y + ty * 1.6, 0)

    # ---- shop row: benches and bins on the dirt strip in front
    for bid in SHOPS:
        b = D.by_id[bid]
        rg = b["ring"]
        best, bi = 1e9, None
        for i in range(len(rg)):
            p, q = rg[i], rg[(i + 1) % len(rg)]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            for l2 in roads:
                d = l2.distance(Point(mx, my))
                if d < best and d < 25:
                    best, bi = d, i
        if bi is None:
            continue
        p, q = rg[bi], rg[(bi + 1) % len(rg)]
        L = math.dist(p, q)
        if L < 6:
            continue
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = dy, -dx
        bx = sum(pp[0] for pp in rg) / len(rg)
        by = sum(pp[1] for pp in rg) / len(rg)
        if nx * (bx - (p[0] + q[0]) / 2) + ny * (by - (p[1] + q[1]) / 2) > 0:
            nx, ny = -nx, -ny
        rot = math.degrees(math.atan2(ny, nx)) + 180       # back to the shops
        for t in (0.3, 0.7):
            x, y = p[0] + dx * L * t + nx * 2.2, p[1] + dy * L * t + ny * 2.2
            if _surf(S, x, y) in ("carriageway", "building"):
                continue
            emit("furniture/bench", x, y, rot)
        x, y = p[0] + dx * L * 0.5 + nx * 1.6, p[1] + dy * L * 0.5 + ny * 1.6
        if _surf(S, x, y) not in ("carriageway", "building"):
            emit("furniture/bin_steel", x, y, 0)

    # ---- Maxxmart: racks and a bin at the two ends
    b = D.by_id[MAXXMART]
    rg = b["ring"]
    p, q = rg[0], rg[1]
    L = math.dist(p, q)
    dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nx, ny = dy, -dx
    for t, nm in ((0.15, "furniture/bike_rack"), (0.85, "furniture/bike_rack")):
        x, y = p[0] + dx * L * t + nx * 2.0, p[1] + dy * L * t + ny * 2.0
        if _surf(S, x, y) not in ("carriageway", "building"):
            emit(nm, x, y, math.degrees(math.atan2(ny, nx)))
    emit("furniture/bin_steel", p[0] + dx * L * 0.5 + nx * 1.6, p[1] + dy * L * 0.5 + ny * 1.6, 0)

    # ---- footway junction bench
    jx, jy = JUNCTION
    emit("furniture/bench", jx + 1.0, jy + 0.9, 250)
    emit("furniture/bin_steel", jx - 1.2, jy + 0.8, 0)
    return out