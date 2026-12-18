"""c06_34 hand-made details: the north-west industrial / warehouse cluster along
Адам Мицкевич and the house colony in the centre and east ("3020" addresses).

build(): worn dirt driveways and yard tracks, concrete loading aprons in front
of the warehouse doors, transformer cabinets, the guard hut by the lift gate,
clothes lines and little vegetable plots in the colony gardens.
place(): waste containers, bins, a bench and a picnic table, fruit trees.

All heights come from ground(x, y); nothing stands in a traffic lane or
inside a building (checked with the same buffers ks check uses).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ palette
SOIL = "#8a7660"          # worn dirt, a shade off the grass
SOIL_D = "#7c6a55"
CONC = "#a9a59b"
CONC_D = "#98948a"
WOOD = "#98826a"
METAL = "#7d8388"
CAB = "#76827a"           # transformer cabinet, faded grey-green
CAB_D = "#5f6a63"
CLOTH = ["#c8c2b4", "#9db0b8", "#b8a898", "#a8b0a0", "#c4b8a8"]   # muted laundry

DRIVE_W = (2.6, 3.4)      # driveway width range
TRACK_W = (3.2, 4.2)      # yard track width range


# ------------------------------------------------------------------ helpers (copied into every cell file)
def _ctx(cell):
    """Building polygons + traffic-lane area around this cell (the same buffers the checker uses)."""
    bx = D.cells[cell]["bounds"]; near = sbox(*bx).buffer(30)
    blds = [b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
                             or [shapely.Point(1e7, 1e7)])
    shapely.prepare(lane)
    return shapely.union_all(blds), lane


def _ok(x, y, pad, blds, lane):
    """Point at least `pad` clear of buildings and out of the traffic lanes."""
    p = Point(x, y)
    return not lane.contains(p) and (not blds.contains(p)) and blds.distance(p) >= pad - 1e-9


PAVED = ("carriageway", "pavement", "path_paved", "cycleway", "tram_bed", "parking", "steps", "industrial")


def _paved(cell):
    """Union of paved/trafficked surfaces: dirt tracks pass under these, never on top."""
    gs = [g for k, g in surfaces(cell).items() if k in PAVED]
    return shapely.union_all(gs) if gs else shapely.Point(1e7, 1e7)


def _track(m, pts, width, blds, lane, mat="soil", dz=.03, filter=True, pv=None):
    """Worn dirt track: terrain-following ribbon; points inside a building or on a paved surface
    are dropped, so the ribbon splits into the unpaved runs between pavements."""
    P = [tuple(p) for p in pts]
    if filter:
        P = [p for p in P if _ok(p[0], p[1], .4, blds, lane)] or P[:1]
    runs = [P]
    if pv is not None:
        runs, run = [], []
        for p in P:
            if pv.distance(Point(p)) > .05:
                run.append(p)
            elif len(run) >= 2:
                runs.append(run); run = []
        if len(run) >= 2: runs.append(run)
    for run in runs:
        if len(run) >= 2:
            m.ribbon(mat, run, width, lambda xs, ys: ground(xs, ys) + dz)


def _pad(m, cx, cy, w, l, rot, mat, dz, color=None):
    """Flat rectangle (apron, gravel pad) draped on the terrain."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    ring = [(cx + u * c - v * s, cy + u * s + v * c) for u, v in ((-w / 2, -l / 2), (w / 2, -l / 2), (w / 2, l / 2), (-w / 2, l / 2))]
    m.drape(mat, shapely.Polygon(ring), dz, step=2.0, color=color)


def _hut(m, x, y, rot, blds, lane):
    """Guard hut by a lift gate: plaster box, dark window band, flat roof with overhang."""
    if not _ok(x, y, 1.4, blds, lane): return
    z = ground(x, y)
    m.box("concrete", (x, y, z + 1.15), (2.4, 2.0, 2.5), rot, "#c9c2b2")
    m.box("roof_bitumen", (x, y, z + 2.46), (2.8, 2.4, .12), rot, "#8b8a86")
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    wx, wy = x + 1.245 * c, y + 1.245 * s                     # window band on the road side, clear of the wall
    m.box("glass", (wx, wy, z + 1.7), (.04, 1.5, .8), rot, "#4c565c", bottom=False)
    m.box("door", (x - 1.245 * c, y - 1.245 * s, z + 1.0), (.04, .85, 1.9), rot, "#77857b", bottom=False)


