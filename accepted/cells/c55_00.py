"""c55_00 — the old village by the water (западината на НПЗ Искър).

Houses, sheds and two small workshop halls around dirt tracks and one short
asphalt service road; a pond at the south-west corner with the mapped footpaths
and benches along it.

Hand-made here (nothing the shared modules already do):
  - worn dirt paths from the tracks / service road to the house doors that
    have none (the mapped path network stops short of most doors);
  - front garden fences (concrete posts + wire, two low plaster walls) with a
    gate gap where the new path crosses;
  - clothes lines with a few faded sheets in three yards.
Place: two benches and two picnic tables at the verified spots by the road
and the pond path.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points

from ks import D, ground, rng, surfaces, cell_box

# ---- sizes (m) ----------------------------------------------------------------
PATH_W = 1.3            # worn dirt path width
PATH_DZ = 0.085         # above grass/yard (0.06), below paved paths (0.13)
FENCE_T = 0.62          # fence line at this fraction from house to road centre
FENCE_H = 1.05          # post height
WALL_H = 0.55           # low plaster garden wall
GATE_W = 1.5            # gate gap in the middle of every fence
LINE_H = 2.05           # clothes-line pole height
SAG = 0.13              # clothes line sag in the middle
DRIVE = set("motorway trunk primary secondary tertiary unclassified residential living_street service motorway_link trunk_link secondary_link tertiary_link busway road".split())
VILLAGE_ROADS = ("service", "track", "footway", "path", "unclassified", "residential")
CLOTH = ["#d8d4c8", "#8a99a8", "#a86858", "#7d8a70", "#c9b8a0", "#b8b0a0"]


def _lanes(cell, margin=0.15):
    """Union of the drivable carriageways (+margin), as the checker sees them."""
    L = [LineString(r["pts"]).buffer(r["width"] / 2 - 0.1 + margin, cap_style=2)
         for r in D.roads if r.get("kind") in DRIVE and not r.get("bridge") and not r.get("tunnel") and len(r["pts"]) > 1]
    return shapely.union_all(L) if L else None


def _near_road(poly, roads):
    """(point_on_poly, point_on_road, distance) to the nearest mapped village road."""
    best = None
    for r in roads:
        if len(r["pts"]) < 2:
            continue
        L = LineString(r["pts"])
        a, b = nearest_points(poly, L)
        d = a.distance(b)
        if best is None or d < best[2]:
            best = (a, b, d, r)
    return best


def _worn_paths(cell, m, lod):
    """Dirt paths from the road to the doors that have no mapped path yet."""
    sf = surfaces(cell)
    g = lambda k: sf.get(k) if sf.get(k) is not None and not sf.get(k).is_empty else None
    paved = shapely.union_all([q for q in (g("path_paved"), g("path_unpaved"), g("pavement")) if q is not None])
    solid = shapely.union_all([q for q in (g("building"), g("water"), g("carriageway"), g("tram_bed"), g("parking")) if q is not None])
    roads = [r for r in D.roads if r.get("kind") in VILLAGE_ROADS]
    bx = cell_box(cell)
    r0 = rng(cell, "paths")
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("house", "yes", "apartments", "shed", "industrial"):
            continue
        poly = Polygon(b["ring"])
        hit = _near_road(poly, roads)
        if hit is None:
            continue
        a, bp, d, _r = hit
        if not 3.5 < d < 42:
            continue
        line = LineString([a.coords[0], bp.coords[0]])
        if line.length < 4:
            continue
        # already served by a mapped path?
        if line.buffer(1.1).intersection(paved).length / line.length > 0.45:
            continue
        w = PATH_W * r0.uniform(0.85, 1.15)
        p = line.buffer(w / 2, cap_style=2).intersection(bx).difference(solid).difference(paved)
        if p.is_empty or p.area < 3:
            continue
        m.drape("soil", p, PATH_DZ, 2)


def _lines(g):
    """The LineString parts of any geometry (for difference results)."""
    if g.is_empty:
        return
    if g.geom_type == "LineString":
        yield g
    elif g.geom_type in ("MultiLineString", "GeometryCollection", "MultiPolygon", "Polygon"):
        for q in getattr(g, "geoms", [g]):
            yield from _lines(q)


def _blds(cell):
    """Union of every building footprint near this cell (the checker's own set)."""
    near = cell_box(cell).buffer(30)
    return shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])


