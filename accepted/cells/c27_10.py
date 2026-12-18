"""Cell details for c27_10 (Lozenets North, Sofia).

The shared modules build the buildings, the roads and the house garden fences;
this file adds what the map data does not carry but the yards are missing:

  * worn desire paths from the block doors across the big shared yards to the
    pavement (gravel for the old blocks, paved slabs for the post-1995 ones),
  * clothes lines with a bit of laundry, standing in the middle of the yards,
  * a 2 m site-fence around the landuse=construction lot, with a gate gap
    towards the nearest road,
  * benches under the yard trees and rough shrub planting: front gardens of the
    old houses, and self-sown shrubs on the brownfield lot.

Everything is derived from the mapped data (buildings, surfaces, areas, tree
points); nothing here moves or invents a building or a road.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box, roads
from ks.build import arch_of

# ---- named constants (metres unless stated) -----------------------------------
YARD_MIN = 800.0            # only these shared yards get paths and clothes lines
PATH_STEP, PATH_STEP_FAR = 1.0, 2.0     # path sampling, lod 0 / lod 1
PATH_DZ = 0.09              # above terrain: yards are draped at 0.06, pavement at 0.13
PATH_W = (1.2, 1.8)         # worn path width
PATH_MAX = 36.0             # a desire path stops here
PATH_GAP = 2.5              # two paths closer than this are one path
GRAVEL_TINTS = ("#c9c2b4", "#bfb8aa", "#d0cabc")
PAVE_TINT = "#c6c3ba"
LINE_H = 2.3                # clothes-line post height
LINE_SAG = 0.24             # wire sag in the middle
CLOTH = ("#d8d4c8", "#b9c4cc", "#c9b8a4", "#a8b0a0", "#c4b2b8", "#93a0a8")
WOOD = "#8a6a42"
WIRE = "#5a5d62"
FENCE_H = 2.0               # site fence panel height
SITE_STEP = 2.5             # fence post spacing
GATE_W = 3.0                # gate opening in the site fence
PANELS = ("#6e7d84", "#7d6b55", "#8a8f94", "#75807a")   # faded blue / rust / grey
POST_C = "#6a6f73"
BENCH_N = 5
SHRUB_H = (1.1, 2.4)        # front-garden and brownfield shrub heights

_BLOCKED = ("building", "carriageway", "cut", "tram_bed", "water")


# ---------------------------------------------------------------- helpers
def _polys(g):
    """the polygons of a (multi)polygon, in a stable order"""
    if g is None:
        return []
    return [x for x in getattr(g, "geoms", [g]) if x.geom_type == "Polygon" and not x.is_empty]


def _cls(sf, x, y, kinds):
    pt = Point(x, y)
    for k in kinds:
        g = sf.get(k)
        if g is not None and g.covers(pt):
            return k
    return None


def _outward(p, q):
    """unit outward normal of a counter-clockwise ring edge p->q"""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    return dy / L, -dx / L


def _dz_for(cls):
    return {"pavement": .13, "path_paved": .13, "cycleway": .13,
            "grass": .06, "yard": .06, "wood": .06, "bare": .04}.get(cls, .02)


# ---------------------------------------------------------------- desire paths
def _desire_paths(cell, lod):
    """[(LineString, width, mat, tint)] from the tall blocks' yard-facing doors
    straight out across the shared yard until it hits a building, the roadway or
    the cell edge. One path per building per yard; overlapping ones merge."""
    sf = surfaces(cell)
    box = cell_box(cell).buffer(-1.0)          # keep the worn ribbons (half-width <= .9) inside
    yards = [g for g in _polys(sf.get("yard")) if g.area > YARD_MIN]
    if not yards:
        return []
    step = PATH_STEP if lod == 0 else PATH_STEP_FAR
    found = []
    for b in D.in_cell("buildings", cell):
        if (b.get("levels") or 0) < 4:
            continue
        R = b["ring"]
        n = len(R)
        best = {}
        for e in (b.get("edges") or []):
            if (e.get("party") or 0) > .5 or not (0 <= e["i"] < n):
                continue
            p, q = R[e["i"]], R[(e["i"] + 1) % n]
            L = math.dist(p, q)
            if L < 5:
                continue
            nx, ny = _outward(p, q)
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            for gi, pg in enumerate(yards):
                if not pg.covers(Point(mx + nx * 1.5, my + ny * 1.5)):
                    continue
                pts = [(mx + nx * .25, my + ny * .25)]
                t = .25 + step
                while t < PATH_MAX:
                    x, y = mx + nx * t, my + ny * t
                    if _cls(sf, x, y, _BLOCKED) or not box.covers(Point(x, y)):
                        break
                    pts.append((x, y))
                    t += step
                if len(pts) > 3 and (gi not in best or L > best[gi][0]):
                    best[gi] = (L, pts)
        for L, pts in best.values():
            ls = LineString(pts)
            if ls.length >= 5:
                found.append((ls, b))
    found.sort(key=lambda o: (-o[0].length, o[1]["id"]))
    keep = []
    for ls, b in found:
        if any(ls.distance(k[0]) < PATH_GAP for k in keep):
            continue
        keep.append((ls, b))
    out = []
    for ls, b in keep:
        r = rng(b["id"], "pathw")
        w = r.uniform(*PATH_W)
        if (b.get("year_est") or 0) >= 1993:
            out.append((ls, w, "paving", PAVE_TINT))
        else:
            out.append((ls, w, "gravel", r.choice(GRAVEL_TINTS)))
    return out


def _draw_paths(m, lod, items):
    zc = lambda xs, ys: ground(xs, ys) + PATH_DZ
    for ls, w, mat, tint in items:
        m.ribbon(mat, list(ls.coords), w, zc, tint)


# ---------------------------------------------------------------- clothes lines
def _line_spots(cell, sf, r, n_max=2):
    """well-spread spots in the big yards, clear of buildings and the cell edge"""
    box = cell_box(cell).buffer(-5.5)          # posts reach 4.6 m from the spot
    bpolys = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    spots = []
    for pg in _polys(sf.get("yard")):
        if pg.area <= YARD_MIN:
            continue
        inner = pg.buffer(-8.0)
        if inner.is_empty:
            continue
        n = 1 if pg.area < 2500 else (n_max if r.random() < .6 else 1)
        x0, y0, x1, y1 = inner.bounds
        got = 0
        for _ in range(60):
            if got >= n:
                break
            x, y = r.uniform(x0, x1), r.uniform(y0, y1)
            if not inner.contains(Point(x, y)) or not box.covers(Point(x, y)):
                continue
            if any(bp.distance(Point(x, y)) < 6.0 for bp in bpolys):
                continue
            if any(math.dist((x, y), s) < 14.0 for s in spots):
                continue
            spots.append((x, y))
            got += 1
    return spots


def _clothes_line(m, x, y, ang, lod, r):
    """two wooden posts and two sagging wires, sometimes with laundry on them"""
    ca, sa = math.cos(ang), math.sin(ang)
    half = r.uniform(3.2, 4.6)
    z0 = float(ground(x, y))
    for s in (-1, 1):
        px, py = x + ca * half * s, y + sa * half * s
        m.box("wood", (px, py, z0 + LINE_H / 2), (.09, .09, LINE_H), color=WOOD)
    wires = ((LINE_H - .12, LINE_SAG), (LINE_H - .62, LINE_SAG + .03))
    for h, sag in wires:
        pts = [(x + ca * half * (2 * t - 1), y + sa * half * (2 * t - 1),
                z0 + h - sag * 4 * t * (1 - t)) for t in (0, .25, .5, .75, 1)]
        m.tube("metal_dark", pts, .012, 4 if lod else 5, WIRE)
    if r.random() < .75:                                   # laundry on the lower wire
        h, sag = wires[1]
        for _ in range(r.randrange(2, 5)):
            t = r.uniform(.15, .85)
            cx = x + ca * half * (2 * t - 1)
            cy = y + sa * half * (2 * t - 1)
            cz = z0 + h - sag * 4 * t * (1 - t)
            hw, drop = r.uniform(.22, .30), r.uniform(.55, .75)
            m.quad("fabric", (cx - ca * hw, cy - sa * hw, cz), (cx + ca * hw, cy + sa * hw, cz),
                   (cx + ca * hw, cy + sa * hw, cz - drop), (cx - ca * hw, cy - sa * hw, cz - drop),
                   r.choice(CLOTH))


# ---------------------------------------------------------------- site fence
def _site_fence(m, cell, lod):
    """2 m panels around the landuse=construction lot, gate gap towards the road.
    Posts and panels that would stand inside a building are skipped: the fence
    simply stops at the wall there."""
    if lod > 0:
        return
    for a in D.in_cell("areas", cell):
        if a["kind"] != "landuse=construction":
            continue
        bpolys = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
        def in_building(x, y, half=0.0, ang=0.0):
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            for u, v in ((half, 0), (-half, 0), (0, half), (0, -half)) if half else ((0, 0),):
                if any(bp.covers(Point(x + u * ca - v * sa, y + u * sa + v * ca)) for bp in bpolys):
                    return True
            return False
        bnd = Polygon(a["ring"]).exterior
        n = max(10, int(bnd.length / SITE_STEP))
        pts = [bnd.interpolate(bnd.length * i / n) for i in range(n)]
        # the gate goes where the fence is closest to a road
        gate, bd = None, 1e18
        for rp in D.in_cell("roads", cell):
            if len(rp["pts"]) < 2:
                continue
            ls = LineString(rp["pts"])
            for p in pts:
                d = ls.distance(p)
                if d < bd:
                    bd, gate = d, p
        r = rng(a["id"], "site")
        col = r.choice(PANELS)
        for i in range(n):
            p, q = pts[i], pts[(i + 1) % n]
            px, py, qx, qy = p.x, p.y, q.x, q.y
            if not in_building(px, py):
                gz = float(ground(px, py))
                m.box("metal_dark", (px, py, gz + (FENCE_H + .1) / 2), (.07, .07, FENCE_H + .1), color=POST_C)
            mx, my = (px + qx) / 2, (py + qy) / 2
            if gate is not None and math.dist((mx, my), (gate.x, gate.y)) < GATE_W / 2 + .8:
                continue                                          # the gate opening
            L = math.dist((px, py), (qx, qy))
            if L < .4:
                continue
            ang = math.degrees(math.atan2(qy - py, qx - px))
            if in_building(mx, my, L / 2, ang):
                continue
            m.box("metal", (mx, my, float(ground(mx, my)) + FENCE_H / 2), (L, .05, FENCE_H - .04),
                  rot=ang, color=col)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    paths = _desire_paths(cell, lod)
    _draw_paths(m, lod, paths)
    if lod > 0:
        return
    sf = surfaces(cell)
    r = rng(cell, "yard")
    for x, y in _line_spots(cell, sf, r):
        ang = r.uniform(0, math.pi)
        _clothes_line(m, x, y, ang, lod, r)
    _site_fence(m, cell, lod)


# ---------------------------------------------------------------- place()
def place(cell):
    """benches under the yard trees, shrubs in the front gardens and on the brownfield"""
    sf = surfaces(cell)
    box = cell_box(cell).buffer(-1.5)          # shrub crowns reach ~1.4 m from the stem
    r = rng(cell, "props")
    special = [Polygon(a["ring"]) for a in D.in_cell("areas", cell)
               if a["kind"] in ("landuse=construction", "landuse=brownfield")]
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", ()) if p["cell"] == cell]

    # ---- benches: under trees that stand in or next to a shared yard
    yards = [g for g in _polys(sf.get("yard")) if g.area > 400]
    cands = []
    for tx, ty in trees:
        for pg in yards:
            if pg.distance(Point(tx, ty)) < 6.0:
                cands.append((tx, ty, pg))
                break
    r.shuffle(cands)
    n = 0
    for tx, ty, pg in cands:
        if n >= BENCH_N:
            break
        cx, cy = pg.centroid.x, pg.centroid.y
        d = math.dist((tx, ty), (cx, cy)) or 1.0
        bx, by = tx + (cx - tx) / d * 2.4, ty + (cy - ty) / d * 2.4
        if not box.covers(Point(bx, by)) or _cls(sf, bx, by, _BLOCKED):
            continue
        cls = _cls(sf, bx, by, ("pavement", "path_paved", "grass", "yard", "wood", "bare"))
        if cls is None or roads.in_lane(bx, by, .3):
            continue
        n += 1
        rot = math.degrees(math.atan2(ty - by, tx - bx))     # the sitter looks at the tree
        yield "furniture/bench", bx, by, float(ground(bx, by)) + _dz_for(cls), rot, 1.0

    # ---- shrubs in the front gardens of the old houses
    taken = []
    def shrub_ok(x, y, gap, in_special=True):
        if not box.covers(Point(x, y)) or _cls(sf, x, y, _BLOCKED):
            return False
        if in_special and any(sp.covers(Point(x, y)) for sp in special):
            return False
        if roads.in_lane(x, y, .3):
            return False
        if any(math.dist((x, y), t) < 2.2 for t in trees):
            return False
        if any(math.dist((x, y), s) < gap for s in taken):
            return False
        return True

    def shrub(x, y, rr):
        h = rr.uniform(*SHRUB_H)
        name, nom = ("trees/shrub", 2.0) if h < 1.9 else ("trees/shrub_b", 3.0)
        taken.append((x, y))
        yield name, x, y, float(ground(x, y)) + .02, rr.uniform(0, 360), round(h / nom, 3)

    houses = [b for b in D.in_cell("buildings", cell) if arch_of(b) == "house"]
    houses.sort(key=lambda b: b["id"])
    for b in houses:
        rh = rng(b["id"], "garden")
        if rh.random() > .62:
            continue
        R = b["ring"]
        n = len(R)
        placed = 0
        for e in (b.get("edges") or []):
            if placed >= 2:
                break
            if (e.get("party") or 0) > .5 or (e.get("road_dist") or 99) > 14 or not (0 <= e["i"] < n):
                continue
            p, q = R[e["i"]], R[(e["i"] + 1) % n]
            if math.dist(p, q) < 6:
                continue
            nx, ny = _outward(p, q)
            for u in (.3, .7):
                if placed >= 2:
                    break
                sx, sy = p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u
                off = rh.uniform(2.2, 4.2)
                x, y = sx + nx * off, sy + ny * off
                cls = _cls(sf, x, y, ("grass", "yard", "bare"))
                if cls is None or not shrub_ok(x, y, 2.2):
                    continue
                placed += 1
                yield from shrub(x, y, rh)

    # ---- self-sown shrubs on the brownfield lot
    for a in D.in_cell("areas", cell):
        if a["kind"] != "landuse=brownfield":
            continue
        pg = Polygon(a["ring"])
        inner = pg.buffer(-2.0)
        if inner.is_empty:
            continue
        rb = rng(a["id"], "rough")
        x0, y0, x1, y1 = inner.bounds
        got = 0
        for _ in range(80):
            if got >= 10:
                break
            x, y = rb.uniform(x0, x1), rb.uniform(y0, y1)
            if not inner.contains(Point(x, y)) or not shrub_ok(x, y, 3.0, in_special=False):
                continue
            got += 1
            yield from shrub(x, y, rb)