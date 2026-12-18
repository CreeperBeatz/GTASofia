"""Village plots of c31_-24 (Simeonovo north, "Sveta Magdalena" estate, streets off Elena Nikolai).

The shared ground/barriers module already fences every yard along the pavement
(from the mapped yard surfaces) and leaves a gate gap where a mapped path
crosses. This file adds what no module does: a gravel or concrete drive from
the road shoulder through that gate to the house, a worn dirt path from the
gate to the door, a clothes line in the yard and small shrub beds. Heights all
come from ground(x, y); nothing stands in a carriageway or inside a building;
lod 1 keeps only the drives and paths.
"""

import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, kit, surfaces
from ks import roads as R

# ---- named sizes (metres)
DRIVE_W = (2.6, 3.2)        # drive width range
DRIVE_Z = {"paved": .14, "gravel": .10}
PATH_Z = .08                # worn dirt path just above the grass sheet
CLOTH_H = 1.85
CLEAR = 3.6                 # vertical stuff stays this far from a road centre line
SHRUB_H = .55

GRAVEL, PAVED, PATH = "gravel", "paving_slab", "soil"


def _roadlines(cell):
    """Drivable centre lines near the cell, including neighbours within 30 m (the checker's lane)."""
    bx = D.cells[cell]["bounds"]
    near = shapely.box(bx[0] - 30, bx[1] - 30, bx[2] + 30, bx[3] + 30)
    out = []
    for r in D.roads:
        if r["kind"] in R.DRIVE and len(r.get("pts", [])) > 1:
            L = LineString([p[:2] for p in r["pts"]])
            if L.intersects(near): out.append(L)
    return out


def _strip(m, pts, width, dz, mat):
    """Draped flat strip along a 2D polyline, dz above the ground."""
    m.ribbon(mat, np.asarray(pts, float)[:, :2], width,
             lambda xs, ys: ground(xs, ys) + dz)


def _polys(g):
    if g is None: return []
    if g.geom_type == "Polygon": return [g]
    return [q for q in getattr(g, "geoms", []) if q.geom_type == "Polygon"]


def _seg_dist(p, a, b):
    """Distance from point p to the segment a..b (2D numpy)."""
    ab = b - a
    t = max(0.0, min(1.0, float((p - a) @ ab) / max(float(ab @ ab), 1e-9)))
    return float(np.hypot(*(p - (a + ab * t))))


def _gates(cell):
    """{house id: [gate points]} - the gaps the shared ground/barriers module leaves
    in its yard fence where a mapped path crosses it. Same rule as that module:
    yard polygons (>= 60 m2, within 14 m of the house), boundary pieces within
    0.9 m of the pavement, gate where the path surfaces (buffered 1 m) cross."""
    sf = surfaces(cell)
    pav, yards = sf.get("pavement"), sf.get("yard")
    if pav is None or yards is None: return {}
    P = [sf[k] for k in ("path_paved", "path_unpaved") if sf.get(k) is not None and not sf[k].is_empty]
    if not P: return {}
    pathg = shapely.union_all(P).buffer(1.0)
    pb = pav.buffer(0.9)
    Y = [q for q in _polys(yards) if q.area >= 60]
    out = {}
    for b in D.buildings:
        if b.cell != cell or b.kind != "house": continue
        hp = Polygon(b.ring)
        pts = []
        for y in Y:
            if y.distance(hp) > 14: continue
            bd = y.boundary
            for bl in (bd.geoms if bd.geom_type == "MultiLineString" else [bd]):
                if bl.geom_type != "LineString": continue
                cs = list(bl.coords)
                for p, q in zip(cs[:-1], cs[1:]):
                    ls = LineString([p, q])
                    if ls.intersection(pb).length <= 1.0: continue
                    hit = ls.intersection(pathg)
                    for g in (hit.geoms if hit.geom_type.startswith("Multi") else [hit]):
                        if g.is_empty: continue
                        c = g.centroid
                        pts.append(np.array([c.x, c.y]))
        if pts: out[b.id] = pts
    return out


