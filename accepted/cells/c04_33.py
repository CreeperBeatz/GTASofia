"""c04_33 - Moderno predgradie SW: village houses, garage courts, the blk. 9 slab and
its yard, a playground at the south end. What the shared modules leave open:
worn door-to-street paths, clothes lines in the yards, garden plots, and the
paved approaches / bins / benches around the panel block."""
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
    """Point on the street-facing wall, mid-height of its lower part."""
    e = b.main_edge()
    p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
    return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), (q[0] - p[0], q[1] - p[1]), e


def _clothes_line(m, x, y, ang, L, r):
    """Two steel posts, a sagging wire and a few hanging garments."""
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
    if lod: return                                        # far view: props carry the life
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
        (dx, dy), d, e = _door(b)
        tx = tx0 = None
        tgt = None
        if pave is not None and not pave.is_empty:
            q = pave.exterior if pave.geom_type == "Polygon" else None
            near = nearest_points(Point(dx, dy), pave)[1]
            if 3 < Point(dx, dy).distance(near) < 30: tgt = near
        if tgt is None:
            near = nearest_points(Point(dx, dy), roads_g)[1]
            if 2 < Point(dx, dy).distance(near) < 26: tgt = near
        if tgt is None: continue
        # start just outside the wall, end just before the paved area
        a = Point(dx, dy); v = np.hypot(*(np.array(tgt.coords[0]) - np.array([dx, dy])))
        u = (np.array(tgt.coords[0]) - np.array([dx, dy])) / v
        p0 = np.array([dx, dy]) + u * .35
        p1 = np.array(tgt.coords[0]) - u * .1
        g = LineString([p0, p1]).buffer(.55, cap_style=2).intersection(bx).difference(keep)
        for q in (g.geoms if g.geom_type in ("MultiPolygon", "GeometryCollection") else [g]):
            if q.is_empty or q.area < 2: continue
            m.drape("gravel", q, .085, 2, "#d8d3c8")
            n_path += 1

    # ---- garden plots beside a few houses: soil bed, low border, a fruit tree
    FRUIT = []
    yards = sf.get("yard")
    if yards is not None and not yards.is_empty:
        ys = [q for q in (yards.geoms if yards.geom_type == "MultiPolygon" else [yards]) if q.area > 80]
        for y in ys[:8]:
            c = y.representative_point()
            x, yy = c.x + r.uniform(-2, 2), c.y + r.uniform(-2, 2)
            if lanes.contains(Point(x, yy)) or blds.contains(Point(x, yy)): continue
            bed = Point(x, yy).buffer(r.uniform(1.4, 2.2), resolution=8).intersection(y).difference(blds.buffer(.3))
            if bed.is_empty or bed.area < 3: continue
            m.drape("soil", bed, .1, 2, "#6b5844")
            FRUIT.append((x + r.uniform(-3, 3), yy + r.uniform(-3, 3)))

    # ---- clothes lines in the bigger yards
    if yards is not None and not yards.is_empty:
        big = [q for q in (yards.geoms if yards.geom_type == "MultiPolygon" else [yards]) if q.area > 200]
        big.sort(key=lambda q: -q.area)
        n_line = 0
        for y in big:
            if n_line >= 10: break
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

    # ---- blk. 9: paved approaches from the stairwell doors, bins, benches
    b9 = D.by_id["w166931126"]
    R9 = b9["ring"]
    for en in b9.get("entrances", []):
        e = en["edge"]
        p, q = R9[e], R9[(e + 1) % len(R9)]
        L = math.dist(p, q)
        if en["at"] > L: continue
        t = en["at"] / L
        x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
        if not bx.buffer(5).contains(Point(x, y)): continue
        # towards the nearest street
        near = nearest_points(Point(x, y), roads_g)[1]
        d = Point(x, y).distance(near)
        if not 4 < d < 40: continue
        u = (np.array(near.coords[0]) - np.array([x, y])) / d
        p0 = np.array([x, y]) + u * .3; p1 = np.array(near.coords[0]) - u * .1
        g = LineString([p0, p1]).buffer(1.05, cap_style=2).intersection(bx).difference(blds.buffer(-.1).union(lanes.buffer(.3)))
        for q2 in (g.geoms if g.geom_type in ("MultiPolygon", "GeometryCollection") else [g]):
            if q2.is_empty or q2.area < 3: continue
            m.drape("paving", q2, .12, 2, "#b8b4ac")

    m.cover("w166931126")


# ---------------------------------------------------------------- place
def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "place")
    b9 = D.by_id["w166931126"]
    R9 = b9["ring"]
    poly9 = Polygon(b9["ring"])
    a = sum(R9[i][0] * R9[(i + 1) % len(R9)][1] - R9[(i + 1) % len(R9)][0] * R9[i][1] for i in range(len(R9)))
    cx, cy = poly9.centroid.x, poly9.centroid.y

    bxc = D.cells[cell]["bounds"]

    def free(x, y, g=.5):
        return (bxc[0] + 1 < x < bxc[2] - 1 and bxc[1] + 1 < y < bxc[3] - 1
                and not R.in_lane(x, y, .4) and not poly9.buffer(g).contains(Point(x, y)))

    # bins by the stairwell doors that face our cell, out along the wall normal
    for i, en in enumerate(b9.get("entrances", [])):
        e = en["edge"]; p, q = R9[e], R9[(e + 1) % len(R9)]
        L = math.dist(p, q)
        if en["at"] > L: continue
        tx, ty = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = ty, -tx
        if nx * (cx - p[0]) + ny * (cy - p[1]) > 0: nx, ny = -nx, -ny      # outward
        x = p[0] + tx * en["at"] + nx * 1.3 + tx * r.uniform(-1.5, 1.5)
        y = p[1] + ty * en["at"] + ny * 1.3 + ty * r.uniform(-1.5, 1.5)
        if not free(x, y, .8): continue
        yield ("furniture/bin_steel" if i % 2 else "furniture/bin_stone"), x, y, _zf(sf, x, y), r.uniform(0, 360), 1.0
    # waste containers where the block turns towards Черни Дрин
    p, q = R9[13], R9[14]
    L = math.dist(p, q); tx, ty = (q[0] - p[0]) / L, (q[1] - p[1]) / L; nx, ny = ty, -tx
    if nx * (cx - p[0]) + ny * (cy - p[1]) > 0: nx, ny = -nx, -ny
    x = p[0] + tx * 6 + nx * 2.2; y = p[1] + ty * 6 + ny * 2.2
    if free(x, y, 1.0):
        yield "furniture/container", x, y, _zf(sf, x, y), math.degrees(math.atan2(ty, tx)), 1.0
        yield "furniture/container_green", x + nx * 1.8, y + ny * 1.8, _zf(sf, x + nx * 1.8, y + ny * 1.8), math.degrees(math.atan2(ty, tx)), 1.0
    # benches under the trees by the playground and the block
    for x, y, aa in ((-962.0, 5023.0, 250), (-958.0, 5012.0, 70), (-977.0, 5026.0, 150),
                     (-983.0, 5078.0, 250), (-940.0, 5060.0, 300)):
        if not free(x, y, .8): continue
        yield "furniture/bench", x, y, _zf(sf, x, y), aa + r.uniform(-6, 6), .95 + .1 * r.random()
    if free(-967.5, 5024.5, .8):
        yield "furniture/picnic_table", -967.5, 5024.5, _zf(sf, -967.5, 5024.5), 20, 1.0
