"""c42_-9: the infill half of zh.k. Mladost 2 north - the 1971-74 slab row (bl. 232,
233, 234 on Малкият принц / Св. Киприян) behind a yard of 2000s 4-6 storey blocks
(bl. 249-258) with shops along the residential street, garages and a big private
surface car park.

Filled here (lod 0 only): worn desire-lines through the courtyards; clothes lines and
vegetable beds in the two yard corners by the service buildings; lift-barrier gates
at the four mapped lift_gate points (car park and yard entries); benches in the yards
and waste containers at the stairwell doors (place())."""
import math
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "pitch": .06, "flowerbed": .06, "bare": .02}
_WALK = ("grass", "yard", "wood", "path_unpaved", "playground", "pitch")
_CLOTH = ["#b9b3a6", "#8fa0a8", "#c9b896", "#a8603f", "#7d8a92"]


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and g.covers(p):
            return k
    return None


def _ok(sf, x, y):
    c = _cls(sf, x, y)
    return c in _WALK and not R.in_lane(x, y, .3)


def _clear(sf, poly):
    """a whole footprint must sit on walkable ground, not poke into a neighbour"""
    if not poly.is_valid:
        poly = poly.buffer(0)
    for k in ("building", "carriageway", "water", "cut"):
        g = sf.get(k)
        if g is not None and poly.intersects(g):
            return False
    return True


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _worn(m, sf, pts, w=.85):
    line = LineString(pts)
    run = []
    for i in range(int(line.length) + 1):
        p = line.interpolate(min(i, line.length)); x, y = p.x, p.y
        if _ok(sf, x, y):
            run.append((x, y))
        else:
            if len(run) > 3 and _clear(sf, LineString(run).buffer(w / 2, cap_style=2)):
                m.drape("soil", LineString(run).buffer(w / 2, cap_style=2), .015, 3.0)
            run = []
    if len(run) > 3 and _clear(sf, LineString(run).buffer(w / 2, cap_style=2)):
        m.drape("soil", LineString(run).buffer(w / 2, cap_style=2), .015, 3.0)


def _clothesline(m, sf, p, q, r):
    if not (_ok(sf, *p) and _ok(sf, *q)):
        return
    zp, zq = ground(*p), ground(*q)
    for (x, y, z) in (p + (zp,), q + (zq,)):
        m.tube("metal_dark", [(x, y, z), (x, y, z + 1.45)], .035, 6)
    m.tube("metal_dark", [(p[0], p[1], zp + 1.4), (q[0], q[1], zq + 1.4)], .007, 4)
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    for i in range(3):
        t = .22 + .28 * i + r.uniform(-.04, .04)
        cx, cy = p[0] + dx * t, p[1] + dy * t
        cz = zp + (zq - zp) * t
        h, w = r.uniform(.65, .95), r.uniform(.5, .8)
        c0 = (cx - ux * w / 2 - uy * .03, cy - uy * w / 2 + ux * .03)
        c1 = (cx + ux * w / 2 - uy * .03, cy + uy * w / 2 + ux * .03)
        c2 = (cx + ux * w / 2 + uy * .03, cy + uy * w / 2 - ux * .03)
        c3 = (cx - ux * w / 2 + uy * .03, cy - uy * w / 2 - ux * .03)
        if not _clear(sf, Polygon([c0, c1, c2, c3]).buffer(.05)):
            continue
        m.quad("fabric", (c0[0], c0[1], cz + 1.32),
               (c1[0], c1[1], cz + 1.32),
               (c2[0], c2[1], cz + 1.32 - h),
               (c3[0], c3[1], cz + 1.32 - h),
               color=r.choice(_CLOTH))


def _bed(m, sf, x, y, w, h, rot):
    from shapely.geometry import box
    if _ok(sf, x, y) and _clear(sf, box(x - w / 2 - .1, y - h / 2 - .1, x + w / 2 + .1, y + h / 2 + .1)):
        m.box("soil", (x, y, ground(x, y) + .10), (w, h, .16), rot=rot)


