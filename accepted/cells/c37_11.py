"""c37_11 — north end: ДГ №184 „Мечо Пух", the playground, the big car park and the
Горазд / Хемус courtyards.

Details a real quarter has: the kindergarten's metal fence with a gap where the gate
is, worn dirt paths where feet have chosen the shortcut, two clothes lines strung
between the Горазд blocks with a bit of laundry on them, and the lift barrier at the
car park entrance. Standalone: only ks + shapely.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

KINDER = "w353580173"        # ДГ №184 „Мечо Пух" yard ring
FENCE_H = 1.65               # picket fence height
FENCE_STEP = 2.5             # post spacing
GATE_R = 1.7                 # fence gap radius around a path crossing
SOIL_DZ = 0.09
CLOTH = ["#b9c4c9", "#c9b8a8", "#a8b3a0", "#c4c0b4", "#b04a3e"]   # last one: a red towel


def _sf_union(sf, names):
    parts = [sf[c] for c in names if c in sf]
    return unary_union(parts) if parts else None


def _worn(cell):
    sf = surfaces(cell)
    keep = _sf_union(sf, ("yard", "grass", "playground"))
    drop = _sf_union(sf, ("building", "cut", "carriageway", "tram_bed", "water", "pavement",
                          "path_paved", "path_unpaved", "parking", "steps", "cycleway"))
    lines = [((5658, 668), (5666, 690), 1.3),        # kindergarten -> Хемус pavement
             ((5636, 676), (5627, 700), 1.2),        # kindergarten -> west pavement
             ((5641, 752), (5668, 746), 1.3),        # playground -> бл. 2
             ((5706, 754), (5714, 777), 1.2)]        # car park -> bus stop
    parts = [LineString([p, q]).buffer(w, cap_style=2).intersection(keep)
             .difference(drop if drop is not None else shapely.GeometryCollection())
             for p, q, w in lines]
    g = unary_union([p for p in parts if not p.is_empty])
    return None if g.is_empty else g


def _gates(cell):
    """Where the worn paths meet the kindergarten fence: leave gaps there."""
    ring = Polygon_ring(cell)
    if ring is None:
        return []
    line = ring.exterior
    out = []
    for p, q in (((5658, 668), (5666, 690)), ((5636, 676), (5627, 700))):
        hit = LineString([p, q]).intersection(line)
        for geom in getattr(hit, "geoms", [hit]):
            if not geom.is_empty:
                out.extend(geom.coords)
    return out


def Polygon_ring(cell):
    for a in D.in_cell("areas", cell):
        if a.get("id") == KINDER:
            return shapely.Polygon(a["ring"])
    return None


def _fence(m, cell, gates):
    """Metal picket fence along the kindergarten ring: posts every ~2.5 m, two rails.
    Cut away where it would cross a road, a building or a gate path."""
    ring = Polygon_ring(cell)
    if ring is None:
        return
    clip = cell_box(cell).buffer(1.8)                 # posts have radius: keep 1.8, not 2
    bld = unary_union([D.by_id[b["id"]].poly() for b in D.buildings
                       if D.by_id[b["id"]].poly().intersects(clip)])
    zg = lambda x, y: ground(x, y)
    col = "#77807a"                                   # galvanised, sun-faded
    line = LineString(list(ring.exterior.coords))
    line = line.difference(bld.buffer(1.2))           # never through a building
    for seg in getattr(line, "geoms", [line]):
        if seg.geom_type != "LineString" or seg.length < .3:
            continue
        seg = seg.intersection(clip)                  # clip the LINE, not the polygon:
        for sub in getattr(seg, "geoms", [seg]):      # no fence along the clip edge
            if sub.geom_type != "LineString" or sub.length < .3:
                continue
            # cut out the parts that would block a road
            for part in R.clear(list(sub.coords), .4):
                _fence_seg(m, part, gates, zg, col)


def _fence_seg(m, part, gates, zg, col):
    pts = [shapely.Point(x, y) for x, y in part]
    line = LineString(part)
    n = max(1, int(line.length / FENCE_STEP))
    keep = []
    for i in range(n + 1):
        x, y = line.interpolate(i / n, normalized=True).coords[0]
        if R.in_lane(x, y, .3):
            continue
        if any(math.hypot(x - gx, y - gy) < GATE_R for gx, gy in gates):
            continue
        keep.append((i, x, y))
    for (i0, x0, y0), (i1, x1, y1) in zip(keep, keep[1:]):
        if (x1 - x0) ** 2 + (y1 - y0) ** 2 > (FENCE_STEP * 1.6) ** 2:
            continue                                  # a gap (gate or road) between them
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if R.in_lane(mx, my, .3):
            continue
        for h, r in ((FENCE_H - .12, .022), (.35, .022)):
            m.tube("metal", [(x0, y0, zg(x0, y0) + h), (x1, y1, zg(x1, y1) + h)], r=r, sides=5, color=col)
    for i, x, y in keep:
        m.tube("metal", [(x, y, zg(x, y) - .1), (x, y, zg(x, y) + FENCE_H)], r=.045, sides=6, color=col)


def _clothesline(m, p, q, seed, n_cloth=3):
    """Two wooden posts, a wire between them and a few pieces of laundry."""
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
    if lod > 0:
        worn = _worn(cell)
        if worn is not None:
            m.drape("soil", worn, dz=SOIL_DZ, step=16.0)
        return
    worn = _worn(cell)
    if worn is not None:
        m.drape("soil", worn, dz=SOIL_DZ, step=8.0)
    _fence(m, cell, _gates(cell))
    if _cl_ok(cell, (5736, 726), (5740, 733)):
        _clothesline(m, (5736, 726), (5740, 733), "c37_11-cl1")       # Горазд courtyard
    if _cl_ok(cell, (5706, 674), (5714, 674)):
        _clothesline(m, (5706, 674), (5714, 674), "c37_11-cl2")       # Хемус courtyard
    # two bollards flanking the car park entrance, only where no car passes
    for bx, by in ((5646.6, 776.9), (5649.6, 779.5)):
        if not R.in_lane(bx, by, .2):
            m.tube("metal_dark", [(bx, by, ground(bx, by) - .05), (bx, by, ground(bx, by) + .85)], r=.06, sides=6, color="#5d6660")


def place(cell):
    bld = [D.by_id[b["id"]].poly() for b in D.buildings if b["cell"] == cell]
    def ok(x, y):
        if R.in_lane(x, y, .6):
            return False
        p = Point(x, y)
        return not any(b.contains(p) for b in bld)
    out = []
    pg = Point(5640.0, 747.8)                                     # playground w106700286 centre
    for name, x, y, tgt in (("furniture/bench", 5630.0, 742.0, pg),
                            ("furniture/bench", 5652.0, 756.0, pg),
                            ("furniture/bin_steel", 5635.0, 746.0, None),
                            ("furniture/bin_steel", 5711.0, 777.0, None),
                            ("furniture/bike_rack", 5682.0, 721.0, None),
                            ("furniture/bench", 5709.0, 776.0, Point(5716.1, 781.5))):
        if not ok(x, y):
            continue
        rot = math.degrees(math.atan2(tgt.y - y, tgt.x - x)) if tgt else rng(x, "r").uniform(0, 180)
        out.append((name, x, y, ground(x, y), rot, 1.0))
    return out