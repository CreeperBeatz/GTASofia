"""c37_10 — east of the hall: the Kalina Malina tower, the KM / Проф. Георги Павлов
blocks and the memorial of Pavel T. Lilov (5690.4, 448.6).

Details: a slab-paving ring around the tower's base, the little stone stele with its
plaque where the memorial point is (the map only has the point), worn dirt paths
between the blocks, and two clothes lines in the KM courtyards. Standalone file.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

TOWER = "w105079246"         # Kalina Malina 1, L13
MEMORIAL = (5690.4, 448.6)   # "Павел Т. Лилов" point
PLAZA_W = 8.0
PLAZA_DZ = 0.10
SOIL_DZ = 0.09
CLOTH = ["#b9c4c9", "#c9b8a8", "#a8b3a0", "#c4c0b4", "#b04a3e"]


def _plaza(cell):
    sf = surfaces(cell)
    yard = sf.get("yard")
    if yard is None:
        return None
    t = D.by_id[TOWER].poly()
    ring = t.buffer(PLAZA_W, join_style=2).difference(t).intersection(yard)
    ring = ring.intersection(cell_box(cell).buffer(2.0))
    return None if ring.is_empty else ring


def _worn(cell):
    sf = surfaces(cell)
    parts = [sf[c] for c in ("yard", "grass", "playground") if c in sf]
    keep = unary_union(parts) if parts else None
    drop_parts = [sf[c] for c in ("building", "cut", "carriageway", "tram_bed", "water", "pavement",
                                  "path_paved", "path_unpaved", "parking", "steps", "cycleway") if c in sf]
    drop = unary_union(drop_parts) if drop_parts else shapely.GeometryCollection()
    lines = [((5653, 445), (5654, 458), 1.3),         # tower plaza -> north
             ((5683, 556), (5697, 552), 1.2),         # KM 7 / KM 9 courtyard
             ((5775, 559), (5772, 546), 1.2),         # playground -> KM 22 side
             ((5620, 542), (5626, 556), 1.2)]         # Разлъка courtyard
    if keep is None:
        return None
    parts = [LineString([p, q]).buffer(w, cap_style=2).intersection(keep).difference(drop)
             for p, q, w in lines]
    g = unary_union([p for p in parts if not p.is_empty])
    return None if g.is_empty else g


def _memorial_spot(cell):
    """Where the stele stands: as close to the memorial point as the drive and the
    community centre allow. The whole footprint (1.9 x 1.0 m) must stay clear —
    a centre-only check let the pedestal corners stand in the lane."""
    bld = [D.by_id[b["id"]].poly() for b in D.buildings if b["cell"] == cell]
    for dx, dy in ((0, 0), (-2, -2), (-2.5, 2), (-8, 1), (0, 3), (-9, 1), (-10, 1),
                   (-11, 0), (-12, 1), (-13, 1), (-14, 2)):
        px, py = MEMORIAL[0] + dx, MEMORIAL[1] + dy
        p = Point(px, py)
        if any(b.contains(p) or b.distance(p) < 1.2 for b in bld):
            continue
        if any(R.in_lane(px + sx * .95, py + sy * .5, -.2) for sx in (-1, 0, 1) for sy in (-1, 0, 1)):
            continue
        return px, py
    return None


def _memorial(m, x, y):
    """Stone stele with a bronze plaque: pedestal, slab, cap. Faces west."""
    zg = ground(x, y)
    stone = "#a9a49b"
    m.box("stone", (x, y, zg + .16), (1.0, 1.9, .32), rot=90, color=stone)     # pedestal
    m.box("stone", (x, y, zg + .32 + .75), (.32, 1.35, 1.5), rot=90, color=stone)  # stele
    m.box("stone", (x, y, zg + .32 + 1.5 + .06), (.42, 1.5, .12), rot=90, color="#b5b0a6")  # cap
    m.box("metal_dark", (x - .18, y, zg + .32 + 1.0), (.04, .6, .4), rot=90, color="#4a4640")  # plaque


def _clothesline(m, p, q, seed, n_cloth=3):
    rb = rng(seed)
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    if L < 3 or L > 16:
        return
    zg = ground(p[0], p[1])
    H = 2.05
    for pt in (p, q):
        m.tube("wood", [(pt[0], pt[1], zg - .1), (pt[0], pt[1], zg + H)], r=.05, sides=6, color="#8a7a63")
    m.tube("metal_dark", [(p[0], p[1], zg + H - .04), (q[0], q[1], zg + H - .04)], r=.012, sides=4)
    n = max(1, min(n_cloth, int(L // 1.8)))
    rot = math.degrees(math.atan2(dy, dx))
    for i in range(n):
        t = (i + 1) / (n + 1) + rb.uniform(-.05, .05)
        x, y = p[0] + dx * t, p[1] + dy * t
        w, h = rb.uniform(.55, .8), rb.uniform(.7, 1.0)
        col = CLOTH[rb.randrange(len(CLOTH) - 1)] if rb.random() < .85 else CLOTH[-1]
        m.box("fabric", (x, y, zg + H - .06 - h / 2), (w, .04, h), rot=rot, color=col)


def _cl_ok(cell, p, q):
    """Could a clothes line stand here: posts out of the lanes and out of the walls."""
    bld = [D.by_id[b["id"]].poly() for b in D.buildings
           if D.by_id[b["id"]].poly().intersects(cell_box(cell).buffer(10))]
    for x, y in (p, q):
        if R.in_lane(x, y, .3):
            return False
        if any(b.distance(Point(x, y)) < 1.0 for b in bld):
            return False
    return True


def build(cell, m, lod):
    step = 8.0 if lod == 0 else 16.0
    plaza = _plaza(cell)
    if plaza is not None:
        m.drape("paving_slab", plaza, dz=PLAZA_DZ, step=step)
    worn = _worn(cell)
    if worn is not None:
        m.drape("soil", worn, dz=SOIL_DZ, step=step)
    if lod > 0:
        return
    # the memorial point: keep it clear of the community centre and the drive next to it
    spot = _memorial_spot(cell)
    if spot is not None:
        _memorial(m, *spot)
    if _cl_ok(cell, (5674, 538), (5682, 540)):
        _clothesline(m, (5674, 538), (5682, 540), "c37_10-cl1")     # Разлъка 8 / KM 5 court
    if _cl_ok(cell, (5735, 533), (5743, 536)):
        _clothesline(m, (5735, 533), (5743, 536), "c37_10-cl2")     # KM 10 / KM 22 court


def place(cell):
    bld = [D.by_id[b["id"]].poly() for b in D.buildings if b["cell"] == cell]
    plaza = _plaza(cell)
    def ok(x, y, near=0.0):
        if R.in_lane(x, y, .6):
            return False
        p = Point(x, y)
        return not any(b.contains(p) or b.distance(p) < near for b in bld)
    out = []
    pg = Point(5775.7, 572.3)                                   # playground w106700279 centre
    tow = D.by_id[TOWER].poly().centroid
    spot = _memorial_spot(cell)
    mem = Point(*spot) if spot else Point(*MEMORIAL)
    for name, x, y, tgt in (("furniture/bench", 5769.0, 566.0, pg),
                            ("furniture/bin_steel", 5767.0, 563.0, None),
                            ("furniture/bench", 5660.0, 447.0, tow),
                            ("furniture/bench", 5680.0, 451.0, mem),
                            ("furniture/bin_steel", 5681.0, 449.0, None),
                            ("furniture/bike_rack", 5712.0, 462.0, None)):
        if not ok(x, y, .8):
            continue
        if tgt is tow and plaza is not None and not plaza.contains(Point(x, y)):
            continue
        rot = math.degrees(math.atan2(tgt.y - y, tgt.x - x)) if tgt else rng(x, "r").uniform(0, 180)
        out.append((name, x, y, ground(x, y), rot, 1.0))
    return out