"""c44_14: the rail cutting edge. One house on the corner of Боян Магесник / Коста Петрунов with
a fenced yard, clothes line and shed; the old depot office (ribbon windows) with a worn yard path
and a bin. Nothing in the railway itself."""
import math
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

POST, RAIL_R = .07, .014
CLOTH = ["#aebdca", "#b9ab94", "#8e9aa6", "#a3ab9c", "#c0b9aa"]
_CELL = None


def _surf(x, y):
    return ""


def _samples(pts, closed, step=2.4):
    line = LineString(list(pts) + ([pts[0]] if closed else []))
    total = line.length
    out, s = [], 0.0
    while s < total:
        out.append(line.interpolate(s))
        s += step
    out.append(line.interpolate(total))
    return [(p.x, p.y) for p in out]


def _wire_fence(m, parts, h=1.1):
    """parts: list of polylines (each a list of (x,y)); a closed loop repeats its first point."""
    for pts in parts:
        smp = _samples(pts, False, 2.6)
        for x, y in smp:
            m.tube("wood", [(x, y, ground(x, y)), (x, y, ground(x, y) + h)], .05, 5, "#8f8d88")
        for i in range(len(smp) - 1):
            x0, y0 = smp[i]; x1, y1 = smp[i + 1]
            for zz in (h * .4, h * .7, h * .98):
                m.tube("metal_dark", [(x0, y0, ground(x0, y0) + zz), (x1, y1, ground(x1, y1) + zz)], RAIL_R, 4, "#70747a")


def _rot(cx, cy, a, u, v):
    ca, sa = math.cos(a), math.sin(a)
    return (cx + u * ca - v * sa, cy + u * sa + v * ca)


def _shed(m, cx, cy, a, l=3.0, w=2.2, h=2.2, rh=1.0):
    """small gabled shed: plaster walls, metal roof, door on the -v side"""
    z0 = ground(cx, cy) - .1
    ov = .25
    P = lambda u, v, z: (*_rot(cx, cy, a, u, v), z)
    for (u0, v0, u1, v1) in [(-l / 2, -w / 2, l / 2, -w / 2), (l / 2, -w / 2, l / 2, w / 2),
                             (l / 2, w / 2, -l / 2, w / 2), (-l / 2, w / 2, -l / 2, -w / 2)]:
        m.quad("plaster", P(u0, v0, z0), P(u1, v1, z0), P(u1, v1, z0 + h), P(u0, v0, z0 + h), color="#c9c2b4")
    # door on -v wall
    m.quad("door", P(-.45, -w / 2 - .02, z0), P(.45, -w / 2 - .02, z0), P(.45, -w / 2 - .02, z0 + 1.9), P(-.45, -w / 2 - .02, z0 + 1.9), color="#5c4433")
    # roof: two slopes + gables
    for s in (1, -1):
        m.quad("roof_metal", P(-l / 2 - ov, s * (w / 2 + ov), z0 + h - .05), P(l / 2 + ov, s * (w / 2 + ov), z0 + h - .05),
               P(l / 2 + ov, 0, z0 + h + rh), P(-l / 2 - ov, 0, z0 + h + rh), color="#8f9498")
    for s in (1, -1):
        m.tri("plaster", [P(s * l / 2, -w / 2, z0 + h), P(s * l / 2, w / 2, z0 + h), P(s * l / 2, 0, z0 + h + rh)], color="#c9c2b4")


def _clothesline(m, x0, y0, x1, y1, r):
    for x, y in ((x0, y0), (x1, y1)):
        m.tube("wood", [(x, y, ground(x, y)), (x, y, ground(x, y) + 2.1)], .045, 5, "#6b4a33")
    m.tube("metal_dark", [(x0, y0, ground(x0, y0) + 1.8), (x1, y1, ground(x1, y1) + 1.8)], .008, 4, "#4a4d50")
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(2, int(L / 2.2))
    for k in range(n):
        t = (k + .7) / (n + .4)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        zt = ground(cx, cy) + 1.78
        m.quad("fabric", (cx - .30, cy, zt), (cx + .30, cy, zt), (cx + .27, cy + .06, zt - .85), (cx - .27, cy + .06, zt - .85),
               color=r.choice(CLOTH))


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "c14")
    # ---- house on the corner: fenced yard, gate to Коста Петрунов, clothes line, shed
    # the house sits on the cell border: north-west part of the yard here, south-east in c44_13
    from shapely.geometry import box as SBox
    hb = D.by_id["w258881973"]
    hpoly = Polygon(hb["ring"], hb.get("holes") or ())
    yard = hpoly.buffer(2.4, join_style=2)
    inpart = yard.intersection(SBox(7000, 1200, 7200, 1400))
    if inpart.geom_type == "Polygon":
        free = LineString(list(inpart.exterior.coords)).difference(hpoly.buffer(.3))
        parts = [list(g.coords) for g in getattr(free, "geoms", [free])
                 if g.geom_type == "LineString" and g.length > .3]
        _wire_fence(m, parts, h=1.2)
    # clothes line in the north-west strip between wall and fence
    p1, p2 = (7057.1, 1200.9), (7063.8, 1207.9)
    nx, ny = -.72, .69
    _clothesline(m, p1[0] + nx * 1.3, p1[1] + ny * 1.3, p2[0] + nx * 1.3, p2[1] + ny * 1.3, r)
    # ---- depot office: worn yard path on the service-road side + bin
    ob = D.by_id["w413030317"]
    es = [e for e in ob["edges"] if e.get("road_dist", 99) < 20]
    if es:
        e = max(es, key=lambda e: e["len"])
        ring = ob["ring"]
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = e["normal"]
        ang = math.atan2(q[1] - p[1], q[0] - p[0])
        ca, sa = math.cos(ang), math.sin(ang)
        path = Polygon([(mx + nx * 3.0 + dx * ca - dy * sa, my + ny * 3.0 + dx * sa + dy * ca)
                        for dx, dy in [(-5.0, -1.0), (5.0, -1.0), (5.0, 1.0), (-5.0, 1.0)]])
        surf = surfaces(_CELL)
        if not any(surf.get(bad) and path.intersects(surf[bad]) for bad in ("carriageway", "building", "water")):
            m.drape("soil", path, .07, step=2)


def place(cell):
    ob = D.by_id["w413030317"]
    es = [e for e in ob["edges"] if e.get("road_dist", 99) < 20]
    if es:
        e = max(es, key=lambda e: e["len"])
        ring = ob["ring"]
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = e["normal"]
        bx, by = R.push_out(mx + nx * 2.5, my + ny * 2.5, .8)
        yield "furniture/bin_steel", bx, by, ground(bx, by), 0, 1.0