"""c-8_24: the garage yard and the forest track on the slope - a long warehouse /
garage block, a garage row, a shed and one villa house, two gravel tracks, mostly
wood. The 110 kV line crosses the cell between two pylons that stand in the
neighbour cells.
Place details: gravel aprons in front of the garage doors and the warehouse, worn
paths from the track to the house, a clothes line, a waste container by the garage,
a picnic table and a bench where the track bends, and the crossing conductors.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, rng, surfaces, cell_box, Mesh
from ks import roads as R


def _houses(cell):
    return [b for b in D.buildings if b.cell == cell]


def _poles_free(x, y, ax):
    """The two uprights of a clothes line must stand off the traffic lane."""
    dx, dy = math.cos(ax), math.sin(ax)
    return all(not R.in_lane(x + s * dx, y + s * dy, .2) for s in (-2.6, 0, 2.6))


def _clothes_line(m, x, y, ang):
    z0 = ground(x, y)
    dx, dy = math.cos(ang), math.sin(ang)
    for s in (-2.6, 2.6):
        m.tube("metal_dark", [(x + s * dx, y + s * dy, z0), (x + s * dx, y + s * dy, z0 + 1.9)], .03, 4)
    m.tube("metal_dark", [(x - 2.6 * dx, y - 2.6 * dy, z0 + 1.8), (x, y, z0 + 1.7),
                          (x + 2.6 * dx, y + 2.6 * dy, z0 + 1.8)], .006, 3)


def _aprons(m, lod, cell):
    """Gravel apron from the track to the garage doors, the warehouse and the house."""
    S = surfaces(cell)
    cw = S.get("carriageway")
    hs = shapely.union_all([b.poly() for b in _houses(cell)])
    cut = shapely.union_all([x for x in ([cw.buffer(.25)] if cw is not None else []) + [hs.buffer(.25)]])
    tracks = [LineString([p[:2] for p in r["pts"]]) for r in D.in_cell("roads", cell)
              if not r.get("tunnel") and not r.get("bridge")]
    step = 2.0 if lod == 0 else 4.0
    for b in _houses(cell):
        poly = b.poly(); c = poly.centroid
        if not (b.kind in ("garage", "utility") or b.area > 150): continue
        e, d = None, 1e9
        for L in tracks:
            q = L.distance(c)
            if q < d and q < 30: d, e = q, L.interpolate(L.project(Point(c)))
        if e is None: continue
        front = shapely.shortest_line(poly, Point(e)).coords[0]
        dx, dy = e.x - front[0], e.y - front[1]
        n = math.hypot(dx, dy) or 1.0
        if d < 30:
            g = LineString([front, e]).buffer(3.5, cap_style=2, join_style=2).difference(cut)
            if not g.is_empty: m.drape("gravel", g, .08, step=step)
        if b.area > 300:
            # the big garage block gets a hardstanding in front of the doors,
            # on the side facing the track
            far = (front[0] + dx / n * 40.0, front[1] + dy / n * 40.0)
            lens = LineString([front, far]).buffer(50.0, cap_style=2)
            g = poly.buffer(11.0, join_style=2).difference(poly).intersection(lens).difference(cut)
            if not g.is_empty: m.drape("asphalt", g, .5, step=step)


def _pylon(m, x, y, h, ang):
    z = ground(x, y)
    m.revolve("concrete", [(.55, 0), (.42, h * .5), (.30, h * .85), (.24, h)], (x, y, z), sides=8, smooth=False)
    for hz, aw in ((h * .70, 2.6), (h * .93, 2.0)):
        m.box("concrete", (x, y, z + hz - .1), (.18, aw, .22), rot=math.degrees(ang) + 90)


def _power_wires(m, cell, lod):
    """The 110 kV line that crosses the cell: pylons standing here, conductors
    sampled from the global tower heights, clipped to the cell box."""
    box = cell_box(cell)
    for l in D.in_cell("lines", cell):
        if l.get("kind") != "power=line": continue
        pts = [tuple(p[:2]) for p in l["pts"]]
        L = LineString(pts)
        towers = sorted([p for p in D.points.get("tower", []) if L.distance(Point(p["x"], p["y"])) < 6],
                        key=lambda p: L.project(Point(p["x"], p["y"])))
        if len(towers) < 2: continue
        ts_ = np.array([L.project(Point(p["x"], p["y"])) for p in towers])
        att = []
        for i, p in enumerate(towers):
            lo = max(i - 1, 0); hi = min(i + 1, len(towers) - 1)
            xs, ys = [], []
            for a, b in zip(towers[lo:hi], towers[lo + 1:hi + 1]):
                n = 16
                xs.append(np.linspace(a["x"], b["x"], n)); ys.append(np.linspace(a["y"], b["y"], n))
            terr = float(ground(np.concatenate(xs), np.concatenate(ys)).max())
            att.append(ground(p["x"], p["y"]) + min(max(11.0, terr + 5.0 - ground(p["x"], p["y"])), 32.0))
        att = np.array(att)
        for p, h in zip(towers, att):
            if p["cell"] != cell: continue
            a = L.interpolate(max(ts_[0], L.project(Point(p["x"], p["y"])) - 1))
            b = L.interpolate(min(ts_[-1], L.project(Point(p["x"], p["y"])) + 1))
            _pylon(m, p["x"], p["y"], h - ground(p["x"], p["y"]) + 2.5,
                   math.atan2(b.y - a.y, b.x - a.x))
        seg = L.intersection(box)
        parts = [g for g in (seg.geoms if seg.geom_type == "GeometryCollection" else [seg])
                 if g.geom_type == "LineString" and g.length > 20]
        for g in parts:
            g = shapely.segmentize(g, 15.0)
            P = np.asarray(g.coords)
            terr = ground(P[:, 0], P[:, 1])
            s = np.array([L.project(Point(x, y)) for x, y in P])
            i = np.clip(np.searchsorted(ts_, s) - 1, 0, len(towers) - 2)
            f = np.clip((s - ts_[i]) / (ts_[i + 1] - ts_[i]), 0, 1)
            z0 = att[i] + (att[i + 1] - att[i]) * f
            sag = np.minimum(2.2, .012 * (ts_[i + 1] - ts_[i])) * np.sin(np.pi * f)
            tang = np.stack([np.gradient(P[:, 0]), np.gradient(P[:, 1])], 1)
            nrm = np.stack([-tang[:, 1], tang[:, 0]], 1)
            nrm /= np.linalg.norm(nrm, axis=1)[:, None]
            for lev, off in ((0, -1.1), (0, 1.1), (2.6, -1.1), (2.6, 1.1)):
                zs = np.maximum(z0 + lev - sag, terr + 3.5)
                m.tube("metal_dark", [(x + nx * off, y + ny * off, z) for (x, y), nx, ny, z in zip(P, nrm[:, 0], nrm[:, 1], zs)], .035, 3)


def _worn_paths(m, lod, cell):
    """Narrow worn gravel from the track to the house door."""
    S = surfaces(cell)
    path = S.get("path_unpaved")
    if path is None: return
    hs = shapely.union_all([b.poly() for b in _houses(cell)])
    cut = shapely.union_all([hs.buffer(.25)])
    step = 2.0 if lod == 0 else 4.0
    for b in _houses(cell):
        poly = b.poly(); c = poly.centroid
        if path.distance(poly) > 20: continue
        e = shapely.shortest_line(poly, path.boundary).coords[1]
        front = shapely.shortest_line(poly, Point(e)).coords[0]
        g = LineString([front, e]).buffer(.9, cap_style=2, join_style=2).difference(cut)
        if not g.is_empty: m.drape("gravel", g, .08, step=step)


def _free(cell, x, y):
    hs = shapely.union_all([b.poly() for b in _houses(cell)])
    return not R.in_lane(x, y, .2) and not hs.contains(Point(x, y))


def _rest_pad(m, lod, cell):
    """Gravel pad where the track bends by the garage yard: the picnic table and
    the bench stand on it instead of bare grass."""
    S = surfaces(cell)
    hs = shapely.union_all([b.poly() for b in _houses(cell)])
    cut = shapely.union_all([hs.buffer(.25)])
    g = LineString([(-3232.0, 3348.0), (-3226.0, 3344.5)]).buffer(2.6, cap_style=2,
                                                                 join_style=2).difference(cut)
    if not g.is_empty: m.drape("gravel", g, .08, step=2.0 if lod == 0 else 4.0)


def build(cell, m, lod):
    if lod > 1: return
    _aprons(m, lod, cell)
    if lod == 0:
        _worn_paths(m, lod, cell)
        _rest_pad(m, lod, cell)
        for x, y, a in ((-3222.0, 3330.0, 0.0), (-3208.0, 3347.0, 0.0), (-3232.0, 3336.0, 90.0)):
            if _free(cell, x, y) and _poles_free(x, y, math.radians(a)):
                _clothes_line(m, x, y, math.radians(a)); break
        _power_wires(m, cell, lod)


def place(cell):
    for name, x, y, rot in (("furniture/picnic_table", -3232.0, 3348.0, 90.0),
                            ("furniture/bench", -3226.0, 3344.5, 270.0),
                            ("furniture/container_green", -3214.0, 3341.0, 0.0)):
        if _free(cell, x, y):
            yield name, x, y, ground(x, y) + .06, rot, 1.0