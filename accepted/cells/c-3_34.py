"""c-3_34 — the old village (махала) north of bul. Панчо Владигеров + the metro portals.

One-floor houses and garage rows on dirt and gravel lanes (331-ва, 330-та, 329-та),
yards with wire and plank fences, clothes lines, vegetable plots, a transformer hut,
worn dirt paths from every gate to the kerb, benches and bins at the two metro
entrances and the bus stop.  All heights from ground(x, y); nothing in a lane.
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

_NEAR = None

def _free(x, y, margin=.4):
    """Outside every building and outside every traffic lane."""
    if R.in_lane(x, y, .2): return False
    if _NEAR is not None and _NEAR.distance(shapely.Point(x, y)) < margin: return False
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

def _transformer(m, x, y, r):
    z = ground(x, y)
    m.box("concrete", (x, y, z + .9), (1.7, 1.0, 1.8), color="#a9a49a")
    m.box("concrete", (x, y, z + 1.85), (1.9, 1.2, .12), color="#8f8b81")
    m.quad("metal_dark", (x - .5, y - .501, z + .7), (x + .5, y - .501, z + .7), (x + .5, y - .501, z + 1.3), (x - .5, y - .501, z + 1.3), color="#514d46")

# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    global _NEAR
    _NEAR = _near(cell)
    r = rng(cell, "vill")
    if lod > 0:
        return                                                       # far away: the ground modules are enough
    houses = [b for b in D.in_cell("buildings", cell) if b.get("kind") in ("house", "yes", "detached", "apartments") and (b.get("levels") or 1) <= 3]
    roads = [rd for rd in D.in_cell("roads", cell) if rd["kind"] in ("residential", "service", "track")]
    # worn paths: the main lane spine of 330-та plus a spur from every second house
    _path(m, [(-2226, 5210), (-2228, 5222), (-2225, 5236), (-2222, 5248), (-2226, 5262), (-2230, 5276), (-2238, 5288)], 1.5, "soil")
    _path(m, [(-2250, 5342), (-2244, 5330), (-2238, 5318), (-2233, 5306), (-2230, 5296)], 1.3, "soil")
    for i, b in enumerate(houses):
        if i % 2: continue
        near = min(roads, key=lambda rd: shapely.LineString(rd["pts"]).distance(shapely.Point(b.centre)))
        _spur(m, b, near["pts"], (near.get("width") or 4) / 2)
    for b in houses:
        if rng(b.id, "yard").random() < .5:
            _yard(m, b, rng(b.id, "fence"))
    for (x, y, rot) in [(-2222, 5240, 10), (-2214, 5266, 80), (-2226, 5290, 5), (-2216, 5327, 75), (-2236, 5310, 20)]:
        if _free(x, y, 1.0): _clothes(m, x, y, rot, rng(x, y, "cl"))
    for (cx, cy, w, d) in [(-2210, 5252, 5, 7), (-2231, 5282, 6, 5), (-2212, 5318, 5, 6), (-2240, 5262, 5, 5), (-2224, 5246, 4, 5)]:
        _plot(m, cx, cy, w, d, rng(cx, cy, "plot"))
    for (x, y) in [(-2247, 5286), (-2254, 5310), (-2205, 5296)]:
        if _free(x, y, .8): _transformer(m, x, y, rng(x, y, "tr"))
    # gravel aprons in front of the garage rows
    for (cx, cy, w, d) in [(-2216, 5260, 7, 3), (-2204, 5244, 6, 3), (-2226, 5231, 6, 3)]:
        poly = shapely.box(cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2)
        if all(_free(x, y, .1) for x, y in poly.exterior.coords): m.drape("gravel", poly, .04, 2.0)

def place(cell):
    global _NEAR
    _NEAR = _near(cell)
    out = []
    def bench(x, y, to_x, to_y):
        if not _free(x, y, .3): return
        z = ground(x, y) + .13
        out.append(("furniture/bench", x, y, z, math.degrees(math.atan2(to_y - y, to_x - x)), 1.0))
    def bin(x, y):
        if not _free(x, y, .3): return
        q = R.push_out(x, y, .5) or (x, y)
        out.append(("furniture/bin_steel", q[0], q[1], ground(*q) + .02, rng(q[0], q[1], "bin").uniform(0, 360), 1.0))
    bench(-2262, 5389, -2267, 5392)                      # metro portal "Люлин I"
    bench(-2231, 5353, -2237, 5358)                      # metro portal "Люлин VIII"
    bin(-2245, 5341)                                     # bus stop on the service road
    bin(-2252, 5368)
    for (nm, x, y, rot) in [("furniture/container", -2254, 5303, 20), ("furniture/trashbag", -2252, 5305, 140), ("furniture/container_green", -2251, 5301, 15)]:
        if _free(x, y, .5): out.append((nm, x, y, ground(x, y) + .02, rot, 1.0))
    return [o for o in out if not R.in_lane(o[1], o[2], .3)]