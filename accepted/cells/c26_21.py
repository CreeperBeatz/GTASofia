"""c26_21 — the old villa quarter NW of Centre: low plastered houses and 1930s blocks between
11-ти август, Екзарх Йосиф, Цар Симеон and Чумерна, with a school, a kindergarten and a garage row.

The shared ground already lays carriageway, pavement, grass and the big yard areas. What this file
adds is the wear and the life of the quarter:
  * worn dirt paths where residents actually cut across the yards (school gate, courtyard rows,
    the way to the playground),
  * the playground the OSM node marks at 3534,2758: a pale sand bed with a low kerb and worn
    patches, plus the equipment itself (furniture module only fills playground area records, and
    there is none here - just the node),
  * two clotheslines in the courtyards, because every block between Екзарх Йосиф and Дунав has them,
  * benches, bins and a bike rack at the school gate, café tables by the converted-garage café on
    Екзарх Йосиф, a bench by the bakery on Цар Симеон, a few shrubs.
Nothing is placed in a traffic lane or inside a building; every point was checked against the
lane polygons and building outlines before it was written down.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
from ks import D, ground, rng

# ------------------------------------------------------------------ sizes (metres)
PATH_W = 0.9            # worn dirt path, wide enough for one person with a barrow
PATH_DZ = 0.09          # yard drape is 0.06; +3 cm so the path never flickers with it
SAND_DZ = 0.09          # same reasoning for the playground bed
SAND_WEAR_DZ = 0.115    # worn patches on the bed
KERB_H = 0.15           # low kerb around the sand bed
YARD_DZ = 0.06          # props standing on the yard surface
SOIL_TINTS = ("#cfc9ba", "#d6d0c1", "#c9c3b5")       # very light tints of the soil
SAND_TINTS = ("#e2e4e1", "#d8dcda")                  # pale, cool, never terracotta
CLOTHES = ("#c9c3b5", "#aeb9c0", "#c4b3a4", "#b9c0ae", "#d0cbc0")   # sun-faded sheets
LINE_H = 2.05           # clothesline pole height
# playground pocket (the free ground the OSM node sits in, west of Чумерна, south of Цар Симеон)
PLAY_AT = (3533.0, 2756.0)
# worn paths: (points, tint index)
PATHS = (
    ((3577.0, 2612.0), (3581.0, 2620.0)),                       # school gate into the yard
    ((3468.0, 2646.5), (3474.0, 2654.0), (3478.0, 2660.0)),     # Екзарх Йосиф row into the court
    ((3428.0, 2745.0), (3437.0, 2752.0), (3445.0, 2758.0)),     # 11-ти август corner cut
    ((3508.0, 2769.0), (3514.0, 2774.0), (3520.0, 2779.0)),     # north court cross-cut
    ((3533.0, 2760.0), (3532.0, 2757.5)),                       # pavement to the playground
)
CLOTHLINES = (                                                # (pole a, pole b)
    ((3470.0, 2666.8), (3474.5, 2669.5)),
    ((3439.0, 2761.0), (3443.5, 2763.5)),
)


def _free_ground():
    """Cell ground that is neither building nor traffic lane, exactly as the checker sees it."""
    near = box(3400 - 30, 2600 - 30, 3600 + 30, 2800 + 30)
    hs = unary_union([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
                     or [Point(1e7, 1e7)])
    from ks import roads
    lane = unary_union([roads.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                        for r in roads.drivable() if not r["tunnel"] and not r["bridge"]
                        and roads.line(r).intersects(near)] or [Point(1e7, 1e7)])
    return box(3400, 2600, 3600, 2800).difference(hs).difference(lane)


def _playground_bed():
    """The sand bed: the free pocket around PLAY_AT, kept a hand's width off walls and kerb."""
    free = _free_ground()
    g = free.intersection(box(PLAY_AT[0] - 9, PLAY_AT[1] - 9, PLAY_AT[0] + 9, PLAY_AT[1] + 9))
    if g.is_empty:
        return None
    parts = [q for q in (g.geoms if hasattr(g, "geoms") else [g])
             if q.geom_type == "Polygon" and q.covers(Point(PLAY_AT))]
    if not parts:
        return None
    bed = max(parts, key=lambda q: q.area)
    return bed.buffer(-.35, join_style=1)           # rounded, off the walls


