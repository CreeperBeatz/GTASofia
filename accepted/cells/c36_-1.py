"""c36_-1: lab block and aula of the mining university behind the boulevard, towers of blk 65
in front: worn paths between them, benches, bins, and the metro entrance the bus stops name.

Waypoints are rough; _clean() pushes them off building footprints and off the carriageway."""
import math
from shapely.geometry import Point
from ks import ground, rng, kit, surfaces
from ks import roads as R

PATHS = [
    [(5460, -1737), (5475, -1730), (5490, -1725), (5519, -1716)],    # lab block -> aula
    [(5519, -1716), (5525, -1700), (5532, -1686)],                   # aula -> south, toward the houses
    [(5431, -1621), (5440, -1635), (5450, -1650), (5460, -1662)],    # blk 65 court -> service road
    [(5552, -1647), (5546, -1660), (5540, -1672)],                   # metro bus stop -> south footway
]
PATH_W, PATH_DZ = 1.6, 0.09
METRO = (5549, -1612)          # on the south footway of bul. Dr GM Dimitrov, by the named bus stop
METRO_ROT = 242.0              # along the boulevard
PROPS = [
    ("furniture/bench", 5462, -1734, 0),      # lab block door
    ("furniture/bench", 5492, -1722, 0),
    ("furniture/bench", 5526, -1699, 180),    # aula door
    ("furniture/bench", 5436, -1624, 90),     # blk 65 court
    ("furniture/bin_steel", 5465, -1732, 0),
    ("furniture/bin_steel", 5522, -1713, 0),
    ("furniture/bin_steel", 5438, -1627, 0),
    ("furniture/bike_rack", 5545, -1650, 90),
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


def _metro(m, x, y, rot):
    """Simplified metro entrance: concrete plinth with a dark stair mouth, glass canopy on posts."""
    z = ground(x, y) + 0.13
    hd = math.radians(rot)
    u = (math.sin(hd), math.cos(hd)); n = (-u[1], u[0])
    W = lambda su, sn, zz: (x + u[0] * su + n[0] * sn, y + u[1] * su + n[1] * sn, zz)
    a, b = 1.5, 1.0                     # half sizes of the stair mouth
    A, B = a + 0.25, b + 0.25           # outer plinth
    h = z + 0.35
    m.prism("concrete", [W(-A, -B, 0), W(A, -B, 0), W(A, B, 0), W(-A, B, 0)], z - 0.05, h,
            holes=[[W(a, -b, 0), W(-a, -b, 0), W(-a, b, 0), W(a, b, 0)]], top=True, color="#a5a199")
    m.polygon("flat", [W(-a, -b, 0), W(a, -b, 0), W(a, b, 0), W(-a, b, 0)], z=z + 0.22, color="#26292c")
    CW, CD, CH = 4.4, 3.4, 2.9
    for su in (-1, 1):
        for sn in (-1, 1):
            c = (x + u[0] * su * (CW / 2 - 0.15) + n[0] * sn * (CD / 2 - 0.15),
                 y + u[1] * su * (CW / 2 - 0.15) + n[1] * sn * (CD / 2 - 0.15))
            m.tube("metal_dark", [[c[0], c[1], z], [c[0], c[1], z + CH]], 0.07, sides=6)
    m.quad("glass", W(-CW / 2, -CD / 2, z + CH), W(CW / 2, -CD / 2, z + CH), W(CW / 2, CD / 2, z + CH), W(-CW / 2, CD / 2, z + CH), "#8fa2ab")
    m.quad("glass", W(-CW / 2, -CD / 2, z + CH - .03), W(-CW / 2, CD / 2, z + CH - .03), W(CW / 2, CD / 2, z + CH - .03), W(CW / 2, -CD / 2, z + CH - .03), "#8fa2ab")


def build(cell, m, lod):
    for p in PATHS: _quad_path(m, _clean(cell, p))
    if lod > 1: return
    _metro(m, *METRO, METRO_ROT)


def place(cell):
    for n, x, y, rot in PROPS:
        cl = _clean(cell, [(x, y)], door=False)
        if not cl: continue
        x, y = cl[0]
        x, y = R.push_out(x, y, 0.6) or (x, y)
        if R.in_lane(x, y, 0.3): continue
        if _S.get("building") is not None and _S["building"].covers(Point(x, y)): continue
        yield n, x, y, _z(x, y), rot, 1.0