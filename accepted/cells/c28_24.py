"""c28_24 - the "Зимница" wholesale market beside the canal.

The big market hall (74 x 20 m, turned ~45° to the grid) stands with its long
front across a paved forecourt off the street; the street runs on past it and
then the canal, so behind the hall a narrow strip of yard falls to the water.
Warehouses, sheds and an office fill the rest of the cell.

What this file adds (the generic modules leave it empty):
  - a gravel promenade and a worn footpath along the canal bank on the
    market's side of the water;
  - worn soil cart tracks over the market forecourt and along the truck side;
  - pallets and crates stacked against the hall's walls where dry ground allows;
  - benches facing the water, bins at the doors, bollards across the forecourt,
    two willows on the bank and some litter bags (place()).
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

SOIL = "#a9c0d6"          # cool tint: keeps the soil texture dusty grey, not orange
GRAVEL = "#d4d2cc"
STEP = 4.0
HALL = "w166923037"
DRY = ("yard", "industrial", "bare", "grass")


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if hasattr(g, "geoms") else [g]


def _free(cell):
    """surfaces that a worn path may run over: everything unpaved and not a road."""
    sf = surfaces(cell)
    keep = [sf[k] for k in DRY if sf.get(k) is not None]
    return unary_union(keep) if keep else None


def _path(m, pts, w, free, dz=0.11):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(free)
    if g.is_empty: return
    m.drape("soil", g, dz, STEP, SOIL)


def _hall_frame(hall):
    """main (front) edge as (p0, p1, unit along, unit out)."""
    ring = hall.ring; e = hall.main_edge()
    p0, p1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1.0
    nx, ny = e["normal"]
    return (p0, p1, (dx / L, dy / L), (nx, ny), L)


def _stack(m, x, y, z, rot, r):
    """a pallet with one to three wooden crates on top, ~1 m tall."""
    m.box("wood", (x, y, z + .06), (.92, .72, .12), rot=rot, color="#9a8465")
    zz = z + .12
    for _ in range(r.randint(1, 3)):
        s = float(r.uniform(.5, .62))
        m.box("wood", (x + float(r.uniform(-.06, .06)), y + float(r.uniform(-.06, .06)), zz + s / 2),
              (s, s * float(r.uniform(.8, 1.0)), s), rot=rot + float(r.uniform(-14, 14)),
              color=r.choice(("#8a6d50", "#7d6248", "#6f6a5e", "#95795a")))
        zz += s


def build(cell, m, lod):
    if lod > 0: return
    x0, y0, x1, y1 = cell_box(cell).bounds
    cellg = sbox(x0, y0, x1, y1)
    sf = surfaces(cell)
    free = _free(cell)
    if free is None: return
    free = free.intersection(cellg)
    water = sf.get("water")
    hall = D.by_id.get(HALL)
    r = rng(cell, "market")

    # ---- gravel promenade + worn footpath along the canal bank on the market side
    if water is not None and hall is not None:
        hc = hall.poly().centroid
        kinds = unary_union([sf[k] for k in DRY if sf.get(k) is not None])
        strip = water.buffer(6.0).difference(water).intersection(kinds).intersection(cellg)
        for g in _polys(strip):
            if g.area > 6 and hc.distance(g.centroid) < 60:
                m.drape("gravel", g, 0.09, STEP, GRAVEL)
        ex = shapely.boundary(water)
        ep = ex.interpolate(ex.project(hc))
        dx, dy = hc.x - ep.x, hc.y - ep.y
        L = math.hypot(dx, dy) or 1.0
        nx, ny = dx / L, dy / L                       # from the bank towards the hall
        tx, ty = -ny, nx                              # along the canal
        for s in (-70, 70):
            _path(m, [(ep.x + nx * 3, ep.y + ny * 3), (ep.x + nx * 3 + tx * s, ep.y + ny * 3 + ty * s)], 1.5, free)

    if hall is None: return

    # ---- worn cart tracks over the forecourt in front of the hall
    p0, p1, u, n, L = _hall_frame(hall)
    a = (p0[0] + n[0] * 5.5 - u[0] * 1.5, p0[1] + n[1] * 5.5 - u[1] * 1.5)
    b = (p1[0] + n[0] * 5.5 + u[0] * 1.5, p1[1] + n[1] * 5.5 + u[1] * 1.5)
    _path(m, [a, b], 2.2, free)
    for t in (0.22, 0.5, 0.78):                       # spurs from the track to the doors
        sx, sy = p0[0] + u[0] * L * t, p0[1] + u[1] * L * t
        _path(m, [(sx + n[0] * 1.2, sy + n[1] * 1.2), (sx + n[0] * 5.5, sy + n[1] * 5.5)], 1.4, free)

    # ---- truck side: a worn track along the walls that face dry ground, then pallets
    ring = hall.ring
    for e in hall.edges:
        if e["party"] > 0.5 or e["len"] < 6: continue
        q0, q1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        en = e["normal"]
        mx, my = (q0[0] + q1[0]) / 2, (q0[1] + q1[1]) / 2
        px, py = mx + en[0] * 2.6, my + en[1] * 2.6
        if not any(sf.get(k) is not None and shapely.covers(sf[k], Point(px, py)) for k in DRY): continue
        if R.in_lane(px, py, 1.2): continue
        _path(m, [(q0[0] + en[0] * 2.6, q0[1] + en[1] * 2.6), (q1[0] + en[0] * 2.6, q1[1] + en[1] * 2.6)], 1.8, free)
        for _ in range(max(2, int(e["len"] / 12))):
            t = float(r.uniform(.12, .88))
            cx = q0[0] + (q1[0] - q0[0]) * t + en[0] * float(r.uniform(1.1, 1.9))
            cy = q0[1] + (q1[1] - q0[1]) * t + en[1] * float(r.uniform(1.1, 1.9))
            if R.in_lane(cx, cy, 1.2): continue
            if not any(sf.get(k) is not None and shapely.covers(sf[k], Point(cx, cy)) for k in DRY): continue
            _stack(m, cx, cy, ground(cx, cy), float(r.uniform(0, 180)), r)


def place(cell):
    sf = surfaces(cell)
    built = sf.get("building")
    hall = D.by_id.get(HALL)

    def ok(x, y, kinds=("yard", "grass", "pavement", "path_paved", "industrial", "bare")):
        if built is not None and shapely.covers(built, Point(x, y)): return False
        if R.in_lane(x, y, .4): return False
        p = Point(x, y)
        return any(sf.get(k) is not None and shapely.covers(sf[k], p) for k in kinds)

    def z(x, y):
        p = Point(x, y)
        for k in ("pavement", "path_paved", "cycleway"):
            if sf.get(k) is not None and shapely.covers(sf[k], p): return ground(x, y) + .13
        return ground(x, y) + .06

    out = []
    if hall is not None:
        p0, p1, u, n, L = _hall_frame(hall)
        # ---- benches and bins at the market doors
        for t in (0.22, 0.5, 0.78):
            dx_, dy_ = p0[0] + u[0] * L * t, p0[1] + u[1] * L * t
            bx, by = dx_ + n[0] * 2.2, dy_ + n[1] * 2.2
            if ok(bx, by, kinds=("pavement", "industrial", "yard")):
                out.append(("furniture/bin_steel", bx, by, z(bx, by), rng(bx, by, "bn").uniform(0, 360), 1.0))
            bx, by = dx_ + n[0] * 9.5, dy_ + n[1] * 9.5
            if ok(bx, by, kinds=("pavement", "industrial")):
                out.append(("furniture/bench_iron", bx, by, z(bx, by), math.degrees(math.atan2(-n[1], -n[0])) + rng(bx, by, "br").uniform(-6, 6), 1.0))
        # ---- bollards across the forecourt so cars do not cut through the doors
        for t in [i / 14 for i in range(1, 14)]:
            bx, by = p0[0] + u[0] * L * t + n[0] * 10.6, p0[1] + u[1] * L * t + n[1] * 10.6
            if ok(bx, by, kinds=("pavement", "industrial")):
                out.append(("furniture/bollard", bx, by, z(bx, by), 0, 1.0))
        # ---- litter bags where the crates are stacked (truck side)
        ring = hall.ring
        for e in hall.edges:
            if e["party"] > 0.5 or e["len"] < 6: continue
            q0, q1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            en = e["normal"]
            mx, my = (q0[0] + q1[0]) / 2, (q0[1] + q1[1]) / 2
            px, py = mx + en[0] * 2.6, my + en[1] * 2.6
            if not any(sf.get(k) is not None and shapely.covers(sf[k], Point(px, py)) for k in DRY): continue
            for t in (0.3, 0.62):
                bx = q0[0] + (q1[0] - q0[0]) * t + en[0] * 2.0
                by = q0[1] + (q1[1] - q0[1]) * t + en[1] * 2.0
                if ok(bx, by, kinds=DRY): out.append(("furniture/trashbag", bx, by, z(bx, by), rng(bx, by, "tb").uniform(0, 360), rng(bx, by, "ts").uniform(.85, 1.1)))
    # ---- two willows on the canal bank by the market
    water = sf.get("water")
    if water is not None and hall is not None:
        hc = hall.poly().centroid
        ex = shapely.boundary(water)
        ep = ex.interpolate(ex.project(hc))
        dx, dy = hc.x - ep.x, hc.y - ep.y
        L2 = math.hypot(dx, dy) or 1.0
        nx, ny = dx / L2, dy / L2
        tx, ty = -ny, nx
        for s in (-26, 30):
            x, y = ep.x + nx * 3.2 + tx * s, ep.y + ny * 3.2 + ty * s
            if ok(x, y, kinds=("yard", "grass")):
                out.append(("trees/willow", x, y, z(x, y), rng(x, y, "wl").uniform(0, 360), rng(x, y, "w2").uniform(.7, 1.0)))
    yield from out