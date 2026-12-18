"""Cell c-4_36 (junction of bul. Slivnica and Obelsko shose, west side): the auto-parts
rows along"Fortov pat / Balgarski pravednici" get concrete forecourts with oil stains,
the kindergarten a paved court, the small industrial cluster in the middle gravel
collars, and the old village houses at the south-east get worn dirt lanes, garden
plots and clothes lines.  Nothing tall goes near a carriageway or into a building."""
import math
import shapely
from shapely.geometry import LineString, Polygon as SPoly
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CONC_Z = 0.13        # concrete forecourt, same as a pavement
GRAVEL_Z = 0.10      # worn gravel / dirt: above the 0.06 yard, below the pavement
DIRT_Z = 0.10
PAVE_Z = 0.13
STAIN_Z = 0.15       # 2 cm over the pavement it sits on: no flicker

CONC = "#a9a59d"
OIL = ("#6f6b63", "#7c7870", "#87837b")
GRAVEL = "#b3a892"
DIRT = ("#b0a48e", "#a2957d", "#cfc4ac")
PAVEMENT = ("#c6c2b8", "#b2aea4", "#d6d2c8")
SOIL = "#8a7358"

# concrete forecourts: (edge p, edge q, outward normal, depth) - computed from the map data
PADS = [
    ((-2557.8, 5691.6), (-2562.5, 5689.2), (-0.46, 0.89), 2.5),   # w26666126, north yard strip
    ((-2562.5, 5689.2), (-2566.1, 5684.0), (-0.82, 0.58), 1.5),   # w26666126, west yard strip
    ((-2581.0, 5805.1), (-2540.9, 5773.0), (-0.62, -0.78), 4.5),  # w26666638, TIR avtochasti / Euro07
    ((-2516.5, 5791.1), (-2489.6, 5774.9), (-0.52, -0.86), 4.0),  # w1249884832, retail near the junction
    ((-2585.7, 5735.3), (-2591.6, 5727.6), (-0.80, 0.61), 3.0),   # w766427104, shop on the industrial side
]
# kindergarten w26649624: paved court on its south side (edge ring[3] -> ring[0])
KINDER_COURT = (((-2556.8, 5653.9), (-2538.2, 5649.4), (-0.235, -0.972)), 5.0)
# oil / grease stains on the existing pavement in front of the truck-parts shop w26666352
STAINS = [
    (((-2559.0, 5704.7), (-2529.6, 5683.6), (-0.58, -0.81)), 0.3, 2.5, 6),
]
# gravel collars around the small industrial / warehouse buildings in the middle
SKIRTS = ["w26650319", "w26672198", "w26650610", "w26666700", "m1754525706", "w26650192", "w26666636"]

# worn village lanes between the old houses (polyline, width)
VILLAGE = [
    ([(-2429.0, 5694.5), (-2421.0, 5698.5), (-2413.0, 5702.5), (-2405.0, 5704.0), (-2400.5, 5703.0)], 2.4),
    ([(-2432.5, 5748.5), (-2426.0, 5747.5), (-2420.0, 5749.5), (-2417.0, 5753.0), (-2417.5, 5757.0)], 2.2),
    ([(-2426.5, 5789.5), (-2421.0, 5787.5), (-2417.5, 5788.0)], 2.0),
]
# garden plots of the village houses (x0, y0, x1, y1)
GARDENS = [
    (-2435.0, 5744.0, -2431.0, 5747.5),
    (-2434.0, 5752.0, -2430.0, 5755.5),
    (-2425.5, 5697.0, -2421.5, 5700.5),
]
CLOTHESLINES = [
    ((-2430.5, 5745.5), (-2426.5, 5744.0)),
    ((-2423.0, 5762.0), (-2419.0, 5760.5)),
]
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")


# ---------------------------------------------------------------- pieces
def _blockers(cell):
    """Lane polygons and hard surfaces: fresh pours must not land on those."""
    near = cell_box(cell).buffer(30)
    lanes = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in R.drivable()
             if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    sf = surfaces(cell)
    hard = [sf[k] for k in ("building", "carriageway", "pavement", "path_paved", "parking",
                            "cycleway", "water", "steps", "cut", "tram_bed") if k in sf]
    g = shapely.union_all((lanes or [shapely.Point(1e9, 1e9)]) + (hard or [shapely.Point(1e9, 1e9)]))
    shapely.prepare(g)
    return g


