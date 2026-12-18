"""Cell c-1_00 - the Pushkin boulevard block and the "Знаме на мира" square.

What is really here: the sculpture stands on a small green wedge that the boulevard
wraps around; the surrounding pavement has no seat, no bin and no flower - a proper
Sofia square gets a paved apron round the monument, a kerb ring, radial walks to the
pavement, flowerbeds in the free arcs, benches and bins. The low houses along
Пелистер / Ветрушка keep worn concrete shortcuts across their front yards and
clotheslines behind them; the garages on Деспот Слав get a gravel apron.

build(cell, m, lod): lod 0 = everything, lod 1 = the square only (flat, few tris).
place(cell): benches, bins and bike racks the data points do not already carry.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon

from ks import D, ground, rng, cell_box, surfaces
from ks import roads as R

# ---- the square ----------------------------------------------------------------
CX, CY = -1865.42, -1532.84            # the sculpture "Знаме на мира"
APRON_R = 2.9                          # paved disc round the monument
APRON_DZ = 0.13
STRIPS = (25, 50, 115, 275, 305)       # radial walks, degrees (free of carriageway)
STRIP_W = 1.5
STRIP_R1, STRIP_R2 = APRON_R - .1, 5.8
BEDS = (5, 60, 100, 140, 260, 320)     # flowerbed angles at BED_R
BED_R = 6.4
BED_RAD = 1.0
BENCHES = ((37, 5.3), (127, 5.3), (290, 5.3))
BINS = ((25, 6.0), (305, 6.0))
KERB_H = 0.14            # top stays at .19: below the checker's .2 lane-test height
KERB_DZ = 0.05
FLOWER = ("#e6e0ae", "#e2bcbc", "#d6e2bc")

# ---- village-ish details -------------------------------------------------------
PATH_DZ = 0.10
PATH_W = (1.3, 1.9)
PATH_START = 0.9
ROADS = ("Пелистер", "Деспот Слав", "Ветрушка", "бул. Александър Пушкин", "Народен певец", "Голям Братан", "Белмекен", "Купените")
POLE_H = 2.3
LINE_H = 2.05
SAG = 0.20
CLOTH = ("#9aa4ac", "#b4a89a", "#7e8894", "#c0b6a6", "#8a9488")


def _road_widths():
    w = {}
    for r in D.roads:
        n = (r.get("tags") or {}).get("name")
        if n:
            w[n] = max(w.get(n, 0.0), r["width"])
    return w


def _blocked(cell):
    near = cell_box(cell).buffer(30)
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    lanes = shapely.union_all([R.line(r).buffer(r["width"]/2 - .1, cap_style=2)
                               for r in R.drivable() if not r.get("tunnel") and not r.get("bridge") and R.line(r).intersects(near)])
    return hs, lanes


def _free(hs, lanes, pts, gap=1.0):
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


def _card(m, mat, x, y, z, w, h, yaw, color=None):
    r = math.radians(yaw); C, S = math.cos(r), math.sin(r)
    dx, dy = C * w / 2, S * w / 2
    a, b = (x - dx, y - dy, z), (x + dx, y + dy, z)
    c, d = (x + dx, y + dy, z + h), (x - dx, y - dy, z + h)
    m.quad(mat, a, b, c, d, color, [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.quad(mat, d, c, b, a, color, [(0, 1), (1, 1), (1, 0), (0, 0)])


def _clump(m, x, y, z, r):
    for _ in range(r.randint(6, 9)):
        a = r.uniform(0, 2 * math.pi); rr = r.uniform(0, .42)
        _card(m, "leaf", x + rr * math.cos(a), y + rr * math.sin(a), z,
              .32, r.uniform(.22, .42), r.uniform(0, 180), r.choice(FLOWER))


def _polar(a_deg, rad, dz=0.0):
    a = math.radians(a_deg)
    return CX + rad * math.cos(a), CY + rad * math.sin(a)


def _kerb_ring(m, cx, cy, rad, dz=0.0, n=18):
    pts = [(cx + rad * math.cos(2 * math.pi * i / n), cy + rad * math.sin(2 * math.pi * i / n)) for i in range(n)]
    m.sweep("kerb", [(-.09, dz), (-.09, dz + KERB_H), (.09, dz + KERB_H), (.09, dz)],
            pts, z=lambda xs, ys: ground(xs, ys), closed=True)


def _clothesline(m, ax, ay, bx, by, r):
    za, zb = ground(ax, ay), ground(bx, by)
    for x, y, z in ((ax, ay, za), (bx, by, zb)):
        m.tube("wood", [(x, y, z - .05), (x, y, z + POLE_H)], .045, 6)
    z0a, z0b = za + LINE_H, zb + LINE_H
    pts = [(ax + (bx - ax) * i / 4, ay + (by - ay) * i / 4,
            z0a + (z0b - z0a) * i / 4 - SAG * math.sin(math.pi * i / 4)) for i in range(5)]
    m.tube("metal_dark", pts, .012, 5, caps=False)
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    for t in sorted(r.sample([.25, .4, .55, .7], r.randint(2, 3))):
        i = min(3, int(t * 4)); f = t * 4 - i
        p0, p1 = pts[i], pts[i + 1]
        x, y, z = (p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f, p0[2] + (p1[2] - p0[2]) * f)
        _card(m, "fabric", x, y, z - r.uniform(.45, .7), r.uniform(.45, .62),
              r.uniform(.45, .7), math.degrees(math.atan2(uy, ux)) + r.uniform(-12, 12), r.choice(CLOTH))


def _square(m, lod):
    """Paved apron, kerb ring, radial walks, flowerbeds."""
    z = ground(CX, CY)
    m.drape("paving", Point(CX, CY).buffer(APRON_R, 20), APRON_DZ, 2, "#c9c5bb")
    _kerb_ring(m, CX, CY, APRON_R + .15, KERB_DZ, 22)
    for a in STRIPS:
        p0, p1 = _polar(a, STRIP_R1), _polar(a, STRIP_R2)
        d = np.asarray(p1) - np.asarray(p0); d = d / (np.hypot(*d) or 1)
        n = np.asarray([-d[1], d[0]]) * STRIP_W / 2
        ring = [tuple(np.asarray(p0) - n), tuple(np.asarray(p1) - n),
                tuple(np.asarray(p1) + n), tuple(np.asarray(p0) + n)]
        m.drape("paving", Polygon(ring), APRON_DZ, 2, "#c9c5bb")
    for i, a in enumerate(BEDS):
        x, y = _polar(a, BED_R)
        rr = rng("square", "bed", i)
        rad = BED_RAD * rr.uniform(.9, 1.1)
        m.drape("soil", Point(x, y).buffer(rad, 10), APRON_DZ - .02, 2)
        if lod == 0:
            _kerb_ring(m, x, y, rad + .12, KERB_DZ - .02, 14)
            _clump(m, x, y, ground(x, y) + APRON_DZ - .02, rr)


def build(cell, m, lod):
    _square(m, lod)
    if lod >= 1:
        return

    hs, lanes = _blocked(cell)
    bx = cell_box(cell).buffer(1.0)
    W = _road_widths()
    carri = surfaces(cell).get("carriageway")
    r = rng(cell, "boulevard")

    # ---- worn concrete shortcuts across the front yards ----------------------
    n_path = 0
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("house", "yes", "apartments", "semidetached_house") or (b.get("levels") or 9) > 3:
            continue
        for i, e in enumerate(b["edges"]):
            nm = e.get("road")
            if nm not in ROADS or e.get("party", 0) > .5 or nm not in W:
                continue
            curb = e["road_dist"] - W[nm] / 2
            if curb < 1.2 or curb > 14 or r.random() < .45:
                continue
            n = np.asarray(e["normal"], float)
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
            for j in range(1, max(2, int(L / 3))):
                t = j / max(2, int(L / 3))
                pts.append((start[0] + (end[0] - start[0]) * t + rr.uniform(-.4, .4),
                            start[1] + (end[1] - start[1]) * t + rr.uniform(-.4, .4)))
            pts.append(tuple(end))
            m.ribbon("paving", pts, rr.uniform(*PATH_W), lambda xs, ys: ground(xs, ys) + PATH_DZ, "#d3cfc6")
            n_path += 1
        if n_path >= 14:
            break

    # ---- clotheslines behind the low houses ----------------------------------
    cand = [b for b in D.in_cell("buildings", cell) if b["kind"] in ("house", "semidetached_house") and (b.get("levels") or 9) <= 3]
    r.shuffle(cand)
    n_line = 0
    for b in cand:
        if n_line >= 3:
            break
        rr = rng(b["id"], "line")
        cx, cy = b["centre"]
        front = _front(b, W)
        best = None
        for dist in (5.5, 7.5):
            for a in range(0, 360, 45):
                x = cx + dist * math.cos(math.radians(a + rr.uniform(-12, 12)))
                y = cy + dist * math.sin(math.radians(a + rr.uniform(-12, 12)))
                ang = math.radians(a + 90 + rr.uniform(-25, 25))
                L = rr.uniform(5.0, 7.0)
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

    # ---- gravel apron in front of the Деспот Слав garages --------------------
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "garages":
            continue
        for e in b["edges"]:
            nm = e.get("road")
            if nm not in ROADS or e.get("party", 0) > .5:
                continue
            n = np.asarray(e["normal"], float)
            p0 = np.asarray(b["ring"][e["i"]], float)
            p1 = np.asarray(b["ring"][(e["i"] + 1) % len(b["ring"])], float)
            mid = (p0 + p1) / 2
            d = p1 - p0; d = d / (np.hypot(*d) or 1)
            hw = min(7.0, e["len"] / 2 + 1)
            c = mid + n * 2.8
            ring = [tuple(c - d * hw - n * 2.8), tuple(c + d * hw - n * 2.8),
                    tuple(c + d * hw + n * 2.4), tuple(c - d * hw + n * 2.4)]
            m.drape("gravel", Polygon(ring), .10, 2, "#cbc6ba")
            break


def place(cell):
    for a, rad in BENCHES:                       # facing the sculpture
        x, y = _polar(a, rad)
        if R.in_lane(x, y, .4):
            continue
        yield "furniture/bench", x, y, ground(x, y), a + 180, 1.0
    for a, rad in BINS:
        x, y = _polar(a, rad)
        if R.in_lane(x, y, .4):
            continue
        yield "furniture/bin_stone", x, y, ground(x, y), 0, 1.0
    x, y = -1846.0, -1475.5                      # by the playground, at the park edge
    if not R.in_lane(x, y, .4):
        yield "furniture/bike_rack", x, y, ground(x, y), 90, 1.0
    # the monument itself: props/furniture skips it because the OSM carriageway
    # surface polygon swallows the sculpture point (see review.json)
    yield "furniture/statue", CX, CY, ground(CX, CY) + APRON_DZ, 180, 0.9