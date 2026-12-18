"""c03_20 - the old village edge of Западен парк: 1-2 floor lime-wash houses along
Несебър / Суходолска, a corner shop, a garage row and a shed; the park wood starts
at the north end of Западна.  The generic ground already lays the yards, the
pavements and the garden fences/hedges (barriers).  What this file adds:
  - worn dirt paths from the front doors to the pavement, where the data has none
    (they cross the yard dirt; the garden fence runs get their gate gaps from
    barriers, so the paths read as the way people actually walk)
  - a concrete apron and a gravel strip in front of the garage row doors
  - a worn gravel shortcut along the park fence at the north end of Западна
  - place(): a bin and bollards in front of the shop, two bins and a bench where
    Западна meets the park, a couple of fruit trees in the deep backyards
Nothing at lod 1 (far away these patches are noise); place() adds the props.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points

from ks import D, ground, rng, surfaces, kit
from ks import roads as R

CELL = "c03_20"

PATH_W = 1.1          # worn front path
DIRT = "#8a7a63"      # trodden earth, a touch lighter than soil
GRAVEL = "#9a9284"
SLAB = "#b0a89a"


def _polys(g):
    if g is None:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return [q for q in getattr(g, "geoms", []) if q.geom_type == "Polygon"]


def _unit(v):
    n = math.hypot(v[0], v[1])
    return (v[0] / n, v[1] / n) if n > 1e-9 else (1.0, 0.0)


def _frames():
    bx = shapely.box(*D.cells[CELL]["bounds"]).buffer(40)
    out = []
    for r in R.drivable():
        g = R.line(r)
        if g.intersects(bx) and g.length > 5:
            out.append((g, r["width"] / 2))
    return out


def _near_road(poly, frames):
    """(line, half width) of the nearest drivable line to a building polygon."""
    best = None
    for g, hw in frames:
        d = poly.distance(g)
        if best is None or d < best[0]:
            best = (d, g, hw)
    return best


def build(cell, m, lod):
    if lod:
        return
    sf = surfaces(cell)
    yards = shapely.union_all(_polys(sf.get("yard")) + _polys(sf.get("grass"))) if (sf.get("yard") or sf.get("grass")) else None
    hs = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    frames = _frames()
    lane = shapely.union_all([g.buffer(hw - .1, cap_style=2) for g, hw in frames])
    shapely.prepare(lane); shapely.prepare(hs)

    # ---- worn front paths: building edge facing the road -> 1.2 m into the pavement
    walks = []
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "apartments"):
            continue
        poly = b.poly()
        if poly.area < 40:
            continue
        near = _near_road(poly, frames)
        if near is None or near[0] > 25:
            continue
        g = near[1]
        q = nearest_points(poly.centroid, g)[1]
        a = nearest_points(poly, Point(q))[1]
        u = _unit((q.x - a.x, q.y - a.y))
        walks.append(LineString([(a.x, a.y), (q.x + u[0] * 1.2, q.y + u[1] * 1.2)]))

    # extra: a shortcut along the park edge at the north end of Западна
    walks.append(LineString([(-1196, 2560), (-1193, 2577), (-1188, 2592)]))

    keep_off = shapely.union_all([g.buffer(hw + .15, cap_style=2) for g, hw in frames])   # no soil on the asphalt
    shapely.prepare(keep_off)
    for i, w in enumerate(walks):
        rr = rng("walk", i)
        w = w.simplify(.3)
        if w.length < 2:
            continue
        u = _unit(np.subtract(w.coords[-1], w.coords[0]))
        nrm = (-u[1], u[0])
        off = rr.uniform(-.3, .3)
        w2 = LineString([(w.coords[0][0] + nrm[0] * off, w.coords[0][1] + nrm[1] * off),
                         (w.coords[-1][0] - nrm[0] * off, w.coords[-1][1] - nrm[1] * off)])
        patch = w2.buffer(PATH_W / 2 * rr.uniform(.8, 1.15), cap_style=2).difference(keep_off)
        if patch.is_empty or patch.area < 1.5:
            continue
        m.drape("soil", patch, .02, step=2.0,
                color=["#8a7a63", "#8f7f68", "#847459"][i % 3])

    # ---- garage row: concrete apron on the road-facing side + a gravel strip
    gar = [b for b in D.in_cell("buildings", cell) if b["id"] == "w425426412"]
    if gar:
        poly = gar[0].poly()
        near = _near_road(poly, frames)
        if near:
            q = nearest_points(poly.centroid, near[1])[1]
            cs = list(poly.exterior.coords)
            e = min(range(len(cs) - 1), key=lambda i: LineString([cs[i], cs[i + 1]]).distance(Point(q)))
            A, Bv = cs[e], cs[e + 1]
            n = _unit((q.x - (A[0] + Bv[0]) / 2, q.y - (A[1] + Bv[1]) / 2))
            quad = Polygon([A, Bv, (Bv[0] + n[0] * 3, Bv[1] + n[1] * 3), (A[0] + n[0] * 3, A[1] + n[1] * 3)])
            quad = quad.intersection(shapely.box(*D.cells[cell]["bounds"]))
            if not quad.is_empty and quad.area > 4:
                m.drape("concrete", quad, .05, step=3.0, color="#aca49a")
                m.drape("gravel", quad.difference(quad.buffer(-1.7)), .06, step=3.0, color=GRAVEL)

    m.cover("c03_20")


def place(cell):
    """Shop front: a steel bin and bollards on the pavement; park corner: two bins
    and an iron bench; fruit trees in the deep backyards."""
    bx = shapely.box(*D.cells[cell]["bounds"])
    sf = surfaces(cell)
    pave = shapely.union_all(_polys(sf.get("pavement"))) if sf.get("pavement") else shapely.Polygon()
    hs = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in R.drivable()])
    shapely.prepare(pave); shapely.prepare(hs); shapely.prepare(lane)

    def ok(x, y, on=None):
        p = Point(x, y)
        if not bx.buffer(1.0).contains(p) or lane.contains(p) or hs.contains(p):
            return False
        if on is not None and not on.contains(p):
            return False
        return not R.in_lane(x, y, .25)

    def z_at(x, y):
        z = ground(x, y)
        p = Point(x, y)
        if pave.contains(p):
            z += .13
        elif sf.get("path_paved") and sf["path_paved"].contains(p):
            z += .13
        return z

    # ---- corner shop (w167323372, -1119..-1093 / 2524..2548): bin + bollards on the paved forecourt
    pp = sf.get("path_paved")
    front = shapely.union_all([pp]) if pp is not None else shapely.Polygon()
    shapely.prepare(front)
    r = rng("c03_20", "shop")
    for x in (-1116.0, -1112.5, -1109.0):
        if ok(x, 2519.0, front):
            yield "furniture/bollard", x, 2519.0 + r.uniform(-.2, .2), ground(x, 2519.0) + .13, r.uniform(0, 360), 1.0
    if ok(-1116.5, 2521.5, front):
        yield "furniture/bin_steel", -1116.5, 2521.5, ground(-1116.5, 2521.5) + .13, r.uniform(0, 360), 1.0

    # ---- where Западна meets the park (NW corner of the cell): bins + a bench
    for (x, y, name) in ((-1197.0, 2545.0, "furniture/bin_stone"), (-1199.5, 2553.0, "furniture/bin_steel"),
                         (-1198.5, 2548.5, "furniture/bench_iron")):
        if ok(x, y):
            yield name, x, y, z_at(x, y), r.uniform(0, 360), 1.0

    # ---- fruit trees in the deep backyards (north of Суходолска, away from the street trees)
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
    placed = []
    bs = [b for b in D.in_cell("buildings", cell) if b.get("kind") in ("house", "yes")]
    for b in bs:
        r2 = rng(b["id"], "c20fruit")
        poly = b.poly()
        if poly.area < 60:
            continue
        c = poly.centroid
        if r2.random() < .4:
            for _k in range(5):
                x = c.x + r2.uniform(-9, 9)
                y = c.y + r2.uniform(-9, 9)
                if not ok(x, y) or hs.contains(Point(x, y)):
                    continue
                if any(math.hypot(x - px, y - py) < 4.5 for px, py in trees + placed):
                    continue
                if sf.get("yard") and not sf["yard"].contains(Point(x, y)) and not (sf.get("grass") and sf["grass"].contains(Point(x, y))):
                    continue
                yield "trees/fruit", x, y, ground(x, y) + .06, r2.uniform(0, 360), r2.uniform(.8, 1.15)
                placed.append((x, y))
                break