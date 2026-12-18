"""Cell c23_14 — Sredets West, between бул. Патриарх Евтимий and улица Хан Аспарух.

Two big interwar courtyards behind the street walls, so the cell file lives in them:
worn gravel paths crossing the yards, fenced garden plots with soil and fruit trees,
a couple of clotheslines, cafe terraces on the pavement in front of the mapped
cafes/restaurants/bars, benches under the courtyard trees, bollards at the parking
entry and a small kindergarten yard. lod1 gets nothing: the yards read fine from
above and the streets are already busy.

Metres, z-up, everything draped on ground(x, y). Nothing stands in a traffic lane
(roads.in_lane) and nothing is inside a building footprint.
"""
import math
from shapely.geometry import Point, box, LineString
from shapely import union_all
from ks import D, ground, rng, surfaces
from ks import roads as RO

CELL = "c23_14"
GR_DZ = 0.10            # gravel paths over the yard (yard surface sits at +0.06)
SOIL_DZ = 0.07
FENCE_H = 1.15
PATH_W = 1.1            # half width of the worn paths

# worn gravel paths: the yards are narrow passages between the rows of blocks, so the
# paths run along the free corridors and get clipped where a block stands in the way
PATHS = [
    [(2878, 1266.5), (2910, 1266.8), (2941, 1266.5)],  # court A, middle corridor
    [(2944, 1267.8), (2960, 1267.8), (2978, 1267.8)],  # court A, east corridor
    [(2905, 1262), (2904, 1281)],                    # court A, short north-south link
    [(2884, 1337.5), (2912, 1337.5), (2929, 1339)],  # court B, middle corridor
    [(2920, 1366), (2940, 1366), (2960, 1366)],      # court B, north corridor
]
# fenced garden plots (x0, y0, w, h, gate side 0..3): small squares in the free yard gaps
PLOTS = [
    (2882, 1274.0, 5.0, 5.0, 0),
    (2940, 1336.0, 5.0, 5.0, 2),
]
CLOTHES = ["#b9b3a6", "#8fa3b0", "#c2b49a", "#a67f6e", "#9aa88f"]   # faded shirts, sheets
WOOD, WOOD2, METAL = "#8d7c66", "#7c6c58", "#5d6165"


# ------------------------------------------------------------------ helpers
def _free(cell):
    """Courtyard ground clear of traffic lanes, plus the cell's surfaces."""
    sf = surfaces(cell)
    yd = sf.get("yard")
    if yd is None or yd.is_empty:
        return None, sf
    cb = box(*D.cells[cell]["bounds"])
    lane = union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                      for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                      and RO.line(r).intersects(cb.buffer(30))])
    return yd.intersection(cb).difference(lane.buffer(.35)), sf


def _lerp(p, q, t):
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


def _door_point(b, p, off):
    """Point off the wall, 'off' metres outside it, at the mapped door/poi position."""
    e = b.edges[p["edge"]]
    i = e["i"]
    p0, p1 = b.ring[i], b.ring[(i + 1) % len(b.ring)]
    L = e["len"]
    if not (0.8 < p["at"] < L - 0.8):
        return None
    nx, ny = e["normal"]
    dx, dy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
    x, y = p0[0] + dx * p["at"] + nx * off, p0[1] + dy * p["at"] + ny * off
    return x, y, math.degrees(math.atan2(ny, nx))


def _fence(m, rect, z, gate_side):
    """One plot: wood posts every ~2 m, two rails, a gate gap on one side."""
    x0, y0, w, h, gs = rect
    x1, y1 = x0 + w, y0 + h
    sides = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
    for si, (p, q) in enumerate(sides):
        segs = [(p, q)]
        if si == gs:
            L = math.dist(p, q)
            segs = [(p, _lerp(p, q, (L - 1.6) / 2 / L)), (_lerp(p, q, (L + 1.6) / 2 / L), q)]
        for a, b in segs:
            L = math.dist(a, b)
            ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            for rz in (.45, .95):
                m.box("wood", (mx, my, z + rz), (L, .06, .06), ang, WOOD)
            n = max(2, int(math.ceil(L / 2.0)))
            for k in range(n + 1):
                u, v = _lerp(a, b, k / n)
                m.box("wood", (u, v, z + FENCE_H / 2), (.09, .09, FENCE_H), 0, WOOD2)


def _bench(m, x, y, z, rot):
    m.box("wood", (x, y, z + .45), (1.3, .45, .06), rot, WOOD)
    # backrest on the far side, seat facing the tree it was placed under
    m.box("wood", (x - .22 * math.sin(math.radians(rot)), y + .22 * math.cos(math.radians(rot)), z + .72),
          (1.3, .06, .5), rot, WOOD2)
    for s in (-.55, .55):
        lx = x + s * math.cos(math.radians(rot))
        ly = y + s * math.sin(math.radians(rot))
        m.box("metal_dark", (lx, ly, z + .22), (.08, .4, .44), rot, METAL)


