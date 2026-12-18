"""c37_01: Museum of Socialist Art sculpture park + Post Office + KEK + school.
The office archetype ignores mapped ground-floor pois, so the Post Office and the
museum gift shop get their shopfronts here. The park gets benches, bins, an info
board and soil flower-beds; the KEK yard gets containers. Statue props already
come from the furniture module (monument/memorial points) - nothing duplicated."""
import math
import numpy as np
from shapely.geometry import Point, LineString, Polygon
from ks import Wall, D, ground, rng, surfaces, cell_box

GH = 4.0
SH_H = 3.4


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
    box = cell_box(cell)
    byedge = {}
    for e in b.get("entrances") or []:
        byedge.setdefault(e["edge"], []).append((e["at"], {"__ent": True}))
    for p in b.get("pois") or []:
        if p.get("edge") is None: continue
        byedge.setdefault(p["edge"], []).append((p["at"], p))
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


def _occupied(sf):
    from shapely.ops import unary_union
    ks = ("carriageway", "pavement", "path_paved", "path_unpaved", "building", "parking", "steps", "water")
    gs = [sf[k] for k in ks if k in sf and sf[k] is not None and not sf[k].is_empty]
    return unary_union(gs) if gs else Polygon()


def _beds(cell, m, lod):
    """Soil flower-beds in the museum garden, off the mapped paths."""
    sf = surfaces(cell)
    occ = _occupied(sf)
    box = cell_box(cell)
    b = D.by_id.get("w166203465")
    if not b: return
    R = b["ring"]
    r = rng("c37_01", "beds")
    for edge in range(len(R)):
        p0, d, L = _edge_frame(R, edge)
        n = np.array([d[1], -d[0]])
        for t in (L * .25, L * .75):
            c = p0 + d * t + n * 5.0
            if not box.contains(Point(c)): continue
            disc = Point(c).buffer(2.2 + r.uniform(-.4, .6), 12).difference(occ)
            if disc.is_empty or disc.area < 2: continue
            m.drape("soil", disc, .09, 2.0)


def build(cell, m, lod):
    _fronts(cell, m, lod, "w166204270")
    _fronts(cell, m, lod, "w166203465")
    _beds(cell, m, lod)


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


def _statues(cell):
    out = []
    for kind in ("monument", "memorial"):
        for q in D.points.get(kind, []):
            if q.get("cell") == cell: out.append((q["x"], q["y"]))
    return out


def place(cell):
    if cell != "c37_01": return
    sf = surfaces(cell)
    r = rng("c37_01", "place")
    statues = _statues(cell)
    path = sf.get("path_paved")
    spots = []
    if path is not None and statues:
        geoms = list(path.geoms) if path.geom_type == "MultiPolygon" else [path]
        for g in geoms:
            ring = np.asarray(g.exterior.coords)[:-1]
            for i in range(0, len(ring), 4):
                x, y = ring[i]
                # step 2 m towards the nearest statue, bench stands on the grass beside the path
                near = min(statues, key=lambda s: (s[0] - x) ** 2 + (s[1] - y) ** 2)
                dd = math.hypot(near[0] - x, near[1] - y)
                if dd < 4: continue
                bx, by = x + (near[0] - x) / dd * 2.2, y + (near[1] - y) / dd * 2.2
                if _free(sf, bx, by, ("grass", "path_paved", "pavement")) is None: continue
                if _near_point(cell, bx, by, ("bench", "waste_basket", "tree", "light_pole"), 4.0): continue
                if any(math.hypot(bx - s[0], by - s[1]) < 6 for s in spots): continue
                spots.append((bx, by, math.degrees(math.atan2(by - near[1], bx - near[0]))))
                if len(spots) >= 9: break
            if len(spots) >= 9: break
    for j, (x, y, rot) in enumerate(spots):
        z = ground(x, y) + .06
        yield "furniture/bench", x, y, z, rot + 180 + r.uniform(-6, 6), 1.0   # seat faces the statue
        if j % 3 == 0:
            yield "furniture/bin_steel", x + 2.0, y + 1.2, z, r.uniform(0, 360), 1.0
    # info board by the museum door, containers in the KEK yard
    b = D.by_id.get("w166203465")
    if b:
        for edge in range(len(b["ring"])):
            p0, d, L = _edge_frame(b["ring"], edge)
            n = np.array([d[1], -d[0]])
            for off in (2.5, 4.0):
                x, y = p0 + d * (L * .5) + n * off
                if _free(sf, x, y, ("pavement", "path_paved", "grass", "yard", "bare")) is None: continue
                if _near_point("c37_01", x, y, ("info_board", "bench", "tree", "light_pole", "monument", "memorial"), 3.0): continue
                yield "furniture/info_board", float(x), float(y), ground(x, y) + .06, math.degrees(math.atan2(-n[1], -n[0])), 1.0
                break
            else:
                continue
            break
    k = D.by_id.get("w166203399")
    if k:
        R = k["ring"]; placed = 0
        for edge in range(len(R)):
            p0, d, L = _edge_frame(R, edge)
            n = np.array([d[1], -d[0]])
            for t in (L * .3, L * .7):
                x, y = p0 + d * t + n * 6.0
                if _free(sf, x, y, ("yard", "industrial", "bare", "parking")) is None: continue
                if _near_point(cell, x, y, ("container", "tree", "light_pole", "lift_gate"), 4.0): continue
                yield "furniture/container" if placed % 2 else "furniture/container_green", \
                    float(x), float(y), ground(x, y) + .06, math.degrees(math.atan2(d[1], d[0])), 1.0
                placed += 1
                if placed >= 3: break
            if placed >= 3: break