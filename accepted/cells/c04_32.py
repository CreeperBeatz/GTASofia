"""c04_32 - the quiet north half of the village block: houses with gardens, garage
courts, the workshop row along Подкрепа and the transformer station at Кутловица.
Details the shared modules skip: the substation fence, worn door paths, clothes
lines, garden beds, and the small yard life in front of the workshops."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---------------------------------------------------------------- helpers (copied into every cell file)
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "playground": .06, "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06}
ORDER = ("pavement", "path_paved", "cycleway", "steps", "playground", "parking",
         "carriageway", "tram_bed", "water", "yard", "grass", "wood", "flowerbed", "industrial", "bare")


def _cls(sf, x, y):
    p = Point(x, y)
    for k in ORDER:
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(p):
            return k
    return None


def _zf(sf, x, y):
    return float(ground(x, y)) + DZ.get(_cls(sf, x, y), 0.0)


def _houses(cell):
    return [b for b in D.in_cell("buildings", cell) if (b.get("kind") or "") in ("house", "yes", "apartments", "detached", "semidetached_house") or b["levels"] <= 3 and b["area"] < 320]


def _door(b):
    e = b.main_edge()
    p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
    return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)


def _clothes_line(m, x, y, ang, L, r):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ends = []
    for s in (-.5, .5):
        px, py = x + ca * L * s, y + sa * L * s
        pz = float(ground(px, py))
        ends.append((px, py, pz))
        m.tube("metal_dark", [(px, py, pz - .05), (px, py, pz + 2.0)], .022, 5)
    (x0, y0, z0), (x1, y1, z1) = ends
    wire = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
             z0 + (z1 - z0) * t + 1.94 - .28 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 6)]
    m.tube("metal_dark", wire, .005, 4, caps=False)
    CLOTH = ["#c8c2b4", "#8fa8b8", "#a4543e", "#d8d4c6", "#5e6970", "#c2a355", "#7d8288"]
    for t in sorted(r.sample([.14, .3, .46, .62, .78, .9], k=r.randint(2, 4))):
        px = x0 + (x1 - x0) * t; py = y0 + (y1 - y0) * t
        pz = z0 + (z1 - z0) * t + 1.94 - .28 * math.sin(math.pi * t)
        w = r.uniform(.45, .8); h = r.uniform(.7, 1.15)
        m.quad("fabric", (px - ca * w / 2, py - sa * w / 2, pz), (px + ca * w / 2, py + sa * w / 2, pz),
               (px + ca * w / 2, py + sa * w / 2, pz - h), (px - ca * w / 2, py - sa * w / 2, pz - h),
               color=r.choice(CLOTH))


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod: return
    r = rng(cell, "details")
    sf = surfaces(cell)
    bx = shapely.box(*D.cells[cell]["bounds"])
    blds = unary_union([Polygon(b["ring"]) for b in D.in_cell("buildings", cell)])
    lanes = shapely.union_all([R.line(x).buffer(x["width"] / 2 - .1, cap_style=2)
                               for x in R.drivable() if R.line(x).intersects(bx.buffer(30))])
    shapely.prepare(blds); shapely.prepare(lanes)

    # ---- worn paths: door of every house towards the nearest pavement / street edge
    pave = sf.get("pavement")
    roads_g = shapely.union_all([R.line(x) for x in R.drivable() if R.line(x).intersects(bx.buffer(20))])
    keep = blds.buffer(-.12).union(lanes.buffer(.3))
    n_path = 0
    for b in _houses(cell):
        if n_path >= 16: break
        dx, dy = _door(b)
        tgt = None
        if pave is not None and not pave.is_empty:
            near = nearest_points(Point(dx, dy), pave)[1]
            if 3 < Point(dx, dy).distance(near) < 30: tgt = near
        if tgt is None:
            near = nearest_points(Point(dx, dy), roads_g)[1]
            if 2 < Point(dx, dy).distance(near) < 26: tgt = near
        if tgt is None: continue
        v = np.hypot(*(np.array(tgt.coords[0]) - np.array([dx, dy])))
        u = (np.array(tgt.coords[0]) - np.array([dx, dy])) / v
        p0 = np.array([dx, dy]) + u * .35
        p1 = np.array(tgt.coords[0]) - u * .1
        g = LineString([p0, p1]).buffer(.55, cap_style=2).intersection(bx).difference(keep)
        for q in (g.geoms if g.geom_type in ("MultiPolygon", "GeometryCollection") else [g]):
            if q.is_empty or q.area < 2: continue
            m.drape("gravel", q, .085, 2, "#d8d3c8")
            n_path += 1

    # ---- yard life: garden plots and clothes lines
    yards = sf.get("yard")
    if yards is not None and not yards.is_empty:
        ys = [q for q in (yards.geoms if yards.geom_type == "MultiPolygon" else [yards]) if q.area > 80]
        ys.sort(key=lambda q: -q.area)
        n_bed = 0
        for y in ys:
            if n_bed >= 8: break
            c = y.representative_point()
            x, yy = c.x + r.uniform(-2, 2), c.y + r.uniform(-2, 2)
            if lanes.contains(Point(x, yy)) or blds.contains(Point(x, yy)): continue
            bed = Point(x, yy).buffer(r.uniform(1.4, 2.2), resolution=8).intersection(y).difference(blds.buffer(.3))
            if bed.is_empty or bed.area < 3: continue
            m.drape("soil", bed, .1, 2, "#6b5844")
            n_bed += 1
        n_line = 0
        for y in ys[:8]:
            if n_line >= 9: break
            for _ in range(12):
                x, yy = r.uniform(y.bounds[0], y.bounds[2]), r.uniform(y.bounds[1], y.bounds[3])
                if not y.contains(Point(x, yy)): continue
                if lanes.buffer(1.2).contains(Point(x, yy)): continue
                if blds.buffer(.6).contains(Point(x, yy)): continue
                ang, L = r.uniform(0, 180), r.uniform(6, 9)
                ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                if any(lanes.buffer(.6).contains(Point(x + ca * L * (t - .5), yy + sa * L * (t - .5)))
                       or blds.buffer(.3).contains(Point(x + ca * L * (t - .5), yy + sa * L * (t - .5)))
                       for t in np.linspace(0, 1, 7)):
                    continue
                _clothes_line(m, x, yy, ang, L, rng(cell, "line", round(x), round(yy)))
                n_line += 1
                break

    # ---- workshop row: worn gravel apron in front and a bench by the service door
    ind = sf.get("industrial")
    if ind is not None and not ind.is_empty:
        m.drape("gravel", ind.intersection(bx.buffer(-1)), .03, 2, "#cfc9bd")


# ---------------------------------------------------------------- place
def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "place")
    polys = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    blds = unary_union(polys)

    bxc = D.cells[cell]["bounds"]

    def free(x, y, g=.6):
        return (bxc[0] + 1 < x < bxc[2] - 1 and bxc[1] + 1 < y < bxc[3] - 1
                and not R.in_lane(x, y, .4) and not blds.buffer(g).contains(Point(x, y)))

    # containers and bags in front of the workshops, pushed out of the lane
    for x, y, a in ((-888, 4812.5, 90), (-872, 4812.0, 90), (-951, 4817.0, 100), (-903, 4818.0, 95)):
        xx, yy = (R.push_out(x, y, 1.0) or (x, y))
        if not free(xx, yy, .8): continue
        z = _zf(sf, xx, yy)
        yield "furniture/container", xx, yy, z, a + r.uniform(-4, 4), 1.0
        if r.random() < .7:
            x2, y2 = xx + 1.8, yy + .3
            if free(x2, y2, .8):
                yield "furniture/container_green", x2, y2, _zf(sf, x2, y2), a + r.uniform(-8, 8), 1.0
        if r.random() < .6:
            x2, y2 = xx + r.uniform(-1, 2), yy + r.uniform(-1.2, .4)
            if free(x2, y2, .5):
                yield "furniture/trashbag", x2, y2, _zf(sf, x2, y2), r.uniform(0, 360), r.uniform(.8, 1.1)
    # a bench and a bin by the road at Кутловица, near the transformer station
    for x, y, aa in ((-893.0, 4948.0, 200), (-899.0, 4946.5, 200)):
        xx, yy = (R.push_out(x, y, 1.0) or (x, y))
        if not free(xx, yy, .8): continue
        yield "furniture/bench" if aa == 200 else "furniture/bin_steel", xx, yy, _zf(sf, xx, yy), aa + r.uniform(-6, 6), .95
