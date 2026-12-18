"""c10_20 - ж.к. Разсадника-Коньовица: worn paths from every stairwell to the paths,
benches and bins in the courtyards of бл. 9/10/11/75/76/80, a couple of clothes lines
in the old 1968 block's court, seats by the playground and the fitness corner."""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = 0.11            # a worn dirt track: just over the grass (0.06) and the building apron (0.08)
PATH_W = 1.7
BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}


def _site(cell):
    sf = {k: g for k, g in surfaces(cell).items() if g is not None}
    def cls(x, y):
        pt = Point(x, y)
        for k in BLOCK:
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in sf.items():
            if k not in BLOCK and g is not None and shapely.covers(g, pt): return k
        return None
    def z(x, y, c=None):
        if c is None: c = cls(x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    return sf, cls, z


def _ent_pts(b):
    """absolute (x, y, outward-normal-angle) of the staircase entrances of a building"""
    Rr = b.ring
    out = []
    for e in b.entrances or []:
        i, at = e.get("edge"), e.get("at")
        if i is None or i >= len(Rr) or at is None: continue
        p, q = Rr[i], Rr[(i + 1) % len(Rr)]
        L = math.dist(p, q)
        if not (0 < at < L): continue
        t = at / L
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = dy, -dx                       # ring is CCW: (dy, -dx) points outwards
        out.append((x, y, math.degrees(math.atan2(ny, nx))))
    return out


def build(cell, m, lod):
    if lod > 0: return
    bx = cell_box(cell)
    sf, cls, z = _site(cell)
    r = rng(cell, "details")
    road = unary_union([sf[k] for k in ("carriageway", "tram_bed", "water") if k in sf])
    keep = unary_union([sf[k] for k in ("grass", "yard", "bare", "parking", "playground", "pitch") if k in sf])
    bldg = sf.get("building")

    def worn(pts, w=PATH_W, mat="soil", dz=PATH_DZ):
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
        g = g.intersection(keep).difference(road)
        if bldg is not None: g = g.difference(bldg.buffer(0.5))
        g = g.intersection(bx)
        if g.is_empty or g.area < 2: return
        m.drape(mat, g, dz, 2, None if r.random() < .5 else "#cfc9bd")

    # ---- a worn track from every stairwell door out 5-7 m, towards the courts
    for b in D.in_cell("buildings", cell):
        if (b.levels or 0) < 6: continue
        for x, y, a in _ent_pts(b):
            for da in (-25, 0, 25):
                ar = math.radians(a + da)
                L = 5.0 + 2.0 * r.random()
                worn([(x + math.cos(ar) * 1.0, y + math.sin(ar) * 1.0),
                      (x + math.cos(ar) * L, y + math.sin(ar) * L)], w=1.5)

    # ---- court between бл. 75 and 76 (the two 1968/80 slabs): cross paths + benches
    worn([(334, 2556), (352, 2552), (368, 2548)], w=1.8)
    worn([(340, 2544), (352, 2552), (362, 2562)], w=1.5)
    # ---- round the playground at (239, 2549)
    worn([(239, 2543), (239, 2555)], w=1.6)
    worn([(233, 2549), (245, 2549)], w=1.6)
    # ---- from бл. 11's doors down to Атон street footway
    worn([(255, 2560), (262, 2575), (266, 2588)], w=1.6)
    # ---- clothes lines in the yard court west of бл. 10, by the garage row
    for (u0, v0), (u1, v1) in [((222, 2482), (232, 2478)), ((230, 2460), (240, 2464)), ((260, 2445), (270, 2449))]:
        _clothesline(m, (u0, v0), (u1, v1), r)

    m.cover(cell)


def _clothesline(m, p0, p1, r, h=2.1):
    """two wooden posts and two sagging wires between them"""
    for p in (p0, p1):
        zg = float(ground(*p))
        m.tube("wood", [(p[0], p[1], zg), (p[0], p[1], zg + h)], 0.045, 5, "#7a6a52")
    for dv in (-0.35, -0.75):
        a = (p0[0], p0[1], float(ground(*p0)) + h + dv)
        b = (p1[0], p1[1], float(ground(*p1)) + h + dv)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 - 0.18)
        m.tube("metal_dark", [a, mid, b], 0.012, 4, "#4a4642")


def place(cell):
    sf, cls, z = _site(cell)
    r = rng(cell, "props")
    out = []

    def seat(x, y, rot=None):
        c = cls(x, y)
        if c in BLOCK: return
        if rot is None: rot = r.uniform(0, 360)
        out.append(("furniture/bench_iron", x, y, z(x, y, c) + 0.02, rot, 1.0))

    # benches: playground, fitness corner, the 75/76 court, by the shops on Stamboliyski
    seat(236, 2546, 0); seat(243, 2552, 180)
    seat(345, 2551, 90); seat(358, 2549, -90)
    seat(379, 2596, 90); seat(388, 2596, 90)
    # bins and one container group at the court of 75/76
    for x, y in ((349, 2550), (330, 2560), (263, 2432)):
        c = cls(x, y)
        if c not in BLOCK:
            out.append(("furniture/bin_steel", x, y, z(x, y, c), r.uniform(0, 360), 1.0))
    c = cls(356, 2568)
    if c not in BLOCK:
        out.append(("furniture/container", 356, 2568, z(356, 2568, c), 90, 1.0))
    # small playground set at the mapped playground point (no area mapped, so the
    # furniture module leaves it empty): swing + slide + seesaw
    if cls(239, 2549) not in BLOCK:
        zg = float(ground(239, 2549)) + 0.06
        a0 = r.uniform(0, 180)
        out.append(("furniture/swing", 237.6, 2550.2, zg, a0, 0.9))
        out.append(("furniture/slide", 240.8, 2547.6, zg, a0 + 180, 0.9))
        out.append(("furniture/seesaw", 239.4, 2551.6, zg, a0 + 90, 0.9))
    for q in out:
        x, y = q[1], q[2]
        if R.in_lane(x, y, .25):
            p = R.push_out(x, y, .55)
            if p is None: continue
            x, y = p
            q = (q[0], x, y, float(ground(x, y)) + _DZ.get(cls(x, y), 0), q[4], q[5])
        yield tuple(q)