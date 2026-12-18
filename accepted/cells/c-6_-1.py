"""Cells c-6_-1: village houses with yards between Rayska gradina / Planinets and the
Tsar Boris III boulevard, a garage row, a greenhouse, and the "ul. Planinets" tram stops
on the boulevard. Details: worn gravel paths from doors to the pavement, garage aprons,
clothes lines and vegetable plots in the yards, benches under the boulevard trees and
beside the tram stops.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, cell_box
from ks import roads as R
from ks.data import surfaces as _sf

PATH_DZ = .09          # worn path sits just above the grass/yard surface (dz .06)
PATH_W = .45           # half width of a worn path


def _hard(cell):
    """Everything a worn path or a post may not cross: roads, pavements, buildings, water."""
    s = _sf(cell)
    parts = [s[k] for k in ("carriageway", "pavement", "path_paved", "tram_bed", "steps",
                            "cycleway", "water", "building", "parking") if k in s]
    return shapely.union_all(parts) if parts else shapely.Point(1e7, 1e7)


def _paved(cell):
    s = _sf(cell)
    parts = [s[k] for k in ("pavement", "path_paved", "steps") if k in s]
    return shapely.union_all(parts) if parts else shapely.Point(1e7, 1e7)


def _roads(cell, reach=50.0):
    bx = cell_box(cell).buffer(reach)
    out = []
    for r in D.roads:
        if r.get("kind") in ("rail_tram", "rail_subway"): continue
        L = LineString([p[:2] for p in r["pts"]])
        if L.intersects(bx):
            out.append((L, r.get("width") or 5.0))
    return out


def _cell_polys(cell):
    return [b.poly() for b in D.buildings if b.cell == cell]


def _near_bs(cell, reach=20.0):
    """Union of every building footprint near the cell, neighbour cells included."""
    x0, y0, x1, y1 = cell_box(cell).buffer(reach).bounds
    out = []
    for b in D.buildings:
        xs = [p[0] for p in b.ring]; ys = [p[1] for p in b.ring]
        if max(xs) < x0 or min(xs) > x1 or max(ys) < y0 or min(ys) > y1: continue
        out.append(b.poly())
    return shapely.union_all(out) if out else shapely.Point(1e7, 1e7)


def _edge_frame(bb):
    e = bb.main_edge()
    if not e: return None
    ring = bb.ring
    a, c = np.array(ring[e["i"]]), np.array(ring[(e["i"] + 1) % len(ring)])
    d = c - a; L = float(np.hypot(*d)) or 1.0
    u = d / L
    n = np.array([d[1], -d[0]]) / L
    return (a + c) / 2, u, n


def _door_point(bb):
    if bb.entrances:
        p = bb.entrances[0]
        e = bb.edges[p["edge"]]
        ring = bb.ring
        a, c = np.array(ring[e["i"]]), np.array(ring[(e["i"] + 1) % len(ring)])
        d = c - a; L = float(np.hypot(*d)) or 1.0
        t = min(max(p["at"] / L, 0), 1)
        pt = a + d * t
        n = np.array([d[1], -d[0]]) / L
        return Point(*(pt + n * .9))
    f = _edge_frame(bb)
    if not f: return None
    mid, u, n = f
    return Point(*(mid + n * .9))


def _free(x, y, hard, polys, cell, gap=.5):
    if not cell_box(cell).buffer(-2).contains(Point(x, y)): return False
    p = Point(x, y)
    if hard.buffer(gap).contains(p): return False
    if R.in_lane(x, y, .5): return False
    for g in polys:
        if g.buffer(.8).contains(p): return False
    return True


def _paths(cell, m):
    """Worn gravel paths from doors to the nearest street, clipped off the paved surfaces."""
    hard = _hard(cell)
    roads = _roads(cell)
    bx = cell_box(cell).buffer(1.0)
    for b in D.in_cell("buildings", cell):
        bb = D.by_id[b["id"]]
        if bb.kind in ("garage", "garages"): continue
        p = _door_point(bb)
        if p is None: continue
        best = None
        for L, w in roads:
            d = L.distance(p)
            if d > 40: continue
            if best is None or d < best[0]: best = (d, L, w)
        if not best: continue
        d, L, w = best
        c = L.interpolate(L.project(p))
        vx, vy = p.x - c.x, p.y - c.y
        ln = math.hypot(vx, vy) or 1
        edge_pt = Point(c.x + vx / ln * (w / 2 + .4), c.y + vy / ln * (w / 2 + .4))
        g = LineString([(p.x, p.y), (edge_pt.x, edge_pt.y)]).buffer(PATH_W, cap_style=2, resolution=1)
        g = g.difference(hard.buffer(.15)).intersection(bx)
        if g.is_empty: continue
        for q in (g.geoms if hasattr(g, "geoms") else [g]):
            if q.geom_type == "Polygon" and q.area >= 1.2:
                m.drape("gravel", q, PATH_DZ, 2)


def _garage_aprons(cell, m):
    hard = _hard(cell)
    bx = cell_box(cell).buffer(1.0)
    for b in D.in_cell("buildings", cell):
        bb = D.by_id[b["id"]]
        if bb.kind not in ("garage", "garages"): continue
        f = _edge_frame(bb)
        if not f: continue
        mid, u, n = f
        e = bb.main_edge()
        ring = bb.ring
        a, c = np.array(ring[e["i"]]), np.array(ring[(e["i"] + 1) % len(ring)])
        L = float(np.hypot(*(c - a)))
        p0 = Point(*(mid + n * .3)); p1 = Point(*(mid + n * 5.0))
        g = LineString([(p0.x, p0.y), (p1.x, p1.y)]).buffer(L / 2 * .9, cap_style=2, resolution=1)
        g = g.difference(hard.buffer(.1)).intersection(bx)
        if g.is_empty: continue
        for q in (g.geoms if hasattr(g, "geoms") else [g]):
            if q.geom_type == "Polygon" and q.area > 2:
                m.drape("gravel", q, .07, 2)


def _clothes_lines(cell, m):
    hard = _hard(cell)
    polys = _cell_polys(cell)
    houses = [D.by_id[b["id"]] for b in D.in_cell("buildings", cell)
              if D.by_id[b["id"]].kind == "house"]
    r = rng(cell, "lines")
    r.shuffle(houses)
    done = 0
    for bb in houses:
        if done >= 3: break
        f = _edge_frame(bb)
        if not f: continue
        mid, u, n = f
        cx, cy = bb.centre
        for ang in (0, .5, -.5, 1.1, -1.1):
            ca, sa = math.cos(ang), math.sin(ang)
            ax = cx - n[0] * 8 - (ca * u[0] - sa * u[1]) * 2.0
            ay = cy - n[1] * 8 - (ca * u[1] + sa * u[0]) * 2.0
            bx2 = cx - n[0] * 8 + (ca * u[0] - sa * u[1]) * 2.0
            by2 = cy - n[1] * 8 + (ca * u[1] + sa * u[0]) * 2.0
            if not (_free(ax, ay, hard, polys, cell) and _free(bx2, by2, hard, polys, cell)): continue
            z = ground(ax, ay)
            m.tube("wood", [(ax, ay, z), (ax, ay, z + 1.7)], r=.045, sides=5)
            m.tube("wood", [(bx2, by2, z), (bx2, by2, z + 1.7)], r=.045, sides=5)
            m.tube("metal_dark", [(ax, ay, z + 1.62), ((ax + bx2) / 2, (ay + by2) / 2, z + 1.62 - .18),
                                  (bx2, by2, z + 1.62)], r=.012, sides=3)
            done += 1
            break


def _veg_gardens(cell, m):
    hard = _hard(cell)
    near = _near_bs(cell)
    keep = cell_box(cell).buffer(-1.0)
    r = rng(cell, "veg")
    houses = [D.by_id[b["id"]] for b in D.in_cell("buildings", cell) if D.by_id[b["id"]].kind == "house"]
    r.shuffle(houses)
    done = 0
    for bb in houses:
        if done >= 2: break
        f = _edge_frame(bb)
        if not f: continue
        mid, u, n = f
        cx, cy = bb.centre
        for dist in (11, 14, 9):
            gx, gy = cx - n[0] * dist, cy - n[1] * dist
            g = sbox(gx - 3, gy - 4.5, gx + 3, gy + 4.5)
            if near.buffer(1.2).intersects(g): continue
            if hard.buffer(.3).intersects(g): continue
            if R.in_lane(gx, gy, 1.0): continue
            g = g.intersection(keep)
            if g.is_empty: continue
            x0, y0, x1, y1 = g.bounds
            if x1 - x0 < 3.5 or y1 - y0 < 3.5: continue
            corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            m.drape("soil", sbox(x0, y0, x1, y1), .12, 2)
            for (px, py) in corners:
                m.tube("wood", [(px, py, ground(px, py)), (px, py, ground(px, py) + 1.0)], r=.05, sides=5)
            for h in (.45, .9):
                m.tube("metal_dark", [(px, py, ground(px, py) + h) for (px, py) in corners + corners[:1]], r=.012, sides=3)
            done += 1
            break


def build(cell, m, lod):
    if lod > 1: return
    _paths(cell, m)
    if lod: return
    _garage_aprons(cell, m)
    _clothes_lines(cell, m)
    _veg_gardens(cell, m)


def place(cell):
    """Benches under the boulevard trees and beside the tram stops; a bin by the waste points."""
    hard = _hard(cell)
    polys = _cell_polys(cell)
    roads = _roads(cell)
    paved = _paved(cell)
    s = _sf(cell)
    bed = s.get("tram_bed")
    r = rng(cell, "place")

    def ok_stop(x, y):
        p = Point(x, y)
        if R.in_lane(x, y, .4): return False
        if bed is not None and bed.buffer(.2).contains(p): return False
        if any(g.buffer(.6).contains(p) for g in polys): return False
        return True

    # benches under the big street trees
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell and p.get("crown", 0) >= 14]
    n = 0
    for p in trees:
        if n >= 5: break
        x, y = p["x"], p["y"]
        best = None
        for L, w in roads:
            d = L.distance(Point(x, y))
            if d > 30: continue
            if best is None or d < best[0]: best = (d, L, w)
        if not best: continue
        d, L, w = best
        c = L.interpolate(L.project(Point(x, y)))
        vx, vy = c.x - x, c.y - y
        ln = math.hypot(vx, vy) or 1
        bx, by = x + vx / ln * 2.3, y + vy / ln * 2.3
        if not _free(bx, by, hard, polys, cell): continue
        z = ground(bx, by) + (.13 if paved.contains(Point(bx, by)) else 0)
        yield ("furniture/bench_iron" if r.random() < .5 else "furniture/bench", bx, by, z,
               math.degrees(math.atan2(vy, vx)), 1.0)
        n += 1

    # a bench and a bin beside each tram stop, on the pavement side, facing the tracks
    for p in D.points.get("tram_stop", []):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]
        best = None
        for L, w in roads:
            d = L.distance(Point(x, y))
            if best is None or d < best[0]: best = (d, L, w)
        if not best: continue
        d, L, w = best
        c = L.interpolate(L.project(Point(x, y)))
        vx, vy = x - c.x, y - c.y
        ln = math.hypot(vx, vy) or 1
        vx, vy = vx / ln, vy / ln
        for side in (3.2, -3.2):
            bx, by = x + vx * 2.2 + (-vy) * side, y + vy * 2.2 + vx * side
            if not ok_stop(bx, by): continue
            if not paved.contains(Point(bx, by)): continue
            z = ground(bx, by) + .13
            rot = math.degrees(math.atan2(c.y - by, c.x - bx))
            yield ("furniture/bench_iron", bx, by, z, rot, 1.0)
            qx, qy = bx - vx * 1.2 + (-vy) * 1.6, by - vy * 1.2 + vx * 1.6
            if ok_stop(qx, qy) and paved.contains(Point(qx, qy)):
                yield ("furniture/bin_steel", qx, qy, ground(qx, qy) + .13, rot, 1.0)
            break

    for p in D.points.get("waste_disposal", []):
        if p.get("cell") != cell: continue
        q = R.push_out(p["x"] + 1.6, p["y"] + .8, .8)
        if not q: continue
        if _free(q[0], q[1], hard, polys, cell):
            yield ("furniture/bin_steel", q[0], q[1], ground(*q), r.choice([0, 90, 180, 270]), 1.0)