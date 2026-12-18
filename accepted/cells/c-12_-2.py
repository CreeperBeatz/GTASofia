"""Cell c-12_-2 — Knyazhevo North-East: the worn everyday layer of an old-house quarter.

The map data carries the houses, the streets and the trees, but not what happens
between them: the dirt-and-concrete paths worn from every door to the pavement,
the clothes lines strung between the garages and the back walls, the little
fenced vegetable plots in the yard gaps, and the firewood stacks leaning against
the side walls. This file adds exactly that, plus a few hedges and benches in
place(). Nothing here touches a traffic lane or the inside of a building.
"""
import math

import shapely
from shapely.geometry import LineString, Point

from ks import D, cell_box, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ constants
PATH_DZ = 0.10          # worn path over yard patches (max .06) and the apron (.08)
PATH_HW = (0.70, 1.05)  # half-width of a worn ribbon, m
FENCE_H = 0.5           # low vegetable plot fence: the crops must show over it
FENCE_T = 0.05
PLOT_W, PLOT_L = 3.6, 5.0
ROW_H = 0.45            # crop rows inside the plots
POST_H = 1.9            # clothes-line posts
WIRE_R = 0.012
WIRE_Z = 1.72
SAG = 0.07              # wire sag over the span

# worn-path materials: worn concrete, gravel, dry soil (vertex colour can only darken)
PATH_MATS = [("paving", "#bcb8ac"), ("paving", "#b3afa4"),
             ("gravel", "#c2beb6"), ("soil", "#a89a88"), ("soil", "#9e9080")]

# candidate vegetable plots: (cx, cy, rot deg). Each is kept only if the whole
# rectangle lies on yard/grass and stays clear of buildings, lanes and paths.
PLOTS = [
    (-4152, -1812, 0), (-4186, -1914, 90), (-4094, -1890, 0),
    (-4118, -1988, 0), (-4160, -1979, 90), (-4037, -1821, 0),
    (-4014, -1878, 0), (-4146, -1936, 0), (-4082, -1826, 90),
    (-4171, -1836, 0),
    (-4140, -1818, 0), (-4172, -1812, 0), (-4126, -1904, 0), (-4088, -1878, 0),
    (-4162, -1902, 90), (-4106, -1962, 0), (-4132, -1962, 90), (-4070, -1932, 0),
    (-4152, -1946, 0), (-4098, -1938, 90),
]

# extra furniture for place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bench", -4183, -1907, 65, 0.95),
    ("furniture/bench", -4097, -1887, 250, 0.9),
    ("trees/fruit", -4124, -1983, 0, 0.9),
]

# classes the worn paths drape over (all at dz 0.06 or less)
PATH_GROUND = ("yard", "grass")
# classes a prop must stand on
PROP_GROUND = ("yard", "grass", "bare")


def _clear_of(sf, x, y, rad=0.4):
    """True if a disc at (x, y) stays out of buildings, roads, parking and water."""
    p = Point(x, y)
    for k in ("building", "carriageway", "pavement", "parking", "water", "steps", "tram_bed"):
        g = sf.get(k)
        if g is None or g.is_empty:
            continue
        if shapely.intersects(g, p.buffer(rad)):
            return False
    return True


def _union(sf, keys):
    geoms = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(geoms) if geoms else None


def _outward(b, e):
    """Midpoint of an edge record and its outward normal (away from the centroid)."""
    ring = b["ring"]
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = e["normal"]
    c = shapely.Polygon(b["ring"]).centroid
    if nx * (mx - c.x) + ny * (my - c.y) < 0:
        nx, ny = -nx, -ny
    return mx, my, nx, ny


def _road_for(e, x, y):
    """The road record this edge faces, else the nearest drivable one."""
    name = e.get("road")
    if name:
        for r in D.in_cell("roads", CELL):
            if (r.get("tags") or {}).get("name") == name:
                return r
    best, bd = None, 1e9
    for r in R.drivable():
        if r["cell"] != CELL:
            continue
        d = R.line(r).distance(Point(x, y))
        if d < bd:
            best, bd = r, d
    return best


CELL = "c-12_-2"


def _in_cell(cb, x, y, rad=0.0):
    """True if a disc at (x, y) stays inside the cell (the checker allows +2 m)."""
    return cb.buffer(1.0).covers(Point(x, y).buffer(rad)) if rad else cb.buffer(1.0).covers(Point(x, y))


