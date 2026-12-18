"""Details of c15_34 (Triagalnika-Nadezhda, the block between бул. Ломско шосе and
Старозагорско въстание): the worn door paths people actually walk from the house doors
to the pavement, a few clothes lines and small fenced gardens in the yard mottle of the
old house quarter, benches and bins where the shops and the tower block meet the street.

Everything is placed from the map data (buildings, surfaces, roads); nothing is invented
on the carriageways or inside buildings.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

UNPAVE_DZ = .08           # worn path over the yard/grass mottle (yard is .045-.06)
PATH_W = 1.15             # width of a door path
CL_H = 1.9                # clothes line post height

# houses that get a worn path from the door to the street (id -> nothing, list only)
DOOR_PATHS = ("w1049212575", "w1049212576", "w1049212586", "w589154201", "w481042813",
              "w481042810", "w481043619", "w481001704", "w481001709", "w589154195",
              "w589154192", "w589154196", "w589154191", "w1049212583")
# candidate clothes lines / gardens in the house quarter; each is checked at run time
CLINES = ((1310, 5317), (1333, 5338), (1352, 5308), (1301, 5352), (1247, 5383))
GARDENS = ((1322, 5369), (1297, 5361))
BENCHES = ((1390, 5368), (1281.5, 5292.5), (1288.5, 5262.0))     # supermarket corner, two bus stops
BINS = ((1288, 5244), (1216, 5273))                              # shop strip, tower block
CONTAINERS = ((1213, 5267),)


def _ok_pt(x, y, sf, hs, lane, gap=1.2):
    """True where a small thing may stand: in the cell, out of the traffic lanes,
    clear of the buildings."""
    if not (1200 < x < 1400 and 5200 < y < 5400): return False
    if R.in_lane(x, y, .3): return False
    if hs.contains(Point(x, y)): return False
    for g in (hs,):
        if g.distance(Point(x, y)) < gap: return False
    return True


def _z(x, y, sf):
    for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13),
                  ("grass", .06), ("yard", .06), ("wood", .06), ("parking", 0.0)):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return ground(x, y) + dz
    return ground(x, y)


def _face_street(x, y):
    """degrees so that +x points at the nearest drivable road."""
    best, ang = 1e9, 0.0
    for r in D.roads:
        if r["kind"] not in R.DRIVE or len(r["pts"]) < 2: continue
        q = nearest_points(Point(x, y), R.line(r))[1]
        d = math.dist((q.x, q.y), (x, y))
        if d < best:
            best, ang = d, math.degrees(math.atan2(q.y - y, q.x - x))
    return ang


def _door_path(m, b, clip, r, sf):
    cands = [e for e in b.edges if e.get("road")]
    if not cands: return
    e = max(cands, key=lambda ed: ed["len"])
    i = e["i"]; Rn = b.ring
    p0 = np.array(Rn[i]); p1 = np.array(Rn[(i + 1) % len(Rn)])
    t = .5 + r.uniform(-.12, .12)
    start = p0 + (p1 - p0) * t
    n = np.array(e["normal"])
    L = 1.2
    while L < 16 and not R.in_lane(*(start + n * L), .25): L += .5
    if L >= 16: return
    end = start + n * max(.8, L - .5)
    mid = (start + end) / 2 + np.array([-n[1], n[0]]) * r.uniform(-.5, .5)
    g = LineString([tuple(start), tuple(mid), tuple(end)]).buffer(PATH_W / 2, cap_style=1)
    g = g.intersection(clip)
    if g.is_empty or g.area < 1: return
    m.drape("gravel", g, UNPAVE_DZ, 2, "#d8d4cc")


def _cline(m, x, y, r):
    """Two wooden posts and three wires, along a random-but-fixed direction."""
    a = r.uniform(0, math.pi)
    dx, dy = math.cos(a), math.sin(a)
    L = r.uniform(4.2, 5.4)
    p = np.array([x, y]); q = np.array([x + dx * L, y + dy * L])
    z0 = ground(x, y)
    for P in (p, q):
        m.tube("wood", [(P[0], P[1], z0 - .1), (P[0], P[1], z0 + CL_H)], .045, 5)
    for h in (1.35, 1.62, CL_H - .05):
        sag = (p + q) / 2
        m.tube("metal_dark", [(p[0], p[1], z0 + h), (sag[0], sag[1], z0 + h - .12), (q[0], q[1], z0 + h)], .012, 4)


def _garden(m, x, y, r, clip):
    """A 6 x 4 m plot: dark soil inside, a low wire fence of thin posts."""
    a = math.radians(20 + r.uniform(-14, 14))
    dx, dy = math.cos(a), math.sin(a); nx, ny = -dy, dx
    W, H = 6.0, 4.0
    c = np.array([x, y])
    ring = [c + np.array([dx, dy]) * (sx * W / 2) + np.array([nx, ny]) * (sy * H / 2)
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    g = Polygon(ring)
    if not clip.contains(g): return
    soil = Polygon([tuple(np.array(pt) * .93 + c * .07) for pt in ring])
    z = ground(x, y)
    m.drape("soil", soil.intersection(clip), .075, 2, "#b9c6d2")
    posts = []
    for k in range(4):
        p, q = np.array(ring[k]), np.array(ring[(k + 1) % 4])
        n = max(2, int(np.linalg.norm(q - p) / 1.6))
        for j in range(n):
            P = p + (q - p) * (j / n)
            posts.append(P)
            m.tube("metal_dark", [(P[0], P[1], z - .05), (P[0], P[1], z + .75)], .02, 4)
    for h in (.45, .72):
        for k in range(len(posts)):
            P, Q = posts[k], posts[(k + 1) % len(posts)]
            if np.linalg.norm(Q - P) > 2.2: continue
            m.tube("metal_dark", [(P[0], P[1], z + h), (Q[0], Q[1], z + h)], .008, 3)


def build(cell, m, lod):
    if lod > 0: return
    bx = D.cells[cell]["bounds"]
    clip = sbox(bx[0], bx[1], bx[2], bx[3])
    sf = surfaces(cell)
    hs = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    r = rng(cell, "details")
    for bid in DOOR_PATHS:
        b = D.by_id.get(bid)
        if b and b["cell"] == cell:
            try: _door_path(m, b, clip, rng(bid, "path"), sf)
            except Exception: pass
    for x, y in CLINES:
        if _ok_pt(x, y, sf, hs, None, 1.4):
            try: _cline(m, x, y, rng(x, y, "cline"))
            except Exception: pass
    for x, y in GARDENS:
        if _ok_pt(x, y, sf, hs, None, 1.8):
            try: _garden(m, x, y, rng(x, y, "garden"), clip)
            except Exception: pass
    m.cover(cell)


def place(cell):
    sf = surfaces(cell)
    hs = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    for x, y in BENCHES:
        if R.in_lane(x, y, .3) or hs.distance(Point(x, y)) < .8:
            q = R.push_out(x, y, .6)
            if q is None or hs.contains(Point(*q)): continue
            x, y = q
        yield "furniture/bench", x, y, _z(x, y, sf), _face_street(x, y), 1.0
    for x, y in BINS:
        if R.in_lane(x, y, .3) or hs.distance(Point(x, y)) < .6:
            q = R.push_out(x, y, .6)
            if q is None or hs.contains(Point(*q)): continue
            x, y = q
        yield "furniture/bin_steel", x, y, _z(x, y, sf), rng(x, y, "bin").uniform(0, 360), 1.0
    for x, y in CONTAINERS:
        if R.in_lane(x, y, .5) or hs.distance(Point(x, y)) < 1.0:
            q = R.push_out(x, y, .8)
            if q is None or hs.contains(Point(*q)): continue
            x, y = q
        yield "furniture/container", x, y, _z(x, y, sf), _face_street(x, y) + 90, 1.0