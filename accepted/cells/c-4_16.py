"""c-4_16 - Факултета – югозапад: one-storey lime-wash villa lanes with garage and
shed yards behind low garden fences; the north quarter is still open grass.
What the generic modules leave empty, filled here (the garden fences and their gate
are ground/barriers' work and are NOT duplicated):
  - gravel aprons at the shed / garage doors that face a lane,
  - clothes lines and small vegetable plots in the yards,
  - garden trees (fruit, thuja, shrubs) between house and fence,
  - parked cars on the aprons (place).
lod 0 only; lod 1 adds nothing."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from ks import build as KB
import ground.barriers as BAR

APRON_D = 2.8           # gravel apron in front of a shed door, m
APRON_Z = .12           # above the grass drape (.06)
LINE_H = 1.8            # clothes-line pole height
PLOT = (2.4, 3.4)       # vegetable plot size, m
CARS = ["punto", "compact", "hatch", "hatch5", "logan", "suzuki", "saloon", "merc",
        "wagon", "tucson", "minivan", "vaz", "ducato"]
# (prop name, nominal height, height range we place at)
GARDEN_TREES = [("fruit", 5.5, (3.2, 4.6), 40), ("shrub", 2.0, (1.5, 2.2), 28),
                ("shrub_b", 3.0, (2.3, 3.1), 14), ("thuja", 5.8, (4.0, 5.4), 18)]


def _garden(sf):
    gs = [g for k, g in sf.items() if k in ("grass", "yard", "wood", "bare", "flowerbed") and g is not None and not g.is_empty]
    return unary_union(gs) if gs else None


def _cls_fn(sf):
    items = [(k, g) for k, g in sf.items() if g is not None and not g.is_empty]
    def cls(x, y):
        pt = Point(x, y)
        for k, g in items:
            if g.contains(pt): return k
        return None
    return cls


def _fence_runs(cell, garden, houses):
    """The garden fence runs ground/barriers builds along the pavement-side yard edges."""
    sf = surfaces(cell)
    yards, pav = sf.get("yard"), sf.get("pavement")
    if yards is None or pav is None: return []
    hp = [Polygon(b.ring) for b in houses]
    pb = pav.buffer(0.9)
    out = []
    for y in BAR._polys(yards):
        if y.geom_type != "Polygon" or y.area < 60: continue
        if not any(y.distance(h) < 14 for h in hp): continue
        segs = []
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString": continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0: segs.append((p, q))
        if not segs: continue
        for run in BAR._chain_segments(segs):
            ls = LineString(run)
            if ls.length >= 3: out.append(ls)
    return out


def _road_lines(cell):
    out = []
    for r in D.in_cell("roads", cell):
        try:
            ln = R.line(r)
        except Exception:
            continue
        if ln is not None and not ln.is_empty: out.append(ln)
    return out


def _street_edge(b, roads, max_d=12.0):
    """(edge index, midpoint, unit direction along the edge, distance) of the edge
    closest to a lane: the side a door or a car faces."""
    if not roads: return None
    Rr = b.ring
    best = None
    for e in b.get("edges") or []:
        i = e["i"]
        a, c = np.array(Rr[i][:2], float), np.array(Rr[(i + 1) % len(Rr)][:2], float)
        L = float(np.linalg.norm(c - a))
        if L < 1.2: continue
        mid = (a + c) / 2
        d = min(float(ln.distance(Point(*mid))) for ln in roads)
        if d > max_d: continue
        if best is None or d < best[3]:
            best = (i, mid, (c - a) / L, d)
    return best


def _shed_doors(cellr, roads):
    """Utility sheds / garages (our overrides) with their street-facing edge."""
    out = []
    for b in cellr:
        P = KB.params(b)
        st = P.get("style")
        if KB.arch_of(b) != "utility" or st not in ("shed", "garage"): continue
        se = _street_edge(b, roads)
        if se is None or se[3] > 9.0: continue
        out.append((b, se))
    return out


def _clothesline(m, mid, d, garden, runs, r):
    """Two wooden poles and two sagging wires in the yard, clear of fences and houses."""
    for sg in (1, -1):
        t = np.array([mid[0], mid[1]]) + np.array([-d[1], d[0]]) * 4.2 * sg
        if not garden.contains(Point(*t)): continue
        if any(ls.distance(Point(*t)) < 1.6 for ls in runs): continue
        t1, t2 = t - d * 1.5, t + d * 1.5
        if not all(garden.contains(Point(*p)) for p in (t1, t2)): continue
        if any(ls.distance(Point(*p)) < 1.4 for ls in runs for p in (t1, t2)): continue
        for p in (t1, t2):
            zg = float(ground(*p))
            m.tube("wood", [(p[0], p[1], zg - .1), (p[0], p[1], zg + LINE_H)], .035, 5, "#8a6f52")
        for h in (1.5, 1.7):
            mt = (t1 + t2) / 2
            zg = float(ground(*mt))
            m.tube("metal", [(t1[0], t1[1], float(ground(*t1)) + h), (mt[0], mt[1], zg + h - .16),
                             (t2[0], t2[1], float(ground(*t2)) + h)], .012, 4, "#70767a")
        return True
    return False


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell)
    garden = _garden(sf)
    if garden is None: return
    cellr = D.in_cell("buildings", cell)
    roads = _road_lines(cell)
    runs = _fence_runs(cell, garden, cellr)

    # gravel aprons in front of the shed / garage doors that face a lane
    for b, (i, mid, d, dist) in _shed_doors(cellr, roads):
        Rr = b.ring
        a, c = np.array(Rr[i][:2], float), np.array(Rr[(i + 1) % len(Rr)][:2], float)
        apr = LineString([a, c]).buffer(APRON_D / 2 + .6, cap_style=2, join_style=2).intersection(garden)
        if apr.is_empty or apr.area < 2: continue
        m.drape("gravel", apr, APRON_Z, step=2.0)

    # clothes lines and vegetable plots in the house yards
    for b in cellr:
        if KB.arch_of(b) != "house": continue
        r = rng(b.id, "yard")
        cx, cy = b["centre"]
        me = b.main_edge()
        if me is None: continue
        Rr = b.ring
        a, c = np.array(Rr[me["i"]][:2], float), np.array(Rr[(me["i"] + 1) % len(Rr)][:2], float)
        mid = (a + c) / 2
        d = (c - a) / max(1e-9, float(np.linalg.norm(c - a)))
        if r.random() < .30 and not _clothesline(m, mid, d, garden, runs, r):
            pass
        if r.random() < .22:                                  # a vegetable plot at the back
            ang = r.uniform(0, 2 * math.pi)
            rad = math.hypot(*b["box"]) / 2 + r.uniform(3.5, 6.5)
            px, py = cx + math.cos(ang) * rad, cy + math.sin(ang) * rad
            ca, sa = math.cos(ang), math.sin(ang)
            hw, hh = PLOT[0] / 2, PLOT[1] / 2
            corners = [np.array([px, py]) + np.array([ca, sa]) * su * hw + np.array([-sa, ca]) * sv * hh
                       for su, sv in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
            if not all(garden.contains(Point(*p)) for p in corners): continue
            if any(shapely.Point(*p).distance(Point(*mid)) < 3 for p in corners): continue
            if any(ls.distance(Point(*p)) < 1.5 for ls in runs for p in corners): continue
            if any(Polygon(b.ring).distance(Point(*p)) < 1.5 for p in corners): continue
            m.drape("soil", Polygon(corners), .07, step=1.0)


def place(cell):
    """Garden trees between house and fence; cars on the shed aprons."""
    sf = surfaces(cell)
    cls = _cls_fn(sf)
    garden = _garden(sf)
    if garden is None: return
    cellr = D.in_cell("buildings", cell)
    roads = _road_lines(cell)
    runs = _fence_runs(cell, garden, cellr)
    hs = unary_union([Polygon(b.ring).buffer(.4) for b in cellr])
    lane = shapely.union_all([R.line(r) for r in D.in_cell("roads", cell)] or [shapely.Point(1e7, 1e7)])
    shapely.prepare(lane)
    taken = []

    for b in cellr:
        r = rng(b.id, "gtree")
        cx, cy = b["centre"]
        base = math.hypot(*b["box"]) / 2
        for _ in range(r.randint(0, 2)):
            for _try in range(14):
                ang = r.uniform(0, 2 * math.pi)
                rad = base + r.uniform(1.8, 6.5)
                x, y = cx + math.cos(ang) * rad, cy + math.sin(ang) * rad
                pt = Point(x, y)
                if not garden.contains(pt): continue
                if cls(x, y) not in ("grass", "yard", "flowerbed", "bare"): continue
                if lane.contains(pt.buffer(.3)): continue
                if hs.contains(pt): continue
                if any(ls.distance(pt) < 1.6 for ls in runs): continue
                if any(math.hypot(x - tx, y - ty) < 3.0 for tx, ty in taken): continue
                if any(Polygon(bb.ring).distance(pt) < 1.8 for bb in cellr): continue
                taken.append((x, y))
                name, nom, (h0, h1), _w = GARDEN_TREES[r.choices(range(4), [w for _, _, _, w in GARDEN_TREES])[0]]
                h = r.uniform(h0, h1)
                yield "trees/" + name, x, y, float(ground(x, y)), r.uniform(0, 360), round(h / nom, 3)
                break

    for b, (i, mid, d, dist) in _shed_doors(cellr, roads):
        r = rng(b["id"], "cars")
        Rr = b.ring
        a, c = np.array(Rr[i][:2], float), np.array(Rr[(i + 1) % len(Rr)][:2], float)
        L = float(np.linalg.norm(c - a))
        nv = np.array([-d[1], d[0]])
        if not garden.contains(Point(*(mid + nv * 2.0))):
            if garden.contains(Point(*(mid - nv * 2.0))): nv = -nv
            else: continue
        base = math.degrees(math.atan2(d[1], d[0]))
        for k in range(r.randint(1, 2)):
            u = ((k + .5) / 2. - .5) * L * .6
            x, y = mid + d * u + nv * 2.0
            if R.in_lane(x, y, .6): continue
            if cls(x, y) in ("carriageway", "pavement", "building", "path_paved"): continue
            if any(ls.distance(Point(x, y)) < 1.0 for ls in runs): continue
            bestdeg, bestz = None, 1e9
            for yawoff in (0, 90, 180, 270):
                rad = math.radians(base + yawoff)
                ca, sa = math.cos(rad), math.sin(rad)
                zs = [ground(x + ca * hl * sx - sa * hw * sy, y + sa * hl * sx + ca * hw * sy)
                      for hl, hw, sx, sy in ((2.2, 0, 1, 0), (2.2, 0, -1, 0), (0, .9, 0, 1), (0, .9, 0, -1),
                                             (2.2, .9, 1, 1), (2.2, .9, 1, -1), (2.2, .9, -1, 1), (2.2, .9, -1, -1))]
                zr = max(zs) - min(zs)
                if zr < bestz: bestz, bestdeg = zr, (base + yawoff) % 360
            if bestdeg is None or bestz > .13: continue
            yield f"vehicles/{CARS[r.randrange(len(CARS))]}", x, y, float(ground(x, y)) + APRON_Z, bestdeg, 1.0