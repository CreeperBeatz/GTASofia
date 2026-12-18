"""c48_02 - the wooded edge: a two floor house with a yard of its own, the
Rompetrol forecourt and the track into the wood. The ground module lays the wood
floor and the parking; this file gives the house its plot: the worn track from the
apron edge into the wood, a fruit tree and shrubs in the plot, and the bench, bin
and picnic table where people actually stand.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- what a worn track looks like here -----------------------------------------
GRAVEL = ("#c9c4ba", "#bfbab0", "#b5b0a6", "#ccc7bd")
GRAVEL_DZ = .125         # above every dry-grass / litter patch the ground lays
TRACK_W = (1.3, 1.8)

# surface heights above terrain, as in the ground modules
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "playground": .06, "pitch": .06, "flowerbed": .06,
       "grass": .06, "wood": .06, "yard": .06, "bare": .06, "industrial": .06,
       "parking": 0.0}
_ORDER = ("building", "carriageway", "parking", "path_paved", "pavement", "cycleway",
          "steps", "playground", "pitch", "path_unpaved", "water", "wood", "grass",
          "flowerbed", "yard", "bare", "industrial")


def _union(sf, *keys):
    gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(gs) if gs else shapely.Polygon()


def _cls(x, y, sf):
    for k in _ORDER:
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return k
    return None


def _z(x, y, sf):
    return ground(x, y) + _DZ.get(_cls(x, y, sf) or "grass", .06)


def _lines(g):
    if g.is_empty: return []
    gs = g.geoms if hasattr(g, "geoms") else [g]
    return [q for q in gs if q.geom_type == "LineString"]


def _worn(s, r, w):
    """A ragged-edged worn strip along a line: the width breathes +-35 cm so the
    edges are not a ruler line."""
    n = max(2, int(s.length / 2.0))
    pts = [s.interpolate(i / n, normalized=True) for i in range(n + 1)]
    left, right = [], []
    for i, p in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, n)]
        dx, dy = b.x - a.x, b.y - a.y
        L = math.hypot(dx, dy) or 1.0
        half = w / 2 * (1.0 + r.uniform(-.35, .35))
        left.append((p.x - dy / L * half, p.y + dx / L * half))
        right.append((p.x + dy / L * half, p.y - dx / L * half))
    return Polygon(left + right[::-1])


def _tracks(m, cell, doors, dests, r):
    """Worn gravel tracks from the house towards the wood path. Only where feet
    could have left the paved apron: paving and yard concrete are subtracted."""
    sf = surfaces(cell)
    bx = cell_box(cell)
    paved = _union(sf, "path_paved", "pavement")
    forb = _union(sf, "building", "carriageway", "parking", "playground", "pitch",
                  "water", "pavement", "path_paved", "steps", "yard", "industrial")
    for (x0, y0) in doors:
        for d, tx, ty in sorted((math.hypot(tx - x0, ty - y0), tx, ty) for tx, ty in dests):
            if d > 40 or d < 4: continue
            line = LineString([(x0, y0), (tx, ty)])
            seg = _lines(line.difference(paved)) if not paved.is_empty else [line]
            for s in seg:
                if s.length < 3: continue
                dx, dy = s.coords[-1][0] - s.coords[0][0], s.coords[-1][1] - s.coords[0][1]
                L = math.hypot(dx, dy) or 1.0
                j = r.uniform(-.10, .10) * L
                mx, my = (s.coords[0][0] + s.coords[-1][0]) / 2, (s.coords[0][1] + s.coords[-1][1]) / 2
                path = LineString([s.coords[0], (mx - dy / L * j, my + dx / L * j), s.coords[-1]])
                g = _worn(path, r, r.uniform(*TRACK_W)).intersection(bx).difference(forb)
                for p in (g.geoms if g.geom_type.startswith("Multi") else [g]):
                    if p.geom_type == "Polygon" and p.area > 1.5:
                        m.drape("gravel", p, GRAVEL_DZ, 2, r.choice(GRAVEL))
                break


def build(cell, m, lod):
    if lod >= 1: return
    r = rng(cell, "plot")
    # the worn track between the house and the track into the wood
    house = D.by_id["m2786418895"]
    ring = house["ring"]
    door = min(ring, key=lambda p: math.hypot(p[0] - 7875.0, p[1] + 1105.0))
    # the wood starts at the east edge of the apron; the grass pocket lies north
    _tracks(m, cell, [(door[0], door[1])], [(7898.0, -1116.0), (7884.0, -1090.0)], r)


def place(cell):
    """Fruit tree and shrubs in the plot; bench, bin and a picnic table by the wood."""
    sf = surfaces(cell)
    r = rng(cell, "props")
    house = Polygon(D.by_id["m2786418895"]["ring"])
    hx0, hy0, hx1, hy1 = house.bounds
    spots = []
    gx = hx0 - 4.0
    while gx < hx1 + 4.0:
        gy = hy0 - 4.0
        while gy < hy1 + 4.0:
            if _cls(gx, gy, sf) in ("grass", "yard", "bare", "wood") \
                    and not house.buffer(2.5).contains(Point(gx, gy)) \
                    and not R.in_lane(gx, gy, .4):
                spots.append((gx, gy, house.distance(Point(gx, gy))))
            gy += 1.4
        gx += 1.4
    spots.sort(key=lambda s: (-s[2], s[0], s[1]))          # farthest from the house first
    chosen = []
    for s in spots:
        if all(math.hypot(s[0] - c[0], s[1] - c[1]) > 3.5 for c in chosen):
            chosen.append(s)
        if len(chosen) == 3: break
    for i, (x, y, _d) in enumerate(chosen):
        if i == 0:
            yield "trees/fruit", x, y, ground(x, y) + .06, r.uniform(0, 360), .85 + .2 * r.random()
        else:
            yield "trees/shrub", x, y, ground(x, y) + .06, r.uniform(0, 360), .8 + .4 * r.random()
    # bench and bin at the edge of the plot, towards the parking and the wood
    for (x, y) in ((7866.5, -1114.0), (7869.0, -1097.0), (7863.0, -1114.5)):
        if _cls(x, y, sf) not in ("building", "carriageway", "parking", "path_paved",
                                  "pavement", "path_unpaved") and not R.in_lane(x, y, .3):
            rot = math.degrees(math.atan2(-1063.0 - y, 7895.0 - x))     # towards the forecourt
            yield "furniture/bench", x, y, _z(x, y, sf), rot, 1.0
            yield "furniture/bin_steel", x + 1.1, y + .4, _z(x + 1.1, y + .4, sf), rot, 1.0
            break
    # a picnic table at the edge of the wood track
    for (x, y) in ((7892.0, -1107.0), (7890.5, -1104.0), (7886.0, -1097.0), (7884.0, -1090.0)):
        if _cls(x, y, sf) in ("wood", "grass", "yard", "bare") and not R.in_lane(x, y, .3):
            yield "furniture/picnic_table", x, y, ground(x, y) + .06, r.uniform(0, 180), 1.0
            break