"""c01_34 - Moderno predgradie SW, villa suburb (houses 1910-2010, garage co-ops, one panel slab).

What the generic modules leave empty here and what this file adds:
  * low garden fences (concrete posts + two metal rails) with a gate gap along every street
    frontage of a house, plus the worn gravel path from the porch to the gate,
  * clothes lines in the back gardens, concrete/gravel aprons in front of the garages,
  * worn paths across the school yard (НГДЕК "Konstantin-Preski"? no - the school of
    "Konstantin-Philosoph") from the street gate to the pitch,
  * place(): benches under the yard trees, bins at the yard gate and the panel block,
    a picnic table in the dog park, a couple of cars parked in the garage yards.
Nothing is put into traffic lanes or inside buildings; heights come from ground(x, y).
"""
import math
import numpy as np
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c01_34"
BX = D.cells[CELL]["bounds"]


def _in_cell(x, y, pad=1.2):
    """keep every detail a safe margin inside the cell box (the check allows only +-2 m)"""
    return BX[0] + pad <= x <= BX[2] - pad and BX[1] + pad <= y <= BX[3] - pad

# ---- named sizes (metres)
FENCE_H = 1.05          # fence post height
POST_S = 0.08           # square post side
POST_STEP = 2.6         # max post spacing
RAIL_V = (0.50, 0.95)   # rail heights above ground
RAIL_S = 0.05           # rail section
POST_C = "#9b968c"        # sun-bleached concrete post
RAIL_C = "#565b56"        # dark steel rail, never white
PATH_C = "#a89778"        # worn dirt, a shade off the grass
GATE_W = 1.4            # gate gap in the fence
PATH_W = 1.1            # worn front path width
PATH_DZ = 0.09          # above the grass drape (0.06), so the worn dirt reads
APRON_L = 3.5           # garage apron length
CLOTHES_H = 1.9
LINE_V = 1.72           # clothes wire height
WORN_W = 1.0            # school yard worn path width


def _out_normal(b, e):
    """outward normal of edge i of a counter-clockwise ring, checked against the data normal"""
    R = b["ring"]; p, q = R[e["i"] % len(R)], R[(e["i"] + 1) % len(R)]
    d = np.asarray(q) - np.asarray(p); L = float(np.hypot(*d)) or 1e-9; d /= L
    n = np.asarray([d[1], -d[0]])
    nn = np.asarray(e.get("normal") or n, float)
    if float(np.dot(nn, n)) < 0: n = -n
    return np.asarray(p, float), d, n, L


def _first_hit(S, cls, m0, n, t0=0.5, t1=40.0, step=0.25):
    """distance along n from m0 to the first point inside the given surface class"""
    g = S.get(cls)
    if g is None or g.is_empty: return None
    t = t0
    while t < t1:
        if g.contains(Point(*(m0 + n * t))): return t
        t += step
    return None


def _strip(m, a, b, w, dz, mat="gravel", color=None):
    """flat worn strip from a to b (2D), width w, draped on the ground at dz"""
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 0.3: return
    d /= L; p = np.asarray([-d[1], d[0]])
    q = [a - p * w / 2, b - p * w / 2, b + p * w / 2, a + p * w / 2]
    m.quad(mat, (*q[0], ground(*q[0]) + dz), (*q[1], ground(*q[1]) + dz),
           (*q[2], ground(*q[2]) + dz), (*q[3], ground(*q[3]) + dz), color=color)


def _post(m, x, y, h, s, mat, rot, color=None):
    z = ground(x, y)
    m.box(mat, (x, y, z + h / 2 - 0.05), (s, s, h), rot=rot, bottom=False, color=color)


