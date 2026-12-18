"""Cell c-4_37 (bul. Slivnica 168: the bread factory "Hlebni izdelani Lyulin AD" and
the huge works next to it, plus the garages and the last village houses at the south
end by Obelsko shose): gravel collars and truck ruts around the works, concrete
forecourts by the office block and the garage row, worn dirt lanes and clothes lines
in the village, a bench under each of the two big trees by the factory gate."""
import math
import shapely
from shapely.geometry import LineString, Polygon as SPoly
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CONC_Z = 0.13        # concrete forecourt, same as a pavement
GRAVEL_Z = 0.10      # worn gravel: above the 0.06 yard, below the pavement
RUT_Z = 0.12         # 2 cm over the gravel it presses into
DIRT_Z = 0.10

CONC = "#a9a59d"
OIL = ("#6f6b63", "#7c7870", "#87837b")
GRAVEL = "#b3a892"
RUT = ("#a89e88", "#9d937d", "#b3a98f")
DIRT = ("#b0a48e", "#a2957d", "#cfc4ac")

# concrete forecourts: (edge p, edge q, outward normal, depth) - from the map data
PADS = [
    ((-2484.0, 5913.4), (-2506.3, 5884.8), (-0.79, 0.61), 3.5),    # w26666202, office block west side
    ((-2506.3, 5884.8), (-2492.8, 5874.1), (-0.62, -0.78), 3.0),   # w26666202, south side
    ((-2417.8, 5839.9), (-2411.6, 5846.9), (0.75, -0.67), 3.0),    # m1758025848, small shop
    ((-2474.3, 5826.1), (-2466.7, 5820.5), (-0.59, -0.81), 3.5),   # w26649880, garage row apron
]
# gravel collars around the works (the bread factory and the Nestle-era plant)
SKIRTS = ["w198456701", "w198457598", "w198457625", "w198457614", "w198457630", "w198457482",
          "w198457579", "w26666319", "w26666549", "w26666400", "w26666338", "w26666360",
          "w26665985", "w26650430", "w26666105", "w166920064", "w26666202"]
# worn gravel tracks between the works (polyline, width)
TRACKS = [
    ([(-2545.0, 5858.0), (-2535.0, 5875.0), (-2525.0, 5895.0), (-2515.0, 5915.0), (-2512.0, 5935.0)], 2.5),
    ([(-2488.0, 5868.0), (-2470.0, 5856.0), (-2455.0, 5846.0), (-2445.0, 5840.0)], 2.5),
]
# the village lane at the south end, past the garages (polyline, width)
VILLAGE = [
    ([(-2487.0, 5806.0), (-2478.0, 5809.0), (-2468.0, 5813.0), (-2458.0, 5816.0),
      (-2452.0, 5820.0), (-2455.0, 5826.0)], 2.2),
]
# truck ruts pressed into the gravel collars (polyline, width)
RUTS = [
    ([(-2536.0, 5915.0), (-2531.0, 5910.0)], 1.2),   # w198457630
    ([(-2515.0, 5934.0), (-2510.0, 5930.0)], 1.2),   # w198457482
    ([(-2570.0, 5855.0), (-2565.0, 5851.0)], 1.2),   # w198457598
    ([(-2452.0, 5845.0), (-2446.0, 5840.0)], 1.3),   # bread factory, south-east corner
    ([(-2500.0, 5880.0), (-2495.0, 5876.0)], 1.2),   # w26666338 / w26666202 yard
]
CLOTHESLINES = [
    ((-2476.0, 5806.5), (-2472.0, 5804.5)),
    ((-2456.5, 5822.0), (-2452.5, 5824.0)),
    ((-2474.0, 5823.0), (-2470.5, 5821.0)),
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
    u = SPoly(b.ring, b.holes or [])
    for p in (b.get("parts") or []):
        u = shapely.union_all([u, SPoly(p["ring"], p.get("holes") or [])])
    g = u.buffer(depth, join_style=1).difference(u).difference(block).intersection(box)
    if g.is_empty or g.area < 2:
        return
    m.drape(mat, g, dz, step, tint)
    if nstain:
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
    r = rng(cell, "works")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    block = _blockers(cell)
    box = cell_box(cell)

    for (p, q, n, depth) in PADS:
        g = _quad(p, q, n, 0.3, depth).difference(block).intersection(box)
        if not g.is_empty and g.area > 2:
            m.drape("concrete", g, CONC_Z, step, CONC)
            if fine:
                _stains(m, r, g, CONC_Z + 0.02, 2, OIL)

    for bid in SKIRTS:
        b = D.by_id.get(bid)
        if b is not None and b.cell == cell:
            _skirt(m, b, 3.5, block, box, "gravel", GRAVEL_Z, step, GRAVEL, r, 2 if fine else 0, DIRT)

    for pts, w in TRACKS:
        _ribbon(m, pts, w, "gravel", "#b0a690", GRAVEL_Z, step, r, fine, DIRT, block)

    for pts, w in VILLAGE:
        _ribbon(m, pts, w, "gravel", "#b0a690", DIRT_Z, step, r, fine, DIRT, block)

    if fine:
        for pts, w in RUTS:
            _ribbon(m, pts, w, "gravel", r.choice(RUT), RUT_Z, 2, r, False, RUT)
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", -2422.6, 5840.2, 150),   # under the big tree (-2423.9,5841.2)
        ("furniture/bench_iron", -2455.0, 5836.8, 320),   # under the big tree (-2456.1,5838.0)
        ("furniture/bin_steel", -2458.5, 5849.5, 0),      # bread factory, by the track
        ("furniture/container", -2530.0, 5861.0, 75),     # yard between the works
        ("furniture/bollard", -2476.0, 5822.8, 0),        # garage apron, outer corner
        ("furniture/bollard", -2470.2, 5818.4, 0),        # garage apron, outer corner
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()