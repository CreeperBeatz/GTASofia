"""c13_17 - Serdika estate, east half: the Гюешево corner with the two low shops, the
big panel slabs 17/18/19, the car park, and the last village houses with their yards.

What this file adds on top of the generic modules:
  - the village playground: a sand bed with a swing, a slide, a climbing frame and
    spring riders (the data has the point but no area, so the generic furniture
    module leaves it empty)
  - worn dirt paths between the village houses and clothes lines in the gaps
  - a paved apron under the staircases of blocks 18 and 19, benches by the doors
  - a few terrace tables and a bin by the shops on Гюешево
  - a parking booth at the car-park entrance and waste containers in the
    industrial corner by the east road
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
_SFC = {}
_CTX = None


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


def _free(ctx, x, y, kinds, margin=.4):
    """stands on one of `kinds`, out of any traffic lane"""
    if _cls(ctx, x, y) not in kinds: return False
    return not R.in_lane(x, y, margin)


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
    """wire fence: concrete posts + strands, along a closed or open 2D ring.
    `avoid(x, y)` -> True skips that span (lane, building...)"""
    pts = list(ring.coords)
    if ring.is_closed and pts and math.dist(pts[0], pts[-1]) < .01: pts = pts[:-1]
    if len(pts) < 2: return
    closed = ring.is_closed
    line = LineString([*pts, pts[0]] if closed else pts)
    # resample every post_step, then split into runs that avoid the blocked spots
    n = max(2, int(line.length / post_step))
    P = [line.interpolate(i * line.length / n) for i in range(n + (0 if closed else 1))]
    ded = []
    for p in P:
        if not ded or math.dist((ded[-1].x, ded[-1].y), (p.x, p.y)) > .05: ded.append(p)
    P = ded
    runs, run = [], []
    for p in P:
        blocked = avoid is not None and avoid(p.x, p.y)
        if blocked:
            if len(run) >= 2: runs.append(run)
            run = []
        else:
            run.append(p)
    if len(run) >= 2: runs.append(run)
    if closed and runs and avoid is None:
        runs = [[*runs[0], runs[0][0]]]
    for run in runs:
        if len(run) < 2: continue
        row_closed = closed and avoid is None and run is runs[0]
        zz = [z0(p.x, p.y) if z0 else ground(p.x, p.y) + BASE_DZ.get(_cls(_CTX, p.x, p.y) or "yard", .06) for p in run]
        if row_closed: zz.append(zz[0])
        for p, z in zip(run, zz):
            m.box("concrete", (p.x, p.y, z + h / 2), (.09, .09, h), color="#948f86")
        for hh in strands:
            row = [(p.x, p.y, z + hh) for p, z in zip(run, zz)]
            if row_closed: row.append(row[0])
            m.tube("metal_dark", row, .011, 4, wire, caps=False)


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
    dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy)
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
        m.drape("soil", bed, .075, 2.0, "#b9a98e")


def _booth(m, x, y, rot=0.0):
    """the little barrier booth at the car-park entrance: concrete box, flat roof,
    a band of glass on the road side"""
    z = ground(x, y)
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)

    def T(dx, dy, dz):
        return (x + dx * ca - dy * sa, y + dx * sa + dy * ca, z + dz)
    m.box("concrete", T(0, 0, 1.35), (2.4, 2.0, 2.7), rot=rot, color="#b3ada1")
    m.box("concrete", T(0, 0, 2.78), (2.7, 2.3, .16), rot=rot, color="#8f8a80")     # roof slab
    m.box("glass", T(0, -1.02, 1.7), (1.5, .06, .9), rot=rot, color="#7d97a3")       # window band
    m.box("metal_dark", T(1.45, 0, .55), (.1, .1, 1.1), rot=rot, color="#6d6a63")    # barrier post
    m.tube("metal_dark", [T(1.45, 0, 1.05), T(4.3, 0, 1.05)], .05, 5, "#b8b2a6", caps=True)  # raised barrier


def build(cell, m, lod):
    global _CTX
    r = rng(cell, "cell")
    ctx = _ctx(cell)
    _CTX = ctx
    sf = ctx[0]
    bld = [b for b in D.in_cell("buildings", cell)]
    _box = shapely.box(*D.cells[cell]["bounds"]).buffer(10)
    near_b = [shapely.Polygon(bb["ring"]) for bb in D.buildings if shapely.Polygon(bb["ring"]).intersects(_box)]
    avoid_all = _blocked(near_b)

    # ---------------- village playground: sand bed + approaches ---------------
    if lod == 0:
        px, py = 860.4, 1820.5
        disc = Point(px, py).buffer(6.2, resolution=24)
        keep = [sf[k] for k in ("yard", "grass", "bare") if sf.get(k) is not None]
        bed = disc.intersection(shapely.union_all(keep)) if keep else Polygon()
        bed = bed.difference(shapely.union_all(near_b))
        for k in ("path_paved", "pavement", "carriageway"):
            if sf.get(k) is not None: bed = bed.difference(sf[k])
        if not bed.is_empty:
            m.drape("sand", bed, .08, 2.0, "#d8c9a4")
        # worn approaches from the footpaths to the sand edge
        _path(m, [(864.6, 1815.6), (870, 1810), (876, 1806)], 1.3, "soil", .075, ctx=ctx, tint=SOIL)
        _path(m, [(855.6, 1824.7), (850, 1829), (846, 1833)], 1.3, "soil", .075, ctx=ctx, tint=SOIL)
        _path(m, [(861.7, 1826.8), (866, 1831), (870, 1834)], 1.2, "soil", .075, ctx=ctx, tint=SOIL)

    # ---------------- village: worn paths, clothes lines, front gardens ------
    if lod == 0:
        _path(m, [(938, 1868), (946, 1872), (954, 1876), (962, 1880)], 1.5, "soil", .075, ctx=ctx, tint=SOIL)
        _path(m, [(966, 1862), (974, 1868), (982, 1874)], 1.4, "soil", .075, ctx=ctx, tint=SOIL)
        _path(m, [(944, 1886), (952, 1890), (960, 1894)], 1.4, "soil", .075, ctx=ctx, tint=SOIL)
        _path(m, [(988, 1878), (992, 1886), (996, 1894)], 1.3, "soil", .075, ctx=ctx, tint=SOIL)
        # shop-yard track by the small workshops north of the village
        _path(m, [(950, 1846), (958, 1842), (966, 1844), (974, 1848)], 2.2, "gravel", .08, ctx=ctx,
              tint="#c4bdb0", kinds=("yard", "bare", "grass"))

        houses = [b for b in bld if b["kind"] in ("house", "yes") and b["levels"] <= 2 and 1840 < b["centre"][1] < 1910]
        for b in houses:
            g = shapely.Polygon(b["ring"])
            rr = rng(b["id"], "garden")
            if rr.random() > .35: continue
            _garden(m, ctx, g, rr, avoid=avoid_all)
        spots = [((943, 1865), (949, 1869)), ((968, 1874), (974, 1878)), ((955, 1887), (961, 1891)), ((988, 1892), (994, 1896))]
        for a, b in spots:
            if _free(ctx, *a, kinds=("yard", "grass")) and _free(ctx, *b, kinds=("yard", "grass")):
                mid = Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                if all(shapely.Polygon(bb["ring"]).distance(mid) > 1.2 for bb in bld):
                    _clothesline(m, a, b, rng(a, b, "cl"))

    # ---------------- estate: entrance aprons of paving (blocks 18, 19) -------
    if lod == 0:
        for bid, e_i in (("w23056550", 2), ("w23056548", 3)):
            b = D.by_id[bid]
            Rg = b["ring"]; p, q = Rg[e_i], Rg[(e_i + 1) % len(Rg)]
            dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
            nx, ny = dy / L, -dx / L                      # outward normal (CCW ring)
            for e in b.get("entrances", []):
                if e.get("edge") != e_i: continue
                s = min(max(e.get("at", 0), 0), L)
                ex, ey = p[0] + dx / L * s + nx * 1.5, p[1] + dy / L * s + ny * 1.5
                g = Point(ex, ey).buffer(1.6)
                keep = [sf[k] for k in ("yard", "pavement", "path_paved", "grass") if sf.get(k) is not None]
                g = g.intersection(shapely.union_all(keep))
                if not g.is_empty and g.area > 2:
                    m.drape("paving_slab", g, .10, 2.0, "#c6c0b2")

    # ---------------- the parking booth at the car-park entrance --------------
    if lod == 0:
        bx, by = 884.0, 1912.5
        if not R.in_lane(bx, by, 2.6) and all(not shapely.covers(g, Point(bx, by)) for g in near_b):
            _booth(m, bx, by, rot=-52)


def place(cell):
    ctx = _ctx(cell)
    r = rng(cell, "props")

    # ---- the village playground set around its point -------------------------
    px, py = 860.4, 1820.5
    z = ground(px, py) + .06
    for nm, ang, rad in (("swing", 200, 3.4), ("slide", 320, 3.6), ("climbing_frame", 80, 4.0), ("spring_rider", 140, 2.6)):
        x, y = px + math.cos(math.radians(ang)) * rad, py + math.sin(math.radians(ang)) * rad
        if _free(ctx, x, y, ("yard", "grass", "bare")):
            yield "furniture/" + nm, x, y, z, ang + 90, 1.0
    # a bench for the grandparents, at the edge of the sand, facing the middle
    for ang in (20, 60, 100):
        x, y = px + math.cos(math.radians(ang)) * 6.8, py + math.sin(math.radians(ang)) * 6.8
        if _free(ctx, x, y, ("yard", "grass", "bare")):
            yield "furniture/bench_iron", x, y, z, ang + 90, 1.0
            break

    # ---- terrace by the shops on Гюешево: the pavement pockets at the two ends
    for x, y, ang, nm in ((831.4, 1889.8, 230, "furniture/bench"), (829.6, 1888.4, 230, "furniture/picnic_table"),
                          (826.6, 1919.2, 142, "furniture/bench_iron"), (832.8, 1890.8, 0, "furniture/trashbag")):
        if _free(ctx, x, y, ("pavement", "path_paved", "grass", "yard")):
            yield nm, x, y, ground(x, y) + .13, ang, r.uniform(.9, 1.05) if nm.endswith("table") else 1.0

    # ---- benches at the staircases of blocks 18 and 19 ------------------------
    for bid, e_i in (("w23056550", 2), ("w23056548", 3)):
        b = D.by_id[bid]
        Rg = b["ring"]; p, q = Rg[e_i], Rg[(e_i + 1) % len(Rg)]
        dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
        nx, ny = dy / L, -dx / L
        ents = [e for e in b.get("entrances", []) if e.get("edge") == e_i]
        for k, e in enumerate(ents[::2]):
            s = min(max(e.get("at", 0), 0), L)
            x, y = p[0] + dx / L * s + nx * 2.2, p[1] + dy / L * s + ny * 2.2
            if _free(ctx, x, y, ("yard", "grass", "pavement", "path_paved")):
                rot = math.degrees(math.atan2(-nx, -ny))     # bench faces away from the wall
                yield "furniture/bench_iron" if k % 2 else "furniture/bench", x, y, ground(x, y) + .13, rot, 1.0

    # ---- waste container groups by the blocks and in the village --------------
    for x, y in ((866, 1884), (928, 1892), (946, 1868), (977, 1858)):
        if _free(ctx, x, y, ("yard", "grass")):
            ang = rng(x, y, "wd").uniform(0, 180)
            x2 = x + math.cos(math.radians(ang + 90)) * 1.5; y2 = y + math.sin(math.radians(ang + 90)) * 1.5
            if not _free(ctx, x2, y2, ("yard", "grass")): continue
            yield "furniture/container", x, y, ground(x, y) + .06, ang, 1.0
            yield "furniture/container", x2, y2, ground(x, y) + .06, ang, 1.0
            if rng(x, y, "bag").random() < .7:
                bx, by = x + r.uniform(-1.5, 1.5), y + r.uniform(-1.5, 1.5)
                if _free(ctx, bx, by, ("yard", "grass")):
                    yield "furniture/trashbag", bx, by, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.85, 1.1)

    # ---- the industrial corner: containers and a skip by the east road --------
    for x, y, nm in ((988, 1828, "furniture/container"), (991, 1833, "furniture/container_green"),
                     (985, 1822, "furniture/trashbag"), (993, 1826, "furniture/block")):
        if _free(ctx, x, y, ("industrial", "bare", "yard", "grass"), margin=.6):
            yield nm, x, y, ground(x, y) + .06, rng(x, y, "ind").uniform(0, 180), 1.0

    # ---- a few bollards where the car park meets the footway ------------------
    for x, y in ((883, 1910), (887, 1908), (891, 1911), (895, 1909)):
        if _free(ctx, x, y, ("parking", "pavement", "path_paved", "yard"), margin=.3):
            yield "furniture/bollard", x, y, ground(x, y) + .1, 0, 1.0