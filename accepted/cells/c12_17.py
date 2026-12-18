"""c12_17 - Serdika estate, west half: the panel blocks (13-16A), the towers, and the
old village of small houses with its sheds by the Vladayska canal.

What this file adds on top of the generic modules:
  - worn dirt paths through the village and the shed yard (people's shortcuts)
  - the substation yard fence (power=substation ring in the data)
  - low wire front gardens in the village, clothes lines between the houses
  - a small paved apron by the old chapel
  - benches and waste containers at the panel-block entrances and by the canal
  - a small playground for the village kids is NOT here (no data for it); the estate
    corners get benches and container groups instead
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

# dz of the generic ground surfaces, kept in sync with gen/props/furniture.py
BASE_DZ = {"carriageway": 0.0, "parking": 0.0, "tram_bed": 0.0, "pavement": 0.13, "path_paved": 0.13,
           "cycleway": 0.13, "steps": 0.13, "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
           "playground": 0.06, "flowerbed": 0.06, "pitch": 0.06, "bare": 0.0, "industrial": 0.0, "water": -0.6}
BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
SOIL = "#c9bda9"          # worn dirt, a light tint over the soil texture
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
    if len(ded) >= 2 and math.dist((ded[0].x, ded[0].y), (ded[-1].x, ded[-1].y)) < .05 and closed: ded[-1] = ded[0]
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
        zz = [(ground(p.x, p.y) + BASE_DZ.get(_cls(_CTX, p.x, p.y) or "yard", .06)) if (z0 is None and row_closed)
              else (z0(p.x, p.y) if z0 else ground(p.x, p.y) + BASE_DZ.get(_cls(_CTX, p.x, p.y) or "yard", .06))
              for p in run]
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

    # ---------------- village: worn paths ------------------------------------
    if lod == 0:
        _path(m, [(613, 1838), (622, 1843), (632, 1841), (641, 1844)], 1.6, "soil", .075, ctx=ctx, tint=SOIL)
        _path(m, [(664, 1818), (655, 1823), (646, 1822), (638, 1825)], 1.5, "soil", .075, ctx=ctx, tint=SOIL)
        _path(m, [(626, 1857), (620, 1850), (612, 1845), (606, 1841)], 1.5, "soil", .075, ctx=ctx, tint=SOIL)
        _path(m, [(652, 1836), (645, 1832), (637, 1831), (630, 1834)], 1.4, "soil", .075, ctx=ctx, tint=SOIL)
        # shed / garage yard in the north
        _path(m, [(601, 1928), (604, 1938), (610, 1947), (618, 1954)], 2.6, "gravel", .08, ctx=ctx, step=2.0,
              tint="#c4bdb0", kinds=("yard", "bare", "grass"))
        _path(m, [(601, 1943), (608, 1948), (614, 1953)], 1.8, "gravel", .08, ctx=ctx, step=2.0,
              tint="#c4bdb0", kinds=("yard", "bare", "grass"))

    # chapel apron (old crossroads chapel at 602,1806)
    if lod == 0:
        g = Polygon([(604, 1801), (611, 1802), (613, 1807), (610, 1812), (604, 1812)]).buffer(.4)
        keep = [sf[k] for k in ("yard", "grass", "pavement", "path_paved") if sf.get(k) is not None]
        g = g.intersection(shapely.union_all(keep))
        if not g.is_empty:
            m.drape("paving_slab", g, .10, 2.0, "#c8c2b4")

    # ---------------- substation yard fence ----------------------------------
    sub = D.by_id.get("w312217408")
    if sub is not None:
        ring = shapely.Polygon(sub["ring"]).buffer(1.6, join_style=1).simplify(.3)
        ring = ring.exterior if ring.geom_type == "Polygon" else shapely.MultiPoint()
        if lod == 0:
            _fence(m, ring, h=1.85, post_step=2.7, strands=(.4, .8, 1.2, 1.6), z0=lambda x, y: ground(x, y) + .06, avoid=avoid_all)
        else:
            _fence(m, ring, h=1.85, post_step=5.5, strands=(.9,), z0=lambda x, y: ground(x, y) + .06, avoid=avoid_all)
        if lod == 0:
            pad = shapely.Polygon(sub["ring"]).buffer(1.5, join_style=1).difference(shapely.Polygon(sub["ring"]))
            for k in ("carriageway", "parking", "water", "building"):
                if sf.get(k) is not None: pad = pad.difference(sf[k])
            if not pad.is_empty and pad.area > 4:
                m.drape("gravel", pad, .07, 2.0, "#c4bdb0")

    # ---------------- village front gardens + clothes lines ------------------
    if lod == 0:
        houses = [b for b in bld if b["kind"] in ("house", "yes") and b["levels"] <= 2 and b["centre"][1] < 1880]
        hp = [(shapely.Polygon(b["ring"]), b) for b in houses]
        avoid = avoid_all
        # gardens: pick houses that face open ground to the south-west
        for g, b in hp:
            x0, y0, x1, y1 = g.bounds
            mid = Point((x0 + x1) / 2, (y0 + y1) / 2)
            # street side = direction of the nearest road
            near = min(((LineString(rr["pts"]), rr) for rr in D.roads if shapely.LineString(rr["pts"]).distance(mid) < 30),
                       key=lambda t: t[0].distance(mid), default=None)
            if near is None: continue
            q = nearest_points(near[0], mid)[1]
            if g.distance(q) > 14: continue
            rr = rng(b["id"], "garden")
            if rr.random() > .3: continue
            _garden(m, ctx, g, rr, avoid=avoid)
        # clothes lines in the gaps between houses (both ends must be free ground)
        spots = [((630, 1846), (636, 1850)), ((644, 1834), (650, 1830)), ((616, 1826), (622, 1822)), ((628, 1826), (634, 1829))]
        for a, b in spots:
            if _free(ctx, *a, kinds=("yard", "grass")) and _free(ctx, *b, kinds=("yard", "grass")):
                mid = Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                if all(shapely.Polygon(bb["ring"]).distance(mid) > 1.2 for bb in houses):
                    _clothesline(m, a, b, rng(a, b, "cl"))

    # ---------------- estate: entrance aprons of paving ----------------------
    if lod == 0:
        for bid, e_i in (("w23056593", 3), ("w23056594", 37), ("w167325328", 3)):
            b = D.by_id[bid]
            Rg = b["ring"]; p, q = Rg[e_i], Rg[(e_i + 1) % len(Rg)]
            d = shapely.LineString([p, q]); n = shapely.LineString([p, q])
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


def place(cell):
    ctx = _ctx(cell)
    r = rng(cell, "props")

    # benches at the panel entrances and by the canal
    for bid, e_i in (("w23056593", 3), ("w23056594", 37), ("w23056600", None), ("w23056598", None)):
        b = D.by_id[bid]
        if e_i is None:
            # towers: bench on the free corner of the block
            g = shapely.Polygon(b["ring"]); c = g.centroid
            for ang in (30, 120, 210, 300):
                x, y = c.x + math.cos(math.radians(ang)) * 14, c.y + math.sin(math.radians(ang)) * 14
                if _free(ctx, x, y, ("yard", "grass", "pavement", "path_paved")):
                    yield "furniture/bench_iron", x, y, ground(x, y) + .13, ang + 90, 1.0
                    break
            continue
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

    # waste container groups by the entrances and in the village
    for x, y in ((742, 1885), (757, 1934), (623, 1848), (659, 1830)):
        if _free(ctx, x, y, ("yard", "grass")):
            ang = rng(x, y, "wd").uniform(0, 180)
            yield "furniture/container", x, y, ground(x, y) + .06, ang, 1.0
            yield "furniture/container", x + math.cos(math.radians(ang + 90)) * 1.5, y + math.sin(math.radians(ang + 90)) * 1.5, ground(x, y) + .06, ang, 1.0
            if rng(x, y, "bag").random() < .7:
                yield "furniture/trashbag", x + r.uniform(-1.5, 1.5), y + r.uniform(-1.5, 1.5), ground(x, y) + .06, r.uniform(0, 360), r.uniform(.85, 1.1)

    # two benches facing the canal
    for x, y, ang in ((641, 1902, 135), (663, 1920, 135)):
        if _free(ctx, x, y, ("grass", "yard")):
            yield "furniture/bench_iron", x, y, ground(x, y) + .06, ang, 1.0