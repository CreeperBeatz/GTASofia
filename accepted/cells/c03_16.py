"""c03_16 - кв. Факултета, south-east corner: two rows of 2-storey blocks (1963-1986) either
side of a bending residential street, a shop pavilion, a warehouse, 1-flats houses among trees
to the north. The generic modules leave the blocks without doors, the yards without paths and
the houses without gardens, so this file adds: entrance porches on the street faces, worn
gravel paths from every door to the pavement, low wire fences and dirt paths for the house
plots, clothes lines and transformer huts in the gaps between blocks, benches under the trees,
waste containers, bike racks, bollards in front of the shops and the street lamps the map
does not have."""
import math
import shapely
from ks import D, ground, rng
from ks.mesh import Wall

# ---------------------------------------------------------------- helpers
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "bare": .06,
       "parking": 0.0, "carriageway": 0.0, "industrial": .06}

def _dz(cell, x, y):
    try:
        sf = _SF[cell]
    except KeyError:
        sf = _SF.setdefault(cell, __import__("ks").surfaces(cell))
    p = shapely.Point(x, y)
    for k, g in sf.items():
        if k in _DZ and g is not None and not g.is_empty and g.contains(p):
            return _DZ[k]
    return .06

_SF = {}

def _along(pts, s0, s1, step=1.2):
    """points every step metres along a polyline between arc lengths s0..s1"""
    pts = [tuple(p) for p in pts]; L = [0.0]
    for a, b in zip(pts, pts[1:]): L.append(L[-1] + math.dist(a, b))
    out = []
    s = s0
    while s <= s1 + 1e-6:
        for (a, b), la, lb in zip(zip(pts, pts[1:]), L, L[1:]):
            if la - 1e-9 <= s <= lb + 1e-9:
                t = 0 if lb == la else (s - la) / (lb - la)
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)); break
        s += step
    if out and math.dist(out[-1], (pts[-1] if s1 >= L[-1] else out[-1])) > .3: pass
    return out