def _fences(cell, m, lod):
    """Front garden fences: concrete posts + wire, two low plaster walls.
    Lines are clipped so no post or wire ever crosses a building."""
    if lod:
        return
    lane = _lanes(cell)
    blds = _blds(cell)
    roads = [r for r in D.roads if r.get("kind") in ("service", "track", "unclassified", "residential")]
    made = 0
    for b in D.in_cell("buildings", cell):
        if made >= 6 or b["kind"] not in ("house", "yes", "apartments"):
            continue
        if rng(b["id"], "fence").random() > 0.75:
            continue
        poly = Polygon(b["ring"])
        hit = _near_road(poly, roads)
        if hit is None:
            continue
        a, bp, d, _r = hit
        if not 6.5 < d < 16:
            continue
        av = np.array(a.coords[0]); bv = np.array(bp.coords[0])
        v = bv - av; L = float(np.hypot(*v))
        if L < 1e-6:
            continue
        u = v / L                        # house -> road
        n = np.array([-u[1], u[0]])      # along the road
        fc = av + v * FENCE_T
        half = min(6.0, max(3.5, math.hypot(*((np.array(poly.bounds[2:]) - np.array(poly.bounds[:2])) / 2))) * 0.6)
        p0, p1 = fc - n * half, fc + n * half
        # gate gap in the middle, where the worn path crosses
        g0, g1 = fc - n * (GATE_W / 2), fc + n * (GATE_W / 2)
        segs = [(p0, g0), (g1, p1)]
        if lane is not None and any(lane.contains(Point(*q)) for q in segs[0] + segs[1]):
            continue
        wall = rng(b["id"], "fencewall").random() < 0.3
        parts = []
        for s0, s1 in segs:
            clear = LineString([tuple(s0), tuple(s1)]).difference(blds.buffer(0.15))
            for part in _lines(clear):
                if part.length < 1.2:
                    continue
                k = max(1, round(part.length / 2.2))
                posts = [part.interpolate(i / k, normalized=True) for i in range(k + 1)]
                if any((lane is not None and lane.contains(q)) or blds.buffer(0.15).contains(q) for q in posts):
                    continue
                parts.append((part, posts))
        if not parts:
            continue
        if wall:
            for part, _ in parts:
                prof = [(-0.11, 0.0), (0.11, 0.0), (0.11, WALL_H), (-0.11, WALL_H)]
                m.sweep("plaster", prof, list(part.coords), z=lambda xs, ys: ground(xs, ys) + 0.02,
                        color="#c9c2b2", caps=True)
            made += 1
            continue
        # concrete posts + three wires
        for part, posts in parts:
            tops = []
            for q in posts:
                x, y = q.x, q.y
                zq = float(ground(x, y))
                m.box("concrete", (x, y, zq + FENCE_H / 2), (0.07, 0.07, FENCE_H),
                      rot=math.degrees(math.atan2(n[1], n[0])), color="#b0aca0")
                tops.append((x, y, zq))
            for h in (0.4, 0.7, 0.98):
                m.tube("metal_dark", [(x, y, z + h) for x, y, z in tops], 0.012, 4)
        made += 1


def _clothes_lines(cell, m, lod):
    """Two poles, a sagging line and a few faded sheets, in three yards."""
    if lod:
        return
    lane = _lanes(cell, 0.3)
    blds = _blds(cell)
    made = 0
    for b in D.in_cell("buildings", cell):
        if made >= 3 or b["kind"] not in ("house", "yes"):
            continue
        if rng(b["id"], "laundry").random() > 0.4:
            continue
        poly = Polygon(b["ring"])
        c = np.array(poly.centroid.coords[0])
        r = rng(b["id"], "line")
        ang = r.uniform(0, math.pi)
        u = np.array([math.cos(ang), math.sin(ang)])
        half = r.uniform(2.6, 3.6)
        p0, p1 = c - u * half, c + u * half
        mid = (p0 + p1) / 2
        ok = all(blds.buffer(0.3).covers(Point(*q)) is False and (lane is None or not lane.contains(Point(*q)))
                 and cell_box(cell).contains(Point(*q)) for q in (p0, p1, mid))
        if not ok:
            continue
        z0, z1 = float(ground(*p0)), float(ground(*p1))
        for q, zq in ((p0, z0), (p1, z1)):
            m.tube("metal", [(q[0], q[1], zq), (q[0], q[1], zq + LINE_H)], 0.028, 6, color="#8f9294")
        ts = np.linspace(0, 1, 7)
        wire = [(float(p0[0] + (p1[0] - p0[0]) * t), float(p0[1] + (p1[1] - p0[1]) * t),
                 z0 + (z1 - z0) * t + LINE_H - SAG * math.sin(math.pi * t)) for t in ts]
        m.tube("metal_dark", wire, 0.007, 4)
        for t in r.sample([0.3, 0.45, 0.6, 0.75], k=r.randint(2, 4)):
            i = int(t * 6)
            x, y, z = wire[i]
            wd, hh = r.uniform(0.55, 0.95), r.uniform(0.6, 0.85)
            col = r.choice(CLOTH)
            side = np.array([-u[1], u[0]]) * 0.02
            m.quad("fabric", (x - side[0], y - side[1], z), (x + side[0] * 3 + u[0] * wd, y + side[1] * 3 + u[1] * wd, z),
                   (x + side[0] * 3 + u[0] * wd, y + side[1] * 3 + u[1] * wd, z - hh),
                   (x - side[0], y - side[1], z - hh), color=col)
        made += 1


def build(cell, m, lod):
    _worn_paths(cell, m, lod)
    _fences(cell, m, lod)
    _clothes_lines(cell, m, lod)


def place(cell):
    # verified spots: bench on the paved path by the service road, bench in a
    # front yard by the track, two picnic tables at the pond-path park.
    yield "furniture/bench", 9330.5, -1489.5, ground(9330.5, -1489.5) + 0.13, 250.0, 1.0
    yield "furniture/bench", 9377.0, -1489.0, ground(9377.0, -1489.0) + 0.06, 20.0, 1.0
    yield "furniture/picnic_table", 9301.0, -1440.0, ground(9301.0, -1440.0) + 0.06, 30.0, 1.0
    yield "furniture/picnic_table", 9294.0, -1466.0, ground(9294.0, -1466.0) + 0.13, 100.0, 1.0