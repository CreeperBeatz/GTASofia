"""c32_02 (Izgrev, the tower cluster around Самоков / Тинтява): worn dirt paths
radiate from every tower entrance to the pavement and the park, and the park and
the tower entrances get the benches and bike racks the empty courtyards lack."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---------------------------------------------------------------- small helpers (standalone copy)
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def _cls(sf, x, y):
    """surface class under a point, None off the mapped areas"""
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _worn(m, cell, pts, w=1.25, dz=.075, mat="soil", color=None):
    """Worn path: ribbon of quads laid on the terrain, clipped to the cell box"""
    if len(pts) < 2: return
    g = LineString(pts).intersection(cell_box(cell))
    if g.is_empty: return
    out = []
    for part in getattr(g, "geoms", [g]):
        if part.geom_type == "LineString" and part.length > .5:
            out += [list(part.interpolate(t).coords)[0]
                    for t in np.linspace(0, part.length, max(2, int(part.length / 2) + 1))]
    if len(out) < 2: return
    m.ribbon(mat, out, w, lambda xs, ys: ground(xs, ys) + dz, color)


def _route(door, t, corners, blocks, w):
    """Polyline door -> t whose whole width avoids buildings and roads: straight
    if free, otherwise around a corner of the own front edge."""
    cands = [[door, t]]
    for v, n in corners:
        wp = (v[0] + n[0] * 2.0, v[1] + n[1] * 2.0)
        if math.dist(wp, t) < 60: cands.append([door, wp, t])
    for pts in cands:
        if not LineString(pts).buffer(w / 2 + .15).intersects(blocks): return pts
    return None


# ---------------------------------------------------------------- tower paths
def _tower_paths(cell, m, sf):
    """Worn dirt paths from every tower entrance to the pavement"""
    pav = sf.get("pavement")
    pp = sf.get("path_paved")
    tgt = [g for g in (pav, pp) if g is not None and not g.is_empty]
    if not tgt: return
    tgt = shapely.union_all(tgt)
    blocks = shapely.union_all([sf[k] for k in ("building", "carriageway", "tram_bed")
                                if sf.get(k) is not None and not sf[k].is_empty])
    for b in D.in_cell("buildings", cell):
        if (b.levels or 0) < 10: continue
        own = Polygon(b.ring)
        e = b.main_edge()
        i = e["i"]
        p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        fm = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        n = e.get("normal") or (0.0, -1.0)
        door = (fm[0] + n[0] * .6, fm[1] + n[1] * .6)
        t = nearest_points(Point(*door), tgt)[1]
        t = (t.x, t.y)
        L = math.dist(door, t)
        if not 2.0 < L < 60.0: continue
        pts = _route(door, t, [(p, n), (q, n)], blocks.difference(own), 1.6)
        if pts is None: continue
        r = rng(b.id, "towerpath")
        _worn(m, cell, pts, 1.6, color="#cdc2ab" if r.random() < .5 else None)


def _tower_seats(cell, sf):
    pav = sf.get("pavement")
    pp = sf.get("path_paved")
    tgt = [g for g in (pav, pp) if g is not None and not g.is_empty]
    if not tgt: return []
    tgt = shapely.union_all(tgt)
    out = []
    for b in D.in_cell("buildings", cell):
        if (b.levels or 0) < 10: continue
        e = b.main_edge()
        i = e["i"]
        p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        fm = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        n = e.get("normal") or (0.0, -1.0)
        door = (fm[0] + n[0] * .6, fm[1] + n[1] * .6)
        t = nearest_points(Point(*door), tgt)[1]
        t = (t.x, t.y)
        L = math.dist(door, t)
        if not 2.0 < L < 60.0: continue
        u = ((t[0] - door[0]) / L, (t[1] - door[1]) / L)
        # a bench and a bike rack where the path leaves the tower, on free ground
        for off, name in ((2.2, "furniture/bench_iron"), (4.5, "furniture/bike_rack")):
            c = (door[0] + u[0] * off - u[1] * 2.6, door[1] + u[1] * off + u[0] * 2.6)
            if _cls(sf, *c) in _BLOCK or _cls(sf, *c) is None: continue
            if R.in_lane(*c, .25): continue
            rot = math.degrees(math.atan2(u[1], u[0]))
            if name.endswith("bike_rack"): rot -= 90.0
            out.append((name, c[0], c[1], rot))
    return out


# ---------------------------------------------------------------- park and playground benches
def _park_seats(cell, sf):
    out = []
    park = [Polygon(a["ring"], a.get("holes") or []) for a in D.areas
            if a.get("cell") == cell and a.get("kind") == "leisure=park"]
    towers = [b for b in D.in_cell("buildings", cell) if (b.levels or 0) >= 10]
    for pk in park:
        c0 = pk.representative_point()
        for b in sorted(towers, key=lambda b: pk.distance(Point(*b.centre)))[:2]:
            q = nearest_points(c0, pk.boundary)[1]
            c = (q.x + (c0.x - q.x) * .12, q.y + (c0.y - q.y) * .12)     # 3-4 m inside the park
            if _cls(sf, *c) not in ("grass", "wood", "playground"): continue
            rot = math.degrees(math.atan2(b.centre[1] - c[1], b.centre[0] - c[0]))
            out.append(("furniture/bench_iron", c[0], c[1], rot))
    for p in D.points.get("playground", []):
        if p.get("cell") != cell: continue
        for a in (30, 150, 260):
            c = (p["x"] + 7.0 * math.cos(math.radians(a)), p["y"] + 7.0 * math.sin(math.radians(a)))
            if _cls(sf, *c) not in ("grass", "playground"): continue
            if R.in_lane(*c, .25): continue
            rot = math.degrees(math.atan2(p["y"] - c[1], p["x"] - c[0]))
            out.append(("furniture/bench_iron", c[0], c[1], rot))
    return out


def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    _tower_paths(cell, m, sf)


def place(cell):
    sf = surfaces(cell)
    for name, x, y, rot in _tower_seats(cell, sf) + _park_seats(cell, sf):
        yield name, x, y, ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0), rot, 1.0