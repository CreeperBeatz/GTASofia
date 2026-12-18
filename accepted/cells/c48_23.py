"""c48_23 - Vasil Levski East: the villa quarter between Letostruy, Knyaginya Tamara,
the north-west diagonal and Baba Tonka. One- to three-floor houses of the 1930s-1980s
with deep yards, rows of garages and sheds behind them, two shop pavilions and small
flats blocks of the 2000s. The generic modules leave the yards empty and the pavement
bare, so this file adds what a resident put there: worn dirt paths from house doors to
the garages, clothes lines in sheltered yards, a sandbox and a picnic table in the big
yard, and a cafe terrace with tables and parasols in front of the shop pavilions.

Nothing here moves a building or a road; everything stands on ground(x, y), stays off
the carriageways, off the building footprints and clear of the mapped tree trunks.
"""
import math

import numpy as np
import shapely
from shapely.geometry import Point

from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c48_23"

# ---- constants (metres) ----
PATH_W = 0.85            # worn dirt path between house and outbuilding
PATH_DZ = 0.10           # above the yard patches (+.08) so the strip is not buried
PATH_TRIM = 0.8          # path starts this far outside the house / garage wall
LINE_H = 2.05            # clothes line height
LINE_HALF = 2.2          # half length of the line
BOX_W, BOX_D, BOX_H = 2.4, 2.4, 0.35      # sandbox frame
TABLE_R, TABLE_H = 0.45, 0.74             # cafe table
PARASOL_R, PARASOL_H = 1.25, 2.3          # parasol
CLOTH = ["#c8c2b6", "#a8b0b8", "#b98f7e", "#8f9a86", "#d0c6a8"]   # sheets, sun-washed
WOOD = "#8a6f52"


def _lanes():
    """Traffic lanes of every drivable road near this cell, as one geometry."""
    near = shapely.box(*D.cells[CELL]["bounds"]).buffer(40)
    g = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in R.drivable()
         if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    return shapely.union_all(g) if g else shapely.Polygon()


def _footprints():
    """Building footprints of this cell AND the neighbours within 30 m: the detail
    check tests points against that whole neighbourhood, not just this cell."""
    box = shapely.box(*D.cells[CELL]["bounds"]).buffer(30)
    out = []
    for c, v in D.cells.items():
        if not shapely.box(*v["bounds"]).intersects(box):
            continue
        for b in D.in_cell("buildings", c):
            out.append(shapely.Polygon(b["ring"]))
    return shapely.union_all(out)


def _ok(x, y, lane, hs):
    """True where a person-sized object may stand: no lane, no building."""
    p = Point(x, y)
    return not lane.contains(p) and not hs.contains(p)


def _clear(x, y, pts, d):
    """True when (x, y) is farther than d from every point in pts."""
    return all((x - px) ** 2 + (y - py) ** 2 > d * d for px, py in pts)


def _spot(yd, lane, hs, trees, r, d_tree=2.6, d_bld=2.0, n=80):
    """One point of a yard polygon: on bare ground (no lane, no building), a margin
    away from walls and trunks so boxes and posts around it stay clear. Yard polygons
    reach into the house footprints, so the centroid alone is not safe."""
    if yd.is_empty:
        return None
    x0, y0, x1, y1 = yd.bounds                            # deterministic 1 m grid, jittered once
    ox, oy = r.uniform(0, 1), r.uniform(0, 1)
    gx = np.arange(int(x0) + int(ox), x1 + 1, 1.0) + ox * .5
    gy = np.arange(int(y0) + int(oy), y1 + 1, 1.0) + oy * .5
    X, Y = np.meshgrid(gx, gy)
    pts = shapely.points(X.ravel(), Y.ravel())
    inside = shapely.contains(yd, pts)
    clear = shapely.distance(hs, pts) > d_bld
    offlane = shapely.distance(lane, pts) > 0.8
    cx, cy = yd.centroid.x, yd.centroid.y
    best = None
    for x, y in zip(X.ravel()[inside & clear & offlane], Y.ravel()[inside & clear & offlane]):
        if not _clear(float(x), float(y), trees, d_tree):
            continue
        d = (float(x) - cx) ** 2 + (float(y) - cy) ** 2
        if best is None or d < best[0]:
            best = (d, float(x), float(y))
    return (best[1], best[2]) if best else None


