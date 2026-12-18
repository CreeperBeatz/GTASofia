"""c35_24 (Сухата река: бл. 15 / 15А / 67 / 68 / 128А, the 2000s flats along Дончо Ватах,
ДКЦ 23 and the last village rows): worn desire lines, clinic forecourt with benches and
bike racks, gravel aprons in front of the garages, garden walls in the old houses."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

BLOCK = ("building", "carriageway", "tram_bed", "water", "cut")
WALK = ("grass", "yard", "bare", "path_unpaved", "path_paved", "pavement", "wood", "flowerbed")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06, "bare": .06}
WALL_C = ("#d8cfba", "#cfc6b0", "#e0d8c6", "#d3c7ac")
CAP_C = "#bdb9b1"
WALL_H = 0.72
WALL_T = 0.14
GATE_W = 2.4


def _sf(cell):
    bx = cell_box(cell)
    return {k: (g.intersection(bx) if g is not None else None) for k, g in surfaces(cell).items()}


def _cls(sf, x, y):
    p = Point(x, y)
    for k in WALK + BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, p):
            return k
    return None


def _free(sf, x, y):
    if RO.in_lane(x, y, .35):
        return False
    return _cls(sf, x, y) in WALK


def _bad(cell):
    near = cell_box(cell).buffer(35)
    bs = unary_union([b.poly() for b in D.buildings if b.poly().intersects(near)] or [])
    lane = unary_union([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                        for r in RO.drivable()
                        if not r.get("tunnel") and not r.get("bridge") and RO.line(r).intersects(near)] or [])
    return unary_union([bs, lane])


def _parts(g, bad, box):
    g = g.intersection(box).difference(bad).buffer(-.005)   # shrink: off the exact lane boundary
    return [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > .3]


def _trail(m, bad, box, p, q, w=1.7):
    for g in _parts(LineString([p, q]).buffer(w / 2, cap_style=2, join_style=2), bad, box):
        m.drape("soil", g, .085, 2)


def _pad(m, bad, box, g, mat, dz):
    for p in _parts(g, bad, box):
        m.drape(mat, p, dz, 2)


def _gwall(m, r, bad, box, cx, cy, ang, L):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    seg = (L - GATE_W) / 2
    col = WALL_C[r.randrange(len(WALL_C))]
    for sgn in (-1, 1):
        u = sorted((sgn * GATE_W / 2, sgn * (GATE_W / 2 + seg)))
        p = (cx + ca * u[0], cy + sa * u[0])
        q = (cx + ca * u[1], cy + sa * u[1])
        for g in _parts(LineString([p, q]).buffer(WALL_T / 2, cap_style=2), bad, box):
            x0, y0, x1, y1 = g.bounds
            z0 = min(ground(x0, y0), ground(x1, y1)) - .1
            z1 = max(ground(x0, y0), ground(x1, y1)) + WALL_H
            m.prism("plaster", list(g.exterior.coords)[:-1], z0, z1 - .07, color=col)
            for cg in _parts(g.buffer(.03), bad, box):      # cap: also kept off lanes
                m.prism("concrete", list(cg.exterior.coords)[:-1], z1 - .07, z1, color=CAP_C)


def _line(m, x, y, ang, L, h=2.0):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ends = []
    for sgn in (-1, 1):
        px, py = x + ca * sgn * L / 2, y + sa * sgn * L / 2
        z = ground(px, py)
        m.tube("metal_dark", [(px, py, z - .05), (px, py, z + h)], .03, 6, color="#4c4f52")
        ends.append((px, py, z))
    m.tube("metal", [(ends[0][0], ends[0][1], ends[0][2] + h - .02),
                     (x, y, (ends[0][2] + ends[1][2]) / 2 + h - .18),
                     (ends[1][0], ends[1][1], ends[1][2] + h - .02)], .008, 4, color="#84878a")


def _village(m, r, bad, box, ids, road):
    """garden wall + gate + dirt path + clothes line for the old house rows"""
    for b in D.buildings:
        if b["cell"] != "c35_24" or b["id"] not in ids:
            continue
        c = Point(b["centre"])
        loc = road.project(c)
        rp = road.interpolate(loc)
        d = math.dist((c.x, c.y), (rp.x, rp.y))
        if d < 6 or d > 24:
            continue
        q2 = road.interpolate(min(loc + 1, road.length))
        ang = math.degrees(math.atan2(q2.y - rp.y, q2.x - rp.x))
        off = 5.2
        ux, uy = (c.x - rp.x) / d, (c.y - rp.y) / d
        wx, wy = rp.x + ux * off, rp.y + uy * off
        _gwall(m, r, bad, box, wx, wy, ang, min(b["box"][0] + 4, 11))
        _trail(m, bad, box, (wx, wy), (c.x, c.y), w=1.5)
        mid = ((wx + c.x) / 2, (wy + c.y) / 2)
        ca, sa = math.cos(math.radians(ang + 90)), math.sin(math.radians(ang + 90))
        poles = [(mid[0] + ca * s * 2.5, mid[1] + sa * s * 2.5) for s in (-1, 1)]
        if r.random() < .6 and all(box.contains(Point(*p)) and not bad.contains(Point(*p)) for p in poles + [mid]):
            _line(m, mid[0], mid[1], ang + 90, 5.0)


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    bad = _bad(cell)
    box = cell_box(cell).buffer(1.0)
    r = rng(cell, "c35_24")

    vatah = LineString([(5420, 3241), (5340, 3254), (5262, 3267), (5198, 3278)])
    klisura_n = LineString([(5258, 3347), (5226, 3376), (5198, 3398)])

    # ---- the last village rows along Дончо Ватах
    _village(m, r, bad, box,
             ("w191045502", "w191045500", "w191045507", "w191045498", "w191045508"), vatah)
    _village(m, r, bad, box, ("w315690932",), klisura_n)

    # ---- desire lines: footways to the block entrances
    targets = {"w166930860": (5271, 3330), "w166928512": (5277, 3406),
               "w166928513": (5291, 3419), "w191045506": (5321, 3332)}
    for b in D.in_cell("buildings", cell):
        t = targets.get(b["id"])
        if t is None:
            continue
        c = Point(b["centre"])
        q = nearest_points(LineString([t, (c.x, c.y)]), b.poly())[1]
        _trail(m, bad, box, t, (q.x, q.y), w=1.8)
    # worn line from the bus stop down the Clinic front
    _trail(m, bad, box, (5271, 3330), (5290, 3316), w=1.6)

    # ---- ДКЦ 23: paved landing at the west door and a footpath to the Klisura kerb
    clinic = [b for b in D.in_cell("buildings", cell) if b["id"] == "w45669743"]
    if clinic:
        _pad(m, bad, box, sbox(5278.5, 3295.3, 5283.5, 3299.3), "paving_slab", .15)
        _pad(m, bad, box, LineString([(5279.5, 3297.2), (5274, 3296.6), (5270.3, 3296.2)]).buffer(1.3, cap_style=2, join_style=2), "paving_slab", .15)

    # ---- gravel aprons in front of the two garage rows
    for b in D.in_cell("buildings", cell):
        if b["id"] in ("w435710830", "w435710839"):
            c = Point(b["centre"])
            _pad(m, bad, box, sbox(c.x - 12, c.y - 11, c.x + 12, c.y - 4), "gravel", .05)


def place(cell):
    sf = _sf(cell)
    r = rng(cell, "c35_24p")
    out = []
    trees = [p for p in D.points.get("tree", ()) if p["cell"] == cell]
    for p in trees:
        if len(out) >= 12:
            break
        if r.random() > .3:
            continue
        x, y = p["x"], p["y"]
        a = r.uniform(0, 360)
        bx2, by2 = x + math.cos(math.radians(a)) * 1.6, y + math.sin(math.radians(a)) * 1.6
        c = _cls(sf, bx2, by2)
        if not _free(sf, bx2, by2) or c not in ("grass", "pavement", "path_paved", "yard"):
            continue
        z = ground(bx2, by2) + _DZ.get(c, .06)
        rot = math.degrees(math.atan2(y - by2, x - bx2)) + 180
        out.append(("furniture/bench_iron" if r.random() < .5 else "furniture/bench",
                    bx2, by2, z, rot, .95 + .1 * r.random()))
    # clinic forecourt: benches and bike racks
    for x, y in ((5290, 3284), (5296, 3284)):
        c = _cls(sf, x, y)
        if _free(sf, x, y):
            out.append(("furniture/bench", x, y, ground(x, y) + _DZ.get(c, .06), 90, 1.0))
    for x, y in ((5284, 3285), (5286, 3285)):
        c = _cls(sf, x, y)
        if _free(sf, x, y):
            out.append(("furniture/bike_rack", x, y, ground(x, y) + _DZ.get(c, .06), r.uniform(0, 180), 1.0))
    return out