def _table(m, x, y, z, rot):
    m.box("wood", (x, y, z + .73), (.72, .72, .05), rot, WOOD)
    m.tube("metal_dark", [(x, y, z), (x, y, z + .73)], .04, 6)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for sgn in (-1, 1):
        cx, cy = x - s * sgn * .72, y + c * sgn * .72
        m.box("wood", (cx, cy, z + .44), (.4, .4, .04), rot, WOOD)
        m.box("wood", (cx - s * sgn * .18, cy + c * sgn * .18, z + .66), (.4, .05, .44), rot, WOOD2)
        for u in (-.16, .16):
            for v in (-.16, .16):
                m.tube("metal_dark", [(cx + u * c - v * s, cy + u * s + v * c, z),
                                      (cx + u * c - v * s, cy + u * s + v * c, z + .44)], .02, 4)


def _terrace_spots(cell):
    """[(x, y, z, rot, kind)] in front of mapped cafe/restaurant/bar/pub/fast_food doors,
    only where the pavement (or yard) really reaches and no lane comes close."""
    out = []
    sf = surfaces(cell)
    for b in D.in_cell("buildings", cell):
        for p in b.pois or []:
            if not p["kind"].startswith(("amenity=cafe", "amenity=restaurant", "amenity=bar",
                                         "amenity=pub", "amenity=fast_food")):
                continue
            q = _door_point(b, p, 2.6)
            if q is None:
                continue
            x, y, rot = q
            # the table and its chairs reach ~1 m around the spot: keep the whole footprint clear
            if RO.in_lane(x, y, 1.2) or any(RO.in_lane(x + u, y + v, .15)
                                            for u, v in ((1.1, 0), (-1.1, 0), (0, 1.1), (0, -1.1))):
                continue
            hit = None
            for k in ("pavement", "yard"):
                g = sf.get(k)
                if g is not None and g.contains(Point(x, y)):
                    hit = k
                    break
            if hit is None:
                continue
            out.append((x, y, ground(x, y), rot + 90, p["kind"]))
    return out


def _kindergarten_spot(cell):
    for b in D.in_cell("buildings", cell):
        for p in b.pois or []:
            if p["kind"] != "amenity=kindergarten":
                continue
            for off in (4.0, 6.0, 8.0):
                q = _door_point(b, p, off)
                if q and not RO.in_lane(q[0], q[1], 1.5) and not any(
                        RO.in_lane(q[0] + u, q[1] + v, .15) for u, v in ((1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5))):
                    sf = surfaces(cell)
                    yd = sf.get("yard")
                    if yd is not None and yd.contains(Point(q[0], q[1])):
                        return q
    return None


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod:
        return                                             # nothing extra above lod0
    F, sf = _free(cell)
    if F is None:
        return
    r = rng(cell, "yards")
    yd = sf.get("yard")

    # ---- worn gravel paths, notched around the trunks that were mapped here first
    trunks = union_all([Point(p["x"], p["y"]).buffer(.55)
                        for p in D.points.get("tree", []) if p.get("cell") == cell])
    for pts in PATHS:
        g = LineString(pts).buffer(PATH_W, cap_style=2).intersection(F).difference(trunks)
        if g.is_empty or g.area < 4:
            continue
        m.drape("gravel", g, GR_DZ, 3.0, color="#b7ac97")
        c = g.buffer(-.45)                                # a lighter centre worn by feet
        if not c.is_empty and c.area > 4:
            m.drape("gravel", c, GR_DZ + .02, 3.0, color="#c4baa6")

    # ---- garden plots: soil, fence, a clothesline now and then
    for i, rect in enumerate(PLOTS):
        poly = box(*rect[:2], rect[0] + rect[2], rect[1] + rect[3])
        if not F.contains(poly):
            continue
        x0, y0, w, h, gs = rect
        z = ground(x0 + w / 2, y0 + h / 2)
        m.drape("soil", poly, SOIL_DZ, 3.0, color="#7d6a54")
        _fence(m, rect, z + .05, gs)
        for k in range(2):                                      # tilled soil ridges with greens
            ry = y0 + .9 + k * .8
            m.box("soil", (x0 + w / 2, ry, z + .05 + .07), (w - 1.6, .42, .14), 0, "#6b5844")
            m.box("light_green", (x0 + w / 2, ry, z + .05 + .17), (w - 1.8, .3, .08), 0, "#59713f")
        if i in (0, 1):                                   # clothesline across the plot
            a = (x0 + 1.2, y0 + h / 2)
            b = (x0 + w - 1.2, y0 + h / 2)
            m.tube("wood", [(a[0], a[1], z), (a[0], a[1], z + 2.1)], .04, 5, WOOD)
            m.tube("wood", [(b[0], b[1], z), (b[0], b[1], z + 2.1)], .04, 5, WOOD)
            for hgt in (1.5, 1.85):
                m.tube("metal_dark", [(a[0], a[1], z + hgt), (b[0], b[1], z + hgt)], .015, 4, "#8a877f")
            for k in range(3):
                u = a[0] + (b[0] - a[0]) * (.25 + .25 * k)
                col = CLOTHES[r.randrange(len(CLOTHES))]
                ww, hh = .5 + r.random() * .15, .6 + r.random() * .15
                for hgt in (1.5, 1.85):
                    m.quad("fabric", (u - ww / 2, a[1], z + hgt), (u + ww / 2, a[1], z + hgt),
                           (u + ww / 2, a[1], z + hgt - hh), (u - ww / 2, a[1], z + hgt - hh), color=col)
                    m.quad("fabric", (u - ww / 2, a[1], z + hgt - hh), (u + ww / 2, a[1], z + hgt - hh),
                           (u + ww / 2, a[1], z + hgt), (u - ww / 2, a[1], z + hgt), color=col)

    # ---- cafe terraces on the pavement
    for x, y, z, rot, kind in _terrace_spots(cell):
        n = 2 if ("cafe" in kind or "restaurant" in kind) else 1
        for k in range(n):
            _table(m, x + (k - (n - 1) / 2) * 1.7 * math.cos(math.radians(rot + 90)),
                   y + (k - (n - 1) / 2) * 1.7 * math.sin(math.radians(rot + 90)), z, rot)

    # ---- benches under the courtyard trees (a few, not all), on yard or lawn
    gr = sf.get("grass")
    nb = 0
    for p in D.points.get("tree", []):
        if p.get("cell") != cell or nb >= 5:
            continue
        x, y = p["x"], p["y"]
        if yd is None or not (yd.contains(Point(x, y)) or (gr is not None and gr.contains(Point(x, y)))):
            continue
        bx, by = x + 2.2, y - 1.4
        on = F.contains(Point(bx, by)) or (gr is not None and gr.contains(Point(bx, by)))
        if not on or RO.in_lane(bx, by, 1.0):
            continue
        if min(LineString(p).distance(Point(bx, by)) for p in PATHS) < 1.5:
            continue                                             # not standing on the path
        nb += 1
        _bench(m, bx, by, ground(bx, by), math.degrees(math.atan2(y - by, x - bx)) + 90)