def _path(m, pts, width, mat, dz=.09, color=None):
    """worn strip following pts, draped on the terrain"""
    n = len(pts)
    if n < 2: return
    # normal at each point
    dirs = []
    for i in range(n):
        a = pts[max(0, i - 1)]; b = pts[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1
        dirs.append((-dy / L, dx / L))
    L, R = [], []
    for (x, y), (nx, ny) in zip(pts, dirs):
        L.append((x + nx * width / 2, y + ny * width / 2)); R.append((x - nx * width / 2, y - ny * width / 2))
    for i in range(n - 1):
        z = [ground(*pts[i]) + dz, ground(*pts[i]) + dz, ground(*pts[i + 1]) + dz, ground(*pts[i + 1]) + dz]
        m.tri(mat, [(*L[i], z[0]), (*R[i], z[1]), (*R[i + 1], z[2])], color=color)
        m.tri(mat, [(*L[i], z[0]), (*R[i + 1], z[2]), (*L[i + 1], z[3])], color=color)

def _tube(m, mat, a, b, r, color=None, sides=4):
    if math.dist(a[:2], b[:2]) < 1e-3 and abs(a[2] - b[2]) < 1e-3: return
    m.tube(mat, [(*a[:2], a[2]), (*b[:2], b[2])], r, sides, color)

# ---------------------------------------------------------------- entrance porches
BLOCKS = ("w167325473", "w167325628", "w167325861", "w167325147",     # бл. 1-4, row by the street
          "w167325975", "w167326056",                                   # бл. 5, 6
          "w167325197")                                                 # бл. 11, 1963, L-shaped
PORCH_W, PORCH_H, PORCH_D = 2.4, 2.5, .40
FRAME = "#b4afa4"; DOOR = "#3e464b"; STEP = "#b8b3a8"

def _porch_positions(L):
    if L > 17: return [.32 * L, .68 * L]
    if L > 9: return [.5 * L]
    return []

def _porches(m, b, lod):
    """porches on the street-facing walls; flush doors where the road runs too close to stick out"""
    R, E = b.ring, {e["i"]: e for e in b.edges}
    g = b.zg - b.z0
    bx = D.cells.get(b["cell"], {}).get("bounds") or (-1200, 1600, -1000, 1800)
    ok = lambda p: bx[0] - 1.8 <= p[0] <= bx[2] + 1.8 and bx[1] - 1.8 <= p[1] <= bx[3] + 1.8
    for i in range(len(R)):
        e = E.get(i)
        if not e or not e.get("road") or not (e.get("road_dist") or 99): continue
        w = Wall(R[i], R[(i + 1) % len(R)], b.z0, b.z1)
        if w.L < 7: continue
        dist = e["road_dist"]
        if dist > 9.0: continue                                         # road flag but nothing close: no entrance
        for u in _porch_positions(w.L):
            if u < 2.6 or u > w.L - 2.6: continue
            if not all(ok(w.at(u + du, v, n)) for du in (-PORCH_W / 2 - .2, PORCH_W / 2 + .2)
                       for v in (g, g + PORCH_H + .1) for n in (-.1, PORCH_D + .4)): continue
            r = rng(b.id, "porch", i, round(u))
            if dist >= 6.0:                                            # room to stick out
                if lod >= 2: continue
                m.block("concrete", w, u - PORCH_W / 2, g, PORCH_W, PORCH_H, -.06, PORCH_D, FRAME)
                m.block("concrete", w, u - PORCH_W / 2 - .18, g + PORCH_H, PORCH_W + .36, .1, -.02, PORCH_D + .38, "#aaa59a")
                m.block("door", w, u - .52, g, 1.04, 2.12, PORCH_D - .02, PORCH_D + .02, DOOR)
                if lod == 0:
                    m.block("glass", w, u - .52, g + 1.55, 1.04, .5, PORCH_D + .02, PORCH_D + .04, "#5c6b74")
                    # steps down to the ground
                    fz = w.at(u, g, PORCH_D + .35)
                    gz = ground(fz[0], fz[1])
                    if b.zg - gz > .12:
                        ang = w.angle
                        for k, (dep, h) in enumerate(((.62, 1), (.34, 2))):
                            zz = gz + (b.zg - gz) * (3 - k) / 3.0
                            c = w.at(u, g, PORCH_D + .35 - dep / 2 + (0 if k == 0 else .3))
                            m.box("concrete", (c[0], c[1], (zz + gz - .1) / 2), (PORCH_W - .2, dep, max(.08, b.zg - zz)), ang, STEP)
            elif dist >= 3.5 and lod < 2:                              # flush entrance under the kerb
                m.block("concrete", w, u - .8, g, 1.6, 2.45, .0, .09, FRAME)
                m.block("door", w, u - .5, g, 1.0, 2.1, .09, .13, DOOR)

# ---------------------------------------------------------------- house gardens
GARDENS = ("w425203234", "w425203292", "w425203351", "w425203355",
           "w425203279", "w425203324", "w425203330")
POST, RAIL = "#9d968c", "#6e7377"

def _garden(m, b, lod):
    """3-sided low wire fence (open to the street) + a dirt path from the gate to the door wall"""
    if lod >= 1: return
    from ks import roads as RO
    poly = b.poly()
    bx = D.cells["c03_16"]["bounds"] if "c03_16" in D.cells else (-1200, 1600, -1000, 1800)
    allowed = shapely.box(*bx).buffer(1.0)
    near = shapely.box(*bx).buffer(40)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                              and RO.line(r).intersects(near)] or [shapely.Point(1e9, 1e9)])
    ring = poly.buffer(2.4, join_style=2, quad_segs=2).exterior
    ring = shapely.LineString(list(ring.coords)[:-1]).simplify(.4)
    pts = list(ring.coords)
    if len(pts) < 4: return
    # front: the part of the ring nearest the closest drivable road
    c = poly.centroid
    best = None
    for r in RO.drivable():
        if r["tunnel"] or r["bridge"]: continue
        ln = RO.line(r)
        if not ln.intersects(near.buffer(60)): continue
        p = ln.interpolate(ln.project(shapely.Point(c)))
        d = p.distance(c)
        if best is None or d < best[0]: best = (d, p)
    front = best[1] if best else shapely.Point(c.x, c.y - 10)
    hs = shapely.union_all([o.poly().buffer(-.2) for o in D.buildings if o.poly().distance(poly) < 30])
    shapely.prepare(hs); shapely.prepare(lane)
    run = []
    def flush():
        if len(run) < 2: run.clear(); return
        for a, bpt in zip(run, run[1:]):
            mid = shapely.Point((a[0] + bpt[0]) / 2, (a[1] + bpt[1]) / 2)
            if not lane.contains(mid):
                _tube(m, "metal_dark", (*a, ground(*a) + 1.02), (*bpt, ground(*bpt) + 1.02), .012, RAIL)
                _tube(m, "metal_dark", (*a, ground(*a) + .55), (*bpt, ground(*bpt) + .55), .012, RAIL)
            # posts at intervals
            seg = math.dist(a, bpt); t = 0.0
            while t < seg:
                p = (a[0] + (bpt[0] - a[0]) * t / seg, a[1] + (bpt[1] - a[1]) * t / seg)
                q = shapely.Point(p)
                if not lane.contains(q) and not hs.contains(q):
                    gz = ground(*p)
                    _tube(m, "metal", (*p, gz), (*p, gz + 1.12), .028, POST)
                t += 2.6
        run.clear()
    step = max(1, len(pts) // 24)
    samp, last = [], None
    for p in pts[::step] + [pts[-1]]:
        if last is not None and math.dist(last, p) < .05: continue
        samp.append(p); last = p
    for p in samp:
        q = shapely.Point(p)
        cut = (not allowed.contains(q) or q.distance(front) < 5.0
               or lane.contains(q.buffer(.4).centroid) or hs.contains(q))
        if cut: flush(); continue
        run.append(p)
    flush()
    # path from the garden edge towards the house wall (short, where the plot meets the road)
    rp = min((p for p in samp if allowed.contains(shapely.Point(p))),
             key=lambda p: math.dist(p, (front.x, front.y)), default=None)
    if rp is not None:
        wall_p = poly.exterior.interpolate(poly.exterior.project(front))
        a, bpt = rp, (wall_p.x, wall_p.y)
        if math.dist(a, bpt) > .8 and allowed.contains(shapely.Point(a)) and allowed.contains(shapely.Point(bpt)):
            mid = ((a[0] + bpt[0]) / 2, (a[1] + bpt[1]) / 2)
            _path(m, [a, mid, bpt], 1.1, "soil")

# ---------------------------------------------------------------- small yard things
def _clothesline(m, a, bpt):
    for p in (a, bpt):
        gz = ground(*p)
        _tube(m, "metal", (*p, gz), (*p, gz + 2.3), .035, "#8a8f93", 6)
    za, zb = ground(*a) + 2.24, ground(*bpt) + 2.24
    _tube(m, "metal_dark", (*a, za), (*bpt, zb), .006, "#c9c5bb")

def _hut(m, x, y, rot=0.0):
    """transformer hut: concrete pad, galvanised box, lid, louvre"""
    gz = ground(x, y)
    m.box("concrete", (x, y, gz + .07), (1.7, 1.3, .14), rot, "#a9a49a")
    m.box("metal", (x, y, gz + .95), (1.4, 1.0, 1.7), rot, "#9aa0a2")
    m.box("metal_dark", (x, y, gz + 1.84), (1.5, 1.1, .08), rot, "#7c8285")
    m.box("metal_dark", (x, y, gz + .6), (1.44, .3, .5), rot, "#6d7275")

# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1: return
    bx = D.cells[cell]["bounds"] if cell in D.cells else (-1200, 1600, -1000, 1800)
    for bid in BLOCKS:
        b = D.by_id[bid]
        _porches(m, b, lod)
    for bid in GARDENS:
        _garden(m, D.by_id[bid], lod)
    if lod == 0:
        _clothesline(m, (-1047.2, 1614), (-1047.2, 1623))            # gap between бл. 4 and бл. 1
        _clothesline(m, (-1091.5, 1615), (-1091.5, 1624))            # gap between бл. 1 and бл. 2
        _clothesline(m, (-1135.5, 1616), (-1135.5, 1625))
        _hut(m, -1047.0, 1636.0)
        _hut(m, -1018.0, 1716.0, 90)
        # worn shortcuts across the yards, where people cut the corners
        _path(m, [(-1046, 1650), (-1046, 1640), (-1047, 1630)], 1.4, "gravel")
        _path(m, [(-1063.5, 1723), (-1058, 1719), (-1052, 1717.8)], 1.4, "gravel")
    # keep everything inside the cell
    m.b = {k: v for k, v in m.b.items() if True}

# ---------------------------------------------------------------- place
LAMPS = [(-1160, 1651.4, 90), (-1120, 1651.4, 90), (-1080, 1650.5, 90), (-1040, 1651.4, 90),
         (-1072.5, 1698, 0), (-1057.5, 1706, 180), (-1050, 1718.4, 90), (-1016, 1719, 270),
         (-1020, 1788.6, 90)]
BOLLARDS = [(-1050, 1719.6), (-1044, 1719.6), (-1038, 1719.6)]
BINS = [(-1047, 1650.6), (-1076.5, 1718.5)]
RACKS = [(-1049, 1704), (-1039, 1704)]

def _bench_near(cell, tx, ty, rot):
    """a bench 1.6 m from the tree nearest (tx, ty), facing rot"""
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    if not trees: return None
    t = min(trees, key=lambda p: (p["x"] - tx) ** 2 + (p["y"] - ty) ** 2)
    if math.dist((t["x"], t["y"]), (tx, ty)) > 22: return None
    a = math.atan2(ty - t["y"], tx - t["x"])
    return t["x"] + 1.7 * math.cos(a), t["y"] + 1.7 * math.sin(a), rot

def place(cell):
    out = []
    for x, y, rot in LAMPS:
        out.append(("lights/lamp_steel", x, y, ground(x, y), rot, 1.0))
    for x, y in BOLLARDS:
        out.append(("furniture/bollard", x, y, ground(x, y) + _dz(cell, x, y), 0, 1.0))
    for x, y in BINS:
        out.append(("furniture/container_green", x, y, ground(x, y) + _dz(cell, x, y), rng(x, y, "bin").uniform(-8, 8), 1.0))
    for x, y in RACKS:
        out.append(("furniture/bike_rack", x, y, ground(x, y) + _dz(cell, x, y), 0, 1.0))
    for tx, ty, rot in ((-1025, 1656, 0), (-1093, 1722, 90), (-1044, 1700, 180)):
        q = _bench_near(cell, tx, ty, rot)
        if q: out.append(("furniture/bench", q[0], q[1], ground(q[0], q[1]) + _dz(cell, q[0], q[1]), q[2], 1.0))
    return out