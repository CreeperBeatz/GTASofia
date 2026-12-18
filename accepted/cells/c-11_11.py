"""Cell c-11_11 (x -4000..-3800, y 600..800): bul. President Lincoln cuts the corner
diagonally, the Ovcha Kupel 2 marketplace (pavilion rows, hall canopy, T-Market) fills
the north-east, the Alex 333 fuel station stands south of it, small offices and a 1986
brick block line the boulevard, and a row of 1970-90s single-storey houses runs along
Boycho Boychev in the south.

What is added here (the shared modules leave these empty):
  - open-market stalls in the paved yard between the mapped pavilions
  - a prof-sheet construction fence round the mapped construction site on the east edge
  - worn dirt paths where the ground is still dirt (house fronts near the yard patches)
  - benches and steel bins at the two bus stops, recycling bells at the two mapped
    recycling points, a bag of rubbish by the market
  - cars at the fuel-station pump islands and a delivery van under the market hall
  - shrubs planted on the three mapped grass islands
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_W = 1.1           # m, worn path width
DZ_PATH = 0.09         # m: yard/grass sit at 0.06, +3 cm so the path shows
GRAVEL_DZ = 0.10
SHEET_H = 2.0          # m, prof-sheet construction fence
SHEET = ["#6e7d84", "#7c6a54", "#6f7a70", "#84705a", "#5f6a6e"]   # faded prof-sheet
AWNING = [("#c8c2b2", "#a84a36"), ("#c4c8c0", "#4a6a8a"), ("#ccc4b4", "#5a7a4a")]   # faded stripe pairs
PRODUCE = ["#a84a36", "#557d49", "#c0a04a", "#8a6a42"]


# ------------------------------------------------------------------ shared helpers
def _ctx(cell):
    sf = surfaces(cell)
    pick = lambda names: unary_union([sf[n] for n in names if n in sf and not sf[n].is_empty]) \
        if any(n in sf and not sf[n].is_empty for n in names) else shapely.GeometryCollection()
    near = sbox(*D.cells[cell]["bounds"]).buffer(30)
    lane = unary_union([R.line(r).buffer(r["width"] / 2 + .25, cap_style=2)
                        for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                        and R.line(r).intersects(near)] or [Point(1e7, 1e7)])
    hs = unary_union([b.poly() for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    return dict(sf=sf, free=pick(("grass", "yard", "bare")), hs=hs, lane=lane,
                paved=pick(("pavement", "path_paved", "path_unpaved", "parking", "cycleway")),
                cb=sbox(*D.cells[cell]["bounds"]))


def worn(m, ctx, pts, width=PATH_W, dz=DZ_PATH, color="#c9beaa", lod=0):
    """A worn path: strip along the line, kept only on dirt ground clear of lanes and buildings."""
    ls = LineString(pts).buffer(width / 2, cap_style=1, join_style=2)
    piece = ls.intersection(ctx["free"]).difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    if piece.is_empty or piece.area < 2.5:
        return
    m.drape("soil", piece, dz, 2.0 if not lod else 5.0, color)


def _front(b):
    """(midpoint, outward normal) of the edge that faces the nearest street."""
    Rg = b["ring"]
    best = None
    for e in b.get("edges") or []:
        if not e.get("road"):
            continue
        d = e.get("road_dist", 99)
        if best is None or d < best[0]:
            best = (d, e)
    if best is None:
        return None
    e = best[1]; i = e["i"]
    p = np.asarray(Rg[i], float); q = np.asarray(Rg[(i + 1) % len(Rg)], float)
    mid = (p + q) / 2
    n = np.asarray(e["normal"], float)
    return mid, n


def _doorstep_paths(m, ctx, ids, lod=0):
    for bid in ids:
        b = D.by_id.get(bid)
        if not b:
            continue
        f = _front(b)
        if not f or ctx["paved"].is_empty:
            continue
        (mx, my), (nx, ny) = f
        start = (mx + nx * 1.0, my + ny * 1.0)
        _, q = nearest_points(Point(start), ctx["paved"])
        if math.dist(start, (q.x, q.y)) > 80:
            continue
        worn(m, ctx, [start, (q.x, q.y)], lod=lod)


def _sheet_fence(m, poly, gate_at=None, gate_w=4.0):
    """Prof-sheet construction fence: posts every 3 m, one faded sheet per bay, a gap for the gate."""
    ring = list(poly.exterior.coords)
    if ring[0] != ring[-1]:
        ring = ring + [ring[0]]
    rr = rng("sheet", "c-11_11")
    for i in range(len(ring) - 1):
        a = np.asarray(ring[i], float); b = np.asarray(ring[i + 1], float)
        L = float(np.hypot(*(b - a)))
        if L < .5:
            continue
        u = (b - a) / L
        n = int(max(1, round(L / 3.0)))
        Lb = L / n
        for k in range(n):
            p0 = a + u * (Lb * k); p1 = a + u * (Lb * (k + 1))
            mid = (p0 + p1) / 2
            if R.in_lane(mid[0], mid[1], .2) or R.in_lane(*p0, .2) or R.in_lane(*p1, .2):
                continue
            if gate_at is not None and abs((mid[0] - a[0]) * u[0] + (mid[1] - a[1]) * u[1] -
                                           ((gate_at[0] - a[0]) * u[0] + (gate_at[1] - a[1]) * u[1])) < gate_w / 2:
                continue
            z0 = float(ground(*mid))
            ang = math.degrees(math.atan2(u[1], u[0]))
            h = SHEET_H - .06 * rr.random()
            m.box("metal", (mid[0], mid[1], z0 + h / 2), (Lb * .96, .04, h), ang, rr.choice(SHEET))
            m.box("metal_dark", (p0[0], p0[1], z0 + (h + .15) / 2), (.09, .09, h + .15), 0, "#5d666c")


# ------------------------------------------------------------------ market stall
def _stall(m, x, y, deg, r):
    """Open-air market stall: four posts, a plank table with crates, a striped awning."""
    ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))

    def P(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)

    z = float(ground(x, y))
    hb, hp = 2.25, 1.95                                    # back posts taller: awning slopes to the front
    for u, v, h in ((-1.0, -.7, hb), (-1.0, .7, hb), (1.0, -.7, hp), (1.0, .7, hp)):
        px, py = P(u, v)
        m.box("wood", (px, py, z + h / 2), (.07, .07, h), 0, "#7d6a52")
    tx, ty = P(.15, 0)
    m.box("wood", (tx, ty, z + .80), (1.9, .8, .05), deg, "#8a6a42")   # table top
    for u in (-.65, .95):
        lx, ly = P(u, 0)
        m.box("wood", (lx, ly, z + .39), (.06, .72, .78), deg, "#7d6a52")  # plank legs
    for k in range(4):                                     # crates of produce on the table
        cx, cy = P(.15 + r.uniform(-.7, .7), r.uniform(-.22, .22))
        m.box("wood", (cx, cy, z + .97), (.44, .34, .30), deg + r.uniform(-8, 8), r.choice(PRODUCE))
    c0, c1 = r.choice(AWNING)
    for k in range(4):                                     # striped awning, back high -> front low
        v0, v1 = -.75 + k * .375, -.75 + (k + 1) * .375
        a = P(-1.05, v0); b = P(-1.05, v1); c = P(1.05, v1); d = P(1.05, v0)
        m.quad("fabric", [a[0], a[1], z + hb + .04], [b[0], b[1], z + hb + .04],
               [c[0], c[1], z + hp + .04], [d[0], d[1], z + hp + .04], c0 if k % 2 else c1)
        m.quad("fabric", [d[0], d[1], z + hp + .04], [c[0], c[1], z + hp + .04],
               [c[0], c[1], z + hp - .22], [d[0], d[1], z + hp - .22], c1 if k % 2 else c0)


def _z(x, y, sf):
    """Standing height: +13 cm on paved surfaces, +6 cm on grass / yard."""
    z = float(ground(x, y))
    for k, dz in (("pavement", .13), ("path_paved", .13), ("grass", .06), ("yard", .06)):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.covers(Point(x, y)):
            return z + dz
    return z


# ------------------------------------------------------------------ the cell itself
def build(cell, m, lod):
    if lod >= 2:
        return
    ctx = _ctx(cell)
    cb = ctx["cb"]
    r = rng(cell, "cell")
    houses, utils = [], []
    market = None
    for a in D.in_cell("areas", cell):
        if a["kind"] == "amenity=marketplace":
            market = Polygon(a["ring"])
    for b in D.buildings:
        if b.cell != cell:
            continue
        k = b["kind"]
        if k in ("utility",):
            utils.append(b.id)
        elif k in ("house", "yes") and (b["levels"] or 1) <= 1:
            houses.append(b.id)

    # worn dirt paths only where the ground is still dirt (the market itself is paved)
    _doorstep_paths(m, ctx, houses, lod=lod)

    # prof-sheet fence round the construction site, gate on the side facing the street
    con = [a for a in D.in_cell("areas", cell) if a["kind"] == "landuse=construction"]
    if con and lod == 0:
        poly = Polygon(con[0]["ring"]).intersection(cb)
        if not poly.is_empty:
            gate = None
            near = unary_union([R.line(rr).buffer(rr["width"] / 2 + .25, cap_style=2)
                                for rr in R.drivable() if R.line(rr).distance(poly) < 25] or [Point(1e7, 1e7)])
            if not near.is_empty:
                _, gp = nearest_points(poly.exterior, near)
                gate = (gp.x, gp.y)
            _sheet_fence(m, poly, gate_at=gate, gate_w=4.0)

    if lod >= 1 or market is None:
        return

    # open-market stalls in the paved yard, clear of the mapped pavilions and of every lane
    hs = [b.poly() for b in D.buildings if b.cell == cell]
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == cell]
    rr = rng(cell, "stalls")
    placed = []
    for gy in np.arange(736, 788, 3.0):
        for gx in np.arange(-3876, -3808, 3.0):
            if len(placed) >= 6:
                break
            x, y = gx + rr.uniform(-1.2, 1.2), gy + rr.uniform(-1.2, 1.2)
            p = Point(x, y)
            if not market.buffer(-2.5).covers(p):
                continue
            if any(h.buffer(3.4).covers(p) for h in hs):
                continue
            if any(math.dist((x, y), (t["x"], t["y"])) < 2.2 for t in trees):
                continue
            if R.in_lane(x, y, .6) or R.blocks_lane(x, y, 0, 1.3, 1.0):
                continue
            if any(math.dist((x, y), q) < 7.5 for q in placed):
                continue
            deg = rr.choice((0., 90., 180., 270.)) + rr.uniform(-12, 12)
            if R.blocks_lane(x, y, deg, 1.3, 1.0):
                continue
            placed.append((x, y))
            _stall(m, x, y, deg, rng(x, y, "stall"))


def _z(x, y, sf):
    """Standing height: +13 cm on paved surfaces, +6 cm on grass / yard."""
    z = float(ground(x, y))
    for k, dz in (("pavement", .13), ("path_paved", .13), ("grass", .06), ("yard", .06)):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.covers(Point(x, y)):
            return z + dz
    return z


def place(cell):
    """Bus-stop furniture, recycling bells, shrubs on the grass islands, cars at the fuel station."""
    r = rng(cell, "props")
    cb = sbox(*D.cells[cell]["bounds"])
    sf = surfaces(cell)
    hs = [b.poly() for b in D.buildings if b.cell == cell]
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == cell]
    put = []

    def ok(x, y, pad=1.6):
        if not cb.buffer(-2.0).covers(Point(x, y)):
            return False
        if R.in_lane(x, y, .5):
            return False
        if any(h.buffer(.3).covers(Point(x, y)) for h in hs):
            return False
        if any(math.dist((x, y), (t["x"], t["y"])) < pad for t in trees):
            return False
        return True

    def road_dir(x, y):
        """unit vector from the nearest road towards the point (the pavement side)"""
        best = None
        for rr in R.drivable():
            ln = R.line(rr)
            if ln.distance(Point(x, y)) > 30:
                continue
            q = ln.interpolate(ln.project(Point(x, y)))
            d = math.dist((x, y), (q.x, q.y))
            if best is None or d < best[0]:
                best = (d, q)
        if best is None or best[0] < .3:
            return None
        d, q = best
        return ((x - q.x) / d, (y - q.y) / d)

    # benches + bins at the bus stops, facing the road
    for s in [p for p in D.points.get("bus_stop", ()) if p.get("cell") == cell]:
        x, y = s["x"], s["y"]
        d = road_dir(x, y)
        if d is None:
            continue
        bx, by = x + d[0] * 1.8, y + d[1] * 1.8
        if ok(bx, by) and _z(bx, by, sf) > float(ground(bx, by)):      # must stand on a paved / grass surface
            ang = math.degrees(math.atan2(-d[1], -d[0]))               # look at the road
            yield "furniture/bench", round(bx, 2), round(by, 2), round(_z(bx, by, sf), 2), round(ang, 1), 1.0
            put.append((bx, by))
        sx, sy = x + d[0] * 1.0 - d[1] * 1.1, y + d[1] * 1.0 + d[0] * 1.1
        if ok(sx, sy, 1.0):
            yield "furniture/bin_steel", round(sx, 2), round(sy, 2), round(_z(sx, sy, sf), 2), round(r.uniform(0, 360), 1), 1.0
            put.append((sx, sy))

    # recycling bells at the mapped recycling points
    for s in [p for p in D.points.get("recycling", ()) if p.get("cell") == cell]:
        for k, (nm, dx, dy) in enumerate((("furniture/bell_blue", 0., 0.), ("furniture/bell_green", 1.1, .4))):
            x, y = s["x"] + dx, s["y"] + dy
            if ok(x, y, 1.2):
                yield nm, round(x, 2), round(y, 2), round(_z(x, y, sf), 2), round(r.uniform(0, 360), 1), 1.0

    # a bag of rubbish by the market entrance, next to the bins
    for x, y in ((-3874.5, 762.0), (-3873.8, 763.2)):
        if ok(x, y, 1.0):
            yield "furniture/trashbag", round(x, 2), round(y, 2), round(_z(x, y, sf), 2), round(r.uniform(0, 360), 1), 1.0

    # shrubs on the three mapped grass islands
    for a in D.in_cell("areas", cell):
        if a["kind"] != "landuse=grass":
            continue
        poly = Polygon(a["ring"])
        n = 0
        for gx in np.arange(poly.bounds[0], poly.bounds[2], 3.0):
            for gy in np.arange(poly.bounds[1], poly.bounds[3], 3.0):
                if n >= 3:
                    break
                x, y = gx + r.uniform(-1, 1), gy + r.uniform(-1, 1)
                if not poly.buffer(-1.2).covers(Point(x, y)) or not ok(x, y, 2.0):
                    continue
                if any(math.dist((x, y), q) < 4.0 for q in put):
                    continue
                yield "trees/shrub", round(x, 2), round(y, 2), round(_z(x, y, sf), 2), round(r.uniform(0, 360), 1), round(.7 + .4 * r.random(), 2)
                n += 1

    def car_ok(x, y, deg):
        if not cb.buffer(-2.5).covers(Point(x, y)):
            return False
        if R.in_lane(x, y, .35):
            return False
        if R.blocks_lane(x, y, deg, 2.3, .95):
            return False
        if any(h.buffer(.3).covers(Point(x, y)) for h in hs):
            return False
        if any(math.dist((x, y), (t["x"], t["y"])) < 2.2 for t in trees):
            return False
        return True

    # cars drawn up at the fuel-station canopies and round the market hall,
    # just clear of every building polygon (the checker forbids props inside buildings)
    for b in D.buildings:
        if b.cell != cell or b["kind"] != "roof":
            continue
        poly = b.poly()
        if poly.area < 40:                                  # only the big canopy roofs, not the sheds
            continue
        cx, cy = poly.centroid.x, poly.centroid.y
        ring = list(poly.exterior.coords)
        n = len(ring) - 1
        for k in range(n):
            px, py = ring[k]
            ox, oy = px - cx, py - cy
            d = math.hypot(ox, oy) or 1.0
            x, y = px + ox / d * 2.4, py + oy / d * 2.4     # 2.4 m outside the roof edge
            x += r.uniform(-.6, .6); y += r.uniform(-.6, .6)
            deg = math.degrees(math.atan2(oy, ox)) + r.uniform(-20, 20)
            if not car_ok(x, y, deg):
                continue
            if any(math.dist((x, y), q) < 5.2 for q in put):
                continue
            put.append((x, y))
            nm = r.choice(["vehicles/punto", "vehicles/compact", "vehicles/logan", "vehicles/hatch", "vehicles/saloon"])
            yield nm, round(x, 2), round(y, 2), round(_z(x, y, sf), 2), round(deg, 1), 1.0