def build(cell, m, lod):
    if lod > 0:
        return                                              # far away: the quarter reads from its roofs
    r = rng(cell, "yards")
    sf = surfaces(cell)
    lane = _lanes()
    bs = D.in_cell("buildings", cell)
    hs = _footprints()
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == CELL]
    bound = shapely.box(*D.cells[CELL]["bounds"]).buffer(2)
    yards = [g for g in shapely.get_parts(sf.get("yard") if sf.get("yard") is not None else shapely.Polygon())
             if g.geom_type == "Polygon" and g.area > 90]
    houses = sorted([b for b in bs if b["kind"] in ("house", "detached", "semidetached_house", "apartments", "yes")
                     and b["levels"] <= 3], key=lambda b: b["id"])
    outs = sorted([b for b in bs if b["kind"] in ("garage", "garages", "shed")], key=lambda b: b["id"])
    hp = [(b, shapely.Polygon(b["ring"])) for b in houses]
    op = [(b, shapely.Polygon(b["ring"])) for b in outs]

    # ---- 1. worn dirt paths: house door side -> nearest garage / shed, the way people walk
    for h, ph in hp:
        a = Point(h["centre"])
        for o, po in sorted(op, key=lambda t: a.distance(t[1].centroid)):
            b = Point(o["centre"])
            if not 6 < a.distance(b) < 42:
                continue
            # start and end on the walls, pushed PATH_TRIM out so the strip is not inside them
            s0 = shapely.LineString([(ph.exterior.interpolate(ph.exterior.project(b)).x,
                                      ph.exterior.interpolate(ph.exterior.project(b)).y), (b.x, b.y)])
            p0 = s0.interpolate(PATH_TRIM, normalized=True)
            s1 = shapely.LineString([(po.exterior.interpolate(po.exterior.project(a)).x,
                                      po.exterior.interpolate(po.exterior.project(a)).y), (a.x, a.y)])
            p1 = s1.interpolate(PATH_TRIM, normalized=True)
            seg = shapely.LineString([(p0.x, p0.y), (p1.x, p1.y)])
            if seg.length < 4:
                continue                                    # garage touches the house: no walk between
            n = max(2, int(seg.length / 1.2))
            pts = [seg.interpolate(k / n * seg.length) for k in range(n + 1)]
            good = (all(any(g.buffer(1.2).covers(p) for g in yards) for p in pts)
                    and all(_ok(p.x, p.y, lane, hs) for p in pts)
                    and all(_clear(p.x, p.y, trees, 1.0) for p in pts))
            if not good or r.random() < 0.2:
                continue                                    # not every door gets a path
            m.ribbon("soil", [(p.x, p.y) for p in pts], PATH_W + r.uniform(-.1, .15),
                     lambda xs, ys: ground(xs, ys) + PATH_DZ,
                     color=r.choice(["#ab9f8b", "#b3a892", "#a1957f"]))
            break

    # ---- 2. clothes lines in the sheltered yards (beside a house, away from the garages)
    streets = shapely.union_all([R.line(x).buffer(6) for x in R.drivable() if not x["tunnel"]])
    used = []
    for yd in sorted(yards, key=lambda g: -g.area):
        if len(used) >= 3:
            break
        c = yd.centroid
        if streets.contains(c):
            continue                                        # too close to a street: sun and wind
        if not any(yd.distance(p) < 12 for _, p in hp):
            continue                                        # not a family yard
        if any(yd.distance(p) < 8 for _, p in op):
            continue                                        # the garage rows are not for laundry
        s = _spot(yd, lane, hs, trees, r, d_tree=3.2)
        if s is None or any((s[0] - u[0]) ** 2 + (s[1] - u[1]) ** 2 < 64 for u in used):
            continue
        ang = r.uniform(0, math.pi)
        dx, dy = math.cos(ang), math.sin(ang)
        x0, y0, x1, y1 = s[0] - dx * LINE_HALF, s[1] - dy * LINE_HALF, s[0] + dx * LINE_HALF, s[1] + dy * LINE_HALF
        if not (_ok(x0, y0, lane, hs) and _ok(x1, y1, lane, hs)
                and _clear(x0, y0, trees, 1.5) and _clear(x1, y1, trees, 1.5)):
            continue
        used.append(s)
        z0, z1 = ground(x0, y0), ground(x1, y1)
        for px, py, pz in ((x0, y0, z0), (x1, y1, z1)):
            m.tube("metal_dark", [(px, py, pz - .05), (px, py, pz + LINE_H)], .03, sides=6, color="#7d8288")
        m.tube("metal_dark", [(x0, y0, z0 + LINE_H), (x1, y1, z1 + LINE_H)], .008, sides=4, color="#8b8f92")
        for k in range(3):
            t = .25 + .25 * k
            px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            pz = z0 + (z1 - z0) * t + LINE_H
            w = .62 + .1 * r.random()
            ox, oy = dy * .12, -dx * .12                     # slight breeze, sheet hangs out
            a, b = (px - dx * w / 2, py - dy * w / 2, pz), (px + dx * w / 2, py + dy * w / 2, pz)
            c3, c4 = (b[0] + ox, b[1] + oy, pz - .95), (a[0] + ox, a[1] + oy, pz - .95)
            col = r.choice(CLOTH)
            m.quad("fabric", a, b, c3, c4, color=col)
            m.quad("fabric", c4, c3, b, a, color=col)        # both windings: visible from either side

    # ---- 3. sandbox and picnic table in a family yard, clear of trunks
    for yd in sorted(yards, key=lambda g: -g.area):
        if not any(yd.distance(p) < 12 for _, p in hp):
            continue
        if any(yd.distance(p) < 8 for _, p in op):
            continue
        s = _spot(yd, lane, hs, trees, r, d_tree=3.4)
        if s is None or any((s[0] - u[0]) ** 2 + (s[1] - u[1]) ** 2 < 100 for u in used):
            continue
        x, y = s
        z = ground(x, y)
        ring = [(x - BOX_W / 2, y - BOX_D / 2), (x + BOX_W / 2, y - BOX_D / 2),
                (x + BOX_W / 2, y + BOX_D / 2), (x - BOX_W / 2, y + BOX_D / 2)]
        m.prism("wood", ring, z - .05, z + BOX_H, color=WOOD)
        m.polygon("sand", [(x - BOX_W / 2 + .12, y - BOX_D / 2 + .12), (x + BOX_W / 2 - .12, y - BOX_D / 2 + .12),
                           (x + BOX_W / 2 - .12, y + BOX_D / 2 - .12), (x - BOX_W / 2 + .12, y + BOX_D / 2 - .12)], z + BOX_H - .12)
        base = r.uniform(0, 2 * math.pi)                     # table out of the trunk's shadow
        for dist in (4.5, 3.4):
            for k in range(4):
                ang = base + k * math.pi / 2
                tx, ty = x + dist * math.cos(ang), y + dist * math.sin(ang)
                if not (bound.contains(Point(tx, ty)) and _ok(tx, ty, lane, hs) and _clear(tx, ty, trees, 1.9)):
                    continue
                tz = ground(tx, ty)
                rot = math.degrees(ang) + 90.0
                m.box("wood", (tx, ty, tz + .72), (1.8, .7, .06), rot=rot, color="#9a8468")
                for sd in (-1, 1):
                    m.box("wood", (tx + sd * .55 * math.cos(math.radians(rot)), ty + sd * .55 * math.sin(math.radians(rot)), tz + .36),
                          (.12, .5, .72), rot=rot, color=WOOD)
                break
            else:
                continue
            break
        break

    # ---- 4. cafe terrace in front of the shop pavilions (pavement or the grass strip)
    for b in bs:
        if b["kind"] != "retail":
            continue
        e = b.main_edge()
        p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
        nx, ny = e["normal"]
        L = math.dist(p, q)
        if L < 8:
            continue
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        for t in (.32, .68):
            tx, ty = p[0] + ux * L * t + nx * 3.2, p[1] + uy * L * t + ny * 3.2
            if not (bound.contains(Point(tx, ty)) and _ok(tx, ty, lane, hs)):
                continue
            tz = ground(tx, ty) + .02
            m.revolve("metal_dark", [(0.05, 0), (0.05, TABLE_H - .04), (TABLE_R, TABLE_H - .04), (TABLE_R, TABLE_H), (0.0, TABLE_H)],
                      (tx, ty, tz), sides=10, color="#6f7478")
            ox, oy = tx + ux * 1.1, ty + uy * 1.1
            if bound.contains(Point(ox, oy)) and _ok(ox, oy, lane, hs):
                oz = ground(ox, oy) + .02
                m.tube("metal_dark", [(ox, oy, oz), (ox, oy, oz + PARASOL_H)], .025, sides=6, color="#7d8288")
                m.revolve("fabric", [(PARASOL_R, PARASOL_H - .55), (0.0, PARASOL_H)], (ox, oy, oz), sides=10,
                          color=r.choice(["#8d5f4e", "#5b6e79", "#77683f"]))


