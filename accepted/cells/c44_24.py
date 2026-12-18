"""c44_24 — Letostroy / 547-ma low-rise house neighbourhood (Vasil Levski west).

What the shared ground modules do not grow here:
  * worn dirt / gravel paths from every front door towards the pavement,
    stopping short of the garden fence line (no mapped footway crosses the
    fence, so there is no gate — the path reads as leading to one);
  * clotheslines in a few side alleys between neighbouring houses;
  * a bench or two under the street trees by the pavement (place()).
lod 1: nothing — the budget goes to lod 0, where the paths are actually seen.

Standalone on purpose (docs/CONTRACT.md): helpers are copied, not imported.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points, unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks.build import arch_of

PATH_DZ = 0.08            # above yard 0.06, below pavement 0.13 — no flicker
PATH_STEP = 3.0           # drape grid
FENCE_BUF = 0.35          # paths stop this far short of a garden fence line
MAX_REACH = 34.0          # longest door-to-pavement path (m)
MIN_PIECE = 3.5           # m², smaller bits are not worth a path
CLOTH_H = 2.35            # clothesline wire height
N_LINES = 3               # clotheslines in the whole cell
N_BENCH = 4               # benches by the pavement
WOOD = ("#8b765e", "#98826a", "#7a6650")
CLOTH = ("#d8d4c6", "#c9cdd2", "#b9c2b0", "#d6c8b4", "#aab4bd", "#c4b8a4")


def _polys(g):
    """Every polygon of any shapely geometry."""
    if g is None or g.is_empty: return []
    if g.geom_type == "Polygon": return [g]
    return [q for part in getattr(g, "geoms", []) for q in _polys(part)]


def _fence_corridor(cell, sf, hp):
    """The garden-fence line barriers.py grows along pavement-side yard edges,
    buffered, so the dirt paths stop where the (gate-less) fence stands."""
    yards, pav = sf.get("yard"), sf.get("pavement")
    if yards is None or pav is None: return None
    pb = pav.buffer(0.9)
    segs = []
    for y in _polys(yards):
        if y.area < 60 or not any(y.distance(h) < 14 for h in hp): continue
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString": continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0:
                    segs.append(LineString([p, q]))
    if not segs: return None
    return unary_union(segs).buffer(FENCE_BUF)


def _door_point(b, me):
    """Where house.py actually puts the door: middle bay of the main edge."""
    ring = b.ring
    p, q = ring[me["i"]], ring[(me["i"] + 1) % len(ring)]
    L = math.dist(p, q)
    if L < 1.2: return None
    area = Polygon(ring).area
    n = max(1, round(L / (3.4 + .8 * min(1, max(0, (area - 160) / 120)))))
    s = L / n
    u = (n // 2 + .5) * s                              # door centre along the wall
    return (p[0] + (q[0] - p[0]) * u / L, p[1] + (q[1] - p[1]) * u / L)


def _paths(cell, m, r, houses, clip, open_ground, target):
    """Worn dirt path from each front door to the nearest pavement/road edge."""
    n = 0
    for b in houses:
        me = b.main_edge()
        if not me or me.get("len", 0) < 2.0: continue
        door = _door_point(b, me)
        if door is None: continue
        nx, ny = me["normal"]
        start = (door[0] + nx * .45, door[1] + ny * .45)
        tp = nearest_points(Point(start), target)[1]
        d = math.dist(start, (tp.x, tp.y))
        if d < 2.5 or d > MAX_REACH: continue
        dx, dy = (tp.x - start[0]) / d, (tp.y - start[1]) / d
        line = LineString([start, (start[0] + dx * (d + .6), start[1] + dy * (d + .6))])
        # open ground FIRST, clip second: mapped yards can overhang the carriageway
        # at the cell edge, and clipping first would let that overlap survive.
        piece = line.buffer(r.uniform(.45, .62), cap_style=1).intersection(open_ground).difference(clip)
        for g in _polys(piece):
            if g.area < MIN_PIECE: continue
            m.drape("gravel" if r.random() < .22 else "soil", g, PATH_DZ, PATH_STEP)
            n += 1
    return n


def _clothesline(m, pa, pb, r):
    """Two wooden posts across the gap, a sagging wire, a couple of cloths."""
    g = math.dist((pa.x, pa.y), (pb.x, pb.y))
    dx, dy = (pb.x - pa.x) / g, (pb.y - pa.y) / g
    za, zb = ground(pa.x, pa.y), ground(pb.x, pb.y)
    wc = r.choice(WOOD)
    ends = []
    for (px, py, pz) in ((pa.x + dx * .3, pa.y + dy * .3, za), (pb.x - dx * .3, pb.y - dy * .3, zb)):
        m.box("wood", (px, py, pz + 1.25), (.08, .08, 2.5), 0, wc)
        ends.append((px, py, pz + CLOTH_H))
    (ax, ay, az), (bx, by, bz) = ends
    zm = (az + bz) / 2 - .14
    m.tube("metal_dark", [(ax, ay, az), ((ax + bx) / 2, (ay + by) / 2, zm), (bx, by, bz)], .012, 4, "#5c6165")
    def at(t):                                          # point on the sagging wire
        x = ax + (bx - ax) * t; y = ay + (by - ay) * t
        z = az + (zm - az) * (t / .5) if t < .5 else zm + (bz - zm) * ((t - .5) / .5)
        return x, y, z
    for t in r.sample([.22, .38, .55, .72, .85], r.randrange(2, 4)):
        x, y, z = at(t)
        wd, ln = r.uniform(.45, .75), r.uniform(.5, .85)
        a = math.radians(r.choice((0, 0, 25, -35, 90)))
        ux, uy = math.cos(a) * wd / 2, math.sin(a) * wd / 2
        c = r.choice(CLOTH)
        p1, p2, p3, p4 = (x - ux, y - uy, z - .02), (x + ux, y + uy, z - .02), (x + ux, y + uy, z - ln), (x - ux, y - uy, z - ln)
        m.quad("fabric", p1, p2, p3, p4, c)             # double-sided: laundry is seen from both sides
        m.quad("fabric", p4, p3, p2, p1, c)


def _clotheslines(cell, m, r, hp):
    """Up to N_LINES lines in the side gaps between neighbouring houses."""
    cand = []
    for i in range(len(hp)):
        for j in range(i + 1, len(hp)):
            if hp[i].distance(hp[j]) > 3.4: continue
            pa, pb = nearest_points(hp[i], hp[j])
            g = math.dist((pa.x, pa.y), (pb.x, pb.y))
            if g < 1.1: continue
            cand.append((pa, pb))
    r.shuffle(cand)
    from ks import roads as R
    placed = []
    for pa, pb in cand:
        if len(placed) >= N_LINES: break
        mx, my = (pa.x + pb.x) / 2, (pa.y + pb.y) / 2
        if R.in_lane(mx, my, .3): continue
        if any(math.dist((mx, my), q) < 30 for q in placed): continue
        placed.append((mx, my))
        _clothesline(m, pa, pb, r)


def build(cell, m, lod):
    if lod: return                                          # lod 1: nothing, budget kept for lod 0
    sf = surfaces(cell)
    allb = D.in_cell("buildings", cell)
    houses = [b for b in allb if arch_of(b) == "house"]
    if not houses: return
    r = rng(cell, "details")
    hp = [Polygon(b.ring) for b in houses]
    blocked = unary_union([Polygon(b.ring) for b in allb])
    hard = unary_union([g for g in (sf.get("carriageway"), sf.get("pavement"), sf.get("path_paved"))
                        if g is not None and not g.is_empty])
    open_ground = unary_union([g for g in (sf.get("yard"), sf.get("grass")) if g is not None and not g.is_empty])
    fences = _fence_corridor(cell, sf, hp)
    clip = unary_union([blocked, hard] + ([fences] if fences is not None else []))
    _paths(cell, m, r, houses, clip, open_ground, hard)
    _clotheslines(cell, m, r, hp)


def place(cell):
    """Benches under the street trees, a couple of metres off the pavement."""
    sf = surfaces(cell)
    pav = sf.get("pavement")
    if pav is None: return
    hard = unary_union([g for g in (pav, sf.get("path_paved")) if g is not None and not g.is_empty])
    from ks import roads as R
    r = rng(cell, "benches")
    cand = []
    for p in D.points.get("tree", []):
        if p["cell"] != cell: continue
        x, y = p["x"], p["y"]
        if R.in_lane(x, y, .5): continue
        tp = nearest_points(Point(x, y), hard)[1]
        d = math.dist((x, y), (tp.x, tp.y))
        if not 2.0 < d < 14.0: continue
        cand.append((x, y, tp.x, tp.y, d))
    r.shuffle(cand)
    used, n = [], 0
    for x, y, px, py, d in cand:
        if n >= N_BENCH: break
        if any(math.dist((x, y), q) < 45 for q in used): continue
        bx, by = x + (px - x) * 1.8 / d, y + (py - y) * 1.8 / d
        if R.in_lane(bx, by, .25):
            q = R.push_out(bx, by, .55)
            if q is None: continue
            bx, by = q
        used.append((bx, by)); n += 1
        z = ground(bx, by) + (.13 if shapely.contains(pav, Point(bx, by)) else .06)
        rot = math.degrees(math.atan2(py - by, px - bx)) + r.uniform(-6, 6)
        yield ("furniture/bench" if r.random() < .6 else "furniture/bench_iron",
               round(bx, 2), round(by, 2), round(z, 2), round(rot, 1), round(r.uniform(.95, 1.05), 3))