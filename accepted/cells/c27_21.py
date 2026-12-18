"""c27_21 - Centre, Oborishte NW: streets and courtyards.

Boulevard Vasil Levski cuts the cell diagonally; behind it tight blocks of
1920-70 flats with paved courtyards, and the yard of SMG "Paisiy Hilendarski"
school (asphalt courts inside a metal fence) on the south-west.
What the generic modules leave empty, this file fills:
  - worn dirt shortcuts across the courtyard grass, where people really walk
  - a paved path through the school yard: gate -> along the pitch -> playground
  - benches under the courtyard trees, one by the school's drinking fountain
  - clothes lines in the Chernomen and Tsar Simeon courtyards
  - a small fenced vegetable plot in the Chernomen yard
  - table-tennis tables on their mapped pitches (the playground gets its
    equipment from the shared furniture module, not from here)
  - two groups of grey waste containers at the yard entrances
"""
import math
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c27_21"
PAVE_DZ, DIRT_DZ = 0.13, 0.09          # above terrain: pavement / worn dirt on grass (.06)
FABRIC = ["#b7534a", "#4a6d8c", "#c9c2b2", "#7a8f6d", "#a8845c", "#8c8296"]


def _free(x, y, margin=0.35):
    """Not in a traffic lane and not inside a building."""
    if R.in_lane(x, y, margin): return False
    return True


def _polys(g):
    if g is None: return []
    return [x for x in (g.geoms if hasattr(g, "geoms") else [g]) if not x.is_empty and x.area > 0.05]


def _z(x, y):
    """Standing height: +0.13 on paved, +0.06 on grass/yard."""
    sf = _polys(surfaces(CELL).get("pavement")) + _polys(surfaces(CELL).get("path_paved"))
    p = Point(x, y)
    return float(ground(x, y)) + (0.13 if any(g.contains(p) for g in sf) else 0.06)


def _path(poly, width, keep, avoid, dz, mat, m, tint=None, step=2.0):
    """Drape a worn/paved path (buffered polyline) that stays on keep and off avoid."""
    g = LineString(poly).buffer(width / 2, cap_style=2, join_style=2)
    if keep is not None: g = g.intersection(keep)
    for a in avoid:
        if not g.is_empty: g = g.difference(a)
    if g.is_empty: return
    for q in _polys(g):
        m.drape(mat, q, dz, step, tint)


def build(cell, m, lod):
    if lod != 0:
        return

    sf = surfaces(cell)
    bx = box(*cell_box(cell).bounds)
    blds = unary_union([b.poly() for b in D.buildings if b.poly().intersects(bx)])
    avoid = unary_union([blds] + _polys(sf.get("carriageway")))
    pitches = unary_union(_polys(sf.get("pitch")) + _polys(sf.get("playground"))) if sf.get("pitch") else None
    grass = unary_union(_polys(sf.get("grass")) + _polys(sf.get("yard"))) if (sf.get("grass") or sf.get("yard")) else None
    existing_paved = unary_union(_polys(sf.get("path_paved")) + _polys(sf.get("pavement")))

    # ---------------- school yard: paved path gate -> pitch west edge -> playground
    gate_path = [(3646.0, 2703.0), (3649.0, 2697.0), (3651.0, 2690.0), (3652.5, 2680.0),
                 (3653.0, 2670.0), (3653.0, 2660.0), (3652.0, 2651.0), (3649.5, 2644.0)]
    _path(gate_path, 1.6, None,
          [avoid, pitches] if pitches is not None else [avoid],
          PAVE_DZ, "paving_slab", m, tint="#d3cfc6", step=2.0)

    # ---------------- worn dirt shortcuts across courtyard grass
    worn = [
        # Tzar Simeon 5 block: from the Chumerna pavement to the entrances
        ([(3603.0, 2762.0), (3614.0, 2760.5), (3626.0, 2757.0), (3638.0, 2752.0), (3648.0, 2748.0)], 1.3),
        # east court: grass strip between the mapped path and the fences
        ([(3741.0, 2672.0), (3756.0, 2675.0), (3772.0, 2679.0), (3786.0, 2682.0)], 1.2),
        # Chernomen yard: from the street to the back doors
        ([(3762.0, 2606.0), (3766.0, 2618.0), (3769.0, 2630.0), (3772.0, 2644.0)], 1.2),
        # school yard: gate to the courts, over the grass
        ([(3646.0, 2703.0), (3652.0, 2700.0), (3660.0, 2698.5), (3668.0, 2697.0)], 1.1),
    ]
    for poly, w in worn:
        keep = grass.intersection(bx) if grass is not None else None
        _path(poly, w, keep, [avoid, existing_paved] + ([pitches] if pitches is not None else []),
              DIRT_DZ, "grass_dry", m, tint="#cfcabb", step=2.0)

    # ---------------- cafe terrace: REMOVED. The shared barrier module fences the
    # whole 43 m front yard of Iskar 59 with one solid plaster run (no mapped path
    # crosses it, so no gate); tables inside it are invisible from the street and
    # parasols stick over the top like debris. Reported in review.json instead.

    # ---------------- table-tennis tables on their mapped pitches
    for (x, y, rot) in ((3653.5, 2645.5, 20.0), (3691.0, 2657.0, 105.0)):
        if not _free(x, y, 0.2): continue
        _ping_pong(m, x, y, float(ground(x, y)) + 0.06, rot)

    # ---------------- clothes lines
    _clothes_line(m, (3756.5, 2627.5), (3763.5, 2632.5))       # Chernomen yard
    _clothes_line(m, (3609.5, 2759.5), (3617.0, 2763.5))       # Tzar Simeon court

    # ---------------- small fenced vegetable plot, Chernomen yard
    _garden(m, 3766.0, 2612.0, 5.0, 3.5)