def build(cell, m, lod):
    bx = D.cells[cell]["bounds"]
    lanes = _roadlines(cell)
    polys = [Polygon(b.ring) for b in D.buildings if b.cell == cell]

    gates = _gates(cell)

    def ok(x, y, need=CLEAR):
        """Free spot: outside every carriageway, outside every building, inside the cell."""
        if not (bx[0] - 1.5 < x < bx[2] + 1.5 and bx[1] - 1.5 < y < bx[3] + 1.5): return False
        if any(q.contains(Point(x, y)) for q in polys): return False
        return all(L.distance(Point(x, y)) >= need for L in lanes)

    for b in D.buildings:
        if b.cell != cell: continue
        r = rng(b.id, "yard")
        if b.kind == "garages":                                   # hard apron in front of garages
            ed = [e for e in b.edges if e.get("road")]
            if ed:
                e = min(ed, key=lambda e: e["road_dist"])
                i = e["i"]; p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
                mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                n = np.array(e["normal"]); f = max(1.5, e["road_dist"] - 2.5)
                a = (mid[0] + n[0] * f, mid[1] + n[1] * f)
                if bx[0] - 1.5 < a[0] < bx[2] + 1.5 and bx[1] - 1.5 < a[1] < bx[3] + 1.5:
                    _strip(m, [a, mid], 4.0, .12, PAVED)
            continue
        if b.kind in ("shed", "industrial"):
            continue
        ed = [e for e in b.edges if e.get("road") and 4.0 <= e["road_dist"] <= 30 and e["len"] >= 5]
        if not ed: continue
        e = min(ed, key=lambda e: e["road_dist"])
        i = e["i"]; L = e["len"]
        p = np.array(b.ring[i], float); q = np.array(b.ring[(i + 1) % len(b.ring)], float)
        d = (q - p) / L; n = np.array(e["normal"], float)
        mid = (p + q) / 2
        rd = e["road_dist"]
        # ---- drive from the shoulder to the house, through the shared fence gate where there is one
        a = mid + n * (rd - 2.2)
        dest = mid + n * .2
        best = None
        for gp in gates.get(b.id, []):
            t = float((gp - mid) @ n); lat = abs(float((gp - mid) @ d))
            if not .3 < t < rd - .8 or lat > 4.5: continue
            if best is None or lat < best[0]: best = (lat, gp)
        if best: dest = best[1]
        if all(bx[0] - 1.5 < c[0] < bx[2] + 1.5 and bx[1] - 1.5 < c[1] < bx[3] + 1.5 for c in (a, dest)):
            kind = PAVED if r.random() < .4 else GRAVEL
            _strip(m, [a, dest], DRIVE_W[0] + r.random() * (DRIVE_W[1] - DRIVE_W[0]),
                   DRIVE_Z["paved" if kind == PAVED else "gravel"], kind)
            _strip(m, [dest, mid + n * .6], 1.1, PATH_Z, PATH)    # worn path gate -> door
        # ---- clothes line and shrub bed in the yard, kept off the drive
        if lod == 0 and b.area > 60:
            side = np.array([-d[1], d[0]])
            for _ in range(2):
                u = L * (.25 + .5 * r.random())
                fc = max(1.0, rd - 4.6)
                c = p + d * u + n * fc
                a2 = c - side * 1.6; b2 = c + side * 1.6
                if _seg_dist(c, a, dest) < 2.3: continue
                if ok(c[0], c[1], CLEAR) and ok(a2[0], a2[1], CLEAR) and ok(b2[0], b2[1], CLEAR):
                    zc = ground(c[0], c[1])
                    m.box("wood", (a2[0], a2[1], zc + CLOTH_H / 2), (.07, .07, CLOTH_H), 0, "#8a7a5c")
                    m.box("wood", (b2[0], b2[1], zc + CLOTH_H / 2), (.07, .07, CLOTH_H), 0, "#8a7a5c")
                    m.tube("rail", [(a2[0], a2[1], zc + CLOTH_H), (b2[0], b2[1], zc + CLOTH_H - .08)], .008, 4)
            if r.random() < .6:
                u = L * (.7 + .25 * r.random())
                c = p + d * u + n * max(1.0, rd - 4.2)
                e1, e2 = c - d * .8, c + d * .8
                if _seg_dist(c, a, dest) > 1.8 and ok(c[0], c[1], CLEAR) and ok(e1[0], e1[1], CLEAR) and ok(e2[0], e2[1], CLEAR):
                    kit.hedge(m, [e1, e2], [ground(*e1) + .02, ground(*e2) + .02], SHRUB_H, 0, rng(b.id, "shrub"))


def place(cell):
    """Benches under roadside trees, waste containers by the garages, a picnic table."""
    bx = D.cells[cell]["bounds"]
    lanes = _roadlines(cell)
    polys = [Polygon(b.ring) for b in D.buildings if b.cell == cell]
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    r = rng(cell, "place")
    out = []

    def free(x, y, need, bmargin=1.0):
        if not (bx[0] < x < bx[2] and bx[1] < y < bx[3]): return False
        if any(L.distance(Point(x, y)) < need for L in lanes): return False
        return not any(q.buffer(-bmargin).contains(Point(x, y)) for q in polys)

    nb = 0
    for t in trees:
        if nb >= 6 or not lanes: break
        p = Point(t["x"], t["y"])
        best = min(lanes, key=lambda L: L.distance(p))
        if not (5.0 < best.distance(p) < 15.0): continue
        rp = best.interpolate(best.project(p))
        v = np.array([rp.x - p.x, rp.y - p.y]); v /= np.linalg.norm(v)
        x, y = p.x + v[0] * 2.3, p.y + v[1] * 2.3
        if not free(x, y, CLEAR): continue
        nb += 1
        out.append(("furniture/bench", x, y, ground(x, y) + .02,
                    math.degrees(math.atan2(-v[1], -v[0])), 1.0))
    for b in D.buildings:
        if b.cell == cell and b.kind == "garages" and len(out) < 12 and lanes:
            c = np.array(b.centre)
            best = min(lanes, key=lambda L: L.distance(Point(c[0], c[1])))
            rp = best.interpolate(best.project(Point(c[0], c[1])))
            v = np.array([rp.x - c[0], rp.y - c[1]]); v /= np.linalg.norm(v)
            x, y = c[0] + v[0] * 3.2, c[1] + v[1] * 3.2
            if not free(x, y, 3.2): continue
            out.append(("furniture/container", x, y, ground(x, y) + .02,
                        math.degrees(math.atan2(v[1], v[0])), 1.0))
    if r.random() < .8 and trees:                                 # one picnic table in a shaded spot
        for _ in range(30):
            x = bx[0] + r.random() * (bx[2] - bx[0]); y = bx[1] + r.random() * (bx[3] - bx[1])
            t = min(trees, key=lambda t: (t["x"] - x) ** 2 + (t["y"] - y) ** 2)
            if math.dist((x, y), (t["x"], t["y"])) < 6 and free(x, y, 5.0, 2.0):
                out.append(("furniture/picnic_table", x, y, ground(x, y) + .02, r.random() * 360, 1.0))
                break
    return out