"""Streets and courtyards of c41_-6 (bl. 70А with its shop front, Т-Маркет and the kiosks
on бул. Андрей Сахаров, the two embassies, and the Въртопо valley with its allotment
gardens): tilled plots with post-and-wire fences down the valley side, the gravel lanes
between them, a paved apron at the Т-Маркет door with bollards keeping cars off it, and
the flagpoles in front of the embassies."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- levels above the terrain ------------------------------------------------
DIRT_Z = 0.075         # gravel lane over grass/wood (both sit at .06)
GRAVEL_Z = 0.085
SLAB_Z = 0.13          # same as the mapped paving
SOIL_Z = 0.16          # tilled bed, a hand-span above the surround
DIRT = ("#b09d7e", "#a89478", "#b5a284")
GRAVEL = ("#c2bbaa", "#b8b1a0", "#cbc4b4")
SLAB = ("#d8d4cc", "#c8c4bc", "#bcb8b0")
SOIL = ("#6d5a45", "#75624c", "#66533f")
WOOD_C = "#7d7060"
WIRE_C = "#55524c"

BX = cell_box("c41_-6")
CELL = box(*BX.bounds)
_S = surfaces("c41_-6")
TAKEN = unary_union([_S[k] for k in ("pavement", "path_paved", "path_unpaved", "steps", "carriageway") if k in _S])
_B = {b.id: Polygon(b.ring) for b in D.in_cell("buildings", "c41_-6")}
BLD = unary_union(list(_B.values()))
FREE = TAKEN.union(BLD)

ALLLOT = next((Polygon(a["ring"]) for a in D.areas
               if a.get("kind") == "landuse=allotments" and a.get("ring") and
               Polygon(a["ring"]).intersects(CELL)), None)
BLK70A = _B.get("w455038100")
TMARKET_ENT = (6549.5, -2683.7)       # the one mapped "main" door of Т-Маркет
CAMBODJA = (6493.0, -2652.0)          # front garden of the Камбоджа embassy


def _inb(x, y, k=0.6):
    return BX.bounds[0] + k < x < BX.bounds[2] - k and BX.bounds[1] + k < y < BX.bounds[3] - k


def _cut(g):
    """Clip to the cell and off everything that already exists."""
    if g is None or g.is_empty:
        return None
    g = g.intersection(CELL).difference(FREE)
    return None if g.is_empty else g


def _path(m, pts, w, mat, dz, tints, r, lod):
    """A worn/gravelled lane: buffered line, draped in tinted patches."""
    line = LineString(pts)
    if line.length < 2:
        return
    g = _cut(line.buffer(w / 2, cap_style=2, join_style=1))
    if g is None:
        return
    m.drape(mat, g, dz, 6.0 if lod else 3.5, r.choice(tints))
    if lod == 0 and g.area > 30:
        p = g.representative_point()
        q = g.intersection(Point(p.x + r.uniform(-6, 6), p.y + r.uniform(-6, 6)).buffer(r.uniform(1.5, 3.0)))
        if q is not None and not q.is_empty and q.area > 3:
            m.drape(mat, q, dz + 0.012, 3.0, r.choice(tints))


def _apron(m, poly, buf, mat, dz, tints, r, lod):
    g = _cut(poly.buffer(buf, join_style=2).difference(poly))
    if g is None:
        return
    m.drape(mat, g, dz, 5.0, r.choice(tints))


def _allotments(m, r, lod):
    """Tilled plots down the valley: soil bed, four corner posts, two wire rails."""
    if ALLLOT is None:
        return
    region = ALLLOT.intersection(CELL).difference(FREE)
    if region.is_empty:
        return
    PW, PD = 5.4, 3.2               # plot: 5.4 along the slope (x), 3.2 across (y)
    SX, SY = 7.4, 5.6               # grid steps: 2 m lanes between the plots
    cap = 110 if lod == 0 else 16
    n = 0
    x = 6402.0
    while x + PW < 6462.0 and n < cap:
        y = -2761.0
        while y + PD < -2601.0 and n < cap:
            if r.random() < (0.42 if lod == 0 else 0.8):
                rect = box(x, y, x + PW, y + PD)
                if region.contains(rect):
                    _plot(m, rect, r, lod)
                    n += 1
            y += SY
        x += SX
    # the main gravel lane where the mapped steps come down, and one across the valley
    _path(m, [(6426.5, -2762), (6425.0, -2680), (6427.5, -2602)], 1.8, "gravel", GRAVEL_Z, GRAVEL, r, lod)
    _path(m, [(6401, -2704), (6462, -2700)], 1.4, "gravel", GRAVEL_Z, GRAVEL, r, lod)


def _plot(m, rect, r, lod):
    x0, y0, x1, y1 = rect.bounds
    zs = [float(ground(x0, y0)), float(ground(x1, y0)), float(ground(x0, y1)), float(ground(x1, y1))]
    bed = _cut(box(x0 + 0.25, y0 + 0.25, x1 - 0.25, y1 - 0.25))
    if bed is not None:
        m.drape("soil", bed, SOIL_Z, 2.5, r.choice(SOIL))
    if lod >= 1:
        return
    # corner posts, each sunk into its own ground level
    for (cx, cy) in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        m.box("wood", (cx, cy, float(ground(cx, cy)) + 0.52), (.09, .09, 1.35), color=WOOD_C)
    # two wire rails following the slope
    loop = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for h in (0.55, 1.02):
        m.sweep("metal_dark", [(-.018, -.018), (.018, -.018), (.018, .018), (-.018, .018)],
                loop, z=lambda xs, ys, h=h: ground(xs, ys) + h, closed=True, caps=False, color=WIRE_C)
    # now and then a tool shed at the back of the plot
    if r.random() < 0.09:
        cx, cy = (x0 + x1) / 2, y1 - 1.1
        z = float(ground(cx, cy))
        m.box("wood", (cx, cy, z + 1.0), (2.0, 1.7, 2.0), rot=r.uniform(-4, 4), color="#7a6248")
        m.box("roof_metal", (cx, cy, z + 2.06), (2.3, 2.0, .1), rot=r.uniform(-4, 4), color="#6e6a64")


def _flag(m, x, y, bands, lod):
    """A flagpole with a horizontal-tricolour flag (no emblem: none of us can draw Angkor Wat)."""
    z = float(ground(x, y))
    if lod >= 2:
        return
    m.tube("metal", [(x, y, z), (x, y, z + 8.5)], .06, 6, "#9a968e")
    if lod >= 1:
        return
    h = 0.42
    for i, (col, frac) in enumerate(bands):
        zb = z + 8.3 - sum(f for _, f in bands[:i]) - frac / 2
        m.box("fabric", (x + 1.15, y, zb), (2.2, .03, frac), color=col)


def build(cell, m, lod):
    if lod >= 2:
        return
    r = rng(cell, "court")

    _allotments(m, r, lod)

    # ---- Т-Маркет door: paved apron on the yard, where the mapped door is -----
    if lod == 0:
        g = _cut(Point(*TMARKET_ENT).buffer(3.2, resolution=12))
        if g is not None:
            m.drape("paving_slab", g, SLAB_Z, 3.0, r.choice(SLAB))
    # ---- bl. 70А: a concrete strip along the shop front ------------------------
    if BLK70A is not None:
        _apron(m, BLK70A, 3.5, "paving_slab", SLAB_Z, SLAB, r, lod)

    # ---- the embassy flag ------------------------------------------------------
    _flag(m, CAMBODJA[0], CAMBODJA[1],
          [("#27357d", .45), ("#b5122e", .9), ("#27357d", .45)], lod)


def place(cell):
    out = []
    r = rng(cell, "place")
    blds = list(_B.values())

    def ok(x, y, margin=0.4):
        if not _inb(x, y, 1.0) or R.in_lane(x, y, 0.5):
            return False
        p = Point(x, y)
        return not any(b.buffer(margin).covers(p) for b in blds)

    def zof(x, y):
        s = _S.get("pavement")
        t = _S.get("path_paved")
        on = (s is not None and s.distance(Point(x, y)) < .01) or (t is not None and t.distance(Point(x, y)) < .01)
        return float(ground(x, y)) + (0.13 if on else 0.0)

    # bollards keeping cars off the Т-Маркет forecourt, along the carriageway edge
    for x, y in ((6530.0, -2670.0), (6530.0, -2675.0), (6530.2, -2680.0),
                 (6530.6, -2685.0), (6531.0, -2690.0)):
        if ok(x, y, .3):
            out.append(("furniture/bollard", x, y, zof(x, y), 0.0, 1.0))
    # benches: on the Т-Маркет forecourt and by the two bus stops
    for x, y, rot in ((6533.5, -2672.5, 265), (6532.8, -2686.5, 265),
                      (6506.5, -2719.5, 350), (6497.0, -2746.0, 160)):
        if ok(x, y):
            out.append(("furniture/bench_iron", x, y, zof(x, y), rot + r.uniform(-5, 5), 1.0))
    # bins by the market door and the stops
    for x, y in ((6532.0, -2680.0), (6528.6, -2668.5), (6505.5, -2718.0)):
        if ok(x, y, .3):
            out.append(("furniture/bin_steel", x, y, zof(x, y), r.uniform(0, 360), 1.0))
    return out