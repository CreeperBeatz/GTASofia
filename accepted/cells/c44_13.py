"""c44_13: the 20-floor towers бл.32А/33/33А, the shop pavilion, houses on Коста Петрунов,
garage row by Гунди. Courtyards get entrance landings, worn paths, benches, bins; the houses
get a wired yard and a clothes line; the garages a gravel apron."""
import math
from shapely.geometry import Point, Polygon, LineString, box as SBox
from shapely import affinity
from ks import D, ground, rng, surfaces
from ks.data import cell_box
from ks import roads as R

POST, RAIL_R = .07, .014
LAND_L, LAND_W = 5.0, 2.2
PATH_W, PATH_L = 1.8, 9.0
CLOTH = ["#aebdca", "#b9ab94", "#8e9aa6", "#a3ab9c", "#c0b9aa", "#96a0ad"]
_SURF = {}
_CELL = None


def _rot_rect(cx, cy, l, w, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    return Polygon([(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
                    for dx, dy in [(-l / 2, -w / 2), (l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2)]])


def _surf(x, y):
    if not _SURF:
        _SURF.update(surfaces(_CELL))
    for k, g in _SURF.items():
        if g.contains(Point(x, y)):
            return k
    return ""


def _z(x, y):
    g = ground(x, y)
    return g + .13 if _surf(x, y) == "pavement" else g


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


def _landing(m, b):
    es = [e for e in b["edges"] if e["party"] < .5 and e.get("road_dist", 99) < 30]
    if not es:
        return
    e = max(es, key=lambda e: e["len"])
    ring = b["ring"]
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = e["normal"]
    ang = math.atan2(q[1] - p[1], q[0] - p[0])
    s = surfaces(_CELL)
    cbox = cell_box(_CELL)
    cx, cy = mx + nx * (LAND_W / 2 + .6), my + ny * (LAND_W / 2 + .6)
    land = _rot_rect(cx, cy, LAND_L, LAND_W, ang).intersection(cbox)
    if land.geom_type != "Polygon" or land.area < 6:
        return
    if any(s.get(bad) and land.intersects(s[bad]) for bad in ("carriageway", "building", "water")):
        return
    m.drape("paving", land, .12, step=2)
    pcx, pcy = mx + nx * (LAND_W + PATH_L / 2 + .6), my + ny * (LAND_W + PATH_L / 2 + .6)
    path = _rot_rect(pcx, pcy, PATH_L, PATH_W, ang).intersection(cbox)
    if path.geom_type == "Polygon" and not any(s.get(bad) and path.intersects(s[bad]) for bad in ("carriageway", "building", "water")):
        m.drape("soil", path, .07, step=2)


def build(cell, m, lod):
    global _CELL
    _CELL = cell
    if lod > 0:
        return
    r = rng(cell, "c13")
    # ---- towers: landings + worn paths
    for bid in ("w166205412", "w166203541", "w166203504"):
        _landing(m, D.by_id[bid])
    # ---- shop pavilion: paved apron on the street side
    b = D.by_id["w412842591"]
    e = max((e for e in b["edges"] if e.get("road_dist", 99) < 20), key=lambda e: e["len"])
    ring = b["ring"]
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = e["normal"]
    ang = math.atan2(q[1] - p[1], q[0] - p[0])
    m.drape("paving", _rot_rect(mx + nx * 2.0, my + ny * 2.0, 12.0, 3.0, ang), .12, step=2)
    # ---- houses on Коста Петрунов: wired yard + clothes line
    for bid in ("w258881971", "w301691208"):
        hb = D.by_id[bid]
        hpoly = Polygon(hb["ring"], hb.get("holes") or ())
        yard = hpoly.buffer(2.2, join_style=2)
        ext = list(yard.exterior.coords)[:-1]
        # keep the fence off the building itself and off roads
        if not R.in_lane(ext[0][0], ext[0][1]):
            _wire_fence(m, [ext + [ext[0]]], h=1.1)
        # clothes line just outside the wall, inside the fence, along the longest edge
        e = max(hb["edges"], key=lambda e: e["len"])
        ring = hb["ring"]
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = e["normal"]
        if hpoly.contains(Point(mx + nx * 1.5, my + ny * 1.5)):
            nx, ny = -nx, -ny
        L = e["len"]
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        half = min(2.0, L / 2 - .3)
        _clothesline(m, mx + nx * 1.5 - ux * half, my + ny * 1.5 - uy * half,
                     mx + nx * 1.5 + ux * half, my + ny * 1.5 + uy * half, r)
    # ---- south-east part of the Боян Магесник 84 yard (house lies on the cell border)
    hb = D.by_id["w258881973"]
    hpoly = Polygon(hb["ring"], hb.get("holes") or ())
    yard = hpoly.buffer(2.4, join_style=2)
    inpart = yard.intersection(SBox(7000, 1000, 7200, 1200))
    if inpart.geom_type == "Polygon":
        free = LineString(list(inpart.exterior.coords)).difference(hpoly.buffer(.3))
        parts = [list(g.coords) for g in getattr(free, "geoms", [free])
                 if g.geom_type == "LineString" and g.length > .3]
        _wire_fence(m, parts, h=1.2)
    nx, ny = .72, -.69
    _clothesline(m, 7066.3 + nx * 1.3, 1192.2 + ny * 1.3, 7073.0 + nx * 1.3, 1199.2 + ny * 1.3, r)
    e = hb["edges"][2]
    ring = hb["ring"]
    p, q = ring[2], ring[3]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    ang = math.atan2(q[1] - p[1], q[0] - p[0])
    path = _rot_rect(mx + nx * 4.0, my + ny * 4.0, 3.0, 1.6, ang)
    s = surfaces(cell)
    if not any(s.get(bad) and path.intersects(s[bad]) for bad in ("carriageway", "building", "water")):
        m.drape("soil", path, .07, step=2)
    # ---- garage row: gravel apron in front
    for bid in ("w1452297130", "w1452297131"):
        gb = D.by_id[bid]
        es = [e for e in gb["edges"] if e.get("road_dist", 99) < 8]
        if not es:
            continue
        e = max(es, key=lambda e: e["len"])
        ring = gb["ring"]
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = e["normal"]
        ang = math.atan2(q[1] - p[1], q[0] - p[0])
        m.drape("gravel", _rot_rect(mx + nx * 1.6, my + ny * 1.6, 4.5, 2.6, ang), .05, step=2)


def place(cell):
    global _CELL
    _CELL = cell
    # benches and bins at the tower entrances
    for bid in ("w166205412", "w166203541", "w166203504"):
        b = D.by_id[bid]
        es = [e for e in b["edges"] if e["party"] < .5 and e.get("road_dist", 99) < 30]
        if not es:
            continue
        e = max(es, key=lambda e: e["len"])
        ring = b["ring"]
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = e["normal"]
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        bx, by = R.push_out(mx + nx * 2.6, my + ny * 2.6, .8)
        if not R.in_lane(bx, by):
            yield "furniture/bench_iron", bx, by, ground(bx, by), ang + 90, 1.0
        tx, ty = R.push_out(bx + nx * 1.4 + ux * 2.4, by + ny * 1.4 + uy * 2.4, .6)
        if not R.in_lane(tx, ty):
            yield "furniture/bin_steel", tx, ty, ground(tx, ty), 0, 1.0
    # shop apron: bench + bin
    b = D.by_id["w412842591"]
    e = max((e for e in b["edges"] if e.get("road_dist", 99) < 20), key=lambda e: e["len"])
    ring = b["ring"]
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = e["normal"]
    bx, by = R.push_out(mx + nx * 3.2, my + ny * 3.2, .8)
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    if not R.in_lane(bx, by):
        yield "furniture/bench", bx, by, ground(bx, by), ang + 90, 1.0
        tx, ty = R.push_out(bx + 1.2, by + 1.2, .6)
        if not R.in_lane(tx, ty):
            yield "furniture/bin_steel", tx, ty, ground(tx, ty), 0, 1.0