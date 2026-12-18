"""c47_-25 — the parking court below the Камбаните park: meadow, the pavilion house, the shed.

The areas module lays the car park itself; this file adds what makes it used rather than
painted: bollards along the road edge, bins at the corners, a bench and a shelter by the footpath,
a worn dirt link between car park and path, and the gravel apron around the old shed.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R


def _lines(cell):
    L = []
    for r in D.in_cell("roads", cell):
        if r.get("kind") in ("residential", "service", "path") and not r.get("bridge"):
            L.append((LineString([p[:2] for p in r["pts"]]), r["width"]))
    return L


def _near(lines, x, y):
    best = None
    for L, w in lines:
        d = L.distance(Point(x, y))
        if best is None or d < best[0]:
            t = L.project(Point(x, y))
            a, b = L.interpolate(max(0, t - .5)), L.interpolate(min(L.length, t + .5))
            p = L.interpolate(t); best = (d, (p.x, p.y), math.degrees(math.atan2(b.y - a.y, b.x - a.x)), w)
    return best


def _park(cell):
    for a in D.in_cell("areas", cell):
        if a.get("ring") and 1500 < a["area"] < 6000:
            return Polygon(a["ring"])
    return None


def build(cell, m, lod):
    if lod: return
    bx = cell_box(cell)
    lines = _lines(cell)
    pk = _park(cell)
    # worn dirt link: car park edge to the footpath head
    path = [t for t in lines if t[1] < 3]
    if pk and path:
        d0, pt0, ang0, w0 = _near(path, pk.centroid.x, pk.centroid.y)
        if d0 < 40:
            a = Point(pk.bounds[0] + (pk.bounds[2] - pk.bounds[0]) * .25, pk.bounds[1] + (pk.bounds[3] - pk.bounds[1]) * .25)
            q = LineString([a, pt0])
            g = q.buffer(0.7, cap_style=2).intersection(bx)
            if g.area > 3: m.drape("gravel", g, .04, step=2.5, color="#dcd8d0")
    # gravel apron around the shed at the south end
    sh = D.by_id.get("m2767613431")
    if sh:
        g = sh.poly().buffer(2.5).intersection(bx)
        if g.area > 4: m.drape("gravel", g, .05, step=3, color="#d0cec8")
    # worn resurfaced strips inside the car park so the sheet is not one pale slab
    if pk:
        lanes = unary_union([R.line(rr).buffer(rr["width"] / 2 + .2) for rr in D.in_cell("roads", cell)
                             if rr.get("kind") in ("residential", "service") and not rr.get("bridge")]
                            or [shapely.geometry.Point(1e7, 1e7)])
        r = rng(cell, "parkpatch")
        x0, y0, x1, y1 = pk.bounds
        n = 0
        for i in range(40):
            if n >= 7: break
            cx = r.uniform(x0 + 2, x1 - 2); cy = r.uniform(y0 + 2, y1 - 2)
            p = Point(cx, cy)
            if not pk.contains(p): continue
            rad = r.uniform(2.5, 5.5)
            g = p.buffer(rad, resolution=1).intersection(pk).intersection(bx).difference(lanes)
            if g.area < 6: continue
            m.drape("asphalt_old", g, .02, step=3, color=r.choice(["#5e5f62", "#6a6b6e", "#56575a"]))
            n += 1


def place(cell):
    lines = _lines(cell)
    pk = _park(cell)
    if pk:
        cx, cy = pk.centroid.x, pk.centroid.y
        ring = list(pk.exterior.coords)
        seen, last = 0.0, None
        for i in range(len(ring) - 1):
            if seen >= 6: break
            p, q = Point(ring[i]), Point(ring[i + 1])
            d0, pt0, ang0, w0 = _near(lines, p.x, p.y)
            if d0 > 3.2 and d0 < 9:                    # car-park edge by the road, out of the lane
                ux, uy = cx - p.x, cy - p.y
                n = math.hypot(ux, uy) or 1
                x, y = p.x + ux / n * .5, p.y + uy / n * .5
                if last and math.dist((x, y), last) < 4.5: continue
                if R.in_lane(x, y): continue
                yield "furniture/bollard", round(x, 1), round(y, 1), round(ground(x, y), 2), 0, 1.0
                seen += 1
                last = (x, y)
        # bins at two far corners; container and shelter at the road end where people see them
        corners = [Point(ring[0]), Point(ring[len(ring) // 3])]
        for c in corners:
            x, y = c.x + (cx - c.x) * .06, c.y + (cy - c.y) * .06
            yield "furniture/bin_steel", round(x, 1), round(y, 1), round(ground(x, y), 2), 0, 1.0
        anchor, ad, aang = None, 99, 0
        for i in range(0, len(ring) - 1, 2):
            p = Point(ring[i])
            d0, pt0, ang0, w0 = _near(lines, p.x, p.y)
            if 3.2 < d0 < 9 and d0 < ad:
                anchor, ad, aang = p, d0, ang0
        if anchor:
            ux, uy = cx - anchor.x, cy - anchor.y
            n = math.hypot(ux, uy) or 1
            x, y = anchor.x + ux / n * 3.5, anchor.y + uy / n * 3.5
            if not R.in_lane(x, y):
                yield "furniture/shelter", round(x, 1), round(y, 1), round(ground(x, y), 2), round(aang, 1), 1.0
                yield "furniture/container_green", round(x + 4, 1), round(y + 2, 1), round(ground(x, y), 2), round(aang, 1), 1.0
                yield "furniture/bin_steel", round(x - 3, 1), round(y - 2, 1), round(ground(x, y), 2), round(aang, 1), 1.0
    # bench + bin by the footpath head, where the walk from the metro-side path arrives
    path = [t for t in lines if t[1] < 3]
    if path:
        d0, pt0, ang0, w0 = _near(path, 7631, -6556)
        x, y = pt0[0] + 1.6, pt0[1] + 1.0
        yield "furniture/bench_iron", round(x, 1), round(y, 1), round(ground(x, y), 2), round(ang0, 1), 1.0
        yield "furniture/bin_steel", round(x - 2.2, 1), round(y + .8, 1), round(ground(x, y), 2), round(ang0, 1), 1.0
    # a picnic table on the meadow edge, seen from the path
    yield "furniture/picnic_table", 7637, -6540, round(ground(7637, -6540), 2), 30, 1.0