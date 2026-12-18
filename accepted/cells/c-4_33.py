"""c-4_33 — the north end of the wide boulevard: two 11-storey towers, an 8-storey slab and a row
of four-storey buildings under construction behind a galvanised hoarding.  On the pavement:
concrete planters with shrubs, benches, bins, bike racks and a bus shelter at the crossings.
All heights from ground(x, y); nothing in a traffic lane, nothing inside a building.
"""
import math
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ local helpers (copied, standalone)
def _near(cell, pad=45):
    bx = D.cells[cell]["bounds"]
    box = shapely.box(bx[0] - pad, bx[1] - pad, bx[2] + pad, bx[3] + pad)
    ps = [b.poly() for b in D.buildings if b.poly().intersects(box)]
    return shapely.union_all(ps) if ps else None

_NEAR, _OTHER = None, None

def _free(x, y, margin=.4):
    """Outside every building (except the ones excluded on purpose) and outside every traffic lane."""
    if R.in_lane(x, y, .2): return False
    g = _OTHER if _OTHER is not None else _NEAR
    if g is not None and g.distance(shapely.Point(x, y)) < margin: return False
    return True

def _sheet(m, a, b, r, h=2.0):
    """One run of galvanised hoarding panels standing on the sloping ground, with a rail on top."""
    L = math.dist(a, b)
    if L < .8: return
    n = max(1, round(L / 2.2))
    pts = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
    zs = [ground(x, y) for x, y in pts]
    for i in range(n):
        col = r.choice(["#9aa0a3", "#8f9599", "#a3a8aa", "#93989b", "#8d8f8a"])
        m.quad("metal", (pts[i][0], pts[i][1], zs[i] + .08), (pts[i + 1][0], pts[i + 1][1], zs[i + 1] + .08),
               (pts[i + 1][0], pts[i + 1][1], zs[i + 1] + h), (pts[i][0], pts[i][1], zs[i] + h), color=col)
    m.tube("metal_dark", [(x, y, z + h - .05) for (x, y), z in zip(pts, zs)], .03, 5)
    for (x, y), z in zip(pts, zs):
        m.box("metal_dark", (x, y, z + h / 2), (.1, .1, h), bottom=False, color="#6f7476")

def _site_fence(m, hull, r):
    """Hoarding around a construction hull: walk the ring, keep only runs that stay clear of
    lanes and other buildings, leave a gate in the middle of every long run."""
    ring = list(hull.exterior.coords)[:-1]
    n = len(ring)
    def ok(x, y):
        if R.in_lane(x, y, .3): return False
        if _OTHER is not None and _OTHER.distance(shapely.Point(x, y)) < .3: return False
        return True
    good = [ok(*p) for p in ring]
    runs, cur = [], []
    for i in range(2 * n):                       # cyclic walk, start at the first good vertex
        j = i % n
        if not good[j] and not cur: continue
        if good[j]: cur.append(ring[j])
        elif cur: runs.append(cur); cur = []
    if cur and good[0]:                          # wrap-around run
        head = [p for p in cur if p == ring[0]]
        if head: runs[0] = cur + runs[0] if runs else cur
    for run in runs:
        if len(run) < 2: continue
        L = sum(math.dist(run[i], run[i + 1]) for i in range(len(run) - 1))
        if L < 3.5: continue
        gate = 3.0 if L >= 8 else 0.0            # a gate every long stretch
        pieces, prev = ([], run[0]) if gate else ([(run[0], run[-1])], None)
        if gate:
            half, acc = [], 0.0
            for i in range(len(run) - 1):
                seg = math.dist(run[i], run[i + 1])
                if acc + seg / 2 < L / 2 - gate / 2: half.append(run[i + 1])
                acc += seg
            # first piece: run[0] .. point gate/2 before mid; second piece: mid+gate/2 .. run[-1]
            def at(dist):
                acc = 0.0
                for i in range(len(run) - 1):
                    seg = math.dist(run[i], run[i + 1])
                    if acc + seg >= dist:
                        t = (dist - acc) / seg
                        return (run[i][0] + (run[i + 1][0] - run[i][0]) * t, run[i][1] + (run[i + 1][1] - run[i][1]) * t)
                    acc += seg
                return run[-1]
            pieces = [(run[0], at(L / 2 - gate / 2)), (at(L / 2 + gate / 2), run[-1])]
        for a, b in pieces:
            if a and b and math.dist(a, b) >= 1.2: _sheet(m, a, b, r)
        if gate and pieces[0][1] and pieces[1][0]:
            g1, g2 = pieces[0][1], pieces[1][0]   # gate posts a little taller, with a header
            for p in (g1, g2):
                m.box("metal_dark", (p[0], p[1], ground(*p) + 1.25), (.12, .12, 2.5), bottom=False, color="#5d6264")
            m.box("metal", ((g1[0] + g2[0]) / 2, (g1[1] + g2[1]) / 2, ground(*g1) + 2.42), (math.dist(g1, g2), .08, .18),
                  math.degrees(math.atan2(g2[1] - g1[1], g2[0] - g1[0])), "#c8b23e")