def build(cell, m, lod):
    global CELL
    CELL = cell
    cb = cell_box(cell)
    sf = surfaces(cell)
    gg = _union(sf, PATH_GROUND)
    if gg is None:
        return
    r = rng(cell, "courtyards")
    blds = D.in_cell("buildings", cell)
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]

    # ---- worn paths: every house door to its street -------------------------
    for b in blds:
        lv = b.get("levels") or 1
        if lv > 3 or b.get("kind") in ("garage", "shed", "service", "industrial"):
            continue
        rr = rng(b["id"], "path")
        if rr.random() > 0.9:                        # almost every door has a worn path
            continue
        try:
            e = max([e for e in b["edges"] if e["party"] < .5] or b["edges"],
                    key=lambda e: e["len"] * (2.2 if (e.get("road_dist") or 99) < 20 else 1.4))
        except ValueError:
            continue
        mx, my, nx, ny = _outward(b, e)
        road = _road_for(e, mx, my)
        if road is None:
            continue
        line = R.line(road)
        rp = line.interpolate(line.project(Point(mx, my)))
        d = math.hypot(rp.x - mx, rp.y - my)
        if d < 4 or d > 60:
            continue
        # one elbow: half way out, nudged sideways so the path is not a ruler line
        px, py = (rp.x - mx), (rp.y - my)
        L = math.hypot(px, py) or 1
        tx, ty = -py / L, px / L                     # across the path
        j = rr.uniform(-2.5, 2.5)
        ex, ey = mx + px * .5 + tx * j, my + py * .5 + ty * j
        hw = rr.uniform(*PATH_HW)
        worn = LineString([(mx + nx * .4, my + ny * .4), (ex, ey), (rp.x, rp.y)]) \
            .buffer(hw, cap_style=2, join_style=2).intersection(gg)
        if worn.is_empty or worn.area < 3:
            continue
        mat, tint = PATH_MATS[rr.randint(0, len(PATH_MATS) - 1)]
        m.drape(mat, worn, PATH_DZ, 4 if lod == 0 else 10, tint)

    if lod:                       # lod 1: paths only, nothing else
        return

    # ---- clothes lines between the small buildings --------------------------
    small = [b for b in blds if (b.get("levels") or 1) <= 2 and b["id"] != "w442498243"]
    for i, a in enumerate(small):
        ra = rng(a["id"], "line")
        if ra.random() > 0.4:
            continue
        ca = shapely.Polygon(a["ring"]).centroid
        best, bd = None, 1e9
        for c in small[i + 1:]:
            d = shapely.Polygon(c["ring"]).centroid.distance(ca)
            if d < bd:
                best, bd = c, d
        if best is None or not 5 <= bd <= 20:
            continue
        ra_, rb_ = shapely.Polygon(best["ring"]).exterior, shapely.Polygon(a["ring"]).exterior
        ca2 = shapely.Polygon(best["ring"]).centroid
        pa = ra_.interpolate(ra_.project(ca))          # anchor on B's side facing A
        ax, ay = pa.x + (pa.x - ca2.x) / max(.1, math.hypot(pa.x - ca2.x, pa.y - ca2.y)) * .9, \
                 pa.y + (pa.y - ca2.y) / max(.1, math.hypot(pa.x - ca2.x, pa.y - ca2.y)) * .9
        pb = rb_.interpolate(rb_.project(ca2))         # anchor on A's side facing B
        bx, by = pb.x + (pb.x - ca.x) / max(.1, math.hypot(pb.x - ca.x, pb.y - ca.y)) * .9, \
                 pb.y + (pb.y - ca.y) / max(.1, math.hypot(pb.x - ca.x, pb.y - ca.y)) * .9
        # the wire must not cross a lane, a building or a tree crown
        ok = True
        for t in [k / 12 for k in range(13)]:
            x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            if not _in_cell(cb, x, y, .3) or R.in_lane(x, y, .6) or not _clear_of(sf, x, y, .5):
                ok = False
                break
            if any(math.hypot(x - tx, y - ty) < 2.2 for tx, ty in trees):
                ok = False
                break
        if not ok:
            continue
        n = max(2, round(math.hypot(bx - ax, by - ay) / 6) + 1)
        posts = [(ax + (bx - ax) * k / (n - 1), ay + (by - ay) * k / (n - 1)) for k in range(n)]
        for x, y in posts:
            z = ground(x, y)
            m.tube("wood", [(x, y, z), (x, y, z + POST_H)], .045, 6, "#8a7458")
        for k in range(n - 1):
            x0, y0 = posts[k]; x1, y1 = posts[k + 1]
            z0, z1 = ground(x0, y0) + WIRE_Z, ground(x1, y1) + WIRE_Z
            zm = (z0 + z1) / 2 - SAG
            m.tube("metal_dark", [(x0, y0, z0), ((x0 + x1) / 2, (y0 + y1) / 2, zm), (x1, y1, z1)],
                   WIRE_R, 4, "#56595d", caps=False)

    # ---- fenced vegetable plots in the yard gaps ----------------------------
    built = shapely.union_all([shapely.Polygon(b["ring"]).buffer(2.) for b in blds])
    for cx, cy, rot in PLOTS:
        rect = shapely.affinity.rotate(shapely.geometry.box(-PLOT_W / 2, -PLOT_L / 2,
                                                            PLOT_W / 2, PLOT_L / 2),
                                       rot, origin=(0, 0))
        rect = shapely.affinity.translate(rect, cx, cy)
        if not gg.contains(rect) or shapely.intersects(built, rect):
            continue
        if any(R.in_lane(x, y, .5) for x, y in rect.exterior.coords):
            continue
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)

        def W(dx, dy):
            return cx + ca * dx - sa * dy, cy + sa * dx + ca * dy
        ring = [W(-PLOT_W / 2, -PLOT_L / 2), W(PLOT_W / 2, -PLOT_L / 2),
                W(PLOT_W / 2, PLOT_L / 2), W(-PLOT_W / 2, PLOT_L / 2)]
        ztop = max(ground(x, y) for x, y in ring) + .10   # soil above everything flat here
        m.polygon("soil", ring, ztop, color="#8a7458")
        for k in range(4):                                   # fence boards
            p, q = ring[k], ring[(k + 1) % 4]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
            m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, ztop + FENCE_H / 2 - .05),
                  (L, FENCE_T, FENCE_H), rot=ang, color="#9a8265", bottom=False)
        rp = rng(cell, "plot", round(cx), round(cy))
        nrow = 2 + rp.randint(0, 2)
        for k in range(nrow):
            dy = -PLOT_L / 2 + (k + .5) * PLOT_L / nrow
            x0, y0 = W(-PLOT_W / 2 + .5, dy); x1, y1 = W(PLOT_W / 2 - .5, dy)
            L = math.hypot(x1 - x0, y1 - y0)
            ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
            tint = (None, "#e8ecd8", "#f2f0dc")[rp.randint(0, 2)]
            m.box("grass", ((x0 + x1) / 2, (y0 + y1) / 2, ztop + ROW_H / 2 + .01),
                  (L, .4 + .1 * rp.random(), ROW_H), rot=ang, color=tint, bottom=False)

    # ---- firewood stacks against the side walls -----------------------------
    for b in blds:
        lv = b.get("levels") or 1
        if lv < 2 or b["id"] in ("w442498257", "w442498258", "w442498461"):
            continue
        rf = rng(b["id"], "firewood")
        if rf.random() > 0.45:
            continue
        sides = [e for e in b["edges"] if e["party"] < .5 and e["len"] > 3]
        if not sides:
            continue
        e = sides[rf.randint(0, len(sides) - 1)]
        mx, my, nx, ny = _outward(b, e)
        x, y = mx + nx * .8, my + ny * .8
        if not _in_cell(cb, x, y, .8) or not _clear_of(sf, x, y, .8) or any(R.in_lane(x + dx, y + dy, .3)
                                              for dx, dy in ((.6, 0), (-.6, 0), (0, .6), (0, -.6))):
            continue
        ang = math.degrees(math.atan2(ny, nx)) - 90      # long side along the wall
        z = ground(x, y)
        m.box("wood", (x, y, z + .4), (1.15, .6, .8), rot=ang, color="#7a6248")
        for k in (-.3, .3):                              # two logs on top
            lx, ly = x + math.cos(math.radians(ang + 90)) * k, y + math.sin(math.radians(ang + 90)) * k
            m.tube("bark", [(lx - math.cos(math.radians(ang)) * .5, ly - math.sin(math.radians(ang)) * .5, z + .92),
                            (lx + math.cos(math.radians(ang)) * .5, ly + math.sin(math.radians(ang)) * .5, z + .92)],
                   .11, 6, "#8a7050")