# ============================================================================
#  small built pieces
# ============================================================================
def _table(m, x, y, z):
    m.revolve("metal", [(0.03, 0.0), (0.03, 0.70), (0.36, 0.70), (0.36, 0.74), (0.03, 0.74)],
              (x, y, z), 10, "#8f9294")


def _chair(m, x, y, z, rot):
    r = math.radians(rot); c, s = math.cos(r), math.sin(r)
    def P(u, v, h): return (x + u * c - v * s, y + u * s + v * c, z + h)
    m.box("plastic", P(0, 0, 0.44), (0.40, 0.40, 0.05), rot, "#7d8288")           # seat
    m.box("plastic", P(-0.18, 0, 0.68), (0.05, 0.40, 0.44), rot, "#7d8288")       # back
    m.box("metal_dark", P(0, 0, 0.21), (0.34, 0.34, 0.42), rot, "#5a5d60", bottom=False)


def _parasol(m, x, y, z, seed):
    r = rng(seed)
    m.tube("metal_dark", [(x, y, z), (x, y, z + 2.55)], 0.03, 6, "#6a6d70")
    m.revolve("fabric", [(0.0, 2.62), (1.30, 2.14), (1.30, 2.08)], (x, y, z), 10,
              r.choice(["#b8543f", "#8c9270", "#c2b49a"]))


def _ping_pong(m, x, y, z, rot):
    rr = rng(x, y, "pp"); col = rr.choice(["#3d5a78", "#3f6650"])
    r = math.radians(rot); c, s = math.cos(r), math.sin(r)
    def P(u, v, h): return (x + u * c - v * s, y + u * s + v * c, z + h)
    m.box("tiles", P(0, 0, 0.755), (1.52, 0.76, 0.03), rot, col)                  # top
    m.box("marking", P(0, 0, 0.772), (1.48, 0.72, 0.004), rot, "#e8e6e0")        # lines hint
    m.box("metal", P(0, 0, 0.85), (0.02, 0.80, 0.16), rot, "#2f3236")            # net
    for u in (-0.55, 0.55):
        m.box("metal_dark", P(u, 0, 0.37), (0.06, 0.60, 0.74), rot, "#55585b")   # Y legs
        m.box("metal_dark", P(u, 0, 0.06), (0.30, 0.10, 0.10), rot, "#55585b")


