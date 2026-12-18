"""c-17_18, Suhodol centre: streets and courtyards of a low villa quarter.
What the generic modules leave empty here:
 - worn gravel paths from the gates of the house plots to the pavement (people cut these corners),
 - gravel aprons in front of the garage co-ops and warehouses along the service roads,
 - the small paved square by the Читалище Просвета memorial (mapped) with flower beds and benches,
 - clothes lines and vegetable beds in the house yards, a few fruit trees.
Nothing is invented: no landmarks, no brand signs, everything stands on ground(x, y)."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = .075          # worn paths sit a little above the grass (.06) and the yard patches
APRON_DZ = .07
PLAZA_DZ = .085

# the mapped memorial by the chitalishte (D.points['memorial']) - the square grows around it
MEM = (-5029.2, 2078.18)
BUS = (-5055.93, 2085.91)


def _normals_out(b):
    """edges with their outward unit normal (checked against the outline, never trusted)."""
    poly = Polygon(b.ring)
    out = []
    for e in b.edges:
        i = e["i"]; p = b.ring[i]; q = b.ring[(i + 1) % len(b.ring)]
        n = e.get("normal") or (0.0, 0.0)
        mid = ((p[0] + q[0]) / 2 + n[0] * .4, (p[1] + q[1]) / 2 + n[1] * .4)
        if not poly.contains(Point(mid)):                 # normal points into the building: flip
            n = (-n[0], -n[1]); mid = ((p[0] + q[0]) / 2 + n[0] * .4, (p[1] + q[1]) / 2 + n[1] * .4)
            if not poly.contains(Point(mid)): continue
        out.append((e, (n[0], n[1]), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)))
    return out


def _roads_near(cell):
    """drivable road centre lines in this cell and the eight next to it (a gate may face a street that only just touches the cell)"""
    import re
    seen, L = set(), []
    m = re.fullmatch(r"c(-?\d+)_(-?\d+)", cell); gx, gy = int(m[1]), int(m[2])
    for i in range(gx - 1, gx + 2):
        for j in range(gy - 1, gy + 2):
            try: rds = D.in_cell("roads", f"c{i}_{j}")
            except Exception: continue
            for r in rds:
                if r["id"] in seen: continue
                seen.add(r["id"])
                if r["kind"] in ("residential", "tertiary", "service", "primary", "secondary", "unclassified") and not r.get("bridge") and not r.get("tunnel"):
                    L.append((LineString(r["pts"]), r["width"], (r.get("tags") or {}).get("name")))
    return L


def _walk_path(m, start, direction, stop_at, r, width=1.1, mat="gravel", tint="#d9d4c8", max_len=40.0, road=None, halfr=0.0):
    """A worn path from start along direction until it meets stop_at (a prepared geometry), the road's own carriageway, or max_len.
    Jittered so it never looks ruled; draped as a ribbon following the terrain."""
    d = math.hypot(*direction)
    if d < 1e-6: return
    u = (direction[0] / d, direction[1] / d)
    pts = [start]
    L = 0.0
    while L < max_len:
        step = 1.2 + r.uniform(-.3, .5)
        a = pts[-1]
        # wander: small deterministic rotation each step
        ang = math.atan2(u[1], u[0]) + r.uniform(-.10, .10)
        u = (math.cos(ang), math.sin(ang))
        b = (a[0] + u[0] * step, a[1] + u[1] * step)
        p = Point(b)
        if stop_at is not None and (stop_at.contains(p) or stop_at.distance(p) < .15): break
        if road is not None and road[0].distance(p) < halfr: break
        if not sbox(-5200, 2000, -5000, 2200).contains(p): break
        pts.append(b); L += step
    if len(pts) < 2: return
    m.ribbon(mat, pts, width * r.uniform(.85, 1.15), lambda xs, ys: ground(xs, ys) + PATH_DZ, tint)


def _clothes_line(m, a, b, r):
    """Two wooden poles with 3 sagging wires between them, some laundry hanging. a, b = (x, y) ends."""
    za, zb = ground(*a), ground(*b)
    for (x, y, z) in (a + (za,), b + (zb,)):
        m.tube("wood", [(x, y, z), (x, y, z + 1.85)], .045, 5, "#8a7355")
    for h in (1.15, 1.55, 1.9):
        pts = []
        for k in range(5):
            t = k / 4
            x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
            z = za + (zb - za) * t + h - math.sin(math.pi * t) * .09      # sag
            pts.append((x, y, z))
        m.tube("metal_dark", pts, .014, 4, "#8f8b82")
        if h > 1.5 and r.random() < .8:                                  # a sheet or two on the top wire
            for t in r.sample(range(1, 4), k=r.randint(1, 2)):
                x = a[0] + (b[0] - a[0]) * (t / 4); y = a[1] + (b[1] - a[1]) * (t / 4)
                z = za + (zb - za) * (t / 4) + h - math.sin(math.pi * t / 4) * .09
                wd = r.uniform(.7, 1.3); hh = r.uniform(.8, 1.3)
                ang = math.atan2(b[1] - a[1], b[0] - a[0]) + (0 if r.random() < .8 else math.pi / 2)
                ca, sa = math.cos(ang), math.sin(ang)
                m.quad("fabric",
                       (x - ca * wd / 2, y - sa * wd / 2, z - .04), (x + ca * wd / 2, y + sa * wd / 2, z - .04),
                       (x + ca * wd / 2 - sa * .06, y + sa * wd / 2 + ca * .06, z - hh),
                       (x - ca * wd / 2 - sa * .06, y - sa * wd / 2 + ca * .06, z - hh),
                       r.choice(["#c8c2b2", "#9db4c0", "#c08a72", "#8a9a7a", "#b8a888"]))


def _veg_bed(m, cx, cy, w, h, r):
    """A small fenced vegetable bed: soil inside a low wooden border."""
    g = sbox(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    m.drape("soil", g, .09, 2, "#c9b593")
    z = ground(cx, cy)
    t = .07
    for (px, py, sx, sy) in ((cx, cy - h / 2, w + 2 * t, t), (cx, cy + h / 2, w + 2 * t, t),
                             (cx - w / 2, cy, t, h), (cx + w / 2, cy, t, h)):
        m.box("wood", (px, py, z + .10), (sx, sy, .16), 0, "#9b8768")
    # a few rows of low plants
    for i in range(int(w / .6)):
        for j in range(int(h / .6)):
            if r.random() < .35: continue
            x = cx - w / 2 + .35 + i * .6 + r.uniform(-.06, .06); y = cy - h / 2 + .35 + j * .6 + r.uniform(-.06, .06)
            m.box("leaf", (x, y, ground(x, y) + .22), (.28, .28, .22), r.uniform(0, 90), "#7d9a63")


def build(cell, m, lod):
    if lod: return                                      # lod 1+: nothing, the cell reads fine from far
    cb = cell_box(cell)
    sf = surfaces(cell)
    B = sf.get("building"); CAR = sf.get("carriageway"); PAV = sf.get("pavement")
    free = cb.difference(unary_union([g for g in (B, CAR, PAV) if g is not None and not g.is_empty]))
    shapely.prepare(free)
    roads = _roads_near(cell)
    bs = [b for b in D.buildings if b["cell"] == cell]

    # ---- worn paths from the house gates to the pavement
    for b in bs:
        if b["kind"] not in ("house", "yes", "apartments") or (b["levels"] or 1) > 3: continue
        r = rng(b["id"], "path")
        if r.random() > .8: continue                     # not every plot has one (many open straight into the yard)
        for e, n, mid in _normals_out(b):
            if not e.get("road") or (e.get("road_dist") or 99) > 28: continue
            # the street the edge really faces: same name if we know it, else the nearest centre line
            named = [rl for rl in roads if rl[2] == e["road"]]
            best = min(named or roads, key=lambda rl: rl[0].distance(Point(mid))) if roads else None
            if not best: continue
            line, w, _nm = best
            if line.distance(Point(mid)) > (e.get("road_dist") or 12) + 8: continue
            toward = line.interpolate(line.project(Point(mid)))
            dx, dy = toward.x - mid[0], toward.y - mid[1]
            if math.hypot(dx, dy) < 1: continue
            if (dx * n[0] + dy * n[1]) < 0: continue    # the road is behind this wall
            start = (mid[0] + n[0] * .6, mid[1] + n[1] * .6)
            stop = CAR.buffer(.4) if CAR is not None else None
            if stop is not None and stop.contains(Point(start)): continue
            _walk_path(m, start, (dx, dy), stop, r, width=r.uniform(.9, 1.4),
                       max_len=min(38, math.hypot(dx, dy) + 6), road=(line, w), halfr=w / 2 + .7)
            break                                       # one path per house, from its main street edge

    # ---- gravel aprons in front of garages, warehouses and service buildings
    for b in bs:
        if b["kind"] not in ("garage", "garages", "warehouse", "industrial", "service", "shed") or b["area"] < 40: continue
        r = rng(b["id"], "apron")
        poly = Polygon(b["ring"])
        apron = poly.buffer(2.2, join_style=2).intersection(free).intersection(cb)
        if apron.is_empty or apron.area < 8: continue
        m.drape("gravel", apron, APRON_DZ, 4, "#d3cfc6")
        if r.random() < .5:                             # a darker patch where the trucks stand
            q = apron.intersection(poly.buffer(4.5, join_style=2))
            if not q.is_empty and q.area > 12:
                m.drape("asphalt_old", q, APRON_DZ + .012, 4, "#c9c7c2")

    # ---- the square by the memorial: paving, kerb ring, flower beds, path to the stop
    plaza = Point(MEM).buffer(8.5, resolution=16).intersection(free)
    if not plaza.is_empty:
        m.drape("paving", plaza, PLAZA_DZ - .012, 4, "#b3aea2")             # border
        inner = Point(MEM).buffer(7.4, resolution=16).intersection(free)
        if not inner.is_empty:
            m.drape("paving_slab", inner, PLAZA_DZ, 4, "#d8d4cb")
        # path from the square to the bus stop and towards the chitalishte door
        for tgt in (BUS, (-5037.5, 2103.0)):
            line = LineString([MEM, tgt]); line2 = line.intersection(free.buffer(1.5))
            if line2.is_empty or line2.length < 3: continue
            pts = [(q.x, q.y) for q in (line2.interpolate(t) for t in
                                        [s * 1.5 for s in range(int(line2.length / 1.5) + 2)]) if q is not None]
            if len(pts) > 1:
                m.ribbon("paving_slab", pts, 1.8, lambda xs, ys: ground(xs, ys) + PLAZA_DZ, "#d2cec4")
        # two flower beds on the square, facing the chitalishte
        for k, off in ((-3.2, 2.6), (3.2, 2.6)):
            cx, cy = MEM[0] + off, MEM[1] + k
            g = sbox(cx - 1.6, cy - .9, cx + 1.6, cy + .9).intersection(free)
            if g.is_empty: continue
            m.drape("soil", g, PLAZA_DZ + .02, 2, "#c9b593")
            r = rng("plaza", k)
            for i in range(10):
                x = cx - 1.3 + i * .29 + r.uniform(-.05, .05); y = cy + r.uniform(-.5, .5)
                m.box("leaf", (x, y, ground(x, y) + .30), (.34, .34, .34), r.uniform(0, 90), r.choice(["#8ba06b", "#a08a5f", "#7d9a63"]))

    # ---- clothes lines in the house yards (pairs of plots with a free gap between them)
    lines = [("w176526894", "w176526902"), ("w392367520", "w392367523"), ("w392367515", "w392367524"),
             ("w176523717", "w392368110"), ("w176523718", "w542505706"), ("w392371627", "w392371641"),
             ("w392371634", "w392371642")]
    for a_id, b_id in lines:
        r = rng(a_id, "line")
        a = [b for b in bs if b["id"] == a_id]; c = [b for b in bs if b["id"] == b_id]
        if not a or not c: continue
        pa = Polygon(a[0]["ring"]); pc = Polygon(c[0]["ring"])
        ca, cc = pa.centroid, pc.centroid
        mid = ((ca.x + cc.x) / 2, (ca.y + cc.y) / 2)
        if not free.contains(Point(mid)): continue
        d = ca.distance(cc)
        if d > 26: continue
        # ends on the line between the two houses, 1/3 and 2/3 of the way, on free ground
        p1 = Point(ca.x + (cc.x - ca.x) * .32, ca.y + (cc.y - ca.y) * .32)
        p2 = Point(ca.x + (cc.x - ca.x) * .68, ca.y + (cc.y - ca.y) * .68)
        if not (free.contains(p1) and free.contains(p2)): continue
        _clothes_line(m, (p1.x, p1.y), (p2.x, p2.y), r)

    # ---- vegetable beds along Бегония (north edge, behind the houses)
    for k, (cx, cy) in enumerate([(-5170, 2196.5), (-5163, 2196.5), (-5090, 2196.5), (-5083, 2196.8), (-5014, 2178.0)]):
        r = rng("veg", k)
        g = sbox(cx - 2.2, cy - 1.4, cx + 2.2, cy + 1.4)
        if not free.buffer(-.3).contains(g): continue
        _veg_bed(m, cx, cy, 4.0, 2.4, r)


def place(cell):
    """Benches on the square and under the trees by Явор; a few fruit trees in the big gardens."""
    sf = surfaces(cell)
    cb = cell_box(cell)
    B = sf.get("building"); CAR = sf.get("carriageway")
    free = cb.difference(unary_union([g for g in (B, CAR) if g is not None and not g.is_empty]))
    shapely.prepare(free)
    z = lambda x, y: float(ground(x, y)) + .09

    # benches on the square, turned to the memorial
    for k, (x, y, rot) in enumerate([(-5026.0, 2081.5, 205), (-5032.5, 2081.8, 160), (-5025.5, 2074.5, 250)]):
        if free.contains(Point(x, y)):
            yield "furniture/bench_iron", x, y, z(x, y), rot, 1.0
    # one bench by the bus stop, one by the far bus stop on the south edge
    for nm, x, y, rot in (("furniture/bench_iron", -5053.6, 2084.6, 115), ("furniture/bench_iron", -5015.1, 2016.6, 340)):
        if free.contains(Point(x, y)) and not R.in_lane(x, y, .3):
            yield nm, x, y, z(x, y), rot, 1.0
    # fruit trees in the deepest gardens (checked: >= 4 m from any wall, off the roads, clear of the mapped trees)
    for k, (x, y) in enumerate([(-5160.0, 2043.5), (-5132.0, 2012.0), (-5064.0, 2032.0), (-5180.0, 2132.0), (-5092.0, 2168.0)]):
        p = Point(x, y)
        if not free.contains(p) or not free.buffer(-1.0).contains(p): continue
        near = any(Polygon(b["ring"]).distance(p) < 3.5 for b in D.buildings if b["cell"] == cell and Polygon(b["ring"]).distance(p) < 8)
        if near or R.in_lane(x, y, 2.0): continue
        r = rng("orchard", k)
        yield "trees/fruit", x, y, float(ground(x, y)) + .06, r.uniform(0, 360), r.uniform(.85, 1.1)