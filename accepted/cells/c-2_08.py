"""Street details of c-2_08 (Овча купел, blk. 35 on Арх. Любомир Нейков).

Paved entrance walks from the four staircases of w167325800 to the pavement,
a site fence around the new building (w600859582, clipped at the cell edge),
benches under the trees along Бързарица and a container group by the block.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "wood": .06}
SLAB = .12                        # entrance walk above the terrain (yard apron sits at .08)
STOP = ("pavement", "path_paved", "carriageway", "parking")
PANELS = ["#9aa0a3", "#8b9296", "#a5a99e", "#7f868b", "#b0b2ad"]   # muted site hoarding
POST = "#565b60"


def _push_out(x, y, roads, pad=.3):
    """Move a point just outside every traffic lane it stands in (fence hugging
    the road edge instead of leaving holes)."""
    from shapely.geometry import LineString
    for _ in range(14):
        moved = False
        for line, half in roads:
            pt = line.interpolate(line.project(Point(x, y)))
            d = math.dist((x, y), (pt.x, pt.y))
            if d < half + pad:
                if d < 1e-6: continue
                k = (half + pad - d) / d
                x += (x - pt.x) * k; y += (y - pt.y) * k
                moved = True
        if not moved: break
    return x, y


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt): return k
    return None


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _ent(b, e):
    ring = b.ring; i = e["edge"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    L = math.dist(p, q)
    if L < 1e-6 or not (0 <= e["at"] <= L): return None
    t = e["at"] / L
    nx, ny = b.edges[i]["normal"]
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), (nx, ny)


def _ways(m, cell, sf, b):
    cb = cell_box(cell)
    for e in (b.entrances or []):
        got = _ent(b, e)
        if got is None: continue
        (x0, y0), (nx, ny) = got
        pts = [(x0, y0)]; s = 0.0
        while s < 46.0:
            s += .25
            x, y = x0 + nx * s, y0 + ny * s
            if not cb.contains(Point(x, y)): break
            c = _cls(sf, x, y)
            if c == "building": break
            if c in STOP:
                pts.append((x0 + nx * (s - .12), y0 + ny * (s - .12))); break
            pts.append((x, y))
        if len(pts) < 2 or math.dist(pts[0], pts[-1]) < 2.5: continue
        m.ribbon("paving_slab", pts, 1.6, lambda xs, ys: ground(xs, ys) + SLAB)


def _fence(m, cell, lod):
    """Hoarding around the construction site: posts every ~2.6 m, sheet panels
    between them, one gate gap on the service-road side. No fence on the cell
    cut line (the neighbour cell continues it) and none inside a traffic lane."""
    b = next((b for b in D.buildings if b.id == "w600859582"), None)
    if b is None: return
    poly = b.poly().buffer(3.0, join_style=2).intersection(cell_box(cell))
    if poly.is_empty: return
    polys = list(poly.geoms) if poly.geom_type.startswith("Multi") else [poly]
    poly = max(polys, key=lambda p: p.area)
    ring = list(poly.exterior.coords)[:-1]
    if len(ring) < 3: return

    # gate: the segment closest to the service-road side of the site
    gp = None
    for e in (b.edges or []):
        if e.get("road_dist") and e["road_dist"] < 8:
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            nx, ny = e["normal"]
            gp = ((p[0] + q[0]) / 2 + nx * 4, (p[1] + q[1]) / 2 + ny * 4)
            break
    gate_i, gd = -1, 1e9
    if gp:
        for i, p in enumerate(ring):
            q = ring[(i + 1) % len(ring)]
            d = math.dist(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), gp)
            if d < gd: gd, gate_i = d, i

    r = rng("c-2_08", "fence")
    roads = [(shapely.LineString(r0["pts"]), r0["width"] / 2 + .15)
             for r0 in D.roads if shapely.LineString(r0["pts"]).distance(Point(-2185, 105)) < 40]
    posts = []                            # kept posts per segment: (x, y, zg) or None
    for i, p in enumerate(ring):
        q = ring[(i + 1) % len(ring)]
        L = math.dist(p, q)
        if L < .5: continue
        if p[0] < -2199.9 and q[0] < -2199.9: continue        # cell cut line
        n = max(1, round(L / 2.6))
        seg = []
        for k in range(n + 1):
            t = k / n
            x, y = _push_out(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, roads)
            if R.in_lane(x, y, .15): seg.append(None); continue
            seg.append((x, y, float(ground(x, y))))
        posts.append((i == gate_i, seg))

    for is_gate, seg in posts:
        for pt in seg:
            if pt is None: continue
            x, y, zg = pt
            m.box("metal_dark", (x, y, zg + 1.25), (.08, .08, 2.5), color=POST)
        if is_gate: continue                       # gate gap: posts only
        for a, bb in zip(seg, seg[1:]):
            if a is None or bb is None: continue
            L = math.dist(a[:2], bb[:2])
            if L < .3 or L > 4.5: continue
            mx, my = (a[0] + bb[0]) / 2, (a[1] + bb[1]) / 2
            z0 = min(a[2], bb[2]) + .08
            rot = math.degrees(math.atan2(bb[1] - a[1], bb[0] - a[0]))
            m.box("metal", (mx, my, z0 + 1.0), (L - .04, .05, 2.0), rot=rot,
                  color=r.choice(PANELS))


def build(cell, m, lod):
    sf = surfaces(cell)
    b = next((b for b in D.buildings if b.id == "w167325800"), None)
    if b is not None: _ways(m, cell, sf, b)
    _fence(m, cell, lod)


def place(cell):
    sf = surfaces(cell)
    r = rng("c-2_08", "props")
    trees = [(p["x"], p["y"]) for p in D.points["tree"] if p.get("cell") == cell]
    free = lambda x, y, mg=.5: (not R.in_lane(x, y, mg)) and \
        _cls(sf, x, y) in ("grass", "yard", "bare", "wood")

    # ---- benches flanking the middle entrance of бл.35
    b = next((b for b in D.buildings if b.id == "w167325800"), None)
    if b is not None and len(b.entrances or []) >= 2:
        for j in (1, 2):
            got = _ent(b, b.entrances[j])
            if got is None: continue
            (x0, y0), (nx, ny) = got
            tx, ty = -ny, nx
            side = 2.6 if j == 1 else -2.6
            x, y = x0 + nx * 3.4 + tx * side, y0 + ny * 3.4 + ty * side
            if not free(x, y): continue
            rot = math.degrees(math.atan2(ny, nx)) + r.uniform(-8, 8)
            yield "furniture/bench_iron", x, y, _z(sf, x, y), rot, 1.0

        # ---- container group by the north entrance
        got = _ent(b, b.entrances[2])
        if got:
            (x0, y0), (nx, ny) = got
            tx, ty = -ny, nx
            deg = math.degrees(math.atan2(ty, tx))
            bx, by = x0 + nx * 7.0 + tx * 4.2, y0 + ny * 7.0 + ty * 4.2
            for k in range(2):
                x, y = bx + tx * (k * 2.7 - 1.35), by + ty * (k * 2.7 - 1.35)
                if not free(x, y, 1.0): continue
                if R.blocks_lane(x, y, deg, 2.3, 1.1): continue
                yield ("furniture/container_green" if k else "furniture/container"), \
                    x, y, _z(sf, x, y), deg, 1.0

    # ---- benches under the trees along Бързарица
    road = next((r0 for r0 in D.roads if r0["id"] == "w23368153"), None)
    if road is not None and len(road["pts"]) >= 3:
        p, q = road["pts"][1], road["pts"][2]
        seg = LineString([p[:2], q[:2]])
        L = seg.length
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = -dy, dx                          # one of the two verges
        taken = []
        for s in range(10, int(L) - 5, 7):
            if len(taken) >= 4: break
            bx, by = p[0] + dx * s, p[1] + dy * s
            for side in (7.0, -7.0):
                x, y = bx + nx * side, by + ny * side
                if not free(x, y, 1.0): continue
                if not any(math.dist((x, y), t) < 7.5 for t in trees): continue
                if any(math.dist((x, y), t) < 16 for t in taken): continue
                taken.append((x, y))
                rot = math.degrees(math.atan2(by - y, bx - x)) + r.uniform(-6, 6)
                yield "furniture/bench_iron", x, y, _z(sf, x, y), rot, 1.0
                break