def _clothesline(m, p, q, r):
    """Two steel poles, a slack wire between them and a few faded sheets hanging."""
    a, b = p, q
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    za, zb = ground(*a), ground(*b)
    m.tube("metal_dark", [(a[0], a[1], za - .05), (a[0], a[1], za + LINE_H)], .045, 5, "#7d8286")
    m.tube("metal_dark", [(b[0], b[1], zb - .05), (b[0], b[1], zb + LINE_H)], .045, 5, "#7d8286")
    top_a, top_b = za + LINE_H - .06, zb + LINE_H - .06
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (top_a + top_b) / 2 - .12)   # 12 cm of sag
    m.tube("metal_dark", [(a[0], a[1], top_a), mid, (b[0], b[1], top_b)], .012, 4, "#5a5f62", caps=False)
    n = r.randint(3, 5)                              # sheets, never a full line
    for k in range(n):
        t = (k + .5) / n + r.uniform(-.06, .06); w = r.uniform(.7, 1.3); h = r.uniform(.75, 1.1)
        cx, cy = a[0] + dx * t, a[1] + dy * t
        zt = top_a + (top_b - top_a) * t - .12 * math.sin(math.pi * t) - .02
        ux, uy = dx / L * w / 2, dy / L * w / 2      # half-width along the wire
        col = r.choice(CLOTHES)
        p1, p2 = (cx - ux, cy - uy, zt), (cx + ux, cy + uy, zt)
        p3, p4 = (cx + ux, cy + uy, zt - h), (cx - ux, cy - uy, zt - h)
        m.quad("fabric", p1, p2, p3, p4, col)        # both sides: a sheet shows from either yard
        m.quad("fabric", p4, p3, p2, p1, col)


def build(cell, m, lod):
    r = rng(cell, "cell")
    step = 4 if lod else 2
    # worn dirt paths through the yards
    for i, pts in enumerate(PATHS):
        g = LineString(pts).buffer(PATH_W / 2, cap_style=1, join_style=1)
        m.drape("soil", g, PATH_DZ, step, SOIL_TINTS[i % len(SOIL_TINTS)])
    # playground: sand bed, kerb, worn patches
    bed = _playground_bed()
    if bed is not None and not bed.is_empty:
        m.drape("sand", bed, SAND_DZ, step, r.choice(SAND_TINTS))
        if not lod:
            m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, KERB_H), (-.05, KERB_H)],
                    list(bed.exterior.coords), closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)
            c = bed.centroid
            x0, y0, x1, y1 = bed.bounds
            for k in range(3):
                p = bed.buffer(-r.uniform(1.5, 3.5)).centroid
                g = Point(p.x + r.uniform(-2, 2) * (x1 - x0) / 12, p.y + r.uniform(-2, 2) * (y1 - y0) / 12) \
                    .buffer(r.uniform(2.0, 4.0)).intersection(bed)
                if g.area > 6:
                    m.drape("sand", g, SAND_WEAR_DZ, 8, SAND_TINTS[(k + 1) % 2])
        if not lod:
            for p, q in CLOTHLINES:
                _clothesline(m, p, q, r)


def place(cell):
    """Props of the quarter. Every (x, y) is off the lanes and out of the buildings."""
    zc = lambda x, y, dz=YARD_DZ: ground(x, y) + dz     # yard / sand level under the feet
    # playground (the node at 3534.25,2757.62 has no area record, so the set is mine)
    yield "furniture/swing", 3530.5, 2753.5, zc(3530.5, 2753.5, SAND_DZ), 25, 0.82
    yield "furniture/slide", 3534.5, 2755.5, zc(3534.5, 2755.5, SAND_DZ), 205, 0.82
    yield "furniture/seesaw", 3531.5, 2757.0, zc(3531.5, 2757.0, SAND_DZ), 65, 0.85
    yield "furniture/bench", 3528.5, 2756.0, zc(3528.5, 2756.0, SAND_DZ), 115, 1.0
    for x, y in ((3532.0, 2760.0), (3534.5, 2759.0)):   # keep the cars off the bed
        yield "furniture/bollard", x, y, zc(x, y, SAND_DZ), 0, 1.0
    # school gate: somewhere to sit, a bin, the bikes
    yield "furniture/bench_iron", 3576.0, 2626.0, zc(3576.0, 2626.0), 295, 1.0
    yield "furniture/bench_iron", 3582.0, 2622.0, zc(3582.0, 2622.0), 235, 1.0
    yield "furniture/bin_steel", 3579.0, 2619.0, zc(3579.0, 2619.0), 40, 1.0
    yield "furniture/bike_rack", 3572.0, 2618.0, zc(3572.0, 2618.0), 116, 1.0
    # garage café on Екзарх Йосиф: two tables on the pavement-side court
    yield "furniture/picnic_table", 3537.2, 2637.8, zc(3537.2, 2637.8), -23, 1.0
    yield "furniture/picnic_table", 3538.6, 2638.5, zc(3538.6, 2638.5), -23, 1.0
    yield "furniture/bin_steel", 3536.0, 2637.2, zc(3536.0, 2637.2), 0, 1.0
    # bakery on Цар Симеон: a bench for the queue that never fits indoors
    yield "furniture/bench", 3464.9, 2732.6, zc(3464.9, 2732.6), -63, 0.95
    # shrubs where the quarter needs a little green between the walls
    for x, y, s in ((3577.0, 2624.0, .55), (3584.0, 2618.0, .5), (3536.0, 2752.0, .6),
                    (3529.0, 2752.0, .5), (3466.0, 2733.0, .55), (3537.0, 2639.0, .5)):
        yield "trees/shrub", x, y, ground(x, y) + .04, rng(x, y, "shrub").uniform(0, 360), s