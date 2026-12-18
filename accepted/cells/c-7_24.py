"""c-7_24: villa quarter on the slope above Lyulin - one/two floor houses along a
paved street (Sveti Lavrenti) and a service lane (Zvonche), a fenced garden with a
pool, a gravel track in the west, 110 kV line crossing the north.
Place details the generic modules leave empty: concrete driveways and worn gravel
paths to the houses, a paved deck round the pool, clothes lines in the side yards,
benches on the pavement and by the water, and the pylon with its wires.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, rng, surfaces, cell_box, Mesh
from ks import roads as R


# ---------------------------------------------------------------- helpers (copied, standalone)
def _road_lines(cell):
    out = []
    for r in D.in_cell("roads", cell):
        if r.get("tunnel") or r.get("bridge"): continue
        out.append(LineString([p[:2] for p in r["pts"]]))
    return out


def _houses(cell):
    return [b for b in D.buildings if b.cell == cell]


def _driveways(m, lod, cell):
    """Concrete apron + drive from the street edge to every house near a road;
    worn gravel where the house faces a gravel path only."""
    S = surfaces(cell)
    cw, path, wat = S.get("carriageway"), S.get("path_unpaved"), S.get("water")
    hs = shapely.union_all([b.poly() for b in _houses(cell)])
    cut = shapely.union_all([x for x in ([cw.buffer(.25)] if cw is not None else []) +
                             ([wat.buffer(.3)] if wat is not None else []) + [hs.buffer(.25)]])
    lines = [(LineString([p[:2] for p in r["pts"]]), r.get("kind"))
             for r in D.in_cell("roads", cell) if not r.get("tunnel") and not r.get("bridge")]
    step = 2.0 if lod == 0 else 4.0
    for b in _houses(cell):
        poly = b.poly(); c = poly.centroid
        best, mat, dz, w = None, None, .10, 1.5
        for L, kind in lines:
            d = L.distance(c)
            if d < 30 and (best is None or d < best[0]):
                best = (d, L.interpolate(L.project(Point(c))))
                if kind == "track": mat, dz, w = "gravel", .08, 1.2
                else: mat, dz, w = "paving", .10, 1.5
        if best is None and path is not None and path.distance(poly) < 22:
            e = shapely.shortest_line(poly, path.boundary).coords[1]
            mat, dz, w, best = "gravel", .08, 1.0, (0, e)
        if best is None: continue
        front = shapely.shortest_line(poly, Point(best[1])).coords[0]
        g = LineString([front, best[1]]).buffer(w, cap_style=2, join_style=2).difference(cut)
        if not g.is_empty: m.drape(mat, g, dz, step=step)
        g = Point(front).buffer(2.4, resolution=6).difference(cut)          # apron at the door
        if not g.is_empty: m.drape(mat, g, dz, step=step)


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


def _pool_deck(m, cell):
    wat = surfaces(cell).get("water")
    if wat is None: return
    m.drape("paving", wat.buffer(1.8, join_style=2).difference(wat.buffer(.05)), .12, step=2.0)


def _side_yard(m, cell):
    """A few clothes lines, in the side yard between house and street."""
    hs = shapely.union_all([b.poly() for b in _houses(cell)])
    r = rng(cell, "line")
    cand = []
    for b in _houses(cell):
        c = b.poly().centroid
        L = min(_road_lines(cell), key=lambda L: L.distance(c))
        if L.distance(c) > 26: continue
        e = L.interpolate(L.project(Point(c)))
        ax = math.atan2(e.y - c.y, e.x - c.x)
        for s in (1, -1):
            px = c.x + (e.x - c.x) * .62 + math.cos(ax + math.pi / 2) * 4.5 * s
            py = c.y + (e.y - c.y) * .62 + math.sin(ax + math.pi / 2) * 4.5 * s
            if not hs.contains(Point(px, py)) and _poles_free(px, py, ax):
                cand.append((px, py, ax)); break
    r.shuffle(cand)
    for px, py, ax in cand[:4]:
        _clothes_line(m, px, py, ax)


# ---------------------------------------------------------------- 110 kV line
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
        # wire height at every pylon: clears the ground of the spans it serves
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


def build(cell, m, lod):
    if lod > 1: return
    _driveways(m, lod, cell)
    if lod == 0:
        _pool_deck(m, cell)
        _side_yard(m, cell)
        _power_wires(m, cell, lod)


def place(cell):
    S = surfaces(cell)
    pav, wat = S.get("pavement"), S.get("water")
    lines = _road_lines(cell)
    if pav is not None:
        for x, y in ((-3062, 3340.5), (-3120, 3339.0)):
            if pav.contains(Point(x, y)) and not R.in_lane(x, y, .2):
                L = min(lines, key=lambda L: L.distance(Point(x, y)))
                e = L.interpolate(L.project(Point(x, y)))
                yield "furniture/bench", x, y, ground(x, y) + .13, math.degrees(math.atan2(e.y - y, e.x - x)), 1.0
    if wat is not None:
        c = wat.centroid
        for a in (0.6, 3.6):
            x, y = c.x + math.cos(a) * 9, c.y + math.sin(a) * 9
            if wat.buffer(2.2).contains(Point(x, y)) and not R.in_lane(x, y, .2):
                yield "furniture/bench", x, y, ground(x, y) + .12, math.degrees(math.atan2(c.y - y, c.x - x)), 1.0