def place(cell):
    cb = cell_box(cell)
    sf = surfaces(cell)
    pg = _union(sf, PROP_GROUND)
    blds = D.in_cell("buildings", cell)
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]

    # thuja hedge rows along the street side of a few houses
    hedge_ids = ["w442491590", "w442491621", "w442498543", "w442498376", "w442491617", "w442498460"]
    for bid in hedge_ids:
        b = next((x for x in blds if x["id"] == bid), None)
        if b is None:
            continue
        rr = rng(bid, "hedge")
        try:
            e = max([e for e in b["edges"] if e["party"] < .5] or b["edges"], key=lambda e: e["len"])
        except ValueError:
            continue
        ring = b["ring"]
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 6:
            continue
        nx, ny = e["normal"]
        c = shapely.Polygon(ring).centroid
        if nx * ((p[0] + q[0]) / 2 - c.x) + ny * ((p[1] + q[1]) / 2 - c.y) < 0:
            nx, ny = -nx, -ny
        n = 3 + rr.randint(0, 2)
        for k in range(n):
            t = (k + .5) / n
            x = p[0] + (q[0] - p[0]) * t + nx * 1.7
            y = p[1] + (q[1] - p[1]) * t + ny * 1.7
            if not _in_cell(cb, x, y, .5) or not _clear_of(sf, x, y, .7) or R.in_lane(x, y, .5):
                continue
            if any(math.hypot(x - tx, y - ty) < 1.6 for tx, ty in trees):
                continue
            z = ground(x, y) + (.06 if pg is not None and shapely.contains(pg, Point(x, y)) else 0)
            yield "trees/thuja", x, y, z, rr.uniform(0, 360), rr.uniform(.75, 1.0)

    for name, x, y, rot, sc in PROPS:
        if not _in_cell(cb, x, y, .5) or not _clear_of(sf, x, y, .5) or R.in_lane(x, y, .5):
            continue
        if any(math.hypot(x - tx, y - ty) < 1.6 for tx, ty in trees):
            continue
        z = ground(x, y)
        if pg is not None and shapely.contains(pg, Point(x, y)):
            z += 0.06
        yield name, x, y, z, rot, sc