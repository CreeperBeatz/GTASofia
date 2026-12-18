"""c10_04 - the Борово blocks south of бул. България: worn paths and forecourts
between the panels and the service lanes, a dirt foot through the little park
by the bench cluster, bins and a bench by the two playgrounds."""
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

PARK_WALK = [((266, -729), (269, -716), (268, -706), (274, -699), (283, -694)),
             ((266, -729), (259, -721), (255, -712))]


def _masks(cell):
    sf = surfaces(cell)
    g = lambda keys: unary_union([sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]) or shapely.Polygon()
    return g(SOFT), g(HARD), cell_box(cell).buffer(2.0)


def _along(p0, p1, t):
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    f = min(1.0, max(0.0, t / max(L, .1)))
    return p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f


def _entrances(cell):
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


def build(cell, m, lod):
    soft, hard, box = _masks(cell)
    roads = [(LineString(r["pts"]), r) for r in D.in_cell("roads", cell) if len(r["pts"]) > 1]
    step = 4 if lod == 0 else 8
    for x, y, nx, ny, ang, bid in _entrances(cell):
        r = rng(bid, round(x, 1), round(y, 1), "ent")
        best = min(roads, key=lambda t: Point(x, y).distance(t[0]))
        q = nearest_points(Point(x, y), best[0])[1]
        d = math.hypot(q.x - x, q.y - y)
        if not (2.5 < d < 45): continue
        sx, sy = x + nx * .35, y + ny * .35
        corridor = LineString([(sx, sy), (q.x, q.y)]).buffer(1.15)
        path = corridor.intersection(soft).difference(hard).intersection(box)
        if path.area > 5:
            m.drape("gravel" if r.random() < .22 else "soil", path, PATH_DZ, step)
        cx, cy = x + nx * 1.5, y + ny * 1.5
        a = math.radians(ang)
        ux, uy = math.cos(a), math.sin(a)
        fore = shapely.Polygon([(cx - ux * 2.3 - nx * 1.25, cy - uy * 2.3 - ny * 1.25),
                                (cx + ux * 2.3 - nx * 1.25, cy + uy * 2.3 - ny * 1.25),
                                (cx + ux * 2.3 + nx * 1.25, cy + uy * 2.3 + ny * 1.25),
                                (cx - ux * 2.3 + nx * 1.25, cy - uy * 2.3 + ny * 1.25)])
        fore = fore.intersection(soft).difference(hard).intersection(box)
        if fore.area > 2:
            m.drape("paving", fore, FORE_DZ, 2)
    # worn foot through the park between the blocks
    for pts in PARK_WALK:
        r = rng("park", pts[0])
        corridor = LineString(pts).buffer(1.35)
        path = corridor.intersection(soft).difference(hard).intersection(box)
        if path.area > 5:
            m.drape("soil" if r.random() < .7 else "gravel", path, PATH_DZ, step)


_SF = {}
def _ok(cell, x, y):
    if _SF.get(cell) is None:
        sf = surfaces(cell)
        _SF[cell] = unary_union([sf[k] for k in ("building", "cut", "carriageway", "tram_bed", "water")
                                 if sf.get(k) is not None])
    if _SF[cell].contains(Point(x, y)) or RO.in_lane(x, y, .35): return False
    return cell_box(cell).buffer(-1).contains(Point(x, y))


def place(cell):
    # bins and a bench where the park foot crosses the bench cluster
    for x, y, rot, name, dz in ((265.5, -711, 35, "furniture/bin_steel", .06),
                                (271, -720, 200, "furniture/bin_steel", .06),
                                (263.5, -704, 60, "furniture/bench", .06),
                                (277, -694, 120, "furniture/bin_steel", .06)):
        if _ok(cell, x, y):
            yield name, x, y, float(ground(x, y)) + dz, rot, 1.0
    # a bench + bin by the small playground SE of the blocks
    for px, py in ((317, -737), (213, -658)):
        for ang in range(0, 360, 45):
            a = math.radians(ang)
            bx, by = px + math.cos(a) * 12, py + math.sin(a) * 12
            if not _ok(cell, bx, by): continue
            yield "furniture/bench", bx, by, float(ground(bx, by)) + .06, math.degrees(math.atan2(py - by, px - bx)), 1.0
            yield "furniture/bin_steel", bx + 2.0, by + .5, float(ground(bx, by)) + .06, 0, 1.0
            break