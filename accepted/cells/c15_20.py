"""c15_20 - the wedge between bul. Aleksandar Stamboliyski (tram) and Odrin lane:
1950s-60s blocks on the boulevard, a 10-storey tower in the centre yard, the old
house quarter west of Odrin, garages and sheds in every yard, an office on Todor
Alexandrov, a fuel station in the north-east corner.

What this file adds on top of the generic modules (all of it in the yards, nothing
in the traffic lanes and nothing inside the buildings):
  - worn dirt paths: people's shortcuts between the house doors and the lane,
    gravel aprons in front of the garage rows
  - low wire front gardens on some of the old houses, clothes lines in the gaps
  - benches under the courtyard trees (the tower entrance, the north yard)
  - waste-container groups at the yard edges, next to the sheds
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

# dz of the generic ground surfaces, kept in sync with gen/props/furniture.py
BASE_DZ = {"carriageway": 0.0, "parking": 0.0, "tram_bed": 0.0, "pavement": 0.13, "path_paved": 0.13,
           "cycleway": 0.13, "steps": 0.13, "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
           "playground": 0.06, "flowerbed": 0.06, "pitch": 0.06, "bare": 0.0, "industrial": 0.0, "water": -0.6}
BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
SOIL = "#c9bda9"          # worn dirt, a light tint over the soil texture
GRAVEL = "#c4bdb0"
_CTX = None
_SFC = {}


def _ctx(cell):
    if cell not in _SFC:
        sf = surfaces(cell)
        pre = {}
        for k, g in sf.items():
            try:
                shapely.prepare(g); pre[k] = g
            except Exception:
                pass
        _SFC[cell] = (sf, pre)
    return _SFC[cell]


def _cls(ctx, x, y):
    sf, pre = ctx
    for k in BLOCK:
        g = pre.get(k)
        if g is not None and shapely.covers(g, Point(x, y)): return k
    for k in ("pavement", "path_paved", "path_unpaved", "parking", "playground", "flowerbed", "grass", "wood", "yard", "bare", "industrial"):
        g = pre.get(k)
        if g is not None and shapely.covers(g, Point(x, y)): return k
    return None


def _free(ctx, x, y, kinds):
    """stands on one of `kinds`, out of any traffic lane"""
    if _cls(ctx, x, y) not in kinds: return False
    return not R.in_lane(x, y, .25)


def _path(m, pts, w, mat, dz, step=2.0, ctx=None, tint=None, kinds=("yard", "grass", "bare", "wood", "path_unpaved")):
    """worn path: buffer the polyline, keep only what is on open ground, drape it"""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
    if ctx is not None:
        sf, _ = ctx
        keep = [sf[k] for k in kinds if sf.get(k) is not None]
        g = g.intersection(shapely.union_all(keep)) if keep else Polygon()
    if g.is_empty or g.area < 1: return
    m.drape(mat, g, dz, step, tint)


def _fence(m, ring, h=1.7, post_step=2.8, strands=(.45, .9, 1.35), wire="#6d6a63", z0=None, avoid=None):
    """wire fence: concrete posts + strands, along a closed or open 2D ring"""
    pts = list(ring.coords)
    if ring.is_closed and pts and math.dist(pts[0], pts[-1]) < .01: pts = pts[:-1]
    if len(pts) < 2: return
    closed = ring.is_closed
    line = LineString([*pts, pts[0]] if closed else pts)
    n = max(2, int(line.length / post_step))
    P = [line.interpolate(i * line.length / n) for i in range(n + (0 if closed else 1))]
    ded = []
    for p in P:
        if not ded or math.dist((ded[-1].x, ded[-1].y), (p.x, p.y)) > .05: ded.append(p)
    if len(ded) >= 2 and math.dist((ded[0].x, ded[0].y), (ded[-1].x, ded[-1].y)) < .05 and closed: ded[-1] = ded[0]
    P = ded
    runs, run = [], []
    for p in P:
        if avoid is not None and avoid(p.x, p.y):
            if len(run) >= 2: runs.append(run)
            run = []
        else:
            run.append(p)
    if len(run) >= 2: runs.append(run)
    for run in runs:
        if len(run) < 2: continue
        zz = [(z0(p.x, p.y) if z0 else ground(p.x, p.y) + BASE_DZ.get(_cls(_CTX, p.x, p.y) or "yard", .06)) for p in run]
        for p, z in zip(run, zz):
            m.box("concrete", (p.x, p.y, z + h / 2), (.11, .11, h), color="#a9a49a")
        for hh in strands:
            m.tube("metal_dark", [(p.x, p.y, z + hh) for p, z in zip(run, zz)], .011, 4, wire, caps=False)


def _blocked(bld_polys):
    """x, y -> True where a fence must not stand: traffic lane or inside a building"""
    for g in bld_polys: shapely.prepare(g)

    def f(x, y):
        if R.in_lane(x, y, .5): return True
        return any(shapely.covers(g, Point(x, y)) for g in bld_polys)
    return f


def _clothesline(m, a, b, r, n=3):
    """two wooden posts + two wires + a few garments between them"""
    ax, ay = a; bx, by = b
    za = ground(ax, ay) + .06; zb = ground(bx, by) + .06
    for (x, y, z) in ((ax, ay, za), (bx, by, zb)):
        m.tube("wood", [(x, y, z), (x, y, z + 2.05)], .045, 5, "#7a6248")
    for hh in (1.55, 1.95):
        m.tube("metal_dark", [(ax, ay, za + hh), (bx, by, zb + hh)], .007, 4, "#8a877f", caps=False)
    dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy) or 1
    cols = ["#d8d3c8", "#a8b4c0", "#c9a06a", "#93a58c", "#c07a6a"]
    for i in range(n):
        t = (i + 1) / (n + 1)
        x, y = ax + dx * t, ay + dy * t
        z = za + (zb - za) * t + 1.95
        w = r.uniform(.38, .62); h = r.uniform(.55, .85)
        px, py = -dy / L * w / 2, dx / L * w / 2
        m.quad("fabric", (x - px, y - py, z), (x + px, y + py, z),
               (x + px * .8, y + py * .8, z - h), (x - px * .8, y - py * .8, z - h),
               color=r.choice(cols))


def _garden(m, ctx, house_poly, r, avoid=None):
    """low wire front garden: a fence around the plot rectangle, the house footprint
    itself left open (no posts inside it), a soil bed inside"""
    x0, y0, x1, y1 = house_poly.bounds
    ring = Polygon([(x0 - 2.2, y0 - 2.2), (x1 + 2.2, y0 - 2.2), (x1 + 2.2, y1 + 2.2), (x0 - 2.2, y1 + 2.2)])
    house = house_poly.buffer(.2)

    def av(x, y):
        if avoid is not None and avoid(x, y): return True
        return shapely.covers(house, Point(x, y))
    _fence(m, ring.exterior, h=.95, post_step=2.4, strands=(.35, .75), z0=lambda x, y: ground(x, y) + .06, avoid=av)
    bed = ring.difference(house_poly)
    sf, _ = ctx
    keep = [sf[k] for k in ("yard", "grass", "bare") if sf.get(k) is not None]
    if keep: bed = bed.intersection(shapely.union_all(keep))
    if not bed.is_empty and bed.area > 2:
        m.drape("soil", bed, .075, 2.0)


def _apron(m, ctx, polys, r, pad=1.8, tint=GRAVEL, step=2.0, kinds=("yard", "bare", "grass", "parking")):
    """flat gravel/soil pad hugging a set of building footprints (garage fronts, sheds)"""
    g = shapely.union_all([shapely.Polygon(p["ring"]).buffer(pad, join_style=1) for p in polys]).simplify(.3)
    for p in polys: g = g.difference(shapely.Polygon(p["ring"]))
    sf, _ = ctx
    keep = [sf[k] for k in kinds if sf.get(k) is not None]
    if keep: g = g.intersection(shapely.union_all(keep))
    if not g.is_empty and g.area > 4:
        m.drape("gravel", g, .08, step, tint)


def build(cell, m, lod):
    global _CTX
    if lod != 0: return                       # the generic modules are enough at lod 1
    ctx = _ctx(cell)
    _CTX = ctx
    sf = ctx[0]
    bld = D.in_cell("buildings", cell)
    by = {b["id"]: b for b in bld}
    _box = shapely.box(*D.cells[cell]["bounds"]).buffer(10)
    near_b = [shapely.Polygon(bb["ring"]) for bb in D.buildings if shapely.Polygon(bb["ring"]).intersects(_box)]
    avoid_all = _blocked(near_b)

    # ---------------- worn paths ----------------------------------------------
    # no tint: the soil texture is russet and any tint multiplies it to mud
    # house quarter west of Odrin: a shortcut along the houses
    _path(m, [(1248, 2478), (1246, 2487), (1250, 2496), (1244, 2506), (1247, 2517), (1243, 2528)],
          1.5, "soil", .075, ctx=ctx)
    _path(m, [(1224, 2518), (1232, 2522), (1241, 2523), (1250, 2520)], 1.4, "soil", .075, ctx=ctx)
    _path(m, [(1237, 2531), (1240, 2538), (1238, 2545)], 1.4, "soil", .075, ctx=ctx)
    # centre yard: from the lane past the garages to the tower
    _path(m, [(1301, 2495), (1310, 2500), (1320, 2503), (1328, 2506)], 1.6, "soil", .075, ctx=ctx)
    _path(m, [(1310, 2512), (1314, 2520), (1317, 2526)], 1.5, "soil", .075, ctx=ctx)
    # north yard: between the sheds and the kiosk
    _path(m, [(1277, 2543), (1272, 2548), (1266, 2552), (1263, 2556)], 1.5, "soil", .075, ctx=ctx)
    _path(m, [(1270, 2560), (1273, 2565), (1276, 2569)], 1.4, "soil", .075, ctx=ctx)
    # east quarter: houses to the garages, and down to the fuel station parking
    _path(m, [(1359, 2472), (1360, 2478), (1368, 2481), (1376, 2483)], 1.5, "soil", .075, ctx=ctx)
    _path(m, [(1384, 2496), (1384, 2504), (1385, 2509)], 1.4, "soil", .075, ctx=ctx)
    _path(m, [(1365, 2551), (1372, 2554), (1380, 2557), (1388, 2558)], 1.8, "gravel", .08, ctx=ctx, step=2.0)

    # ---------------- gravel aprons at the garage rows and sheds --------------
    gar_c = [by[i] for i in ("w1274492977", "w1274492973") if i in by]
    if gar_c: _apron(m, ctx, gar_c, None, pad=2.0)
    gar_b = [by[i] for i in ("w312343530", "w1274492980", "w1274483844") if i in by]
    if gar_b: _apron(m, ctx, gar_b, None, pad=1.8)
    sheds = [by[i] for i in ("w312343992", "w1274483848", "w312343989") if i in by]
    if sheds: _apron(m, ctx, sheds, None, pad=1.6, tint="#bfb6a4")

    # ---------------- front gardens on the old houses -------------------------
    if True:
        for bid in ("w740111578", "w312343986", "w312343988", "w312343998", "w1274483842",
                    "w1274492982", "w312342513", "w312342529", "w312342528", "w312343537"):
            b = by.get(bid)
            if b is None: continue
            rr = rng(b["id"], "garden")
            if rr.random() > .38: continue
            _garden(m, ctx, shapely.Polygon(b["ring"]), rr, avoid=avoid_all)

    # ---------------- clothes lines in the gaps -------------------------------
    spots = [((1247, 2483), (1253, 2488)), ((1244, 2511), (1249, 2515)), ((1231, 2526), (1237, 2529)),
             ((1312, 2497), (1318, 2495)), ((1271, 2557), (1276, 2560))]
    for a, b in spots:
        if _free(ctx, *a, kinds=("yard", "grass")) and _free(ctx, *b, kinds=("yard", "grass")):
            mid = Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if all(shapely.Polygon(bb["ring"]).distance(mid) > 1.2 for bb in bld):
                _clothesline(m, a, b, rng(a, b, "cl"))


def place(cell):
    ctx = _ctx(cell)

    # benches under the courtyard trees (facing away from the trunk), on the right dz
    for x, y, ang in ((1301, 2518, 200), (1303, 2524, 240), (1242, 2524, 160),
                      (1270, 2570, 300), (1345, 2474, 60), (1237, 2544, 20)):
        kinds = ("yard", "grass", "pavement", "path_paved")
        if not _free(ctx, x, y, kinds): continue
        z = ground(x, y) + BASE_DZ.get(_cls(ctx, x, y) or "yard", .06)
        yield "furniture/bench_iron", x, y, z, ang, 1.0

    # waste-container groups at the yard edges, next to the sheds and garages
    for x, y in ((1252, 2533), (1290, 2540), (1313, 2545), (1352, 2524), (1345, 2470)):
        if _free(ctx, x, y, ("yard", "grass")):
            ang = rng(x, y, "wd").uniform(0, 180)
            yield "furniture/container_green", x, y, ground(x, y) + .06, ang, 1.0
            yield "furniture/container_green", x + math.cos(math.radians(ang + 90)) * 1.6, y + math.sin(math.radians(ang + 90)) * 1.6, ground(x, y) + .06, ang, 1.0
            if rng(x, y, "bag").random() < .7:
                r = rng(x, y, "bag2")
                yield "furniture/trashbag", x + r.uniform(-1.6, 1.6), y + r.uniform(-1.6, 1.6), ground(x, y) + .06, r.uniform(0, 360), r.uniform(.85, 1.1)