def _quad(p, q, n, d0, d1):
    """Strip from d0 to d1 metres outwards along n from the edge p->q."""
    return SPoly([(p[0] + n[0] * d0, p[1] + n[1] * d0), (q[0] + n[0] * d0, q[1] + n[1] * d0),
                  (q[0] + n[0] * d1, q[1] + n[1] * d1), (p[0] + n[0] * d1, p[1] + n[1] * d1)])


def _stains(m, r, poly, dz, n, cols):
    for _ in range(n):
        x0, y0, x1, y1 = poly.bounds
        cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
        s = r.uniform(0.4, 1.3)
        q = shapely.Point(cx, cy).buffer(s, resolution=1).intersection(poly)
        if q.is_empty or q.area < 0.3:
            continue
        m.drape("concrete", q, dz, 1.5, r.choice(cols))


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, cols, block=None):
    """A worn path: the ribbon itself, then a few darker / lighter patches on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    if block is not None:
        g = g.difference(block)
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 14))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(cols))


def _skirt(m, b, depth, block, box, mat, dz, step, tint, r, nstain, cols):
    """Gravel collar around one building (its own footprint, parts included)."""
    u = SPoly(b.ring, b.get("holes") or [])
    for p in (b.get("parts") or []):
        u = shapely.union_all([u, SPoly(p["ring"], p.get("holes") or [])])
    g = u.buffer(depth, join_style=1).difference(u).difference(block).intersection(box)
    if g.is_empty or g.area < 2:
        return
    m.drape(mat, g, dz, step, tint)
    for q in shapely.get_parts(g):
        if q.area > 12:
            _stains(m, r, q, dz + 0.02, 1, cols)


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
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
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top0 = (top0[0], top0[1], top0[2] + 0.06)  # overlap the rope so fabric reads pinned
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


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    block = _blockers(cell)
    box = cell_box(cell)

    for (p, q, n, depth) in PADS:
        g = _quad(p, q, n, 0.3, depth).difference(block).intersection(box)
        if not g.is_empty and g.area > 2:
            m.drape("concrete", g, CONC_Z, step, CONC)
            if fine:
                _stains(m, r, g, CONC_Z + 0.02, 3, OIL)

    (p, q, n), depth = KINDER_COURT
    g = _quad(p, q, n, 0.3, depth).difference(block).intersection(box)
    if not g.is_empty and g.area > 2:
        m.drape("paving_slab", g, PAVE_Z, step, "#c8c4ba")
        if fine:
            _stains(m, r, g, PAVE_Z + 0.02, 2, PAVEMENT)

    if fine:
        for ((p, q, n), d0, d1, k) in STAINS:
            g = _quad(p, q, n, d0, d1)
            if not g.is_empty:
                _stains(m, r, g, STAIN_Z, k, OIL)

    for bid in SKIRTS:
        b = D.by_id.get(bid)
        if b is not None and b.cell == cell:
            _skirt(m, b, 3.0, block, box, "gravel", GRAVEL_Z, step, GRAVEL, r, 1 if fine else 0, DIRT)

    for pts, w in VILLAGE:
        _ribbon(m, pts, w, "gravel", "#b0a690", DIRT_Z, step, r, fine, DIRT, block)
        if fine:
            _ribbon(m, pts, w * 0.45, "soil", "#b5a98f", DIRT_Z + 0.02, 2, r, False, DIRT, block)

    if fine:
        for (x0, y0, x1, y1) in GARDENS:
            g = shapely.box(x0, y0, x1, y1).difference(block)
            if not g.is_empty and g.area > 2:
                m.drape("soil", g, 0.10, 2, SOIL)
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bike_rack", -2549.5, 5650.6, 15),    # kindergarten court
        ("furniture/bench", -2545.0, 5650.2, 200),       # kindergarten court, by the wall
        ("furniture/bin_steel", -2553.6, 5651.6, 0),     # kindergarten court, west corner
        ("furniture/bin_steel", -2560.0, 5784.5, 30),    # TIR avtochasti forecourt
        ("furniture/bin_steel", -2544.7, 5693.7, 0),     # Dom na kamiona, pavement
        ("furniture/container", -2427.5, 5742.5, 115),   # village cluster, by the lane
        ("furniture/bollard", -2558.6, 5784.0, 0),       # TIR avtochasti forecourt, outer edge
        ("furniture/bollard", -2566.4, 5790.2, 0),       # TIR avtochasti forecourt, outer edge
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()