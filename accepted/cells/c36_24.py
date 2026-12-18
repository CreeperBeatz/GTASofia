"""c36_24 (Сухата река: the long slabs бл. 139 / 140 / 141, three kindergartens, the little
park by Баба Вида, village rows): desire lines to the slab entrances, benches under the
trees, a gravel walk through the park, low fences at the kindergartens, garden walls."""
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
FENCE_H = 1.15         # kindergarten yard fence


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


def _fence(m, r, bad, box, p, q, h=FENCE_H):
    """steel-tube yard fence: posts every 2.5 m, two rails"""
    g = LineString([p, q])
    if g.length < 1:
        return
    n = max(1, int(g.length / 2.5))
    prev = None
    for i in range(n + 1):
        pt = g.interpolate(g.length * i / n)
        if prev is not None:
            for hh in (.55, h - .12):
                m.tube("metal", [(prev[0], prev[1], prev[2] + hh), (pt.x, pt.y, ground(pt.x, pt.y) + hh)], .016, 4, color="#6f7275")
        z = ground(pt.x, pt.y)
        m.tube("metal_dark", [(pt.x, pt.y, z - .05), (pt.x, pt.y, z + h)], .025, 5, color="#54585b")
        prev = (pt.x, pt.y, z)


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    bad = _bad(cell)
    box = cell_box(cell).buffer(1.0)
    r = rng(cell, "c36_24")

    vatah = LineString([(5266, 3340), (5321, 3332), (5371, 3325), (5417, 3318), (5504, 3317), (5600, 3316)])
    baba = LineString([(5516, 3231), (5516, 3276), (5518, 3317), (5524, 3400)])

    # ---- desire lines from Ангел войвода up to the three long slabs
    slabs = {b["id"]: b for b in D.in_cell("buildings", cell)
             if b["id"] in ("w166928271", "w166928344", "w166928379")}
    for sid, p in (("w166928271", (5440, 3318)), ("w166928344", (5536, 3317)), ("w166928379", (5580, 3317))):
        b = slabs.get(sid)
        if b is None:
            continue
        c = Point(b["centre"])
        q = nearest_points(LineString([p, (c.x, c.y)]), b.poly())[1]
        _trail(m, bad, box, p, (q.x, q.y), w=1.8)

    # ---- village rows along Ангел войвода and Баба Вида
    for b in D.in_cell("buildings", cell):
        if b["id"] not in ("w315687280", "w315687266", "m2558423302", "w189368890"):
            continue
        road = vatah if b["centre"][1] < 3360 else baba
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

    # ---- the park east of Баба Вида: gravel walk with benches on it
    pk = None
    for a in D.in_cell("areas", cell):
        if a.get("kind") == "leisure=park":
            pk = shapely.Polygon(a["ring"])
    if pk is None:
        pk = sbox(5522, 3272, 5600, 3315)
    walk = LineString([(5524, 3293), (5540, 3288), (5560, 3292), (5580, 3298), (5598, 3302)]).buffer(1.1, cap_style=2, join_style=2)
    _pad(m, bad, box, walk.intersection(pk), "gravel", .05)

    # ---- kindergarten yard: low steel fence along the mapped area, gate to the south
    for a in D.in_cell("areas", cell):
        if a.get("kind") != "amenity=kindergarten":
            continue
        x0, y0, x1, y1 = shapely.Polygon(a["ring"]).bounds
        x0, x1 = max(x0, 5402), min(x1, 5598)
        y0, y1 = max(y0, 3202), min(y1, 3398)
        gx = (x0 + x1) / 2
        if all(not bad.contains(Point(x, y)) for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))):
            _fence(m, r, bad, box, (x0, y0), (gx - 1.5, y0))       # south edge with a gate gap
            _fence(m, r, bad, box, (gx + 1.5, y0), (x1, y0))
            _fence(m, r, bad, box, (x0, y0), (x0, y1))             # west
            _fence(m, r, bad, box, (x1, y0), (x1, y1))             # east


def place(cell):
    sf = _sf(cell)
    r = rng(cell, "c36_24p")
    out = []
    trees = [p for p in D.points.get("tree", ()) if p["cell"] == cell]
    for p in trees:
        if len(out) >= 14:
            break
        if r.random() > .35:
            continue
        x, y = p["x"], p["y"]
        a = r.uniform(0, 360)
        bx2, by2 = x + math.cos(math.radians(a)) * 1.6, y + math.sin(math.radians(a)) * 1.6
        c = _cls(sf, bx2, by2)
        if not _free(sf, bx2, by2) or c not in ("grass", "pavement", "path_paved", "yard", "wood"):
            continue
        z = ground(bx2, by2) + _DZ.get(c, .06)
        rot = math.degrees(math.atan2(y - by2, x - bx2)) + 180
        out.append(("furniture/bench_iron" if r.random() < .5 else "furniture/bench",
                    bx2, by2, z, rot, .95 + .1 * r.random()))
    # benches along the park walk, picnic table at its east end
    for x, y, rot in ((5544, 3290, 90), (5566, 3294, 90), (5588, 3300, 90)):
        c = _cls(sf, x, y)
        if _free(sf, x, y):
            out.append(("furniture/bench", x, y, ground(x, y) + _DZ.get(c, .06), rot, 1.0))
    c = _cls(sf, 5594, 3296)
    if _free(sf, 5594, 3296):
        out.append(("furniture/picnic_table", 5594, 3296, ground(5594, 3296) + _DZ.get(c, .06), 20, 1.0))
    return out