"""c35_-1: Diana-bad quarter between the boulevard and Krum Kulyavkov street: worn paths through
the courtyards of the 8-9 floor blocks, benches and bins at the entrances, bike racks.

Waypoints are rough; _clean() pushes them off building footprints and off the carriageway."""
import math
from shapely.geometry import Point
from ks import ground, rng, kit, surfaces
from ks import roads as R

PATHS = [
    [(5279, -1604), (5292, -1626), (5306, -1650), (5318, -1672), (5321, -1688)],   # blk 47 -> blk 60 court
    [(5245, -1742), (5265, -1746), (5281, -1741)],                                 # blk 57 -> service road
    [(5342, -1768), (5336, -1745), (5330, -1720), (5324, -1700), (5321, -1688)],   # fountain square -> blk 60
]
PATH_W, PATH_DZ = 1.6, 0.09
BEDS = [
    [(5330, -1710), (5336, -1710), (5336, -1706), (5330, -1706)],   # flower bed by the court path
]
PROPS = [
    ("furniture/bench", 5308, -1691, 90),     # blk 60 door
    ("furniture/bench", 5314, -1687, 90),
    ("furniture/bench", 5267, -1607, 45),     # blk 47 door
    ("furniture/bench", 5249, -1745, 0),      # blk 57
    ("furniture/bin_steel", 5311, -1690, 0),
    ("furniture/bin_steel", 5265, -1608, 0),
    ("furniture/bin_steel", 5247, -1744, 0),
    ("furniture/bike_rack", 5317, -1691, 20),
    ("furniture/bike_rack", 5271, -1606, 110),
]
_S = {}


def _geoms(g):
    if g is None: return []
    return list(g.geoms) if g.geom_type in ("MultiPolygon", "GeometryCollection") else [g]


def _clean(cell, pts, door=True):
    global _S
    if not _S: _S.update(surfaces(cell))
    S = _S
    bld, cw = S.get("building"), S.get("carriageway")
    pav = _geoms(S.get("pavement")) + _geoms(S.get("path_paved"))
    out = []
    for i, (x, y) in enumerate(pts):
        p = Point(x, y)
        if bld is not None and bld.covers(p) and not (door and i in (0, len(pts) - 1)):
            gs = _geoms(bld)
            q = min((g.exterior.interpolate(g.exterior.project(p)) for g in gs), key=lambda q: q.distance(p))
            c = min(gs, key=lambda g: g.distance(p)).centroid
            dx, dy = q.x - c.x, q.y - c.y; L = math.hypot(dx, dy) or 1.0
            x, y = q.x + dx / L * 1.6, q.y + dy / L * 1.6
            p = Point(x, y)
        if cw is not None and cw.covers(p):
            best, bd = None, 1e9
            for g in pav:
                q = g.exterior.interpolate(g.exterior.project(p))
                d = p.distance(q)
                if d < bd: bd, best = d, q
            if best is not None and bd < 14: x, y = best.x, best.y
            else: continue
        out.append((x, y))
    return out


def _z(x, y):
    for k in ("pavement", "path_paved", "steps"):
        if _S.get(k) is not None and _S[k].covers(Point(x, y)): return ground(x, y) + 0.13
    return ground(x, y) + PATH_DZ


def _quad_path(m, pts, w=PATH_W, dz=PATH_DZ, mat="gravel"):
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]; x1, y1 = pts[i + 1]
        dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy)
        if L < 0.1: continue
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        za, zb = ground(x0 + nx, y0 + ny) + dz, ground(x0 - nx, y0 - ny) + dz
        zc, zd = ground(x1 - nx, y1 - ny) + dz, ground(x1 + nx, y1 + ny) + dz
        m.quad(mat, (x0 + nx, y0 + ny, za), (x0 - nx, y0 - ny, zb), (x1 - nx, y1 - ny, zc), (x1 + nx, y1 + ny, zd))


def build(cell, m, lod):
    for p in PATHS: _quad_path(m, _clean(cell, p))
    if lod > 1: return
    bld = _S.get("building")
    for bed in BEDS:
        if bld is not None and any(bld.covers(Point(*p)) for p in bed): continue
        if _S.get("carriageway") is not None and any(_S["carriageway"].covers(Point(*p)) for p in bed): continue
        z0 = min(ground(*p) for p in bed) - 0.05
        ccw = bed[::-1]
        m.prism("stone", ccw + [ccw[0]], z0, z0 + 0.30, holes=[bed], top=True)
        m.polygon("soil", bed, z=z0 + 0.20)
        if lod == 0:
            r = rng(cell, "bed", bed[0][0])
            for i in range(len(bed)):
                x0, y0 = bed[i]; x1, y1 = bed[(i + 1) % len(bed)]
                x, y = (x0 + x1) / 2, (y0 + y1) / 2
                kit.add(m, "tree/shrub", 0, pos=(x, y, ground(x, y) + 0.22), rot=r.uniform(0, 360), scale=r.uniform(0.28, 0.42))


def place(cell):
    for n, x, y, rot in PROPS:
        cl = _clean(cell, [(x, y)], door=False)
        if not cl: continue
        x, y = cl[0]
        x, y = R.push_out(x, y, 0.6) or (x, y)
        if R.in_lane(x, y, 0.3): continue
        if _S.get("building") is not None and _S["building"].covers(Point(x, y)): continue
        yield n, x, y, _z(x, y), rot, 1.0