# ------------------------------------------------------------------ place
def place(cell):
    F, sf = _free(cell)
    if F is None:
        return
    r = rng(cell, "props")
    pk = sf.get("parking")
    pav = sf.get("pavement")

    # ---- fruit trees in the garden plots (back corner, clear of the clothesline)
    for x0, y0, w, h, gs in PLOTS:
        cx, cy = x0 + 1.05, y0 + h - 1.05
        if F.contains(Point(cx, cy)):
            yield "trees/fruit", cx, cy, ground(cx, cy), r.uniform(0, 360), r.uniform(.85, 1.0)

    # ---- picnic tables in the wider pockets of the passages
    for px, py in ((2957, 1326), (2912, 1270.5)):
        if F.contains(Point(px, py)) and not RO.in_lane(px, py, 1.0):
            yield "furniture/picnic_table", px, py, ground(px, py), r.uniform(0, 180), 1.0

    # ---- bike racks beside mapped shop entrances, on the pavement
    n = 0
    for b in D.in_cell("buildings", cell):
        for e in b.entrances or []:
            q = _door_point(b, e, 1.6)
            if q is None or n >= 2:
                continue
            sx, sy = q[0], q[1]
            if not RO.in_lane(sx, sy, .5) or pav is None or not pav.contains(Point(sx, sy)):
                continue
            n += 1
            yield "furniture/bike_rack", sx, sy, ground(sx, sy), r.uniform(0, 180), 1.0

    # ---- one electric cabinet in a quiet corner of the passages
    for cx, cy in ((2935, 1271), (2942.5, 1343.5)):
        if F.contains(Point(cx, cy)):
            yield "furniture/cabinet", cx, cy, ground(cx, cy), 0, 1.0
            break

    # ---- bollards closing the parking entry on its west edge
    if pk is not None and not pk.is_empty:
        x0, y0, x1, y1 = pk.bounds
        for k in range(3):
            bx, by = x0 + .6, y0 + 2.5 + k * 5.0
            if by < y1 - 1 and (pk.contains(Point(bx, by)) or F.contains(Point(bx, by))) \
                    and not RO.in_lane(bx, by, .4):
                yield "furniture/bollard", bx, by, ground(bx, by), 0, 1.0

    # ---- a slide and a seesaw in the kindergarten yard
    sp = _kindergarten_spot(cell)
    if sp and F.contains(Point(sp[0], sp[1])):
        x, y = sp
        yield "furniture/slide", x, y, ground(x, y), r.uniform(0, 360), 1.0
        sx, sy = x + 3.5, y + 1.0
        if F.contains(Point(sx, sy)) and not RO.in_lane(sx, sy, 1.0):
            yield "furniture/seesaw", sx, sy, ground(sx, sy), r.uniform(0, 360), 1.0