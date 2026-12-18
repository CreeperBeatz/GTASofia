"""c36_01: SoPharma Business Towers mall + 31A/31B towers on bul. Draghan Tsankov.
The office archetype leaves the mall podium as blank glass, so the ground-floor
shopfronts and the main entrance are added here from the mapped pois.
Plus a few benches / bins on the plaza pavement the furniture module misses."""
import math
import numpy as np
from shapely.geometry import Point, LineString
from ks import Wall, D, ground, rng, surfaces, cell_box

GH = 4.0            # ground-floor height of the podium
SH_H = 3.4          # shopfront height


def _edge_frame(R, edge):
    p = np.asarray(R[edge], float); q = np.asarray(R[(edge + 1) % len(R)], float)
    d = q - p; L = float(np.hypot(*d)) or 1e-9
    return p, d / L, L


def _fronts(cell, m, lod, bid, style="modern"):
    """Shopfronts + entrances on the ground-floor wall of one building, from b.pois."""
    from parts.shops import shopfront
    from parts.entrances import entrance
    b = D.by_id.get(bid)
    if not b or b.get("cell") != cell: return
    R = b["ring"]
    z0 = b["ground_min"] - .3 + (b.get("min_height") or 0)
    r = rng(bid, "cellfronts")
    byedge = {}
    for e in b.get("entrances") or []:
        byedge.setdefault(e["edge"], []).append((e["at"], {"__ent": True}))
    for p in b.get("pois") or []:
        if p.get("edge") is None: continue
        byedge.setdefault(p["edge"], []).append((p["at"], p))
    box = cell_box(cell)
    for edge, lst in sorted(byedge.items()):
        lst.sort(key=lambda t: t[0])
        p0, d, L = _edge_frame(R, edge)
        n = np.array([d[1], -d[0]])
        nl = len(lst)
        for i, (at, p) in enumerate(lst):
            prev = lst[i - 1][0] if i else -2.5
            nxt = lst[i + 1][0] if i + 1 < nl else L + 2.5
            w = min(8.0, .82 * (nxt - prev))
            if p.get("__ent"):
                u = min(max(at, 1.0), L - 1.0)
                pt = p0 + d * u
                if not box.contains(Point(pt)): continue
                wall = Wall(pt - d * .01 + n * .12, pt + d * .01 + n * .12, z0, z0 + GH + .5)
                entrance(m, wall, .02, ground(pt[0], pt[1]) - z0 + .02, lod, style=style, r=r)
                continue
            if w < 2.0: continue
            u0 = min(max(at - w / 2, .15), L - w - .15)
            # keep the frontage inside the cell box (the mall straddles two cells)
            seg = LineString([tuple(p0 + d * u0), tuple(p0 + d * (u0 + w))])
            inter = seg.intersection(box)
            if inter.is_empty or inter.length < 2.2: continue
            us = sorted(float((np.asarray(c) - p0) @ d) for c in inter.coords)
            u0, u1 = max(u0, us[0]), min(u0 + w, us[-1])
            if u1 - u0 < 2.2: continue
            w = u1 - u0
            n = np.array([d[1], -d[0]])
            wall = Wall(p0 + d * u0 + n * .12, p0 + d * u1 + n * .12, z0, z0 + GH + .5)
            pt = p0 + d * ((u0 + u1) / 2)
            kind = (p.get("kind") or "").split("=", 1)[-1] or None
            shopfront(m, wall, .1, w - .2, ground(pt[0], pt[1]) - z0 + .02, SH_H, lod, r,
                      name=p.get("name"), kind=kind)


def build(cell, m, lod):
    _fronts(cell, m, lod, "w1058968189")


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
    if cell != "c36_01": return
    sf = surfaces(cell)
    r = rng("c36_01", "place")
    # benches + bins on the pavement in front of the mall (boulevard side)
    b = D.by_id["w1058968189"]; R = b["ring"]
    i = 0
    for edge in (2, 3, 8, 9, 10):
        p0, d, L = _edge_frame(R, edge)
        n = np.array([d[1], -d[0]])                      # outward
        for t in np.arange(6, L, 9):
            x, y = (p0 + d * t + n * 5.0)
            k = _free(sf, x, y, ("pavement", "path_paved", "industrial", "yard"))
            if k is None: continue
            if _near_point(cell, x, y, ("bench", "waste_basket", "waste_disposal", "bus_stop", "tree", "light_pole"), 4.0): continue
            z = ground(x, y) + (.13 if k in ("pavement", "path_paved") else .08)
            rot = math.degrees(math.atan2(-n[1], -n[0])) + r.uniform(-6, 6)   # face the building
            yield "furniture/bench", float(x), float(y), z, rot, 1.0
            if i % 2: yield "furniture/bin_steel", float(x + n[0] * 2.2), float(y + n[1] * 2.2), z, r.uniform(0, 360), 1.0
            i += 1
            if i >= 4: return