"""c35_05 — west half of Geo Milev South (ж.к. Изток).

Details on top of the generated ground:
  * the yard of ДГ №165 „Латинка": low pipe fence around the mapped plot, a sand
    play patch with swing / slide / seesaw, a paved entrance path and flower beds
    along the courtyard facade;
  * the west playground (mapped surface) gets its equipment and two benches;
  * worn gravel desire lines from the 1960s blocks towards the pavements.
Coordinates were checked against the surfaces, lanes and footprints of the cell.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

CELL = "c35_05"
BX = cell_box(CELL)
PAVE, DIRT = 0.13, 0.08          # drape heights: new paving / worn dirt over grass (.06)
FURN = "furniture/"
_PAVED = ("pavement", "path_paved", "path_unpaved", "steps", "cycleway")
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}

# ---------------------------------------------------------------- helpers
_C = {}
def _ctx(cell):
    """surfaces / building footprints / traffic lanes of one cell (computed once)"""
    if cell not in _C:
        sf = surfaces(cell)
        blds = [b.poly() for b in D.buildings if b["cell"] == cell]
        lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                  for r in RO.drivable() if not r["tunnel"] and not r["bridge"]])
        _C[cell] = sf, blds, lane
    return _C[cell]

def _b(cell, bid):
    return next(b.poly() for b in D.buildings if b["id"] == bid)

def _ok(x, y, cell, m=.3):
    _, blds, lane = _ctx(cell)
    p = Point(x, y)
    if not BX.buffer(-.5).covers(p) or lane.buffer(m).covers(p): return False
    return not any(b.buffer(.4).covers(p) for b in blds)

def _z(x, y, cell):
    """standable height at x,y (None on carriageway / inside a footprint)"""
    sf, _, _ = _ctx(cell)
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, p): return None
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, p):
            return float(ground(x, y)) + _DZ.get(k, .06)
    return float(ground(x, y)) + .06

def _path(m, pts, w, mat, dz, cell, col):
    """A strip of paving or worn dirt: never crosses a lane, a footprint or old paving."""
    sf, blds, lane = _ctx(cell)
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    g = g.difference(shapely.union_all([lane, *blds, *(sf[k] for k in _PAVED if k in sf)]))
    for q in shapely.get_parts(g):
        if q.geom_type == "Polygon" and q.area > .5:
            m.drape(mat, q, dz, 2.0, col)

def _spur(m, bpoly, target, cell, w=1.5, col="#e7e3d9"):
    """worn line from the nearest point of a building towards `target`"""
    a = nearest_points(Point(target), bpoly)[1]
    c = bpoly.centroid
    ux, uy = a.x - c.x, a.y - c.y; n = math.hypot(ux, uy) or 1
    _path(m, [(a.x + ux / n * 1.2, a.y + uy / n * 1.2), target], w, "gravel", DIRT, cell, col)

def _fence(m, ring, gate, avoid, h=1.15, col="#616860"):
    """low pipe fence: posts ~2.6 m apart, two rails, a ~3.4 m gate gap.
    `avoid` (a polygon) skips the stretch where the building crosses the plot edge"""
    pts = list(ring)
    if pts and pts[0] != pts[-1]: pts.append(pts[0])
    S = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, round(math.dist(a, b) / 2.6))
        S += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    bad = lambda p: avoid.contains(Point(p)) or (gate is not None and math.dist(p, gate) < 1.7)
    keep = [p for p in S if not bad(p)]
    for x, y in keep:
        z = ground(x, y)
        m.tube("metal", [(x, y, z - .05), (x, y, z + h)], .035, 5, col)
    for a, b in zip(keep, keep[1:]):
        if math.dist(a, b) > 3.4: continue                       # gate gap / building gap
        if gate is not None and math.dist(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), gate) < 2.6: continue
        za, zb = ground(*a), ground(*b)
        for t in (h - .07, h - .45):
            m.tube("metal", [(a[0], a[1], za + t), (b[0], b[1], zb + t)], .024, 5, col)

def _bed(m, cx, cy, L, W, rot):
    """raised flower bed: 30 cm timber rim, dark soil, a few muted flower dots"""
    z = ground(cx, cy); r = math.radians(rot); C, S = math.cos(r), math.sin(r)
    pt = lambda u, v: (cx + u * C - v * S, cy + u * S + v * C)
    m.prism("wood", [pt(-L / 2, -W / 2), pt(L / 2, -W / 2), pt(L / 2, W / 2), pt(-L / 2, W / 2)],
            z - .04, z + .30, top=False, color="#7d6c50")
    m.polygon("soil", [pt(-L / 2 + .15, -W / 2 + .15), pt(L / 2 - .15, -W / 2 + .15),
                       pt(L / 2 - .15, W / 2 - .15), pt(-L / 2 + .15, W / 2 - .15)],
              lambda xs, ys: ground(xs, ys) + .24, color="#514537")
    r2 = rng(cx, cy, "bed")
    for _ in range(r2.randrange(4, 8)):
        x, y = pt(r2.uniform(-L / 2 + .4, L / 2 - .4), r2.uniform(-W / 2 + .3, W / 2 - .3))
        rad = r2.uniform(.13, .22)
        m.polygon("plastic", [(x + rad * math.cos(t), y + rad * math.sin(t)) for t in (0, 2.1, 4.2)],
                  lambda xs, ys: ground(xs, ys) + .26, color=r2.choice(("#8a4a4a", "#a8823e", "#5f5a80", "#9a5560")))

# ---------------------------------------------------------------- geometry
def build(cell, m, lod):
    if lod: return                                   # near view only
    sf, blds, lane = _ctx(cell)
    plot_poly = shapely.Polygon(next(a["ring"] for a in D.areas if a["id"] == "w208736172")).intersection(BX)
    k = _b(cell, "w166205041")                        # ДГ №165 „Латинка"

    # ---- the kindergarten yard: fence, sand patch, entrance path, flower beds
    ext = list(plot_poly.exterior.coords)
    gate = nearest_points(Point(5320, -435), LineString(ext))[1]
    _fence(m, ext[:-1], (gate.x, gate.y), k.buffer(.3))
    inner = (plot_poly.difference(lane.buffer(2.5)).difference(k.buffer(1.5)).buffer(-2.0)
             .intersection(shapely.box(5328, -456, 5350, -438)))
    for q in shapely.get_parts(inner):
        if q.geom_type == "Polygon" and q.area > 5:
            m.drape("sand", q, .095, 2.0, "#d8dbd4")
    _path(m, [(gate.x, gate.y), (5331.7, -432.3)], 1.8, "paving_slab", PAVE, cell, "#c6c2ba")
    # beds along the longest (courtyard-side) facade, 2.2 m out from the wall
    e = list(k.exterior.coords)
    i, L = max(((i, math.dist(a, b)) for i, (a, b) in enumerate(zip(e, e[1:]))), key=lambda t: t[1])
    a, b = e[i], e[i + 1]
    for t in (.3, .55, .8):
        px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        nx, ny = px - k.centroid.x, py - k.centroid.y; n = math.hypot(nx, ny) or 1
        x, y = px + nx / n * 2.2, py + ny / n * 2.2
        if plot_poly.contains(Point(x, y)) and not lane.buffer(1.5).covers(Point(x, y)):
            _bed(m, x, y, 2.6, 1.1, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))

    # ---- worn desire lines between the 1960s blocks and the pavements
    _spur(m, _b(cell, "w225087056"), (5306, -553), cell)       # бл. 3 tower
    _spur(m, _b(cell, "w207952366"), (5350, -476), cell)       # shops block
    _spur(m, _b(cell, "w112078556"), (5222, -428), cell)       # 4-floor block, west
    _spur(m, _b(cell, "w166205933"), (5360, -555), cell)       # east block

# ---------------------------------------------------------------- props
def place(cell):
    def put(name, x, y, rot, scale=1.0, m=.3, on=None):
        if not _ok(x, y, cell, m): return
        z = _z(x, y, cell)
        if z is None: return
        if on is not None:
            sf, _, _ = _ctx(cell)
            if not any(k in sf and shapely.covers(sf[k], Point(x, y)) for k in on): return
        yield FURN + name, x, y, z, float(rot), scale

    # ---- west playground (mapped surface, x 5200-5218)
    yield from put("swing", 5206, -468, 90, on=("playground",))
    yield from put("slide", 5207, -481, 180, on=("playground",))
    yield from put("climbing_frame", 5212, -473, 0, on=("playground",))
    yield from put("seesaw", 5206, -491, 60, on=("playground",))
    yield from put("spring_rider", 5214, -479, 200, on=("playground",))
    yield from put("bin_steel", 5215, -479, 0, m=.5)
    yield from put("bench", 5214, -470, 180)
    yield from put("bench", 5214, -490, 180)

    # ---- kindergarten yard
    yield from put("swing", 5336, -443, 135)
    yield from put("slide", 5344, -446, 315)
    yield from put("seesaw", 5340, -452, 90)
    yield from put("spring_rider", 5347, -441, 200)
    yield from put("bench", 5347, -450, 270)
    yield from put("bin_steel", 5345, -455, 0)
    yield from put("drinking_fountain", 5322.5, -433.5, 0)

    # ---- benches by the tower / waste point
    yield from put("bench", 5284, -577, 0)
    yield from put("bench", 5312, -561, 90)