def _planter(m, x, y, ang, r):
    """A concrete planter with shrubs; skipped when any corner would stand in a lane or a building."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    h = .62
    for u, v in [(-.7, -.7), (.7, -.7), (.7, .7), (-.7, .7)]:
        px, py = x + u * ca - v * sa, y + u * sa + v * ca
        if R.in_lane(px, py, .0) or (_OTHER is not None and _OTHER.distance(shapely.Point(px, py)) < .35): return
    z = ground(x, y)
    m.box("concrete", (x, y, z + h / 2), (1.4, 1.4, h), ang, "#a5a29a", bottom=False)
    m.box("soil", (x, y, z + h - .06), (1.24, 1.24, .1), ang, "#6f6152", bottom=False)
    for k in range(r.choice((2, 3, 3, 4))):
        s = .7 + .6 * r.random(); a = r.uniform(0, math.pi)
        ux, uy = math.cos(a) * s / 2, math.sin(a) * s / 2
        ox, oy = (r.random() - .5) * .5, (r.random() - .5) * .5
        px, py = x + ox * ca - oy * sa, y + ox * sa + oy * ca
        m.quad("leaf", (px - ux, py - uy, z + h), (px + ux, py + uy, z + h), (px + ux, py + uy, z + h + s * .95),
               (px - ux, py - uy, z + h + s * .95), color=r.choice(["#6f8f5a", "#7d9c66", "#5f7f4e", "#75905d"]),
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)])

# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    global _NEAR, _OTHER
    _NEAR = _near(cell)
    r = rng(cell, "site")
    if lod > 0:
        return                                                       # far away: the ground modules are enough
    # --- the construction row w607796106/108/110: hull + 2.2 m, hoarding around it
    cons = [D.by_id[i] for i in ("w607796106", "w607796108", "w607796110") if D.by_id.get(i)]
    hull = shapely.union_all([b.poly() for b in cons]).buffer(2.2, join_style=2)
    others = [b.poly() for b in D.buildings if b.id not in {c.id for c in cons} and b.poly().distance(hull) < 60]
    _OTHER = shapely.union_all(others) if others else None
    _site_fence(m, hull, rng(cell, "hoard"))
    # --- planters along the street faces of the towers
    for bid, n, off in (("w88335374", 4, 2.6), ("w88335373", 3, 2.6), ("w88335376", 3, 2.4)):
        b = D.by_id.get(bid)
        if not b: continue
        e = b.main_edge()
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        L = math.dist(p, q)
        if L < 4: continue
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = -uy, ux                                            # one of the two normals; test both
        for sgn in (1, -1):
            nx2, ny2 = nx * sgn, ny * sgn
            mx, my = (p[0] + q[0]) / 2 + nx2 * off, (p[1] + q[1]) / 2 + ny2 * off
            if not _free(mx, my, .8): continue
            for k in range(-n // 2, n // 2 + 1):
                px, py = mx + ux * k * 2.3, my + uy * k * 2.3
                if _free(px, py, .5): _planter(m, px, py, math.degrees(math.atan2(uy, ux)), rng(px, py, "pl"))
    # --- low kerb planters at the crossings of the boulevard (sampled: only spots clear of lanes)
    for (x, y, ang) in [(-2470.0, 5120.5, 53), (-2472.1, 5122.1, 53), (-2460.6, 5112.9, 53),
                        (-2438.2, 5099.4, 140), (-2431.7, 5112.3, 140),
                        (-2447.6, 5089.2, 54), (-2450.9, 5084.9, 54)]:
        if _free(x, y, .6): _planter(m, x, y, ang, rng(x, y, "pl"))

def place(cell):
    global _NEAR, _OTHER
    _NEAR = _near(cell)
    out = []
    def free(x, y, mg=.3):
        return not R.in_lane(x, y, .25) and (_OTHER is None or _OTHER.distance(shapely.Point(x, y)) >= mg)
    def put(nm, x, y, rot, dz=.02, mg=.3):
        if not free(x, y, mg): return
        out.append((nm, x, y, ground(x, y) + dz, rot, 1.0))
    def bench(x, y, to_x, to_y):
        rot = math.degrees(math.atan2(to_y - y, to_x - x))
        put("furniture/bench_iron", x, y, rot + 90, .02, .45)
    def bin(x, y):
        put("furniture/bin_steel", x, y, rng(x, y, "bin").uniform(0, 360), .02, .4)
    # bus shelter + bench + bin at the west kerb of the boulevard, by the light pole
    sx, sy = -2457.0, 5131.0
    q = R.push_out(sx, sy, .8) or (sx, sy)
    ang = math.degrees(math.atan2(5116 - q[1], -2449 - q[0])) + 90   # facing the boulevard
    put("furniture/shelter", q[0], q[1], ang, .02, .8)
    bench(q[0] + 3.0, q[1] - 1.0, q[0], q[1])
    bin(q[0] + 1.8, q[1] - 2.2)
    # the towers: bench, bin, bike rack by each main entrance
    for bid in ("w88335374", "w88335373", "w88335376"):
        b = D.by_id.get(bid)
        if not b: continue
        e = b.main_edge()
        p, q2 = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        L = math.dist(p, q2)
        ux, uy = (q2[0] - p[0]) / L, (q2[1] - p[1]) / L
        nx, ny = -uy, ux
        mx, my = (p[0] + q2[0]) / 2, (p[1] + q2[1]) / 2
        for sgn in (1, -1):
            bx, by = mx + nx * sgn * 2.8, my + ny * sgn * 2.8
            if not free(bx, by, .5): continue
            bench(bx - ux * 1.6, by - uy * 1.6, bx, by)
            put("furniture/bin_steel", bx + ux * 2.0, by + uy * 2.0, 0)
            put("furniture/bike_rack", bx + ux * 3.4, by + uy * 3.4, math.degrees(math.atan2(uy, ux)))
            break
    # parking square at the north end: bin + bike rack by the service road
    put("furniture/bin_steel", -2445.0, 5163.0, 20)
    put("furniture/bike_rack", -2447.5, 5164.5, 65)
    # construction site: containers and a trash bag near the south gate
    for (nm, x, y, rot) in [("furniture/container", -2497.5, 5108.0, 35), ("furniture/container_green", -2495.0, 5106.0, 35),
                            ("furniture/trashbag", -2499.5, 5106.5, 120)]:
        put(nm, x, y, rot, .02, .8)
    return out