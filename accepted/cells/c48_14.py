"""c48_14 - Hristo Botev southwest: a low self-built quarter of 1-3 floor houses with
yards, sheds and garages behind, crossed by three narrow streets (513-та, 514-та,
518-та) and one unused lot with old trees at the south-east corner.

What the shared modules leave empty here, this file fills:
  - worn dirt paths from every house door to the garden fence, with the gate the
    fence is missing (the mapped data has no footway, so the barrier module
    closes every yard: people still walk to their door and open a gate),
  - clothes lines in the back yards,
  - desire lines across the south-east lot, benches and bins under its trees.
Nothing else: positions, outlines and streets stay as mapped.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# surface heights of the ground modules (docs/CONTRACT.md), so nothing floats
DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "cycleway": .13,
      "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06, "playground": .06,
      "parking": .0, "carriageway": .0}
PATH_DZ = .09               # worn path lies 3 cm above the yard surface
CONCRETE = "#b2aea5"
WOOD = "#8b765e"
METAL = "#7d8388"
CLOTH = ["#c8c2b4", "#8d9aa5", "#b0644a", "#d8d4c6", "#6d7a72"]


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in ("pavement", "path_paved", "path_unpaved", "carriageway", "parking",
              "yard", "grass", "wood", "flowerbed"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _z(x, y, sf, extra=.0):
    return ground(x, y) + DZ.get(_cls(sf, x, y) or "", .06) + extra


def _unit(v):
    n = math.hypot(v[0], v[1])
    return (v[0] / n, v[1] / n) if n else (1.0, 0.0)


def build(cell, m, lod):
    if lod:
        return                                          # lod 1: nothing of its own
    r = rng(cell, "c48_14")
    sf = surfaces(cell)
    roads = [LineString(q["pts"]) for q in D.in_cell("roads", cell) if len(q["pts"]) > 1]
    if not roads:
        return
    yards, pav = sf.get("yard"), sf.get("pavement")
    openy = shapely.union_all([g for g in (yards, sf.get("grass"))
                               if g is not None and not g.is_empty])
    bpoly = shapely.union_all([Polygon(b["ring"]) for b in D.in_cell("buildings", cell)])
    near = cell_box(cell).buffer(30)
    nb = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])   # neighbours too
    clip = openy.difference(bpoly.buffer(.1))
    shapely.prepare(clip)
    pavb = pav.boundary if pav is not None else None

    houses = [b for b in D.in_cell("buildings", cell)
              if (b.get("kind") or "") in ("house", "yes", "apartments") and b["area"] > 40]
    n_path = n_gate = n_line = 0
    for b in houses:
        ring = Polygon(b["ring"])
        q = min(roads, key=lambda L: nearest_points(Point(*b["centre"]), L)[1].distance(Point(*b["centre"])))
        q2 = nearest_points(Point(*b["centre"]), ring.exterior)[1]      # door side of the wall
        q2 = (q2.x, q2.y)
        if pavb is None:
            continue
        pp = nearest_points(Point(*q2), pavb)[1]                        # fence line by the pavement
        d = max(1e-6, shapely.distance(pp, Point(*q2)))
        pp = (pp.x + (q2[0] - pp.x) * .3 / d, pp.y + (q2[1] - pp.y) * .3 / d)
        run = LineString([q2, pp])
        if run.length < 2.5 or run.length > 26:
            continue
        if n_path < 46:
            strip = run.buffer(.55, cap_style=2).intersection(clip)
            if not strip.is_empty and strip.area > 3:
                m.drape("soil", strip, PATH_DZ, step=2)
                n_path += 1
        # the gate the fence does not have: two posts and one leaf stood open
        if run.length > 4 and n_gate < 40:
            s0 = pavb.project(Point(*pp))
            a0 = pavb.interpolate(max(0, s0 - .5)); b0 = pavb.interpolate(min(pavb.length, s0 + .5))
            tx, ty = _unit((b0.x - a0.x, b0.y - a0.y))
            px, py = -ty, tx
            deep = nb.buffer(-.21)                          # a vertex of the gate stands >= .3 m inside a wall
            clear = all((not deep.contains(Point(pp[0] + tx * s, pp[1] + ty * s)))
                        and not R.in_lane(pp[0] + tx * s, pp[1] + ty * s, .1) for s in (-1.5, 0, 1.5))
            if clear:
                z = ground(*pp)
                for s in (-1.5, 1.5):
                    m.box("concrete", (pp[0] + tx * s, pp[1] + ty * s, z + .8), (.13, .13, 1.7), color=CONCRETE, bottom=False)
                cx = cy = None
                if n_gate < 34 and r.random() < .8:
                    ang = math.degrees(math.atan2(ty, tx)) + (95 if r.random() < .5 else -95)
                    c0, s1 = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                    cx, cy = pp[0] + c0 * .75 + px * .1, pp[1] + s1 * .75 + py * .1
                    deep2 = nb.buffer(-.25)
                    if any(deep2.contains(Point(cx + c0 * u + px * v, cy + s1 * u + py * v))
                           for u in (-.72, .72) for v in (-.05, .05)):
                        cx = cy = None                      # the open leaf would stand in a wall
                if cx is not None:
                    m.box("metal", (cx, cy, z + 1.45), (1.45, .05, .06), color=METAL, bottom=False)
                    m.box("metal", (cx, cy, z + .35), (1.45, .05, .06), color=METAL, bottom=False)
                    for u in (-.62, -.2, .2, .62):
                        m.box("metal", (cx + c0 * u, cy + s1 * u, z + .9), (.04, .04, 1.1), color=METAL, bottom=False)
                n_gate += 1
        # clothes line in the back yard
        if n_line < 12 and r.random() < .25:
            ext = list(ring.exterior.coords)[:-1]
            pf = max(ext, key=lambda p: math.dist(p, q2))
            c = (sum(p[0] for p in ext) / len(ext), sum(p[1] for p in ext) / len(ext))
            u = _unit((pf[0] - c[0], pf[1] - c[1]))
            px, py = -u[1], u[0]
            p1 = (pf[0] + u[0] * 1.8 + px * 2.2, pf[1] + u[1] * 1.8 + py * 2.2)
            p2 = (pf[0] + u[0] * 1.8 - px * 2.2, pf[1] + u[1] * 1.8 - py * 2.2)
            ok = all(clip.contains(Point(*p)) and not R.in_lane(*p, .3) for p in (p1, p2))
            if ok:
                z1, z2 = ground(*p1), ground(*p2)
                for p, zz in ((p1, z1), (p2, z2)):
                    m.box("wood", (p[0], p[1], zz + 1.15), (.07, .07, 2.3), color=WOOD, bottom=False)
                m.box("metal", ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, (z1 + z2) / 2 + 2.2),
                      (4.4, .02, .02), rot=math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0])), color="#d8d4c6", bottom=False)
                col = r.choice(CLOTH)
                for t in (.3, .62):
                    a = (p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t)
                    zz = (z1 + z2) / 2 + 2.18
                    w = .55
                    m.quad("fabric", (a[0], a[1], zz), (a[0] + w * px, a[1] + w * py, zz),
                           (a[0] + w * px, a[1] + w * py, zz - 1.2), (a[0], a[1], zz - 1.2), color=col)
                    m.quad("fabric", (a[0], a[1], zz - 1.2), (a[0] + w * px, a[1] + w * py, zz - 1.2),
                           (a[0] + w * px, a[1] + w * py, zz), (a[0], a[1], zz), color=col)
                n_line += 1

    # desire lines across the unused lot at the south-east corner
    big = [g for g in (yards.geoms if yards is not None else [])
           if g.geom_type == "Polygon" and g.area > 1500]
    for g in big:
        x0, y0, x1, y1 = g.bounds
        c = (g.centroid.x, g.centroid.y)
        for a, bb in (((x0 + 2, c[1]), (c[0] + 4, c[1] + 3)), ((c[0] + 4, c[1] + 3), (x1 - 6, y0 + 6)),
                      ((c[0] + 4, c[1] + 3), (c[0] - 2, y1 - 4))):
            run = LineString([a, bb]).intersection(clip)
            if run.is_empty:
                continue
            m.drape("soil", run.buffer(.6, cap_style=2), PATH_DZ, step=2)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "c48_14 place")
    roads = [LineString(q["pts"]) for q in D.in_cell("roads", cell) if len(q["pts"]) > 1]
    bpoly = shapely.union_all([Polygon(b["ring"]) for b in D.in_cell("buildings", cell)])

    def free(x, y):
        return (not R.in_lane(x, y, .25)) and not bpoly.contains(Point(x, y))

    def rot_to(x, y):
        q = min(roads, key=lambda L: nearest_points(Point(x, y), L)[1].distance(Point(x, y)))
        p = nearest_points(Point(x, y), q)[1]
        return math.degrees(math.atan2(p.y - y, p.x - x))

    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    lot = [p for p in trees if p["x"] > 7912 and 1267 < p["y"] < 1348]
    for p in lot[:2]:                                     # benches under the lot trees
        x, y = p["x"] + 2.2, p["y"] - 1.6
        if not free(x, y):
            continue
        name = "furniture/bench_iron" if r.random() < .5 else "furniture/bench"
        yield name, x, y, _z(x, y, sf), rot_to(x, y) + r.uniform(-6, 6), .95
    for x, y in ((7911.5, 1272.0), (7899.0, 1352.0)):    # a bench at the two street corners
        if not free(x, y):
            q = R.push_out(x, y, .4)
            if not q or not free(*q):
                continue
            x, y = q
        yield "furniture/bench", x, y, _z(x, y, sf), rot_to(x, y) + 90, .95
    x, y = 7946.0, 1303.0                                # a table where the desire lines meet
    if free(x, y):
        yield "furniture/picnic_table", x, y, ground(x, y) + .06, 20.0, 1.0
    for x, y in ((7914.0, 1296.0), (7936.0, 1242.0), (7952.0, 1338.0)):   # bins at the lot and by the hall
        if not free(x, y):
            continue
        yield "furniture/bin_steel", x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0