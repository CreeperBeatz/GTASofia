"""Cell c48_20 (Baba Tonka / Баба Тонка, villa quarter of Krasno Selo): the worn
dirt paths people actually walk from their gates to the street, concrete aprons in
front of the garage rows, clothes lines in the front gardens, and the little park
with the playground: benches by the footway, a flower bed ring around the "Stone
animals" sculpture, worn grass where everyone crosses.  Nothing tall near a
carriageway, nothing inside a building."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

BOX = box(7800, 2400, 8000, 2600)

# ---- worn path colours (gravel-dust over the yard grass)
DIRT = ("#c3b9a3", "#bcb29c", "#cabfa9")
DIRT_DARK = ("#b0a48e", "#a89c86")
CONC = "#a9a59d"
STAIN = ("#8f8b83", "#b6b2aa")
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
DIRT_Z = 0.10          # dirt path over the 0.06 yard grass, below the 0.13 pavement
CONC_Z = 0.13
PATH_W = 1.3           # one person + a stroller, not a drive


# ---------------------------------------------------------------- helpers
def _site(cell):
    """surface class under a point, with the same z offsets the props use"""
    sf = surfaces(cell)
    block = ("building", "cut", "carriageway", "tram_bed", "water")
    dz = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
          "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
          "pitch": 0.06, "flowerbed": 0.06, "parking": 0.00, "yard": 0.06}

    def cls(x, y):
        pt = Point(x, y)
        for k in block:
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt):
                return k
        for k, g in sf.items():
            if k not in block and g is not None and g not in (None,) and shapely.covers(g, pt):
                return k
        return None
    return cls, dz, sf


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches=True, keep=None):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1).intersection(BOX)
    if keep is not None:
        g = g.intersection(keep)
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 12))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.8, 2.0)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(DIRT_DARK) if r.random() < .6 else r.choice(DIRT))


def _clothesline(m, p0, p1, r):
    """Two wooden poles and a sagging wire with a couple of things on it."""
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 2.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.25, 0.75) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def _blob(m, cx, cy, rad, r, mat, dz, tint, sq=0.8):
    """A worn / planted patch: one wobbly blob on the ground."""
    n = 9
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = rad * r.uniform(0.75, 1.2)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a) * sq))
    g = Polygon(pts).intersection(BOX)
    if g.is_empty or g.area < 0.5:
        return
    m.drape(mat, g, dz, 2, tint)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "c48_20")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    cls, dz, sf = _site(cell)
    bld = sf.get("building")
    road = next((x for x in D.in_cell("roads", cell) if x["kind"] == "residential"), None)
    rl = LineString([p[:2] for p in road["pts"]]) if road else None
    halfw = (road or {}).get("width", 6) / 2

    # ---- worn paths: front gate of every street-facing house to the kerb
    if rl is not None:
        for b in D.in_cell("buildings", cell):
            if b["kind"] in ("garage", "garages", "shed") or b.get("pois"):
                continue
            free = [e for e in b["edges"] if e["party"] < .5 and e.get("road_dist", 99) < 22]
            if not free:
                continue
            e = max(free, key=lambda e: e["len"])
            Rr = list(b["ring"])
            i = e["i"]
            p, q = Rr[i], Rr[(i + 1) % len(Rr)]
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            n = e["normal"]
            start = (mid[0] + n[0] * 1.6, mid[1] + n[1] * 1.6)
            if bld is not None and bld.covers(Point(*start)):
                continue
            qp = nearest_points(Point(*start), rl)[1]
            if Point(*start).distance(rl) > 30:
                continue
            end = (qp.x + (start[0] - qp.x) / max(.01, math.hypot(start[0] - qp.x, start[1] - qp.y)) * (halfw + .45),
                   qp.y + (start[1] - qp.y) / max(.01, math.hypot(start[0] - qp.x, start[1] - qp.y)) * (halfw + .45))
            line = LineString([start, end])
            ok = True
            for t in [k / 8 for k in range(9)]:
                x, y = line.interpolate(t, normalized=True).coords[0]
                if not BOX.contains(Point(x, y)):
                    ok = False
                    break
                if R.in_lane(x, y, .1) or (bld is not None and bld.covers(Point(x, y))):
                    ok = False
                    break
            if not ok or math.dist(start, end) < 3:
                continue
            _ribbon(m, [start, end], PATH_W + r.uniform(-.15, .25), "gravel", r.choice(DIRT), DIRT_Z, step, r, fine)

    # ---- village lanes between the house rows of the west district: worn gravel,
    #      clipped to the free ground between buildings, kerb and carriageway
    if rl is not None:
        LANES = [
            [(7892.5, 2486.5), (7858.0, 2486.0), (7830.0, 2487.0), (7824.5, 2488.0)],
            [(7889.0, 2516.5), (7845.0, 2517.0), (7802.0, 2517.5)],
            [(7892.5, 2436.5), (7855.0, 2437.0), (7812.5, 2437.5)],
            [(7837.0, 2445.0), (7837.0, 2505.0)],
        ]
        keep = BOX
        if bld is not None:
            keep = keep.difference(bld.buffer(.1))
        for k in ("carriageway", "pavement", "path_paved", "tram_bed", "water"):
            gg = sf.get(k)
            if gg is not None:
                keep = keep.difference(gg)
        for pts in LANES:
            line = LineString(pts)
            ok = True
            for i in range(13):
                x, y = line.interpolate(i / 12, normalized=True).coords[0]
                if R.in_lane(x, y, .25):
                    ok = False
                    break
            if not ok:
                continue
            _ribbon(m, pts, 2.6, "gravel", r.choice(DIRT), DIRT_Z, step, r, fine, keep=keep)

    # ---- concrete aprons in front of the garage rows and big sheds
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("garage", "garages", "shed"):
            continue
        free = [e for e in b["edges"] if e["party"] < .5]
        if not free:
            continue
        e = max(free, key=lambda e: e["len"])
        if e["len"] < 4:
            continue
        Rr = list(b["ring"])
        i = e["i"]
        p, q = Rr[i], Rr[(i + 1) % len(Rr)]
        n = e["normal"]
        a = (p[0] + n[0] * .1, p[1] + n[1] * .1)
        bpt = (q[0] + n[0] * .1, q[1] + n[1] * .1)
        d = 3.2
        g = Polygon([a, bpt, (bpt[0] + n[0] * d, bpt[1] + n[1] * d), (a[0] + n[0] * d, a[1] + n[1] * d)]).intersection(BOX)
        if bld is not None:
            g = g.difference(bld.buffer(.15))
        for k in ("carriageway", "pavement", "path_paved", "tram_bed", "water"):
            gg = sf.get(k)
            if gg is not None:
                g = g.difference(gg)
        if g.is_empty or g.area < 4:
            continue
        m.drape("concrete", g, CONC_Z, 8, CONC)
        if fine:
            c = g.representative_point()
            x0, y0, x1, y1 = g.bounds
            for _ in range(2):
                _blob(m, r.uniform(x0 + .3, x1 - .3), r.uniform(y0 + .3, y1 - .3),
                      r.uniform(.5, 1.1), r, "concrete", CONC_Z + .02, r.choice(STAIN), sq=.7)

    # ---- clothes lines in the front gardens by the street
    if rl is not None:
        houses = [b for b in D.in_cell("buildings", cell)
                  if b["kind"] in ("house", "yes", "residential", "apartments", "detached")]
        for b in r.sample(houses, min(6, len(houses))):
            free = [e for e in b["edges"] if e["party"] < .5 and e.get("road_dist", 99) < 16]
            if not free:
                continue
            e = max(free, key=lambda e: e["len"])
            Rr = list(b["ring"])
            i = e["i"]
            p, q = Rr[i], Rr[(i + 1) % len(Rr)]
            n = e["normal"]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            if L < 5:
                continue
            t0, t1 = .25, .75
            ax = (p[0] + (q[0] - p[0]) * t0 + n[0] * 3.0, p[1] + (q[1] - p[1]) * t0 + n[1] * 3.0)
            bx = (p[0] + (q[0] - p[0]) * t1 + n[0] * 3.0, p[1] + (q[1] - p[1]) * t1 + n[1] * 3.0)
            if not (BOX.contains(Point(*ax)) and BOX.contains(Point(*bx))):
                continue
            bad = False
            for (x, y) in (ax, bx):
                if R.in_lane(x, y, .3) or (bld is not None and bld.covers(Point(x, y))):
                    bad = True
                c = cls(x, y)
                if c in ("carriageway", "pavement", "path_paved", "building", "water", "playground"):
                    bad = True
            if bad:
                continue
            _clothesline(m, ax, bx, r)

    # ---- the little park: flower bed ring around the sculpture, worn grass
    sc = next((p for p in D.points.get("artwork", []) if p["cell"] == cell), None)
    if sc:
        x, y = sc["x"], sc["y"]
        if BOX.contains(Point(x, y)) and cls(x, y) in ("grass", "wood", None):
            ring = Point(x, y).buffer(2.1).difference(Point(x, y).buffer(1.55))
            if fine:
                m.drape("soil", ring, .16, 2, "#8a6f52")
                m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .22), (-.06, .22)],
                        list(Point(x, y).buffer(2.16).exterior.coords), closed=True,
                        z=lambda xs, ys: ground(xs, ys), caps=False)
                m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, .22), (-.05, .22)],
                        list(Point(x, y).buffer(1.5).exterior.coords), closed=True,
                        z=lambda xs, ys: ground(xs, ys), caps=False)
            else:
                m.drape("soil", ring, .16, 4, "#8a6f52")
        for _ in range(3):                                       # worn grass where people step
            a = r.uniform(0, 2 * math.pi)
            _blob(m, x + math.cos(a) * r.uniform(2.6, 4.2), y + math.sin(a) * r.uniform(2.6, 4.2),
                  r.uniform(.7, 1.4), r, "soil", .075, "#a8977c", sq=.75)
    # worn shortcuts on the park grass near the footway bends
    for (cx, cy) in ((7921.5, 2534.5), (7927.5, 2548.0), (7936.0, 2557.5)):
        if cls(cx, cy) == "grass":
            _blob(m, cx, cy, r.uniform(1.0, 1.8), r, "soil", .075, "#a8977c", sq=.7)


# ---------------------------------------------------------------- place
def place(cell):
    cls, dz, sf = _site(cell)
    r = rng(cell, "place")

    def put(name, x, y, rot, ok_cls, scale=1.0):
        c = cls(x, y)
        if c not in ok_cls or R.in_lane(x, y, .3):
            return
        yield name, x, y, float(ground(x, y)) + dz.get(c, 0.0), rot + r.uniform(-5, 5), scale * (0.96 + 0.08 * r.random())

    # park benches by the footway, all facing the path they stand on
    for x, y, rot in ((7921.8, 2535.8, 55), (7930.6, 2552.6, 135), (7944.8, 2520.5, 250), (7918.6, 2544.8, 180)):
        yield from put("furniture/bench_iron", x, y, rot, ("grass", "wood", "pavement", "path_paved", None))
    # bins at the entrance and at the middle bend
    for x, y in ((7899.6, 2513.2), (7926.2, 2542.6)):
        yield from put("furniture/bin_steel", x, y, r.uniform(0, 360), ("grass", "wood", "pavement", "path_paved", None))
    # a table in the shade of the wood, east of the path
    yield from put("furniture/picnic_table", 7953.5, 2523.0, 20, ("wood", "grass", None))