def _clothes_line(m, a, b):
    r = rng(a, "line")
    za, zb = float(ground(*a)), float(ground(*b))
    for (x, y, z) in (a + (za,), b + (zb,)):
        m.tube("metal_dark", [(x, y, z), (x, y, z + 2.3)], 0.025, 6, "#74777a")
    for h, sag in ((2.22, 0.10), (1.70, 0.07)):
        pts = []
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
            z = za + (zb - za) * t + h - sag * math.sin(math.pi * t)
            pts.append((x, y, z))
        m.tube("metal_dark", pts, 0.006, 4, "#8b8e91")
    for i, t in enumerate((0.22, 0.45, 0.68, 0.86)):
        if r.random() < 0.3: continue
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + 2.22 - 0.10 * math.sin(math.pi * t)
        w, h = r.uniform(0.5, 0.8), r.uniform(0.7, 1.1)
        ang = math.atan2(b[1] - a[1], b[0] - a[0]) + r.uniform(-0.3, 0.3)
        ca, sa = math.cos(ang), math.sin(ang)
        m.quad("fabric", (x - ca * w / 2 - sa * 0.03, y - sa * w / 2 + ca * 0.03, z),
               (x + ca * w / 2 - sa * 0.03, y + sa * w / 2 + ca * 0.03, z),
               (x + ca * w / 2 + sa * 0.05, y + sa * w / 2 - ca * 0.05, z - h),
               (x - ca * w / 2 + sa * 0.05, y - sa * w / 2 - ca * 0.05, z - h),
               r.choice(FABRIC))


def _garden(m, x, y, w, h):
    """Small plot fenced with low wire and posts, two soil beds, one old tyre."""
    if not _free(x + w / 2, y + h / 2, 0.5): return
    z = float(ground(x + w / 2, y + h / 2))
    ring = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        n = max(2, int(math.dist(p, q) / 2))
        for k in range(n + 1):
            t = k / n
            px, py = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            m.tube("wood", [(px, py, float(ground(px, py))), (px, py, float(ground(px, py)) + 0.95)], 0.03, 5, "#7a6a52")
        for hgt in (0.35, 0.65, 0.92):
            m.tube("metal_dark", [(p[0], p[1], float(ground(*p)) + hgt), (q[0], q[1], float(ground(*q)) + hgt)], 0.005, 4, "#8b8e91")
    for (bx, by, bw, bh) in ((x + 0.5, y + 0.5, w - 1.0, 1.1), (x + 0.5, y + h - 1.6, w - 1.0, 1.1)):
        m.drape("soil", box(bx, by, bx + bw, by + bh), 0.14, 2.0, "#c9c2b4")
    m.revolve("rubber", [(0.42, 0.0), (0.42, 0.22), (0.26, 0.22), (0.26, 0.0)],
              (x + w - 1.0, y + 0.9, z), 12, "#3a3a3c")


# ============================================================================
#  props
# ============================================================================
def place(cell):
    sf = surfaces(cell)
    blds = [b.poly() for b in D.buildings if b.poly().intersects(box(*cell_box(cell).bounds))]
    in_bld = lambda x, y: any(g.buffer(-0.3).contains(Point(x, y)) for g in blds)
    ok = lambda x, y: (not R.in_lane(x, y, 0.4)) and (not in_bld(x, y))

    benches = [
        # school yard, facing the courts
        (3656.5, 2698.0, 160, "furniture/bench"), (3663.0, 2697.0, 165, "furniture/bench"),
        # by the drinking fountain
        (3786.5, 2718.0, 300, "furniture/bench_iron"),
        # east court grove
        (3748.0, 2741.5, 200, "furniture/bench"), (3757.0, 2731.0, 250, "furniture/bench_iron"), (3741.0, 2729.0, 120, "furniture/bench"),
        # Tzar Simeon court
        (3624.0, 2760.5, 90, "furniture/bench"), (3644.0, 2769.0, 320, "furniture/bench"),
        # Chernomen yard
        (3759.0, 2635.0, 210, "furniture/bench"), (3772.0, 2648.0, 30, "furniture/bench"),
    ]
    for x, y, rot, name in benches:
        if ok(x, y): yield name, x, y, _z(x, y), rot, 1.0

    # the playground keeps its equipment from furniture.place() (it knows the
    # surface and keeps the slide chute off the grass); nothing added here

    # grey waste container groups at the two yard entrances
    for (x, y, ang) in ((3733.0, 2756.0, 15.0), (3779.0, 2656.0, 100.0)):
        if not ok(x, y): continue
        r = rng(x, y, "wd2")
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for i in range(2):
            xx, yy = x + ca * 1.6 * i, y + sa * 1.6 * i
            if ok(xx, yy): yield "furniture/container", xx, yy, _z(xx, yy), ang + r.uniform(-4, 4), 1.0
        for i in range(r.choice((1, 2))):
            xx = x + ca * r.uniform(-1, 2.5); yy = y + sa * r.uniform(-1, 2.5)
            if ok(xx, yy): yield "furniture/trashbag", xx, yy, _z(xx, yy), r.uniform(0, 360), r.uniform(0.85, 1.1)