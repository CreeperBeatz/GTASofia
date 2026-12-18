"""c-9_24: forest plot on the slope - a handful of single floor villas and one two
storey brick house at the end of a service road, an 110 kV line with one pylon
crossing the cell, gravel tracks and meadow.
Place details: gravel drives and door aprons from the road end and the track,
clothes lines in the side yards, the pylon with its conductors, a bench by the
pylon where the track turns.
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


def _drives(m, lod, cell):
    """Gravel drive from the road end or the forest track to every house, plus a
    turning apron at the door."""
    S = surfaces(cell)
    wat = S.get("water")
    hs = shapely.union_all([b.poly() for b in _houses(cell)])
    cut = shapely.union_all([x for x in ([wat.buffer(.3)] if wat is not None else []) + [hs.buffer(.25)]])
    ends = []
    for r in D.in_cell("roads", cell):
        if r.get("tunnel") or r.get("bridge"): continue
        ends.append(LineString([p[:2] for p in r["pts"]]))
    path = S.get("path_unpaved")
    step = 2.0 if lod == 0 else 4.0
    r = rng(cell, "dr")
    for b in _houses(cell):
        poly = b.poly(); c = poly.centroid
        e = None; d = 1e9
        for L in ends:
            q = L.distance(c)
            if q < d: d, e = q, L.interpolate(L.project(Point(c)))
        if path is not None:
            q = path.distance(poly)
            if q < d:
                d = q; e = shapely.shortest_line(poly, path.boundary).coords[1]
        if e is None or d > 85: continue
        front = shapely.shortest_line(poly, Point(e)).coords[0]
        g = LineString([front, e]).buffer(2.0, cap_style=2, join_style=2).difference(cut)
        if not g.is_empty: m.drape("gravel", g, .08, step=step)
        g = Point(front).buffer(2.6, resolution=6).difference(cut)
        if not g.is_empty: m.drape("gravel", g, .08, step=step)


def _pylon(m, x, y, h, ang):
    z = ground(x, y)
    m.revolve("concrete", [(.80, 0), (.58, h * .45), (.42, h * .80), (.34, h)], (x, y, z), sides=8, smooth=False)
    for hz, aw in ((h * .52, 4.6), (h * .74, 3.6), (h * .95, 2.4)):
        m.box("concrete", (x, y, z + hz - .14), (.22, aw, .28), rot=math.degrees(ang) + 90)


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


def _side_yard(m, cell):
    """Two clothes lines in the side yards."""
    hs = shapely.union_all([b.poly() for b in _houses(cell)])
    r = rng(cell, "line")
    cand = []
    for L in _lines(cell):
        for b in _houses(cell):
            c = b.poly().centroid
            if L.distance(c) > 85: continue
            e = L.interpolate(L.project(Point(c)))
            ax = math.atan2(e.y - c.y, e.x - c.x)
            for s in (1, -1):
                px = c.x + (e.x - c.x) * .75 + math.cos(ax + math.pi / 2) * 4.5 * s
                py = c.y + (e.y - c.y) * .75 + math.sin(ax + math.pi / 2) * 4.5 * s
                if not hs.contains(Point(px, py)) and _poles_free(px, py, ax):
                    cand.append((px, py, ax)); break
    r.shuffle(cand)
    for px, py, ax in cand[:2]:
        _clothes_line(m, px, py, ax)


def _lines(cell):
    out = []
    for r in D.in_cell("roads", cell):
        if not r.get("tunnel") and not r.get("bridge"):
            out.append(LineString([p[:2] for p in r["pts"]]))
    return out


def build(cell, m, lod):
    if lod > 1: return
    _drives(m, lod, cell)
    if lod == 0:
        _side_yard(m, cell)
        _power_wires(m, cell, lod)


def place(cell):
    for x, y in ((-3424.0, 3330.0), (-3436.0, 3352.0)):
        if not R.in_lane(x, y, .2):
            yield "furniture/bench", x, y, ground(x, y) + .06, 200.0, 1.0