def _cabinet(m, x, y, rot, blds, lane):
    """Transformer cabinet on a gravel pad."""
    if not _ok(x, y, .9, blds, lane): return
    z = ground(x, y)
    _pad(m, x, y, 2.0, 1.5, rot, "gravel", .03)
    m.box("metal", (x, y, z + .62), (.75, .5, 1.15), rot, CAB)
    m.box("metal_dark", (x, y, z + 1.22), (.82, .57, .07), rot, CAB_D)
    m.box("metal_dark", (x, y, z + .06), (.8, .55, .12), rot, CAB_D)


def _clothes(m, a, b, r, blds, lane):
    """Clothes line between two poles in a garden: sagging wire, a few pieces of laundry."""
    if not (_ok(*a, .8, blds, lane) and _ok(*b, .8, blds, lane)): return
    za, zb = ground(*a), ground(*b)
    for p, zp in ((a, za), (b, zb)):
        m.box("wood", (p[0], p[1], zp + 1.0), (.09, .09, 2.1), 0, WOOD)
    n = 5
    pts = []
    for i in range(n):
        t = i / (n - 1)
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + 1.95 - .18 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, .012, 4)
    for k, t in enumerate((.22, .45, .68)):
        i = int(t * (n - 1)); x, y, z = pts[i]
        wd = .55 + .2 * ((k * 7) % 3); hgt = .8 + .25 * ((k * 5) % 3)
        dx = (b[0] - a[0]); dy = (b[1] - a[1]); L = math.hypot(dx, dy) or 1
        ux, uy = dx / L * wd / 2, dy / L * wd / 2
        col = CLOTH[(k + int(r.random() * 5)) % len(CLOTH)]
        m.quad("fabric", (x - ux, y - uy, z), (x + ux, y + uy, z),
               (x + ux * .9, y + uy * .9, z - hgt), (x - ux * .9, y - uy * .9, z - hgt), col)


def _plot(m, cx, cy, w, l, rot, blds, lane, r):
    """Little fenced vegetable plot: low wooden frame over a soil bed, two crop rows."""
    corners = []
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for u, v in ((-w / 2, -l / 2), (w / 2, -l / 2), (w / 2, l / 2), (-w / 2, l / 2)):
        corners.append((cx + u * c - v * s, cy + u * s + v * c))
    if not all(_ok(*p, .5, blds, lane) for p in corners): return
    zs = [ground(*p) for p in corners]
    m.drape("soil", shapely.Polygon(corners), .02)
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        zp = (zs[i] + zs[(i + 1) % 4]) / 2
        m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, zp + .27),
              (math.dist(p, q), .06, .5), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), WOOD)
    for k in range(2):                                        # crop rows: low dark-green strips
        t = .3 + .4 * k
        p = (corners[0][0] + (corners[1][0] - corners[0][0]) * t, corners[0][1] + (corners[1][1] - corners[0][1]) * t)
        q = (corners[3][0] + (corners[2][0] - corners[3][0]) * t, corners[3][1] + (corners[2][1] - corners[3][1]) * t)
        m.ribbon("grass", [p, q], .5, lambda xs, ys: ground(xs, ys) + .18, color="#4e5e38")


def _apron(m, b, r, blds, lane):
    """Concrete loading apron in front of the wall that faces the nearest road."""
    E = [e for e in (b.get("edges") or []) if e["party"] < .5 and e.get("road_dist", 99) < 14]
    if not E: return
    e = min(E, key=lambda e: e["road_dist"])
    i = e["i"]; ring = b["ring"]; p, q = np.array(ring[i], float), np.array(ring[(i + 1) % len(ring)], float)
    n = np.array(e["normal"], float); L = math.dist(p, q)
    if L < 3: return
    mid = (p + q) / 2 + n * 3.2
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    cx, cy = mid[0], mid[1]
    if not _ok(cx, cy, 1.0, blds, lane): return
    _pad(m, cx, cy, min(L - 1, 13), 6.4, ang, "concrete", .045)
    for k in range(r.randint(1, 3)):                          # oil / dirt stains on the apron
        u = r.uniform(-.4, .4) * min(L - 1, 13); v = r.uniform(-2.4, 2.4)
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        _pad(m, cx + u * ca - v * sa, cy + u * sa + v * ca, r.uniform(1.2, 2.6), r.uniform(.8, 1.6),
             ang + r.uniform(-20, 20), "soil", .07, SOIL_D)


# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    if lod > 0: return                                        # far away: the generic ground says it all
    r = rng(cell, "details")
    blds, lane = _ctx(cell)
    pv = _paved(cell)

    # worn driveways: every house and small shed gets a dirt track from the nearest road
    houses = [b for b in D.buildings if b["cell"] == cell and b["levels"] <= 2 and b["area"] < 400
              and (b.get("kind") in ("house", "yes", "service", "shed", "garages") or b["area"] < 200)]
    roads = [(rec["id"], R.line(rec)) for rec in R.drivable()]
    for b in houses:
        cx, cy = b["centre"]
        near = min(roads, key=lambda t: t[1].distance(Point(cx, cy)))
        line = near[1]
        if line.distance(Point(cx, cy)) > 45: continue
        p0 = line.interpolate(line.project(Point(cx, cy)))
        poly = b.poly()
        p1 = poly.exterior.interpolate(poly.exterior.project(Point(p0.x, p0.y)))
        d = math.dist((p0.x, p0.y), (p1.x, p1.y))
        if d < 2.5: continue
        w = r.uniform(*DRIVE_W)
        _track(m, [(p0.x, p0.y), ((p0.x + p1.x) / 2 + r.uniform(-1, 1), (p0.y + p1.y) / 2 + r.uniform(-1, 1)), (p1.x, p1.y)], w, blds, lane, pv=pv)

    # industrial yard tracks between the warehouses (hand drawn, filtered against buildings)
    for pts, w in (
        ([(-545, 5230), (-535, 5238), (-525, 5246), (-515, 5252)], 3.6),
        ([(-500, 5262), (-508, 5256), (-516, 5250)], 3.4),
        ([(-540, 5262), (-530, 5268), (-522, 5272)], 3.2),
        ([(-490, 5230), (-482, 5236), (-476, 5242)], 3.0),
    ):
        _track(m, pts, r.uniform(*TRACK_W), blds, lane, pv=pv)

    # loading aprons in front of the warehouse doors
    for bid in ("w166925419", "w166922914", "m1948725239", "w182521671", "w182521674", "w166922615", "w166926149", "w182521673"):
        _apron(m, D.by_id[bid], rng(bid, "apron"), blds, lane)

    # transformer cabinets around the cluster
    for x, y, rot in ((-568, 5222, 10), (-497, 5222, -30), (-530, 5272, 15), (-555, 5252, 60)):
        _cabinet(m, x, y, rot, blds, lane)

    # guard hut beside the lift gate at (-561.9, 5242.6), on w674702319
    _hut(m, -561.0, 5247.0, 167, blds, lane)

    # colony: clothes lines and vegetable plots
    for a, b in (((-430, 5286), (-425, 5287)), ((-444, 5290), (-439, 5291)), ((-456, 5312), (-451, 5313)),
                 ((-443, 5332), (-438, 5333)), ((-487, 5352), (-482, 5353)), ((-472, 5386), (-467, 5387))):
        _clothes(m, a, b, r, blds, lane)
    for cx, cy, w, l, rot in ((-434, 5278, 5, 3.5, 10), (-462, 5300, 5, 3.5, -20), (-486, 5338, 5, 3.5, 30)):
        _plot(m, cx, cy, w, l, rot, blds, lane, r)


def place(cell):
    """Props: waste containers and bins by the warehouses, a bench and picnic table, fruit trees."""
    blds, lane = _ctx(cell)
    out = []
    def put(name, x, y, rot=0, pad=1.2):
        if not _ok(x, y, pad, blds, lane): return
        out.append((name, x, y, round(float(ground(x, y)), 2), rot, 1.0))
    put("furniture/container", -570, 5225, 15, 3.5)
    put("furniture/container_green", -545, 5249, 8, 3.5)
    put("furniture/trashbag", -530, 5230)
    put("furniture/trashbag", -505, 5262)
    put("furniture/trashbag", -555, 5240)
    put("furniture/bin_steel", -558, 5300)
    put("furniture/bin_steel", -462, 5296, 90)
    put("furniture/bench", -455, 5296, 200)
    put("furniture/picnic_table", -433, 5292, 20)
    for x, y in ((-427, 5283), (-446, 5287), (-453, 5317), (-440, 5337), (-485, 5349), (-478, 5392)):
        put("trees/fruit", x, y, 0, 2.0)
    return out