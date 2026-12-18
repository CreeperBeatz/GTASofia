"""c10_21 - ж.к. Илинден (1944-50 brick rows) + the tram along buil. Stamboliyski:
worn dirt paths along the two row alleys and to the three playgrounds, seats by the
playgrounds and the 10-ти ДКЦ polyclinic, bins at the kiosk row and by the clinic,
one clothes line pair in the garden gaps between the rows."""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = 0.11            # a worn dirt track: just over the grass (0.06) and the apron (0.08)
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

    # ---- the two alleys between the 1944-50 rows, north-south, slightly crooked
    worn([(287, 2694), (288, 2720), (286.5, 2752), (288, 2790)])
    worn([(368, 2692), (367, 2724), (368.5, 2756), (367, 2796)])
    # ---- cross paths through the blocks of rows
    worn([(240, 2726), (288, 2724), (340, 2727), (388, 2725)])
    worn([(242, 2766), (286, 2764), (336, 2767), (386, 2764)])
    # ---- to the three playgrounds
    worn([(368, 2740), (352, 2742)])
    worn([(286, 2757), (298, 2760)])
    worn([(206, 2774), (222, 2771)])
    # ---- from the 10-ти ДКЦ polyclinic doors towards the tram crossing
    worn([(303, 2676), (301, 2662), (296, 2652)])
    worn([(306, 2678), (316, 2684), (330, 2686)])
    # ---- the kiosk row on the footway west of the tram
    worn([(204, 2674), (216, 2676), (226, 2678)])
    # ---- a worn track from every tall door out 5-7 m (the 11-storey block to the south)
    for b in D.in_cell("buildings", cell):
        if (b.levels or 0) < 6: continue
        for x, y, a in _ent_pts(b):
            for da in (-25, 0, 25):
                ar = math.radians(a + da)
                L = 5.0 + 2.0 * r.random()
                worn([(x + math.cos(ar) * 1.0, y + math.sin(ar) * 1.0),
                      (x + math.cos(ar) * L, y + math.sin(ar) * L)], w=1.5)

    # ---- two clothes lines in the garden gaps behind the rows (off the alley itself)
    for p0, p1 in [((296, 2706), (305, 2708)), ((270, 2782), (279, 2780))]:
        if cls(*p0) not in (None,) + BLOCK and cls(*p1) not in (None,) + BLOCK:
            _clothesline(m, p0, p1, r)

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

    # benches: by the three playgrounds, facing them; one by the polyclinic entrance
    seat(364, 2742, 0); seat(283, 2755, 180); seat(209, 2772, 90)
    seat(300, 2672, 0)
    # bins: the kiosk row, the polyclinic, the Billa corner
    for x, y in ((212, 2673), (222, 2679), (305, 2674), (236, 2618)):
        c = cls(x, y)
        if c not in BLOCK:
            out.append(("furniture/bin_steel", x, y, z(x, y, c), r.uniform(0, 360), 1.0))
    # bike rack by the polyclinic
    c = cls(309, 2676)
    if c not in BLOCK:
        out.append(("furniture/bike_rack", 309, 2676, z(309, 2676, c), 90, 1.0))
    # small playground sets at the three mapped playground points (no areas mapped,
    # so the furniture module leaves them empty): swing + slide each, seesaw on the east one
    for px, py, extra in ((368.3, 2739.9, True), (286.1, 2756.8, False), (206.1, 2773.6, False)):
        if cls(px, py) in BLOCK: continue
        zg = float(ground(px, py)) + 0.06
        a0 = r.uniform(0, 180)
        out.append(("furniture/swing", px - 1.6, py + 0.8, zg, a0, 0.9))
        out.append(("furniture/slide", px + 1.8, py - 0.6, zg, a0 + 180, 0.9))
        if extra:
            out.append(("furniture/seesaw", px + 0.4, py + 2.2, zg, a0 + 90, 0.9))
    for q in out:
        x, y = q[1], q[2]
        if R.in_lane(x, y, .25):
            p = R.push_out(x, y, .55)
            if p is None: continue
            x, y = p
            q = (q[0], x, y, float(ground(x, y)) + _DZ.get(cls(x, y), 0), q[4], q[5])
        yield tuple(q)