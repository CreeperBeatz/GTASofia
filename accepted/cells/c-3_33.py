"""c-3_33 — two village clusters (махала) on the slopes: one-floor houses and garages on the
narrow lanes 197415573/197415458/30668361 in the south, three houses by the service road in
the north; between them the new panel blocks with shops.  Yard fences, clothes lines, vegetable
plots, worn dirt paths, café tables and parasols on the pavement by the two restaurants,
planters at the block entrances.  All heights from ground(x, y); nothing in a lane.
"""
import math
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ local helpers (copied, standalone)
def _near(cell, pad=45):
    bx = D.cells[cell]["bounds"]
    box = shapely.box(bx[0] - pad, bx[1] - pad, bx[2] + pad, bx[3] + pad)
    ps = [b.poly() for b in D.buildings if b.poly().intersects(box)]
    return shapely.union_all(ps) if ps else None

_NEAR, _OTHER = None, None

def _free(x, y, margin=.4):
    """Outside every building and outside every traffic lane."""
    if R.in_lane(x, y, .2): return False
    g = _OTHER if _OTHER is not None else _NEAR
    if g is not None and g.distance(shapely.Point(x, y)) < margin: return False
    return True

def _path(m, pts, width=1.3, mat="soil", dz=.03):
    """Worn dirt footpath: keeps only the points that are free, lays a ribbon on the terrain."""
    keep = [p for p in pts if _free(p[0], p[1], .3)]
    if len(keep) < 2: return
    m.ribbon(mat, keep, width, [ground(x, y) + dz for x, y in keep])