def build(cell, m, lod):
    if lod > 0: return                      # lod 1: nothing - the small parts are invisible from far
    S = surfaces(cell)
    cars = S.get("carriageway"); pav = S.get("pavement")
    blds = [b for b in D.buildings if b["cell"] == cell]
    polys = [b.poly().buffer(-0.3) for b in blds]
    import shapely
    hs = shapely.union_all(polys)

    for b in blds:
        r = rng(b.id, "fence")
        kind = b["kind"]
        e = b.main_edge()
        if e.get("party", 0) > 0.5 or e["len"] < 4: continue
        p, d, n, L = _out_normal(b, e)
        u = [float(np.dot(np.asarray(q) - p, d)) for q in b["ring"]]
        u0, u1 = min(u), max(u)
        m0 = p + d * (u0 + u1) / 2
        # the street can lie to either side of the chosen edge: take the side that really has the road
        road = e.get("road")
        d_c = d_p = None
        for nn in (n, -n):
            dc = _first_hit(S, "carriageway", m0, nn)
            if dc:
                n = nn; d_c = dc; d_p = _first_hit(S, "pavement", m0, nn)
                break
        # ---- garden fence along the street frontage: only a house with a normal garden depth
        if road and d_c and b["levels"] <= 3 and r.random() < 0.9:
            off = (d_p if d_p is not None else d_c - 2.2) - 0.7
            off = min(off, d_c - 0.9)
            if 1.8 <= off <= 9.0:
                a = p + d * (u0 - 0.5) + n * off; c = p + d * (u1 + 0.5) + n * off
                if not (_in_cell(*a) and _in_cell(*c)): continue              # near the cell border: leave it to the neighbour
                if hs.intersects(LineString([a, c]).buffer(0.4)): continue   # garage or neighbour stands in the way
                Lf = float(np.hypot(*(c - a))); ang = math.degrees(math.atan2(*(c - a)[::-1]))
                if Lf > 4:
                    g = np.asarray((c - a) / Lf); gc = (a + c) / 2
                    segs = [(a, gc - g * GATE_W / 2), (gc + g * GATE_W / 2, c)]
                    for s0, s1 in segs:
                        ls = float(np.hypot(*(s1 - s0)))
                        if ls < 0.6: continue
                        k = max(1, int(round(ls / POST_STEP)))
                        for i in range(k + 1):
                            q = s0 + (s1 - s0) * i / k
                            _post(m, q[0], q[1], FENCE_H, POST_S, "concrete", ang, color=POST_C)
                        for v in RAIL_V:
                            z0 = ground(*s0) + v; z1 = ground(*s1) + v
                            m.quad("metal_dark", (*s0, z0), (*s1, z0), (*s1, z0 + RAIL_S), (*s0, z0 + RAIL_S), color=RAIL_C)
                            m.quad("metal_dark", (*s1, z0), (*s0, z0), (*s0, z0 + RAIL_S), (*s1, z0 + RAIL_S), color=RAIL_C)
                    # worn path porch -> gate -> pavement
                    pe = m0 + n * (d_p if d_p is not None else d_c - 1.2)
                    if _in_cell(*(m0 + n * 0.3)) and _in_cell(*pe):
                        _strip(m, m0 + n * 0.3, gc, PATH_W, PATH_DZ, color=PATH_C)
                        _strip(m, gc, pe, PATH_W, PATH_DZ, color=PATH_C)
        # ---- clothes line in the back garden
        if road and r.random() < 0.4 and not b["holes"]:
            base = m0 - n * (5.5 + r.random() * 2.0)
            ang2 = math.degrees(math.atan2(d[1], d[0]))
            if _in_cell(*base) and not hs.contains(Point(*base)) and not R.in_lane(*base, .5):
                for sgn in (-1.6, 1.6):
                    q = base + d * sgn
                    if not _in_cell(*q): continue
                    _post(m, q[0], q[1], CLOTHES_H, 0.06, "metal_dark", ang2, color="#4a4f4c")
                m.box("metal_dark", (*base, ground(*base) + LINE_V), (3.2, 0.025, 0.025), rot=ang2, bottom=False)
                for sgn, col in ((-0.7, "#d8d4c6"), (0.5, "#8f9aa0")):
                    q = base + d * sgn
                    if not _in_cell(*q): continue
                    m.box("fabric", (q[0], q[1], ground(*q) + LINE_V - 0.55), (0.95, 0.03, 1.05), rot=ang2, bottom=False, color=col)
    # ---- apron in front of the garages
    for b in blds:
        if b["kind"] != "garage": continue
        e = b.main_edge()
        if e.get("party", 0) > 0.5: continue
        p, d, n, L = _out_normal(b, e)
        ln = min(APRON_L, max(1.2, (e.get("road_dist") or 4) - 1.6))
        q0 = p + d * 0.1
        if _in_cell(*(q0 + n * 0.2)) and _in_cell(*(q0 + n * ln)):
            _strip(m, q0 + n * 0.2, q0 + n * ln, L - 0.2, PATH_DZ - 0.02, mat="gravel")
    # ---- worn paths across the school yard (the cell holds the south half of the school ground)
    sch = [a for a in D.areas if a["kind"] == "amenity=school" and a["cell"] == cell]
    if sch:
        main = [(-1576, 5331), (-1540, 5326), (-1500, 5323), (-1462, 5322), (-1436, 5327)]
        for a, b2 in zip(main[:-1], main[1:]):
            _strip(m, a, b2, WORN_W, PATH_DZ, color=PATH_C)
        for a, b2 in zip([(-1541, 5326), (-1542, 5358), (-1540, 5388)], [(-1542, 5358), (-1540, 5388), (-1539, 5391)]):
            _strip(m, a, b2, WORN_W, PATH_DZ, color=PATH_C)


def place(cell):
    S = surfaces(cell)
    sch = [Polygon(a["ring"], a["holes"]) for a in D.areas if a["kind"] == "amenity=school" and a["cell"] == cell]
    pitch = [Polygon(a["ring"], a["holes"]) for a in D.areas if a["kind"] == "leisure=pitch" and a["cell"] == cell]
    pc = np.asarray(pitch[0].centroid.coords)[0] if pitch else np.asarray([-1490, 5330])
    trees = [p for p in D.points["tree"] if sch and any(s.contains(Point(p["x"], p["y"])) for s in sch)]
    # benches under the yard trees, facing the pitch
    r = rng(CELL, "benches")
    picked = 0
    for p in trees:
        if picked >= 6: break
        x, y = p["x"], p["y"]
        if r.random() < 0.6: continue
        if R.in_lane(x, y): continue
        a = math.degrees(math.atan2(pc[1] - y, pc[0] - x))
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.02, a + 90 + r.uniform(-8, 8), 1.0
        picked += 1
    dog = [Polygon(a["ring"], a["holes"]) for a in D.areas if a["kind"] == "leisure=dog_park" and a["cell"] == cell]
    if dog:
        c = dog[0].centroid
        yield "furniture/picnic_table", c.x, c.y, ground(c.x, c.y) + 0.02, 25.0, 1.0
    # bins: school yard gate on Varh Mancho and the panel block on Metodi Makedonski
    for x, y in ((-1554.0, 5384.0), (-1459.0, 5240.0)):
        z = ground(x, y) + (0.13 if (S.get("pavement") and S["pavement"].contains(Point(x, y))) else 0.02)
        yield "furniture/bin_steel", x, y, z, rng(x, y, "bin").uniform(0, 360), 1.0
    # a couple of cars parked in the garage yards
    for x, y, a in ((-1554.0, 5222.0, 120.0), (-1524.0, 5229.0, 115.0), (-1444.0, 5341.0, 60.0)):
        if R.in_lane(x, y): continue
        yield "vehicles/vaz", x, y, ground(x, y) + 0.02, a, 1.0