def _gate(m, x, y, rot, sf=None):
    """lift barrier: concrete post, striped arm lying horizontal across the entry"""
    sf = sf if sf is not None else surfaces_cell
    c = _cls(sf, x, y)
    if c in ("building", "carriageway", "water", "cut"):
        return
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    if not _clear(sf, LineString([(x, y), (x + 3.8 * cr, y + 3.8 * sr)]).buffer(.25)):
        return
    z = float(ground(x, y))
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    m.box("concrete", (x, y, z + .55), (.32, .32, 1.1), rot=rot)
    for i, col in enumerate(("#b03a2e", "#e8e6df", "#b03a2e", "#e8e6df")):
        u = .35 + i * .85
        m.box("metal", (x + u * cr, y + u * sr, z + .98), (.85, .09, .10), rot=rot, color=col)
    m.box("metal_dark", (x - .5 * cr, y - .5 * sr, z + .98), (.5, .12, .14), rot=rot)


surfaces_cell = None


def build(cell, m, lod):
    global surfaces_cell
    if lod > 0:
        return
    sf = surfaces(cell)
    surfaces_cell = sf
    r = rng(cell, "detail")
    for pts in (
        [(6650, -3290), (6655, -3280), (6660, -3272)],
        [(6700, -3252), (6706, -3244), (6712, -3238)],
        [(6750, -3300), (6756, -3308), (6760, -3316)],
        [(6620, -3236), (6626, -3228), (6632, -3222)],
        [(6780, -3262), (6786, -3254), (6790, -3248)],
        [(6660, -3320), (6666, -3312), (6672, -3306)],
        [(6735, -3290), (6740, -3282), (6744, -3276)],
    ):
        _worn(m, sf, pts)
    _clothesline(m, sf, (6652, -3286), (6659, -3283), r)
    _clothesline(m, sf, (6735, -3268), (6741, -3265), r)
    _bed(m, sf, 6653, -3285, 3.4, 1.0, 8)
    _bed(m, sf, 6736, -3267, 3.0, 1.0, -8)
    # lift barriers at the mapped gate points
    _gate(m, 6610, -3347, 0)
    _gate(m, 6784, -3347, 0)
    _gate(m, 6796, -3347, 0)
    _gate(m, 6772, -3278, 90)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    # benches in the yards, turned towards the block they serve
    for (x, y, rot) in ((6648, -3300, 20), (6660, -3262, 200), (6700, -3246, 110),
                        (6745, -3300, 0), (6760, -3262, 260), (6620, -3240, 30)):
        if _ok(sf, x, y) and not R.in_lane(x, y, .5):
            yield "furniture/bench_iron", x, y, _z(sf, x, y), rot, 1.0
    # containers and bins at the stairwell doors
    for bid in ("w166111307", "w222482842", "w166110356", "w639007975"):
        b = D.by_id.get(bid)
        if b is None:
            continue
        n = 0
        for e in b.entrances:
            if e["kind"] != "staircase" or n >= 1:
                continue
            ed = b.edges[e["edge"]]
            p0, p1 = b.ring[e["edge"]], b.ring[(e["edge"] + 1) % len(b.ring)]
            t = e["at"] / ed["len"]
            px = p0[0] + (p1[0] - p0[0]) * t + ed["normal"][0] * 3.2
            py = p0[1] + (p1[1] - p0[1]) * t + ed["normal"][1] * 3.2
            if R.in_lane(px, py, .5) or _cls(sf, px, py) in ("building", "carriageway", "water"):
                continue
            ang = math.degrees(math.atan2(ed["normal"][1], ed["normal"][0]))
            yield "furniture/container", px, py, _z(sf, px, py), ang, 1.0
            yield "furniture/bin_steel", px + 1.8, py + 1.2, _z(sf, px + 1.8, py + 1.2), r.uniform(0, 360), 1.0
            n += 1