def _fence(m, a, b, kind, r, h=None):
    """One fence run between two points, standing on the sloping ground."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < .8: return
    h = h or (1.8 if kind == "sheet" else 1.15)
    n = max(1, round(L / 2.4))
    pts = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
    zs = [ground(x, y) for x, y in pts]
    if kind == "sheet":
        for i in range(n):
            col = r.choice(["#8f9498", "#9aa0a4", "#82888d"])
            m.quad("metal", (pts[i][0], pts[i][1], zs[i] + .05), (pts[i + 1][0], pts[i + 1][1], zs[i + 1] + .05),
                   (pts[i + 1][0], pts[i + 1][1], zs[i + 1] + h), (pts[i][0], pts[i][1], zs[i] + h), color=col)
    elif kind == "wood":
        for i in range(n):
            for zz in (.45, .85):
                m.quad("wood", (pts[i][0], pts[i][1], zs[i] + zz), (pts[i + 1][0], pts[i + 1][1], zs[i + 1] + zz),
                       (pts[i + 1][0], pts[i + 1][1], zs[i + 1] + zz + .28), (pts[i][0], pts[i][1], zs[i] + zz + .28),
                       color=r.choice(["#6b4a33", "#86643f", "#7a5a3c"]))
    else:
        for zz in (.45, .75, 1.05):
            m.tube("metal_dark", [(x, y, z + zz) for (x, y), z in zip(pts, zs)], .022, 4)
    for (x, y), z in zip(pts, zs):
        m.box("concrete" if kind != "wood" else "wood", (x, y, z + h / 2), (.09, .09, h), bottom=False,
              color=None if kind == "sheet" else ("#8f8b81" if kind != "wood" else "#6b4a33"))

def _yard(m, b, r):
    """Front-yard fence: a run just outside each road-facing ring edge, gate gap in the middle.
    A run is drawn only where every sample is free of lanes and of neighbours."""
    ring = b.ring
    roads = [rd for rd in D.in_cell("roads", b["cell"]) if rd["kind"] in ("residential", "service", "track")]
    lines = [shapely.LineString(rd["pts"]) for rd in roads]
    others = shapely.union_all([o.poly() for o in D.buildings if o.id != b["id"] and o.poly().distance(shapely.Point(b.centre)) < 40])
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q)
        if L < 5: continue
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = uy, -ux                                  # right of travel = outward on a ccw ring
        mx, my = (p[0] + q[0]) / 2 + nx * 3.0, (p[1] + q[1]) / 2 + ny * 3.0
        if min(ln.distance(shapely.Point(mx, my)) for ln in lines) > 16: continue     # only road-facing sides
        kind = r.choice(["wire", "wire", "wood", "sheet"])
        h = 1.8 if kind == "sheet" else 1.15
        a = (p[0] + nx * 2.2 + ux * .4, p[1] + ny * 2.2 + uy * .4)
        c = (q[0] + nx * 2.2 - ux * .4, q[1] + ny * 2.2 - uy * .4)
        n = max(2, round(math.dist(a, c) / .5))
        ok = True
        for k in range(n + 1):
            x, y = a[0] + (c[0] - a[0]) * k / n, a[1] + (c[1] - a[1]) * k / n
            if R.in_lane(x, y, .25) or others.distance(shapely.Point(x, y)) < .25: ok = False; break
        if not ok: continue
        gx, gy = (c[0] - a[0]) * .16, (c[1] - a[1]) * .16
        mx2, my2 = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
        _fence(m, a, (mx2 - gx, my2 - gy), kind, r, h)
        _fence(m, (mx2 + gx, my2 + gy), c, kind, r, h)

def _clothes(m, x, y, rot, r):
    z = ground(x, y)
    a = math.radians(rot); ux, uy = math.cos(a), math.sin(a)
    L = 5.5 + 3 * r.random()
    p1, p2 = (x - ux * L / 2, y - uy * L / 2), (x + ux * L / 2, y + uy * L / 2)
    for t in (0, .25, .5, .75, 1):                       # poles and hanging cloth must stay clear of houses
        px, py = p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t
        if not _free(px, py, .4): return
    for p in (p1, p2):
        m.tube("metal", [(p[0], p[1], ground(*p)), (p[0], p[1], ground(*p) + 2.1)], .025, 5)
    z1, z2 = ground(*p1) + 2.05, ground(*p2) + 2.05
    m.tube("metal_dark", [(p1[0], p1[1], z1), ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, (z1 + z2) / 2 - .12), (p2[0], p2[1], z2)], .008, 4)
    for k in range(r.choice((2, 2, 3))):
        t = .2 + .25 * k + .08 * r.random()
        cx, cy = p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t
        cz = z1 + (z2 - z1) * t - .12 * math.sin(math.pi * t)
        w = .55 + .3 * r.random(); hh = .9 + .4 * r.random()
        m.quad("fabric", (cx - ux * w / 2, cy - uy * w / 2, cz), (cx + ux * w / 2, cy + uy * w / 2, cz),
               (cx + ux * w / 2, cy + uy * w / 2, cz - hh), (cx - ux * w / 2, cy - uy * w / 2, cz - hh),
               color=r.choice(["#b9c2b0", "#c9b896", "#8fa3b8", "#d8d3c4", "#a3b5c0"]))

def _plot(m, cx, cy, w, d, r):
    """A fenced vegetable plot: soil over the terrain, a few shrub cards, corner posts."""
    for gx in range(-int(w / 2), int(w / 2) + 1):
        for gy in range(-int(d / 2), int(d / 2) + 1):
            if not _free(cx + gx, cy + gy, .3): return
    poly = shapely.box(cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2)
    m.drape("soil", poly, .05, 2.0)
    for x, y in poly.exterior.coords[:-1]:
        m.box("wood", (x, y, ground(x, y) + .5), (.07, .07, 1.0), bottom=False)
    for k in range(6):
        sx, sy = cx + (r.random() - .5) * (w - 1), cy + (r.random() - .5) * (d - 1)
        s = .5 + .5 * r.random(); a = r.uniform(0, 3.14)
        ux, uy = math.cos(a) * s / 2, math.sin(a) * s / 2
        z = ground(sx, sy)
        m.quad("leaf", (sx - ux, sy - uy, z), (sx + ux, sy + uy, z), (sx + ux, sy + uy, z + s), (sx - ux, sy - uy, z + s),
               color=r.choice(["#6f8f5a", "#7d9c66", "#5f7f4e"]), uv=[(0, 0), (1, 0), (1, 1), (0, 1)])

def _spur(m, b, road_pts, width_half):
    """Worn path from the house towards the nearest point of its road, stopping at the kerb."""
    c = b.centre
    line = shapely.LineString(road_pts)
    q = line.interpolate(line.project(shapely.Point(c)))
    d = shapely.Point(q); dx, dy = d.x - c[0], d.y - c[1]
    L = math.hypot(dx, dy)
    if L < 3: return
    ux, uy = dx / L, dy / L
    a = (c[0] + ux * 2.2, c[1] + uy * 2.2)
    e = (d.x - ux * (width_half + .6), d.y - uy * (width_half + .6))
    if not _free(*a, .2) or not _free(*e, .2): return
    _path(m, [a, ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2), e], 1.1, "soil")

def _planter(m, x, y, ang, r):
    """A concrete planter with shrubs; skipped when any corner would stand in a lane or a building."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    h = .62
    for u, v in [(-.7, -.7), (.7, -.7), (.7, .7), (-.7, .7)]:
        px, py = x + u * ca - v * sa, y + u * sa + v * ca
        if R.in_lane(px, py, .0) or (_OTHER is not None and _OTHER.distance(shapely.Point(px, py)) < .35): return
    z = ground(x, y)
    m.box("concrete", (x, y, z + h / 2), (1.4, 1.4, h), ang, "#a5a29a", bottom=False)
    m.box("soil", (x, y, z + h - .06), (1.24, 1.24, .1), ang, "#6f6152", bottom=False)
    for k in range(r.choice((2, 3, 3, 4))):
        s = .7 + .6 * r.random(); a = r.uniform(0, math.pi)
        ux, uy = math.cos(a) * s / 2, math.sin(a) * s / 2
        ox, oy = (r.random() - .5) * .5, (r.random() - .5) * .5
        px, py = x + ox * ca - oy * sa, y + ox * sa + oy * ca
        m.quad("leaf", (px - ux, py - uy, z + h), (px + ux, py + uy, z + h), (px + ux, py + uy, z + h + s * .95),
               (px - ux, py - uy, z + h + s * .95), color=r.choice(["#6f8f5a", "#7d9c66", "#5f7f4e", "#75905d"]),
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)])

