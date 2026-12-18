"""c36_00: Хармония tower, бл.1 (1986) and the long бл.59-63 slab, metro cut.
The courtyard lawn between the blocks is bare grass with no way across it, so
worn dirt-and-gravel shortcuts are draped here (off every mapped surface) and
the staircases get benches and bins along the new paths."""
import math
import numpy as np
from shapely.geometry import Point, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box


def _edge_frame(R, edge):
    p = np.asarray(R[edge], float); q = np.asarray(R[(edge + 1) % len(R)], float)
    d = q - p; L = float(np.hypot(*d)) or 1e-9
    return p, d / L, L


def _occupied(sf):
    ks = ("carriageway", "pavement", "path_paved", "path_unpaved", "building", "parking", "steps", "water", "tram_bed")
    gs = [sf[k] for k in ks if k in sf and sf[k] is not None and not sf[k].is_empty]
    return unary_union(gs) if gs else Point(0, 0).buffer(0)


def _paths(cell):
    """Worn-shortcut polylines: from the бл.1 staircases across the lawn to Хармония."""
    box = cell_box(cell)
    b1 = D.by_id["w50011012"]; R = [np.asarray(p, float) for p in b1["ring"]]
    # the south face of бл.1 (outward normal most towards -y), where the lawn starts
    best, bi = -9, 0
    for i in range(len(R)):
        p, d, L = _edge_frame(R, i)
        if d[0] > best: best, bi = d[0], i          # outward normal n = (d[1], -d[0]); most south = d[0] biggest
    p0, d, L = _edge_frame(R, bi)
    pts = [p0, p0 + d * L]
    h = D.by_id["w681738480"]; HR = h["ring"]
    # Хармония corner nearest the lawn (northernmost point)
    corner = max((np.asarray(p, float) for p in HR), key=lambda c: c[1])
    n = np.array([d[1], -d[0]]) * 3.0                  # 3 m off the facade, onto the lawn
    p1 = LineString([tuple(pts[0] + n), tuple(pts[-1] + n)])
    p2 = LineString([tuple(pts[-1] + np.array([6.0, -6.0])), tuple(corner + np.array([-4.0, 4.0]))])
    p3 = LineString([tuple(pts[0] + np.array([-2.0, -4.0])), (5408.0, -1560.0), (5440.0, -1586.0), tuple(corner + np.array([-6.0, -2.0]))])
    out = []
    for ln in (p1, p2, p3):
        ln = ln.intersection(box)
        if ln.is_empty or ln.length < 6: continue
        out.append(ln)
    return out


def build(cell, m, lod):
    sf = surfaces(cell)
    occ = _occupied(sf)
    for ln in _paths(cell):
        ribbon = ln.buffer(1.4, cap_style=2).difference(occ)
        for g in (ribbon.geoms if ribbon.geom_type == "MultiPolygon" else [ribbon]):
            if g.is_empty or g.area < 3: continue
            m.drape("gravel", g, .08, 2.0)
        core = ln.buffer(.7, cap_style=2).difference(occ)
        for g in (core.geoms if core.geom_type == "MultiPolygon" else [core]):
            if g.is_empty or g.area < 2: continue
            m.drape("soil", g, .10, 2.0)


# ---- props -------------------------------------------------------------------------
def _free(sf, x, y, kinds):
    pt = Point(x, y)
    for k in kinds:
        g = sf.get(k)
        if g is not None and g.contains(pt): return k
    return None


def _near_point(cell, x, y, kinds, d=6.0):
    for kind, lst in D.points.items():
        if kind not in kinds: continue
        for q in lst:
            if q.get("cell") == cell and math.hypot(q.get("x", 0) - x, q.get("y", 0) - y) < d:
                return True
    return False


def place(cell):
    if cell != "c36_00": return
    sf = surfaces(cell)
    r = rng("c36_00", "place")
    taken = []
    for ln in _paths(cell):
        c = np.asarray(ln.coords)
        for i in range(1, len(c) - 1):
            x, y = c[i]
            for side in (2.5, -2.5):
                nx, ny = c[i][1] - c[i - 1][1], -(c[i][0] - c[i - 1][0])
                L = math.hypot(nx, ny) or 1e-9
                bx, by = x + nx / L * side, y + ny / L * side
                if _free(sf, bx, by, ("grass", "yard", "bare")) is None: continue
                if _near_point(cell, bx, by, ("bench", "waste_basket", "waste_disposal", "tree", "light_pole"), 5.0): continue
                if any(math.hypot(bx - t[0], by - t[1]) < 10 for t in taken): continue
                taken.append((bx, by))
                z = ground(bx, by) + .06
                yield "furniture/bench", float(bx), float(by), z, math.degrees(math.atan2(c[i][1] - by, c[i][0] - bx)), 1.0
                if len(taken) % 2:
                    yield "furniture/bin_steel", float(bx + 1.8), float(by + 1.0), z, r.uniform(0, 360), 1.0
                if len(taken) >= 6: return