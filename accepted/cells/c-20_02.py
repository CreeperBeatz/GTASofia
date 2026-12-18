"""c-20_02: the Обзор road side of the slope: scattered villas and the old
hotel-restaurant "На Върха" (1960, 3 floors) with its bus stops named after it.
Details: worn paths from the doors to the road, the restaurant terrace with a
name sign and tables, planters, a worn path from the bus stop to the terrace."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, surfaces, rng
from ks import roads as R
from signs import sign_uv

PATH_W, PATH_DZ = 1.5, .12


def _roads(cell):
    return [(LineString(r["pts"]), r) for r in D.in_cell("roads", cell) if len(r.get("pts") or []) > 1]


def _near_line(lines, x, y):
    best = (1e18, None, None, None)
    for g, r in lines:
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < best[0]:
            best = (d, q.x, q.y, r)
    return best


def _door(b):
    ring = b.ring
    ed = b.get("entrances") or []
    if ed and ed[0].get("edge") is not None:
        i = ed[0]["edge"] % len(ring)
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q) or 1.0
        t = min(max((ed[0].get("at") or L / 2) / L, .05), .95)
        return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    me = b.main_edge()
    if me is not None:
        i = me["i"] % len(ring); p, q = ring[i], ring[(i + 1) % len(ring)]
        return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    return tuple(b.centre)


def _path(m, pts, w=PATH_W):
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / 2.0))
        for k in range(1, n + 1):
            t = k / n
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    m.ribbon("gravel", out, w, lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#b4aa9c")


def _clothesline(m, p, ang, r):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    a = (p[0] - ca * 2.5, p[1] - sa * 2.5); b = (p[0] + ca * 2.5, p[1] + sa * 2.5)
    za, zb = ground(*a), ground(*b)
    for q, z in ((a, za), (b, zb)):
        m.box("wood", (q[0], q[1], z + .95), (.07, .07, 1.95), 0, "#7a6a56")
    m.tube("rail", [(a[0], a[1], za + 1.85), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 + 1.78),
                    (b[0], b[1], zb + 1.85)], .008, 4, "#8a8d90")
    for _ in range(r.randrange(1, 3)):
        t = .25 + .5 * r.random()
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        m.box("fabric", (x, y, (za + zb) / 2 + 1.33), (.65, .03, .9), ang + 90,
              r.choice(["#b9b4a8", "#8d9aa5", "#a6766a"]))


def _terrace(m, b, r):
    """Paved terrace + name sign on the wall of the restaurant that faces the road."""
    cand = [e for e in (b.edges or []) if e.get("road") and (e.get("party") or 0) <= .5 and e["len"] >= 6]
    if not cand: return None
    e = min(cand, key=lambda e: e.get("road_dist") or 99)
    i = e["i"]; ring = b.ring
    p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    nx, ny = uy, -ux                                   # outward normal of a CCW ring
    u0, u1 = L * .12, L * .88
    ring2 = [(p[0] + ux * u0 + nx * .4, p[1] + uy * u0 + ny * .4),
             (p[0] + ux * u1 + nx * .4, p[1] + uy * u1 + ny * .4),
             (p[0] + ux * u1 + nx * 4.2, p[1] + uy * u1 + ny * 4.2),
             (p[0] + ux * u0 + nx * 4.2, p[1] + uy * u0 + ny * 4.2)]
    m.drape("paving_slab", shapely.Polygon(ring2), .15, 2, "#d6d0c2")
    # name sign on two posts at the outer edge, facing the road
    cx, cy = (p[0] + ux * (u0 + u1) / 2 + nx * 3.2, p[1] + uy * (u0 + u1) / 2 + ny * 3.2)
    z = ground(cx, cy)
    for s in (-1.15, 1.15):
        x, y = cx + ux * s, cy + uy * s
        m.box("metal", (x, y, ground(x, y) + 1.1), (.07, .07, 2.2), 0, "#5d6063")
    a = (cx - ux * 1.3, cy - uy * 1.3); c = (cx + ux * 1.3, cy + uy * 1.3)
    z0 = z + 1.75
    uv = sign_uv(b.name or "Ресторант")
    m.quad("sign", (a[0], a[1], z0), (c[0], c[1], z0), (c[0], c[1], z0 + .65), (a[0], a[1], z0 + .65), uv=uv)
    m.quad("sign", (c[0], c[1], z0), (a[0], a[1], z0), (a[0], a[1], z0 + .65), (c[0], c[1], z0 + .65), uv=uv)
    # two planters at the terrace corners
    for s in (u0 + .6, u1 - .6):
        x, y = p[0] + ux * s + nx * 3.0, p[1] + uy * s + ny * 3.0
        zz = ground(x, y)
        m.box("concrete", (x, y, zz + .25), (1.1, 1.1, .5), math.degrees(math.atan2(uy, ux)), "#a8a49c")
        m.box("soil", (x, y, zz + .52), (.9, .9, .06), 0, "#6a5847")
    return (cx, cy), (nx, ny), (ux, uy), z


def build(cell, m, lod):
    if lod >= 1: return
    r = rng(cell, "obzor")
    lines = _roads(cell)
    if not lines: return
    sf = surfaces(cell)
    bld = sf.get("building")
    rest = None
    for b in D.buildings:
        if b.cell != cell or b.kind == "shed": continue
        door = _door(b)
        d2, qx, qy, road = _near_line(lines, door[0], door[1])
        d = math.sqrt(d2)
        if (b.name or "").startswith("Ресторант"):
            rest = b
            continue
        if d > 40 or d < 3: continue
        vx, vy = door[0] - qx, door[1] - qy
        n = math.hypot(vx, vy) or 1.0
        vx, vy = vx / n, vy / n
        half = (road.get("width") or 6.8) / 2 + 1.0
        end = (qx + vx * half, qy + vy * half)
        mid = ((door[0] + end[0]) / 2 - vy * r.uniform(-.8, .8), (door[1] + end[1]) / 2 + vx * r.uniform(-.8, .8))
        _path(m, [door, mid, end])
        if r.random() < .28:
            p = (door[0] - vy * r.uniform(3.5, 5.0), door[1] + vx * r.uniform(3.5, 5.0))
            if not R.in_lane(p[0], p[1], .5) and (bld is None or not shapely.covers(bld, Point(*p))):
                _clothesline(m, p, math.degrees(math.atan2(vy, vx)) + 90, r)
    if rest is None: return
    out = _terrace(m, rest, r)
    if out is None: return
    (cx, cy), (nx, ny), (ux, uy), z = out
    # worn path from the bus stops to the terrace
    for p in D.points.get("bus_stop", []):
        if p["cell"] != cell: continue
        sx, sy = p["x"], p["y"]
        mid = ((sx + cx) / 2 + ny * 1.5, (sy + cy) / 2 - nx * 1.5)
        _path(m, [(sx, sy), mid, (cx + nx * 2.6, cy + ny * 2.6)], 1.3)


def place(cell):
    r = rng(cell, "props")
    rest = None
    for b in D.buildings:
        if b.cell == cell and (b.name or "").startswith("Ресторант"): rest = b
    if rest is None: return
    cand = [e for e in (rest.edges or []) if e.get("road") and (e.get("party") or 0) <= .5 and e["len"] >= 6]
    if not cand: return
    e = min(cand, key=lambda e: e.get("road_dist") or 99)
    i = e["i"]; ring = rest.ring
    p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    nx, ny = uy, -ux
    ang = math.degrees(math.atan2(ny, nx))
    for k, s in enumerate((-0.28, 0.0, 0.28)):
        x, y = p[0] + ux * (L / 2 + s * L) + nx * 1.9, p[1] + uy * (L / 2 + s * L) + ny * 1.9
        if R.in_lane(x, y, .3): continue
        yield "furniture/picnic_table", x, y, ground(x, y) + .12, ang + r.uniform(-10, 10), 1.0
    bx, by = p[0] + ux * (L / 2 - .42 * L) + nx * 3.9, p[1] + uy * (L / 2 - .42 * L) + ny * 3.9
    if not R.in_lane(bx, by, .3):
        yield "furniture/bin_steel", bx, by, ground(bx, by) + .12, r.uniform(0, 360), 1.0