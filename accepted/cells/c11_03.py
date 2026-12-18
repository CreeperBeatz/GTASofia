"""c11_03 - ж.к. Гоце Делчев: worn paths and forecourts between the panel blocks
and the residential lanes, benches by the two playgrounds, bins by the paths.
The blocks stand diagonally SW-NE; every staircase entrance gets a small paved
forecourt and a worn dirt path to the nearest lane (the classic 90s courtyard)."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

SOFT = ("grass", "yard", "bare", "path_unpaved", "path_paved", "pavement", "cycleway")
HARD = ("building", "cut", "carriageway", "tram_bed", "water", "parking", "pitch",
        "playground", "steps", "industrial")
PATH_DZ, FORE_DZ = .09, .14


def _masks(cell):
    sf = surfaces(cell)
    g = lambda keys: unary_union([sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]) or shapely.Polygon()
    return g(SOFT), g(HARD), cell_box(cell).buffer(2.0)


def _entrances(cell):
    """(x, y, outward nx, ny, wall angle deg, bid) of every mapped entrance."""
    out = []
    for b in D.buildings:
        if b.cell != cell: continue
        ring = b["ring"]
        for en in (b.get("entrances") or []):
            i = en["edge"] % len(ring)
            e = b["edges"][i]
            if e.get("party", 0) > .5: continue
            x, y = _along(ring[i], ring[(i + 1) % len(ring)], en.get("at", 0.0))
            out.append((x, y, e["normal"][0], e["normal"][1],
                        math.degrees(math.atan2(ring[(i + 1) % len(ring)][1] - ring[i][1],
                                                ring[(i + 1) % len(ring)][0] - ring[i][0])), b.id))
    return out


def _along(p0, p1, t):
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    f = min(1.0, max(0.0, t / max(L, .1)))
    return p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f


def _targets(cell):
    return [(LineString(r["pts"]), r) for r in D.in_cell("roads", cell) if len(r["pts"]) > 1]


def build(cell, m, lod):
    soft, hard, box = _masks(cell)
    roads = _targets(cell)
    step = 4 if lod == 0 else 8
    for x, y, nx, ny, ang, bid in _entrances(cell):
        r = rng(bid, round(x, 1), round(y, 1), "ent")
        # nearest mapped road to walk to
        best = min(roads, key=lambda t: Point(x, y).distance(t[0]))
        q = nearest_points(Point(x, y), best[0])[1]
        d = math.hypot(q.x - x, q.y - y)
        if not (2.5 < d < 45): continue
        sx, sy = x + nx * .35, y + ny * .35
        corridor = LineString([(sx, sy), (q.x, q.y)]).buffer(1.15)
        path = corridor.intersection(soft).difference(hard).intersection(box)
        if path.area > 5:
            m.drape("gravel" if r.random() < .22 else "soil", path, PATH_DZ, step)
        # paved forecourt hugging the wall under the staircase
        cx, cy = x + nx * 1.5, y + ny * 1.5
        a = math.radians(ang)
        ux, uy = math.cos(a), math.sin(a)          # along the wall
        fore = shapely.Polygon([(cx - ux * 2.3 - nx * 1.25, cy - uy * 2.3 - ny * 1.25),
                                (cx + ux * 2.3 - nx * 1.25, cy + uy * 2.3 - ny * 1.25),
                                (cx + ux * 2.3 + nx * 1.25, cy + uy * 2.3 + ny * 1.25),
                                (cx - ux * 2.3 + nx * 1.25, cy - uy * 2.3 + ny * 1.25)])
        fore = fore.intersection(soft).difference(hard).intersection(box)
        if fore.area > 2:
            m.drape("paving", fore, FORE_DZ, 2)
    # small courtyard playgrounds on the two mapped playground points
    for px, py in PLAY:
        r = rng(px, py, "play")
        pad = Point(px, py).buffer(8.5, resolution=2).intersection(soft).difference(hard).intersection(box)
        if pad.area > 20:
            m.drape("gravel", pad, .09, step)
            for k in range(3):                                   # a few worn patches
                a = r.uniform(0, 2 * math.pi)
                m.drape("soil", Point(px + math.cos(a) * 4, py + math.sin(a) * 4).buffer(1.5), .10, step)


PLAY = ((482, -874), (515, -819))          # mapped playground points without an area


def _benches(cell):
    """bench, bin spots: beside the playgrounds, by the brick block."""
    out = []
    for px, py in PLAY:
        placed = 0
        for ang in range(0, 360, 45):
            a = math.radians(ang)
            bx, by = px + math.cos(a) * 11, py + math.sin(a) * 11
            if not _ok(cell, bx, by): continue
            out.append((bx, by, math.degrees(math.atan2(py - by, px - bx)), "furniture/bench"))
            out.append((bx + 2.2, by + .6, 0, "furniture/bin_steel"))
            placed += 1
            if placed >= 2: break
    # two benches by the old brick block m109 (489,-851), facing it
    for bx, by in ((482, -846), (496, -845)):
        if _ok(cell, bx, by):
            out.append((bx, by, math.degrees(math.atan2(-851 - by, 489 - bx)), "furniture/bench"))
    out.append((520, -848, 15, "furniture/bench_iron"))
    return out


_SF = {}
def _ok(cell, x, y):
    if _SF.get(cell) is None:
        sf = surfaces(cell)
        _SF[cell] = (unary_union([sf[k] for k in ("building", "cut", "carriageway", "tram_bed", "water")
                                  if sf.get(k) is not None]),
                     unary_union([sf[k] for k in ("pavement", "path_paved", "path_unpaved", "cycleway", "steps")
                                  if sf.get(k) is not None]))
    block, pave = _SF[cell]
    p = Point(x, y)
    if block.contains(p) or RO.in_lane(x, y, .35): return False
    if not cell_box(cell).buffer(-1).contains(p): return False
    return True


def place(cell):
    for x, y, rot, name in _benches(cell):
        z = float(ground(x, y)) + .06
        yield name, x, y, z, rot, 1.0
    for px, py in PLAY:                                          # equipment on the pads
        r = rng(px, py, "equip")
        z = float(ground(px, py)) + .09
        spots = [("furniture/slide", -3.2, 1.5, 20), ("furniture/swing", 3.0, -2.0, 190),
                 ("furniture/climbing_frame", 1.5, 4.0, 90)]
        for name, dx, dy, rot in spots:
            x, y = px + dx, py + dy
            if not _ok(cell, x, y): continue
            yield name, x, y, z, rot + r.uniform(-14, 14), 1.0