def place(cell):
    """Benches under the street trees, waste containers by the garage rows, a post box."""
    sf = surfaces(cell)
    lane = _lanes()
    bs = D.in_cell("buildings", cell)
    hs = _footprints()
    pav = sf.get("pavement") if sf.get("pavement") is not None else shapely.Polygon()
    yard = sf.get("yard") if sf.get("yard") is not None else shapely.Polygon()
    roads = sorted([x for x in R.drivable() if not x["tunnel"] and not x["bridge"]],
                   key=lambda x: R.line(x).length, reverse=True)
    out = []
    # benches: by the trees that stand between pavement and road, turned to the road
    trees = sorted([p for p in D.points.get("tree", []) if p.get("cell") == CELL],
                   key=lambda p: (p["y"], p["x"]))
    nb = 0
    for p in trees:
        x, y = p["x"], p["y"]
        if not pav.buffer(3.0).contains(Point(x, y)):
            continue
        near = [q for q in roads if R.line(q).distance(Point(x, y)) < 16]
        if not near:
            continue
        rd = min(near, key=lambda q: R.line(q).distance(Point(x, y)))
        rp = R.line(rd).interpolate(R.line(rd).project(Point(x, y)))
        bx, by = x + (rp.x - x) * .45, y + (rp.y - y) * .45
        if R.in_lane(bx, by) or hs.contains(Point(bx, by)) or (bx - x) ** 2 + (by - y) ** 2 < 1.7 ** 2:
            continue
        rot = math.degrees(math.atan2(rp.y - by, rp.x - bx))
        out.append(("furniture/bench_iron", bx, by, ground(bx, by) + .13, rot, 1.0))
        nb += 1
        if nb >= 6:
            break
    # waste containers: groups where the garage rows and the flats empty onto the yard
    for x, y in ((7949, 3029), (7860, 3052), (7985, 3160)):
        if lane.contains(Point(x, y)) or hs.contains(Point(x, y)) or not yard.contains(Point(x, y)):
            continue
        rr = rng(x, y)
        out.append(("furniture/container_green", x, y, ground(x, y) + .06, rr.uniform(0, 360), 1.0))
        out.append(("furniture/bin_steel", x + 1.3, y + .4, ground(x + 1.3, y + .4) + .06, rr.uniform(0, 360), 1.0))
    # post box at the corner where Tamara meets Letostruy
    px, py = 7912.5, 3073.0
    if pav.contains(Point(px, py)) and not lane.contains(Point(px, py)):
        out.append(("furniture/postbox", px, py, ground(px, py) + .13, 200.0, 1.0))
    return out