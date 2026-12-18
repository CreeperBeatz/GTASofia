"""Cell c-2_00 - the old village core (Ovcha kupel South 2).

What the streets here really have (see photos of similar Sofia village streets and
the aerial/top renders): every house sits a few metres back from the pavement with
a worn dirt shortcut from its gate to the curb, yards between the houses carry
clotheslines, the little park by the playground has a paved footpath and a few
flowerbeds, and the garages have a gravel apron in front of their doors.

build(cell, m, lod): lod 0 = all of it, lod 1 = only the flat ground details.
place(cell): the park benches and bins that the data points do not already carry.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon

from ks import D, ground, rng, cell_box, surfaces
from ks import roads as R

# ---- sizes (m) -----------------------------------------------------------------
PATH_DZ = 0.10            # worn dirt above the yard patches (terrain drapes up to .06)
PATH_W = (1.2, 2.0)       # width of a house->pavement shortcut
PATH_START = 0.9          # how far the path starts out from the wall (clears the .08 apron)
GARAGE_DZ = 0.10         # above the terrain's .08 concrete apron strip round buildings
POLE_H = 2.3              # clothesline posts
LINE_H = 2.05             # wire height
SAG = 0.20                # wire sag in the middle
CLOTH = ("#9aa4ac", "#b4a89a", "#7e8894", "#c0b6a6", "#8a9488", "#a89a9a")
PARK_PATH_W = 1.6
PARK_PATH_DZ = 0.12
BED_R = (0.9, 1.3)
KERB_H = 0.14            # top stays below the checker's .2 m lane-test height

# village streets of this cell (named roads get foot shortcuts; class labels don't)
ROADS = ("Будилник", "Гина Кунчева", "Мадара", "Пелистер", "Купените", "Деспот Слав", "Плевен", "бул. Никола Петков")

# the little park by the playground (area w551354173)
PARK = Polygon([(-2151.84, -1451.19), (-2142.28, -1435.5), (-2173.92, -1432.15), (-2172.73, -1438.55)])
PARK_WALK = [(-2145.0, -1437.0), (-2153.0, -1440.0), (-2160.0, -1442.0), (-2168.0, -1437.0)]
PARK_BEDS = [(-2150.5, -1438.2, 1.1), (-2156.0, -1446.3, 1.2), (-2166.0, -1435.6, 1.0)]
FLOWER = ("#e6e0ae", "#e2bcbc", "#d6e2bc")


def _road_widths():
    w = {}
    for r in D.roads:
        n = (r.get("tags") or {}).get("name")
        if n:
            w[n] = max(w.get(n, 0.0), r["width"])
    return w


def _blocked(cell):
    """Union of building footprints and drivable lanes near the cell (same recipe as the checker)."""
    near = cell_box(cell).buffer(30)
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    lanes = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                               for r in R.drivable() if not r.get("tunnel") and not r.get("bridge") and R.line(r).intersects(near)])
    return hs, lanes


def _free(hs, lanes, pts, gap=1.0):
    """Every point clear of buildings (by gap) and of traffic lanes."""
    for x, y in pts:
        p = Point(x, y)
        if lanes.contains(p) or hs.distance(p) < gap:
            return False
    return True


def _yard_ok(hs, lanes, carri, pts, front):
    """Clear of buildings and lanes, and not on the road-side verge: either
    behind the front facade or more than 3 m away from the carriageway."""
    if not _free(hs, lanes, pts, gap=.8):
        return False
    for x, y in pts:
        if front is not None:
            (mx, my), (nx, ny) = front
            if (x - mx) * nx + (y - my) * ny < -1.5:
                continue                              # behind the house
        if carri is not None and carri.distance(Point(x, y)) < 3.0:
            return False
    return True


def _front(b, widths):
    """(midpoint, outward normal) of the edge facing the nearest named road."""
    best = None
    for e in b["edges"]:
        if e.get("road") not in widths or e.get("party", 0) > .5:
            continue
        if best is None or e["road_dist"] < best[0]:
            best = (e["road_dist"], e)
    if best is None:
        return None
    e = best[1]
    p0 = np.asarray(b["ring"][e["i"]], float)
    p1 = np.asarray(b["ring"][(e["i"] + 1) % len(b["ring"])], float)
    return ((p0 + p1) / 2, np.asarray(e["normal"], float))


def _ribbon_path(m, pts, w, dz, color=None):
    m.ribbon("gravel", pts, w, lambda xs, ys: ground(xs, ys) + dz, color)


def _card(m, mat, x, y, z, w, h, yaw, color=None):
    """Double-sided upright card (leaf, cloth) facing yaw degrees, standing on z."""
    r = math.radians(yaw); C, S = math.cos(r), math.sin(r)
    dx, dy = C * w / 2, S * w / 2
    a, b = (x - dx, y - dy, z), (x + dx, y + dy, z)
    c, d = (x + dx, y + dy, z + h), (x - dx, y - dy, z + h)
    m.quad(mat, a, b, c, d, color, [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.quad(mat, d, c, b, a, color, [(0, 1), (1, 1), (1, 0), (0, 0)])


def _clump(m, x, y, z, r):
    """A few leaf cards with a light tint - the village flowerbed greens."""
    for _ in range(r.randint(6, 9)):
        a = r.uniform(0, 2 * math.pi); rr = r.uniform(0, .42)
        _card(m, "leaf", x + rr * math.cos(a), y + rr * math.sin(a), z,
              .32, r.uniform(.22, .42), r.uniform(0, 180), r.choice(FLOWER))


def _kerb_ring(m, cx, cy, rad, dz=0.0, n=18):
    pts = [(cx + rad * math.cos(2 * math.pi * i / n), cy + rad * math.sin(2 * math.pi * i / n)) for i in range(n)]
    m.sweep("kerb", [(-.09, dz), (-.09, dz + KERB_H), (.09, dz + KERB_H), (.09, dz)],
            pts, z=lambda xs, ys: ground(xs, ys), closed=True)


def _clothesline(m, ax, ay, bx, by, r):
    za, zb = ground(ax, ay), ground(bx, by)
    for x, y, z in ((ax, ay, za), (bx, by, zb)):
        m.tube("wood", [(x, y, z - .05), (x, y, z + POLE_H)], .045, 6)
    z0a, z0b = za + LINE_H, zb + LINE_H
    pts = []
    for i in range(5):
        t = i / 4
        pts.append((ax + (bx - ax) * t, ay + (by - ay) * t,
                    z0a + (z0b - z0a) * t - SAG * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .012, 5, caps=False)
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    for t in sorted(r.sample([.25, .4, .55, .7], r.randint(2, 3))):
        i = min(3, int(t * 4)); f = t * 4 - i
        p0, p1 = pts[i], pts[i + 1]
        x, y, z = (p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f, p0[2] + (p1[2] - p0[2]) * f)
        w = r.uniform(.45, .62); h = r.uniform(.45, .7)
        yaw = math.degrees(math.atan2(uy, ux)) + r.uniform(-12, 12)
        _card(m, "fabric", x, y, z - h, w, h, yaw, r.choice(CLOTH))


def _houses(cell, kinds=("house", "yes"), levels=(1, 2)):
    return [b for b in D.in_cell("buildings", cell)
            if b["kind"] in kinds and b.get("levels") in levels]


def build(cell, m, lod):
    W = _road_widths()
    hs, lanes = _blocked(cell)
    bx = cell_box(cell).buffer(1.0)
    carri = surfaces(cell).get("carriageway")
    r = rng(cell, "village")

    # ---- worn shortcuts house -> pavement ------------------------------------
    n_path = 0
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("house", "yes", "apartments") or (b.get("levels") or 9) > 2:
            continue
        for i, e in enumerate(b["edges"]):
            nm = e.get("road")
            if nm not in ROADS or e.get("party", 0) > .5 or nm not in W:
                continue
            curb = e["road_dist"] - W[nm] / 2            # edge midpoint to the kerb
            if curb < 1.2 or curb > 13:
                continue
            if r.random() < .35:                          # not every yard has one
                continue
            n = np.asarray(e["normal"], float)
            # the edge runs from ring[i] to ring[i+1]; use its midpoint
            p0 = np.asarray(b["ring"][e["i"]], float)
            p1 = np.asarray(b["ring"][(e["i"] + 1) % len(b["ring"])], float)
            mid = (p0 + p1) / 2
            start = mid + n * PATH_START
            end = mid + n * (curb - .15)
            if not (bx.contains(Point(*start)) and bx.contains(Point(*end))):
                continue
            rr = rng(b["id"], "path", i)
            L = math.dist(start, end)
            pts = [tuple(start)]
            k = max(2, int(L / 3))
            for j in range(1, k):
                t = j / k
                pts.append((start[0] + (end[0] - start[0]) * t + rr.uniform(-.45, .45),
                            start[1] + (end[1] - start[1]) * t + rr.uniform(-.45, .45)))
            pts.append(tuple(end))
            _ribbon_path(m, pts, rr.uniform(*PATH_W), PATH_DZ, "#d9d5cb")
            n_path += 1
            if n_path >= 30:
                break
        if n_path >= 30:
            break

    if lod >= 1:
        return                                              # far away: no clotheslines, no park detail

    # ---- clotheslines in the yards -------------------------------------------
    cand = [b for b in _houses(cell) if b["area"] > 60]
    r.shuffle(cand)
    n_line = 0
    for b in cand:
        if n_line >= 6:
            break
        rr = rng(b["id"], "line")
        cx, cy = b["centre"]
        front = _front(b, W)
        best = None
        for dist in (5.5, 7.5, 9.5):
            for a in range(0, 360, 30):
                x = cx + dist * math.cos(math.radians(a + rr.uniform(-10, 10)))
                y = cy + dist * math.sin(math.radians(a + rr.uniform(-10, 10)))
                ang = math.radians(a + 90 + rr.uniform(-25, 25))
                L = rr.uniform(5.5, 7.5)
                ax, ay = x - L / 2 * math.cos(ang), y - L / 2 * math.sin(ang)
                bx2, by2 = x + L / 2 * math.cos(ang), y + L / 2 * math.sin(ang)
                if not (_yard_ok(hs, lanes, carri, ((ax, ay), (x, y), (bx2, by2)), front)
                        and bx.contains(Point(ax, ay)) and bx.contains(Point(bx2, by2))):
                    continue
                score = min(hs.distance(Point(ax, ay)), hs.distance(Point(bx2, by2)))
                if best is None or score > best[0]:
                    best = (score, ax, ay, bx2, by2)
            if best:
                break
        if best:
            _clothesline(m, best[1], best[2], best[3], best[4], rr)
            n_line += 1

    # ---- the park: paved walk, flowerbeds ------------------------------------
    m.ribbon("paving", PARK_WALK, PARK_PATH_W, lambda xs, ys: ground(xs, ys) + PARK_PATH_DZ, "#d8d4ca")
    for i, (x, y, rad) in enumerate(PARK_BEDS):
        if not PARK.contains(Point(x, y)):
            continue
        rr = rng(cell, "parkbed", i)
        m.drape("soil", Point(x, y).buffer(rad * rr.uniform(.9, 1.1), 12), PARK_PATH_DZ - .01, 2)
        _kerb_ring(m, x, y, rad + .12, .03, 16)
        _clump(m, x, y, ground(x, y) + PARK_PATH_DZ, rr)

    # ---- gravel aprons in front of the garages -------------------------------
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "garages":
            continue
        for e in b["edges"]:
            nm = e.get("road")
            if nm not in ROADS or e.get("party", 0) > .5 or e["road_dist"] > 8:
                continue
            n = np.asarray(e["normal"], float)
            p0 = np.asarray(b["ring"][e["i"]], float)
            p1 = np.asarray(b["ring"][(e["i"] + 1) % len(b["ring"])], float)
            mid = (p0 + p1) / 2
            d = (p1 - p0); d = d / (np.hypot(*d) or 1)
            hw = min(7.0, e["len"] / 2 + 1)
            c = mid + n * 3.0
            ring = [tuple(c - d * hw - n * 3.0), tuple(c + d * hw - n * 3.0),
                    tuple(c + d * hw + n * 2.4), tuple(c - d * hw + n * 2.4)]
            m.drape("gravel", Polygon(ring), GARAGE_DZ, 2, "#cbc6ba")
            break


def place(cell):
    g = ground
    yield "furniture/bench", -2147.0, -1443.4, g(-2147.0, -1443.4), 250, 1.0
    yield "furniture/bench", -2166.0, -1436.4, g(-2166.0, -1436.4), 20, 1.0
    yield "furniture/bin_stone", -2153.2, -1441.2, g(-2153.2, -1441.2), 0, 1.0
    yield "furniture/bin_stone", -2144.2, -1437.6, g(-2144.2, -1437.6), 0, 1.0