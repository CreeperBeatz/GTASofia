"""c24_11 - streets and courtyards south of бул. Евлоги и Христо Георгиеви: Милин камък,
Орфей, Калиакра, Кокиче, Синчец and the пл. Папа Йоан Павел II offices.

Mix of the quarter: pre-war 2-3 storey apartments and villas on quiet streets, 1950s-70s
blocks along Милин камък, the national economic gymnasium with its yard and pitch, a small park
lake at the west edge.

What this file adds on top of the arch modules and the OSM-driven props:
  * worn clinker entrance aprons in front of every recorded door
  * courtyard paving hugging the building fronts inside the yard areas
  * short worn paths from the big yards to the nearest pavement
  * a gravel margin round the school pitch and a stone edge round the park water
  * benches by the water (place)

Everything is clipped to the cell box and kept out of the traffic lanes.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import unary_union
from shapely.ops import nearest_points as _np
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

C = "c24_11"
BX = None

CLINKER = "#8e6353"
CLINKER2 = "#845b4e"
GRAVEL = "#a8a094"
STONE = "#b3ad9f"


def _box():
    global BX
    if BX is None: BX = cell_box(C)
    return BX


def _lane():
    near = _box().buffer(30)
    G = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in R.drivable()
         if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    return unary_union(G) if G else Point(1e7, 1e7)


def _buildings():
    return unary_union([b.poly() for b in D.in_cell("buildings", C)])


def _entrance_points():
    out = []
    for b in D.in_cell("buildings", C):
        ring = b.ring
        if not ring: continue
        for e in b.get("entrances") or []:
            i = e.get("edge")
            try: at = float(e.get("at") or 0)
            except (TypeError, ValueError): continue
            if i is None or i < 0 or i >= len(ring): continue
            p0, p1 = ring[i], ring[(i + 1) % len(ring)]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dy)
            if L < .5: continue
            dx, dy = dx / L, dy / L
            x, y = p0[0] + dx * at, p0[1] + dy * at
            nx, ny = -dy, dx
            if b.poly().contains(Point(x + nx * .6, y + ny * .6)): nx, ny = -nx, -ny
            out.append((x, y, nx, ny))
    return out


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type == "MultiPolygon" else [g]


def _path_connectors(sf, lane):
    paved = unary_union(_polys(sf.get("path_paved")) + _polys(sf.get("pavement")))
    ground_ok = unary_union(_polys(sf.get("yard")) + _polys(sf.get("grass")))
    out = []
    for y in sorted(_polys(sf.get("yard")), key=lambda g: -g.area):
        if y.area < 260 or y.distance(paved) > 30: continue
        a, b = _np(y, paved)
        mid = ((a.x + b.x) / 2, (a.y + b.y) / 2)
        seg = LineString([(a.x, a.y), (mid[0], mid[1]), (b.x, b.y)])
        g = seg.buffer(.9, cap_style=2).intersection(ground_ok).difference(lane.buffer(.5))
        for q in (g.geoms if hasattr(g, "geoms") else [g]):
            if q.area > 6: out.append(q)
    return out


def build(cell, m, lod):
    if cell != C: return
    bx = _box()
    sf = surfaces(C)
    lane = _lane()
    bs = _buildings()
    step = 2.0 if lod == 0 else 8.0

    # ---- worn clinker entrance aprons
    r = rng(C, "aprons")
    for x, y, nx, ny in _entrance_points():
        g = Point(x + nx * 1.6, y + ny * 1.6).buffer(1.7, resolution=8)
        g = g.intersection(bx).difference(lane).difference(bs.buffer(-.2))
        for q in (g.geoms if hasattr(g, "geoms") else [g]):
            if q.area > .8:
                m.drape("clinker", q, .15, step, color=CLINKER if r.random() < .6 else CLINKER2)

    # ---- courtyard paving hugging the building fronts
    yards = sf.get("yard")
    if yards is not None and not yards.is_empty:
        court = yards.intersection(bs.buffer(2.5)).intersection(bx).difference(lane.buffer(1.0))
        r2 = rng(C, "court")
        for q in (court.geoms if hasattr(court, "geoms") else [court]):
            if q.area > 12:
                m.drape("clinker", q, .085, step, color=CLINKER if r2.random() < .5 else CLINKER2)

    # ---- short worn paths yard -> pavement
    for q in _path_connectors(sf, lane):
        m.drape("gravel", q.intersection(bx), .085, step, color=GRAVEL)

    if lod == 0:
        # ---- gravel margin round the school pitch
        pitch = sf.get("pitch")
        if pitch is not None and not pitch.is_empty:
            ring = pitch.buffer(1.3, join_style=2).difference(pitch).intersection(bx)
            for q in (ring.geoms if hasattr(ring, "geoms") else [ring]):
                if q.area > 1.5:
                    m.drape("gravel", q, .085, step, color=GRAVEL)
        # ---- stone edge round the park water
        water = sf.get("water")
        if water is not None and not water.is_empty:
            edge = water.buffer(.65, join_style=2).difference(water)
            edge = edge.intersection(unary_union(_polys(sf.get("grass")) + _polys(sf.get("yard")))).intersection(bx)
            for q in (edge.geoms if hasattr(edge, "geoms") else [edge]):
                if q.area > 1.5:
                    m.drape("paving_slab", q, .10, step, color=STONE)


def place(cell):
    if cell != C: return
    sf = surfaces(C)
    lane = _lane()
    bs = _buildings()
    grass = unary_union(_polys(sf.get("grass")))

    def surface_z(x, y):
        p = Point(x, y)
        for k in ("pavement", "path_paved"):
            g = sf.get(k)
            if g is not None and g.contains(p): return ground(x, y) + .13
        return ground(x, y) + .06

    # ---- benches facing the park water
    water = sf.get("water")
    if water is not None and not water.is_empty:
        big = max((water.geoms if water.geom_type == "MultiPolygon" else [water]), key=lambda g: g.area)
        ext = LineString(big.exterior.coords)
        c = big.centroid
        n = max(2, int(ext.length // 55))
        for i in range(n):
            s = ext.length * (i + .5) / n
            p = ext.interpolate(s)
            q = ext.interpolate(min(ext.length, s + .5))
            tx, ty = q.x - p.x, q.y - p.y
            tl = math.hypot(tx, ty) or 1
            nx, ny = -ty / tl, tx / tl
            for sx in (1, -1):
                if not grass.contains(Point(p.x + nx * sx * 3.0, p.y + ny * sx * 3.0)): continue
                x, y = p.x + nx * sx * 2.6, p.y + ny * sx * 2.6
                if lane.contains(Point(x, y)) or bs.contains(Point(x, y)): continue
                yield "furniture/bench_iron", x, y, surface_z(x, y), math.degrees(math.atan2(c.y - y, c.x - x)) - 90, 1.0
                break