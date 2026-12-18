"""Cell c09_17 (Разсадник Коньовица, the self-built quarter east of Даскал Коле).

Street-level detail on top of the ground modules:
  - worn dirt paths from the house / garage gates to the pavement edge (the
    diagonal lanes of Ташкови ливади, 385-та, 386-та, Даскал Коле)
  - clothes lines with a few garments in the back yards of the 1970s houses
  - benches and bins along the diagonal park strip w1147836642
  - a bench + bin at the north edge of the playground w312655822
  - bins by the shop doors, waste-container pads behind the shops
place(): the benches / bins / containers above (the cell's own light poles and
trees are placed by the props modules from D.points).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, roads

# ---- worn paths -----------------------------------------------------------------
PATH_W = (1.5, 2.3)        # width range of a worn path
PATH_DZ = 0.08             # soil sits 2 cm above the grass / yard drape
PATH_MAX_D = 15.0          # no path from a house farther than this from a road

# ---- clothes lines ---------------------------------------------------------------
LINE_H = 1.75              # post height
LINE_SAG = 0.14            # sag in the middle of the line
CLOTH_COLS = ("#c9cdd2", "#b0563f", "#7d94a8", "#d9d2c0", "#5d7060", "#a8b0b8", "#c2b6a0", "#8d6f5a")

# ---- park strip w1147836642: benches along the diagonal green
PARK_A, PARK_B = (46.5, 1884.0), (131.0, 1823.5)
PARK_T = (0.14, 0.40, 0.63, 0.88)

DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .03, "grass": .06, "yard": .06,
      "bare": .06, "playground": .06, "wood": .06}


def _ccw(ring):
    r = [tuple(p[:2]) for p in ring]
    a = sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))
    return r if a > 0 else r[::-1]


def _cls(sf, x, y):
    for k, g in sf.items():
        if g.contains(Point(x, y)):
            return k
    return None


def _allowed(sf):
    """Classes where worn dirt may be laid."""
    gs = [sf[k] for k in ("grass", "yard", "bare", "path_unpaved") if k in sf]
    return unary_union(gs) if gs else Polygon()


def _obstacles(cell):
    """(lane, buildings) unions near the cell, exactly as the checker builds them."""
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(30)
    ls = [roads.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in roads.drivable()
          if not r["tunnel"] and not r["bridge"] and roads.line(r).intersects(near)]
    lane = unary_union(ls) if ls else Point(1e7, 1e7)
    bs = [Polygon(b["ring"], b.get("holes") or ()) for b in D.buildings
          if b.get("ring") and Polygon(b["ring"], b.get("holes") or ()).intersects(near)]
    blds = unary_union(bs) if bs else Point(1e7, 1e7)
    return lane, blds


def _road_lines(cell):
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(30)
    return [roads.line(r) for r in roads.drivable()
            if not r["tunnel"] and not r["bridge"] and roads.line(r).intersects(near)]


def _worn(m, allowed, box, b, r, lines):
    """A worn dirt path from the house edge nearest a road towards that road."""
    ring = _ccw(b["ring"])
    poly = Polygon(ring)
    cen = np.array(poly.centroid.coords[0])
    near = [ln for ln in lines if ln.distance(Point(cen)) < 40]
    if not near:
        return
    ln = min(near, key=lambda L: L.distance(Point(cen)))
    best = None
    for p, q in zip(ring, ring[1:] + ring[:1]):
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        d = ln.distance(Point(mid))
        if best is None or d < best[0]:
            best = (d, np.asarray(mid, float))
    d, mid = best
    if d > PATH_MAX_D or d < 1.2:
        return
    n = mid - cen
    n = n / (np.hypot(*n) or 1)
    L = min(d - 1.4, 10.0)
    if L < 1.6:
        return
    w = r.uniform(*PATH_W)
    bend = r.uniform(-1.2, 1.2)
    end = mid + n * L + np.array([n[1], -n[0]]) * bend
    g = LineString([tuple(mid - n * 0.5), tuple(mid + n * L * 0.5 + np.array([n[1], -n[0]]) * bend * 0.6),
                    tuple(end)]).buffer(w / 2).intersection(allowed).intersection(box)
    if not g.is_empty and g.area > 2.0:
        m.drape("soil", g, dz=PATH_DZ, step=1.5)


def _clothes(m, allowed, box, b, r, lane, blds, lines):
    """Two posts and a sagging line with a few garments, in the back yard."""
    ring = _ccw(b["ring"])
    poly = Polygon(ring)
    cen = np.array(poly.centroid.coords[0])
    ln = min(lines, key=lambda L: L.distance(Point(cen))) if lines else None
    if ln is None:
        return
    best = None
    for p, q in zip(ring, ring[1:] + ring[:1]):
        mid = np.asarray(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), float)
        d = ln.distance(Point(mid))
        if best is None or d > best[0]:
            best = (d, mid, np.asarray(q, float) - np.asarray(p, float))
    d, mid, e = best
    if d < 7.0:
        return
    u = e / (np.hypot(*e) or 1)
    n = mid - cen
    n = n / (np.hypot(*n) or 1)
    if abs(np.dot(n, u)) > 0.9:                      # edge parallel to the view: skip
        pass
    p1 = mid + u * 3.0 + n * 3.2
    p2 = mid - u * 3.0 + n * 3.2
    sf = _SF
    for p in (p1, p2, mid + n * 3.2):
        if not (box.bounds[0] <= p[0] <= box.bounds[2] and box.bounds[1] <= p[1] <= box.bounds[3]):
            return
        if lane.contains(Point(*p)) or blds.contains(Point(*p)):
            return
        if _cls(sf, *p) not in ("grass", "yard", "bare"):
            return
    z1, z2 = ground(*p1), ground(*p2)
    for p, z in ((p1, z1), (p2, z2)):
        m.tube("wood", [(p[0], p[1], z - 0.15), (p[0], p[1], z + LINE_H)], 0.055, sides=6, color="#7a6547")
    zm = (z1 + z2) / 2 - LINE_SAG
    pm = mid + n * 3.2
    m.tube("metal_dark", [(p1[0], p1[1], z1 + LINE_H), (pm[0], pm[1], zm), (p2[0], p2[1], z2 + LINE_H)],
           0.012, sides=4, color="#3f454a")
    ang = math.degrees(math.atan2(u[1], u[0]))
    n_cloth = 1 + r.randrange(3)
    for k in range(n_cloth):
        t = 0.22 + 0.56 * (k + 0.5) / max(n_cloth, 1) + r.uniform(-0.05, 0.05)
        t = min(max(t, 0.15), 0.85)
        x = p1[0] + (p2[0] - p1[0]) * t
        y = p1[1] + (p2[1] - p1[1]) * t
        zt = (z1 + LINE_H) + ((z2 + LINE_H) - (z1 + LINE_H)) * t - LINE_SAG * 4 * t * (1 - t)
        wd, hh = r.uniform(0.55, 0.95), r.uniform(0.6, 0.95)
        m.box("fabric", (x, y, zt - hh / 2 - 0.03), (wd, 0.03, hh), ang,
              CLOTH_COLS[r.randrange(len(CLOTH_COLS))], bottom=False)


_SF = None


def build(cell, m, lod):
    global _SF
    if lod >= 1:
        return
    r = rng(cell, "detail")
    sf = surfaces(cell)
    _SF = sf
    allowed = _allowed(sf)
    box = shapely.box(*D.cells[cell]["bounds"])
    lane, blds = _obstacles(cell)
    lines = _road_lines(cell)

    for b in D.buildings:
        if b.get("cell") != cell or not b.get("ring"):
            continue
        kind = b.get("kind")
        if kind not in ("house", "apartments", "yes", "garage"):
            continue
        ring = b["ring"]
        if min(p[1] for p in ring) < box.bounds[1] - 2 or max(p[0] for p in ring) > box.bounds[2] + 2:
            pass                                          # still fine: the path is clipped
        rr = rng(b["id"], "path")
        p_path = 0.8 if kind == "garage" else (0.5 if kind in ("house", "yes") else 0.35)
        if rr.random() < p_path:
            _worn(m, allowed, box, b, rr, lines)
        if kind == "house" and rng(b["id"], "line").random() < 0.5:
            _clothes(m, allowed, box, b, rng(b["id"], "cloth"), lane, blds, lines)

    # ---- worn footpath along the whole diagonal park strip w1147836642
    g = LineString([PARK_A, PARK_B]).buffer(1.15).intersection(allowed).intersection(box)
    if not g.is_empty and g.area > 2.0:
        m.drape("soil", g, dz=PATH_DZ, step=1.5)


def place(cell):
    r = rng(cell, "place")
    sf = surfaces(cell)
    lane, blds = _obstacles(cell)
    lines_all = _road_lines(cell)
    box = shapely.box(*D.cells[cell]["bounds"])

    def ok(x, y, classes=("grass", "yard", "bare", "pavement", "path_paved", "playground")):
        if not (box.bounds[0] <= x <= box.bounds[2] and box.bounds[1] <= y <= box.bounds[3]):
            return False
        if roads.in_lane(x, y, 0.1) or lane.contains(Point(x, y)) or blds.contains(Point(x, y)):
            return False
        return _cls(sf, x, y) in classes

    def z(x, y):
        return ground(x, y) + DZ.get(_cls(sf, x, y), .06)

    # ---- benches and bins along the diagonal park strip
    ax, ay = PARK_A
    bx, by = PARK_B
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    px, py = -uy, ux                                     # perpendicular
    for i, t in enumerate(PARK_T):
        side = 1 if i % 2 == 0 else -1
        x = ax + dx * t + px * side * 2.6
        y = ay + dy * t + py * side * 2.6
        if not ok(x, y):
            continue
        rot = math.degrees(math.atan2(-py * side, -px * side))   # across the strip
        name = "furniture/bench_iron" if i % 2 else "furniture/bench"
        yield name, x, y, z(x, y), rot + r.uniform(-6, 6), 1.0
        tx, ty = x + px * side * 1.4, y + py * side * 1.4
        if ok(tx, ty):
            yield "furniture/bin_steel", tx, ty, z(tx, ty), r.uniform(0, 360), 1.0

    # ---- bench + bin at the playground edge: scan inwards from the north vertex
    pg = [a for a in D.areas if a["id"] == "w312655822"][0]["ring"]
    pg = Polygon(_ccw(pg))
    cen = np.array(pg.centroid.coords[0])
    rc = pg.exterior.coords
    top = np.array(max(rc, key=lambda p: p[1]))                         # northernmost vertex
    nw = np.array(min((p for p in rc if p[1] > cen[1]), key=lambda p: p[0]))   # west vertex on the north side
    found = None
    for start in (top, nw, (top + nw) / 2):
        v = cen - np.asarray(start, float)
        v = v / (np.hypot(*v) or 1)
        for off in (1.5, 3.0, 4.5, 6.0, 8.0):
            x, y = np.asarray(start, float) + v * off
            if ok(x, y, ("playground", "grass", "yard", "bare", "pavement")):
                found = (float(x), float(y))
                break
        if found:
            break
    if found:
        x, y = found
        rot = math.degrees(math.atan2(cen[1] - y, cen[0] - x))          # towards the playground
        yield "furniture/bench_iron", x, y, z(x, y), rot, 1.0
        tx, ty = x + 1.6, y - 0.4
        if ok(tx, ty, ("playground", "grass", "yard", "bare")):
            yield "furniture/bin_stone", tx, ty, z(tx, ty), r.uniform(0, 360), 1.0

    # ---- bins at the shop / restaurant corners, on the side farthest from a road
    for bid in ("w428656751", "w427874973", "w428656753"):
        b = D.by_id[bid]
        ring = _ccw(b["ring"])
        cen = np.array(Polygon(ring).centroid.coords[0])
        best = None
        for p, q in zip(ring, ring[1:] + ring[:1]):
            p, q = np.asarray(p, float), np.asarray(q, float)
            mid = (p + q) / 2
            n = mid - cen
            n = n / (np.hypot(*n) or 1)
            x, y = mid[0] + n[0] * 1.6, mid[1] + n[1] * 1.6
            if not ok(x, y, ("pavement", "path_paved", "yard", "grass", "bare", "playground")):
                continue
            if roads.in_lane(x, y, 0.5):
                continue
            score = min(ln.distance(Point(x, y)) for ln in lines_all)
            if best is None or score > best[0]:
                best = (score, x, y)
        if best:
            yield "furniture/bin_steel", best[1], best[2], z(best[1], best[2]), r.uniform(0, 360), 1.0

    # ---- waste-container pad behind the west shop row (in the L of w427874973)
    for i, (x, y) in enumerate(((4.6, 1867.6), (13.2, 1858.6))):
        if ok(x, y, ("yard", "bare", "grass")):
            yield "furniture/container" if i == 0 else "furniture/container_green", x, y, z(x, y), \
                r.uniform(-8, 8) + 122, 1.0
    for x, y in ((3.2, 1866.4), (12.2, 1857.6), (6.9, 1866.2)):
        if ok(x, y, ("yard", "bare", "grass")):
            yield "furniture/trashbag", x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.8, 1.15)

    # ---- bike rack by the restaurant corner
    x, y = 152.0, 1821.5
    if ok(x, y, ("pavement", "path_paved", "yard", "grass")):
        yield "furniture/bike_rack", x, y, z(x, y), 32.0, 1.0