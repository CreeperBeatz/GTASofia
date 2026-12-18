"""c37_-25: west edge of Simeonovo East - Bistrishko shose offices, garages and the
Banishka river riparian wood. Place details: concrete drive aprons to the houses and
workshops, worn earth paths to doors and into the wood, benches and bins at the two
bus stops on the bridge road, a forest clearing with a picnic table."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

DRIVE_DZ = .08          # worn surface on the yard, above grass .06
PATH_DZ = .07

DRIVES = ["w395444668", "w395444639", "w395444664", "w395444678", "w395444676",
          "w395442965", "w395444650", "w1565076931", "w1565076928", "w395444646"]
PATHS = ["w395444678", "w395444664", "w395442965", "w395444639"]


def _surf(cell, x, y):
    """base dz of the surface under a point"""
    sf = surfaces(cell)
    for k in ("carriageway", "parking", "pavement", "path_paved", "path_unpaved", "grass",
              "yard", "wood", "bare", "water", "building", "flowerbed", "playground"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return {"carriageway": .0, "parking": .0, "pavement": .13, "path_paved": .13,
                    "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
                    "bare": .04, "water": -.6, "building": .06, "flowerbed": .06,
                    "playground": .06}[k]
    return .06


def _nearest_road(c, dmax=45):
    best = None
    for r in R.drivable():
        if r["tunnel"] or r["bridge"]:
            continue
        L = R.line(r)
        d = L.distance(c)
        if d < dmax and (best is None or d < best[0]):
            best = (d, r, L)
    return best


def _way(m, b, width, mat, dz, color, step=4):
    """concrete drive or worn path from the nearest road to the building"""
    poly = b.poly(); c = poly.centroid
    nb = _nearest_road(c)
    if nb is None:
        return
    d, r, L = nb
    p0 = L.interpolate(L.project(c))
    v = np.array([c.x - p0.x, c.y - p0.y]); nv = float(np.hypot(*v))
    if nv < .5:
        return
    v /= nv
    start = (p0.x + v[0] * (r["width"] / 2 - .3), p0.y + v[1] * (r["width"] / 2 - .3))
    end = poly.exterior.interpolate(poly.exterior.project(Point(start)))
    g = LineString([start, (end.x, end.y)]).buffer(width / 2, cap_style=2)
    g = g.difference(shapely.buffer(L, r["width"] / 2)).difference(poly.buffer(.15)).intersection(cell_box(b["cell"]))
    if g.is_empty or g.area < .5:
        return
    m.drape(mat, g, dz, step, color)


def _fence(m, pts, h=1.05):
    """low metal tube fence: posts + two rails, draped on the ground"""
    line = LineString(pts); L = line.length
    if L < 1.5:
        return
    n = max(2, round(L / 2.6))
    for i in range(n + 1):
        p = line.interpolate(L * i / n)
        m.box("metal", (p.x, p.y, ground(p.x, p.y) + h / 2), (.06, .06, h), 0, "#6f7276")
    for hz in (.92, .5):
        k = max(2, round(L / 3))
        pts2 = [(line.interpolate(L * i / k).x, line.interpolate(L * i / k).y,
                 ground(*line.interpolate(L * i / k).coords[0]) + hz) for i in range(k + 1)]
        m.tube("rail", pts2, .014, 4, "#75787b")


def build(cell, m, lod):
    r = rng(cell, "details")
    for bid in DRIVES:
        b = D.by_id[bid]
        _way(m, b, 3.0, "concrete", DRIVE_DZ, "#a5a199" if r.random() < .5 else "#9b978f", 8 if lod else 4)
    for bid in PATHS:
        b = D.by_id[bid]
        _way(m, b, 1.1, "gravel", PATH_DZ, "#c9c4ba", 8 if lod else 4)
    # worn footpath from the road into the riparian wood
    sf = surfaces(cell)
    wood = sf.get("wood")
    if wood is not None:
        edge = wood.exterior
        best = None
        for rr in R.drivable():
            if rr["tunnel"] or rr["bridge"]:
                continue
            L = R.line(rr)
            if L.intersects(cell_box(cell).buffer(60)):
                d = L.distance(wood)
                if best is None or d < best[0]:
                    best = (d, rr, L)
        if best and best[0] < 60:
            d, rr, L = best
            pw = edge.interpolate(edge.project(wood.representative_point()))
            # road point nearest the wood edge
            s2 = L.project(pw)
            pr = L.interpolate(s2)
            v = np.array([pw.x - pr.x, pw.y - pr.y]); nv = float(np.hypot(*v)) or 1
            v /= nv
            start = (pw.x - v[0] * (rr["width"] / 2 + 1.5), pw.y - v[1] * (rr["width"] / 2 + 1.5))
            g = LineString([start, (pw.x, pw.y)]).buffer(.8, cap_style=2)
            g = g.difference(shapely.buffer(L, rr["width"] / 2)).intersection(cell_box(cell))
            m.drape("soil", g, PATH_DZ, 8 if lod else 4, "#d8d2c6")


def _lane_union(cell):
    """the same lane buffers the check uses"""
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    gs = [R.line(rr).buffer(rr["width"] / 2 - .1, cap_style=2)
          for rr in R.drivable()
          if not rr["tunnel"] and not rr["bridge"] and R.line(rr).intersects(near)]
    return shapely.union_all(gs) if gs else shapely.Point(1e9, 1e9)


def place(cell):
    r = rng(cell, "place")
    lanes = _lane_union(cell)
    # bus stops on the bridge road: bench + bin, pushed out of the lane
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        a = math.radians(p.get("road_dir", 0) or 0)
        for side in (1, -1):
            qx = x + math.cos(a + math.pi / 2 * side) * 2.6
            qy = y + math.sin(a + math.pi / 2 * side) * 2.6
            out = R.push_out(qx, qy, .8)
            if out is None:
                continue
            x, y = out
            yield "furniture/bench", x, y, ground(x, y) + _surf(cell, x, y) - .06, a + math.pi / 2, 1
            # bin along the road from the bench, walked away from the lane if needed
            for t in (1.8, 2.6, 3.4, 4.2):
                bx2, by2 = x + math.cos(a) * t, y + math.sin(a) * t
                if not lanes.contains(shapely.Point(bx2, by2)):
                    yield "furniture/bin_steel", bx2, by2, ground(bx2, by2), a, 1
                    break
            break
    # forest clearing: bench + picnic table at the wood edge near the path end
    wood = surfaces(cell).get("wood")
    if wood is not None:
        x, y = wood.representative_point().coords[0]
        # nudge to the wood edge closest to the road
        best = None
        for rr in R.drivable():
            if rr["tunnel"] or rr["bridge"]:
                continue
            L = R.line(rr)
            d = L.distance(wood)
            if d < 60 and (best is None or d < best[0]):
                best = (d, L)
        if best:
            L = best[1]
            pe = wood.exterior.interpolate(wood.exterior.project(Point(L.interpolate(L.project(Point(x, y))))))
            out = R.push_out(pe.x, pe.y, .5)
            if out:
                x, y = out
                yield "furniture/bench", x, y, ground(x, y), 20, 1
                yield "furniture/picnic_table", x + 3.5, y - 2.5, ground(x, y), 20, 1
                yield "furniture/bin_steel", x - 3.0, y - 2.0, ground(x, y), 0, 1