def _terrace(m, bid, r):
    """Café tables and a parasol on the free pavement around a restaurant, towards its street side."""
    b = D.by_id.get(bid)
    if not b: return
    cx, cy = b.centre
    x0, y0, x1, y1 = b.poly().bounds
    r0 = max(x1 - x0, y1 - y0) / 2 + 1.1               # start outside the footprint
    e = b.main_edge()
    p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    dl = math.hypot(mx - cx, my - cy) or 1
    tx, ty = mx + (mx - cx) / dl * 2.5, my + (my - cy) / dl * 2.5     # a point on the street side
    spots = []
    for rad in [r0 + k * .8 for k in range(6)]:
        for adeg in range(0, 360, 30):
            a = math.radians(adeg)
            x, y = cx + rad * math.cos(a), cy + rad * math.sin(a)
            if not _free(x, y, .5): continue
            if any(math.hypot(x - sx, y - sy) < 1.7 for sx, sy in spots): continue
            spots.append((x, y))
    spots.sort(key=lambda s: math.hypot(s[0] - tx, s[1] - ty))
    spots = spots[:4]
    if not spots: return
    for i, (x, y) in enumerate(spots):
        z = ground(x, y)
        if i == 0:                                       # the parasol over the first table
            m.tube("metal_dark", [(x, y, z), (x, y, z + 2.35)], .03, 5)
            s = 1.15
            top = (x, y, z + 2.5)
            col = r.choice(["#a3543f", "#7d8b6a", "#b08948"])
            for k in range(4):
                a0, a1 = math.radians(90 * k + 10), math.radians(90 * (k + 1) + 10)
                m.quad("fabric", (x + s * math.cos(a0), y + s * math.sin(a0), z + 2.3),
                       (x + s * math.cos(a1), y + s * math.sin(a1), z + 2.3), top, top, color=col)
        m.box("wood", (x, y, z + .74), (.72, .72, .045), r.uniform(0, 90), "#8a6f4d", bottom=False)
        m.tube("metal_dark", [(x, y, z), (x, y, z + .74)], .035, 5)
        for k in range(2):                               # two chairs
            a = r.uniform(0, 2 * math.pi)
            cxx, cyy = x + .62 * math.cos(a), y + .62 * math.sin(a)
            if not _free(cxx, cyy, .3): continue
            m.box("wood", (cxx, cyy, z + .44), (.38, .38, .04), math.degrees(a), "#7a5f42", bottom=False)
            m.box("wood", (cxx + .17 * math.cos(a), cyy + .17 * math.sin(a), z + .62), (.04, .38, .4), math.degrees(a), "#7a5f42", bottom=False)

# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    global _NEAR, _OTHER
    _NEAR = _near(cell)
    r = rng(cell, "vill33")
    if lod > 0:
        return                                                       # far away: the ground modules are enough
    houses = [b for b in D.in_cell("buildings", cell)
              if b.get("kind") in ("house", "yes", "detached") and (b.get("levels") or 1) <= 2
              and (b.centre[1] < 5060 or 5100 < b.centre[1] < 5160)]
    roads = [rd for rd in D.in_cell("roads", cell) if rd["kind"] in ("residential", "service", "track")]
    # worn paths: the spine of the south lane, shifted to its kerb side, plus spurs from every second house
    _path(m, [(-2378, 5010), (-2360, 5016), (-2344, 5021), (-2330, 5024), (-2320, 5026)], 1.4, "soil")
    _path(m, [(-2392, 5046), (-2384, 5030), (-2379, 5012)], 1.2, "soil")
    _path(m, [(-2352, 5138), (-2350, 5126), (-2348, 5112), (-2344, 5104)], 1.2, "soil")
    for i, b in enumerate(houses):
        if i % 2: continue
        near = min(roads, key=lambda rd: shapely.LineString(rd["pts"]).distance(shapely.Point(b.centre)))
        _spur(m, b, near["pts"], (near.get("width") or 4) / 2)
    for b in houses:
        if rng(b.id, "yard").random() < .55:
            _yard(m, b, rng(b.id, "fence"))
    for (x, y, rot) in [(-2356, 5011, 15), (-2368, 5031, 80), (-2358, 5117, 5), (-2346, 5108, 70)]:
        if _free(x, y, 1.0): _clothes(m, x, y, rot, rng(x, y, "cl"))
    for (cx, cy, w, d) in [(-2347, 5029, 5, 6), (-2366, 5041, 5, 5), (-2344, 5116, 4, 5), (-2372, 5015, 5, 4)]:
        _plot(m, cx, cy, w, d, rng(cx, cy, "plot"))
    # gravel aprons in front of the garages
    for (cx, cy, w, d) in [(-2353, 5018.5, 5, 2.5), (-2397, 5049.5, 4, 2.5)]:
        poly = shapely.box(cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2)
        if all(_free(x, y, .1) for x, y in poly.exterior.coords): m.drape("gravel", poly, .04, 2.0)
    # café terraces of the two restaurants
    _terrace(m, "w26667320", rng("w26667320", "cafe"))
    _terrace(m, "w26649898", rng("w26649898", "cafe"))
    # planters along the street faces of the new blocks
    for bid, n, off in (("w914158154", 4, 2.6), ("w628075145", 3, 2.6), ("w914158153", 3, 2.6), ("w984611309", 3, 2.6)):
        b = D.by_id.get(bid)
        if not b: continue
        e = b.main_edge()
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        L = math.dist(p, q)
        if L < 4: continue
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = -uy, ux
        for sgn in (1, -1):
            mx, my = (p[0] + q[0]) / 2 + nx * sgn * off, (p[1] + q[1]) / 2 + ny * sgn * off
            if not _free(mx, my, .8): continue
            for k in range(-n // 2, n // 2 + 1):
                px, py = mx + ux * k * 2.3, my + uy * k * 2.3
                if _free(px, py, .5): _planter(m, px, py, math.degrees(math.atan2(uy, ux)), rng(px, py, "pl"))

def place(cell):
    global _NEAR, _OTHER
    _NEAR = _near(cell)
    out = []
    def put(nm, x, y, rot, dz=.02, mg=.35):
        if R.in_lane(x, y, .25) or (_NEAR is not None and _NEAR.distance(shapely.Point(x, y)) < mg): return
        out.append((nm, x, y, ground(x, y) + dz, rot, 1.0))
    def bench(x, y, to_x, to_y):
        put("furniture/bench_iron", x, y, math.degrees(math.atan2(to_y - y, to_x - x)) + 90, .02, .45)
    def bin(x, y):
        put("furniture/bin_steel", x, y, rng(x, y, "bin").uniform(0, 360), .02, .4)
    # bus stop by the main road east of the kiosk
    bx, by = -2219.0, 5042.0
    q = R.push_out(bx, by, .8) or (bx, by)
    bench(q[0], q[1], -2237, 5049)
    bin(q[0] + 1.6, q[1] - 1.0)
    # benches, bins and bike racks at the block entrances
    for bid in ("w914158154", "w628075145", "w984611309", "w914158153"):
        b = D.by_id.get(bid)
        if not b: continue
        e = b.main_edge()
        p, q2 = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        L = math.dist(p, q2)
        ux, uy = (q2[0] - p[0]) / L, (q2[1] - p[1]) / L
        nx, ny = -uy, ux
        mx, my = (p[0] + q2[0]) / 2, (p[1] + q2[1]) / 2
        for sgn in (1, -1):
            ex, ey = mx + nx * sgn * 2.8, my + ny * sgn * 2.8
            if R.in_lane(ex, ey, .25) or _NEAR.distance(shapely.Point(ex, ey)) < .5: continue
            bench(ex - ux * 1.6, ey - uy * 1.6, ex, ey)
            put("furniture/bin_steel", ex + ux * 2.0, ey + uy * 2.0, 0)
            put("furniture/bike_rack", ex + ux * 3.4, ey + uy * 3.4, math.degrees(math.atan2(uy, ux)))
            break
    # bin + bag by the kiosk on the main road
    put("furniture/bin_steel", -2227.5, 5026.5, 30)
    put("furniture/trashbag", -2226.5, 5025.5, 140)
    return out