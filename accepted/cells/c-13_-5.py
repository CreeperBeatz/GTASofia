"""Cell c-13_-5 (Княжево североизток, villa neighbourhood on the hillside): worn
concrete and gravel ribbons from the pavements to the front doors of the houses on
Ела / Елша / Калинка / Арнаудов / 713-та / Горска теменуга, concrete aprons and
gravel drives at the four garage blocks, low plaster garden walls on the deep
plots, and clothes lines strung in the backyards.  Nothing tall goes near a
carriageway or into a building footprint."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box

RIBBON_Z = 0.115     # worn path: above the 0.06 grass and the 0.08 apron strip, below the 0.13 pavement
APRON_Z = 0.13       # concrete apron, same height as a pavement
WALL_H = 1.0         # garden wall height above ground
WALL_T = 0.16        # garden wall thickness

# front paths: building id, door point (middle of the street-facing edge),
# foot of the perpendicular on the road centre line, width, material.
PATHS = [
    # Ела, south side of the street
    ("w176850551", (-4317.3, -2475.2), (-4316.3, -2493.9), 1.8, "gravel"),
    ("w176850636", (-4359.3, -2481.5), (-4356.5, -2500.0), 1.8, "gravel"),
    ("w489162312", (-4355.5, -2511.7), (-4357.3, -2500.1), 1.6, "gravel"),
    # Ела, north side
    ("w176850499", (-4382.2, -2510.5), (-4383.2, -2504.1), 1.4, "paving_slab"),
    ("w176850504", (-4204.4, -2485.5), (-4205.3, -2478.7), 1.5, "paving_slab"),
    ("w176850583", (-4218.1, -2467.5), (-4216.5, -2480.1), 1.6, "gravel"),
    ("w176850610", (-4244.4, -2471.8), (-4242.9, -2483.5), 1.7, "gravel"),
    ("w176850633", (-4393.3, -2494.4), (-4391.6, -2505.4), 1.5, "gravel"),
    ("w398433659", (-4227.8, -2487.1), (-4228.5, -2481.6), 1.4, "paving_slab"),
    ("w398433701", (-4227.4, -2477.6), (-4226.9, -2481.4), 1.3, "paving_slab"),
    # Елша
    ("w1109118835", (-4382.4, -2424.6), (-4380.1, -2435.2), 1.7, "gravel"),
    ("w1109118836", (-4398.2, -2431.5), (-4396.6, -2438.9), 1.5, "paving_slab"),
    ("w1287821895", (-4216.1, -2406.3), (-4218.0, -2398.5), 1.4, "paving_slab"),
    ("w176850494", (-4298.3, -2404.8), (-4295.7, -2416.8), 1.6, "gravel"),
    ("w176850528", (-4348.4, -2417.0), (-4346.0, -2427.8), 1.7, "gravel"),
    ("w176850557", (-4366.6, -2416.2), (-4363.3, -2431.6), 1.8, "gravel"),
    ("w176850591", (-4248.2, -2418.6), (-4251.0, -2406.4), 1.6, "gravel"),
    ("w176850595", (-4316.9, -2409.6), (-4314.5, -2420.9), 1.6, "gravel"),
    ("w176850604", (-4359.8, -2447.3), (-4363.3, -2431.6), 1.8, "gravel"),
    ("w176850616", (-4318.2, -2430.4), (-4320.0, -2422.1), 1.7, "gravel"),
    ("w176850621", (-4389.2, -2453.6), (-4392.6, -2438.0), 1.8, "gravel"),
    ("w176850623", (-4339.5, -2438.4), (-4342.0, -2426.9), 1.6, "gravel"),
    ("w489158306", (-4330.8, -2416.5), (-4329.2, -2424.1), 1.5, "paving_slab"),
    # Калинка
    ("w176850526", (-4279.9, -2466.5), (-4287.4, -2465.8), 1.5, "paving_slab"),
    ("w176850537", (-4270.1, -2443.1), (-4285.1, -2441.7), 1.8, "gravel"),
    ("w176850602", (-4304.4, -2576.8), (-4296.6, -2577.6), 1.4, "paving_slab"),
    ("w176850608", (-4288.0, -2555.4), (-4294.4, -2554.8), 1.5, "paving_slab"),
    ("w176850640", (-4296.8, -2450.3), (-4286.0, -2451.3), 1.6, "gravel"),
    ("w489162317", (-4305.9, -2504.1), (-4290.5, -2504.9), 1.7, "gravel"),
    # Акад. Михаил Арнаудов
    ("w1287821903", (-4345.5, -2543.7), (-4333.1, -2559.0), 1.8, "gravel"),
    ("w176850603", (-4315.6, -2554.1), (-4320.2, -2548.5), 1.4, "paving_slab"),
    ("w176850607", (-4341.7, -2574.3), (-4345.8, -2569.2), 1.5, "paving_slab"),
    ("w176850634", (-4364.7, -2589.4), (-4367.1, -2586.4), 1.3, "paving_slab"),
    ("w176928558", (-4387.6, -2587.7), (-4380.1, -2597.0), 1.6, "gravel"),
    ("w489162286", (-4324.7, -2534.3), (-4315.8, -2544.9), 1.7, "gravel"),
    ("w489162314", (-4348.9, -2566.3), (-4346.2, -2569.6), 1.4, "paving_slab"),
    ("w489663512", (-4322.4, -2561.5), (-4327.9, -2554.7), 1.6, "gravel"),
    # 713-та (gravel lane)
    ("w176850501", (-4276.5, -2530.6), (-4276.0, -2526.4), 1.4, "paving_slab"),
    ("w398433558", (-4254.6, -2534.7), (-4253.9, -2529.2), 1.5, "paving_slab"),
    ("w398433567", (-4226.2, -2524.5), (-4227.3, -2532.6), 1.6, "gravel"),
    # Горска теменуга
    ("w176850631", (-4233.9, -2595.0), (-4232.0, -2601.8), 1.4, "paving_slab"),
    ("w398433560", (-4213.8, -2589.2), (-4211.8, -2596.2), 1.5, "paving_slab"),
    ("w398433575", (-4207.6, -2577.7), (-4203.1, -2593.8), 1.8, "gravel"),
    # Багра (corner house, path mostly in the next cell)
    ("w176850549", (-4400.1, -2400.6), (-4407.2, -2392.7), 1.5, "gravel"),
]

# gravel drives from the garage aprons out to the street
DRIVES = [
    ("w489162279d", (-4294.5, -2432.0), (-4284.3, -2433.2), 3.2),
    ("m1579517588d", (-4206.0, -2403.5), (-4208.7, -2396.3), 3.2),
]

# concrete aprons in front of the garage doors (quadrilaterals, 3-4.5 m deep)
APRONS = [
    ((-4297.1, -2438.2), (-4297.6, -2425.7), (-4293.6, -2425.5), (-4293.1, -2438.0)),   # w489162279, east
    ((-4202.1, -2406.7), (-4210.0, -2408.1), (-4210.8, -2403.7), (-4202.9, -2402.3)),   # m1579517588, north
    ((-4303.3, -2487.9), (-4296.0, -2487.2), (-4296.3, -2490.7), (-4303.6, -2491.4)),   # w489162278, south
    ((-4355.7, -2572.4), (-4351.7, -2569.2), (-4349.8, -2571.6), (-4353.8, -2574.7)),   # w489162306, south-east
]

# low plaster garden walls flanking the front path, only on the deep plots
WALLPLOTS = [
    ("w176850551", (-4317.3, -2475.2), (-4316.3, -2493.9)),
    ("w176850636", (-4359.3, -2481.5), (-4356.5, -2500.0)),
    ("w1287821903", (-4345.5, -2543.7), (-4333.1, -2559.0)),
    ("w176850557", (-4366.6, -2416.2), (-4363.3, -2431.6)),
    ("w176850621", (-4389.2, -2453.6), (-4392.6, -2438.0)),
    ("w176850604", (-4359.8, -2447.3), (-4363.3, -2431.6)),
    ("w489162317", (-4305.9, -2504.1), (-4290.5, -2504.9)),
    ("w176850537", (-4270.1, -2443.1), (-4285.1, -2441.7)),
    ("w489162286", (-4324.7, -2534.3), (-4315.8, -2544.9)),
    ("w398433575", (-4207.6, -2577.7), (-4203.1, -2593.8)),
]

CLOTHESLINES = [
    ((-4356.5, -2460.5), (-4352.0, -2459.0)),   # behind Елша 13
    ((-4357.5, -2519.5), (-4352.5, -2518.5)),   # behind the house south of Ела 12
    ((-4320.5, -2439.5), (-4315.5, -2438.5)),   # behind Елша 11
    ((-4395.0, -2479.5), (-4390.5, -2478.5)),   # behind Ела 14
]

PAVE_TINTS = ("#c2beb2", "#c5c1b5", "#bfbbae", "#c3bfb3")
PAVE_DARK = ("#aeaaa0", "#a4a096", "#99958b")
PAVE_LIGHT = ("#d2cec2", "#dad6ca")
DIRT = "#b4b0a2"          # cool grey gravel: reads against the warm sun-bleached grass
DIRT_DARK = ("#9c988b", "#a4a093", "#928e81")
DIRT_LIGHT = ("#c4c0b1", "#ccc8b9")
LANDING = "#b1ada2"       # small concrete slab in front of the door
WALL_COLS = ("#d6d0c2", "#cfc9ba", "#d9d3c6", "#c9c3b3", "#c4bdae")
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")


# ---------------------------------------------------------------- pieces
def _ribbon(m, cell, bid, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top.
    The geometry is clipped against pavements, carriageways and buildings."""
    keep = _keepout()
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1).difference(keep)
    g = g.intersection(cell_box(cell).buffer(1.5))
    if g.is_empty or g.area < 0.5:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 12))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


_KEEP = None
def _keepout():
    """Pavements, carriageways and building footprints: paths and aprons never cover these."""
    global _KEEP
    if _KEEP is None:
        sf = surfaces("c-13_-5")
        near = cell_box("c-13_-5").buffer(30)
        _KEEP = shapely.union_all(
            [sf.get("pavement"), sf.get("carriageway")] +
            [b.poly().buffer(.1) for b in D.buildings if b.poly().intersects(near)])
    return _KEEP


def _wall(m, bid, door, foot, r):
    """One low plaster boundary-wall segment at the street end of the plot,
    parallel to the kerb with a gate gap where the path enters.  Skipped if it
    would touch pavement, carriageway or a building."""
    kb = _keepout().buffer(0.15)
    dx, dy = foot[0] - door[0], foot[1] - door[1]
    L = math.hypot(dx, dy)
    if L < 6:
        return
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    if r.random() < 0.25:                                   # some plots get no wall at all
        return
    t_out = None                                             # first leave the building buffer
    for i in range(1, 60):
        t = i / 60
        if not kb.covers(Point(door[0] + dx * t, door[1] + dy * t)):
            t_out = t
            break
    if t_out is None:
        return
    t_end = t_out                                            # ...then where the plot meets the pavement
    for i in range(int(t_out * 60) + 1, 60):
        t = i / 60
        if kb.covers(Point(door[0] + dx * t, door[1] + dy * t)):
            break
        t_end = t
    if t_end < 0.3:
        return
    px, py = door[0] + dx * t_end, door[1] + dy * t_end
    side = r.choice((-1, 1))
    seg = r.uniform(1.4, 2.4)
    cx = px + nx * side * (1.25 + seg / 2)
    cy = py + ny * side * (1.25 + seg / 2)
    ang = math.degrees(math.atan2(ny, nx))
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    corners = [(cx + sx * seg / 2 * ca - sy * WALL_T / 2 * sa,
                cy + sx * seg / 2 * sa + sy * WALL_T / 2 * ca)
               for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    if any(kb.covers(Point(x, y)) for x, y in corners):
        return
    zb = min(ground(x, y) for x, y in corners + [(cx, cy)]) - 0.12
    h = WALL_H + r.uniform(-0.08, 0.15)
    m.box("plaster", (cx, cy, zb + h / 2), (seg, WALL_T, h), rot=ang, color=r.choice(WALL_COLS))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L          # line normal, for the cloth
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
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):                  # two faces 3 cm apart, no flicker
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
    step = 4 if lod == 0 else 16
    fine = lod == 0
    keep = _keepout()
    for i, (bid, door, foot, w, mat) in enumerate(PATHS):
        r = rng(bid, "path")
        if r.random() < 0.12:                          # a few plots stay mown to the kerb
            continue
        dx, dy = foot[0] - door[0], foot[1] - door[1]
        L = math.hypot(dx, dy)
        ux, uy = dx / L, dy / L
        bend = r.uniform(-1.2, 1.2)
        mid = (door[0] + dx / 2 - uy * bend, door[1] + dy / 2 + ux * bend)
        tint = r.choice(PAVE_TINTS) if mat == "paving_slab" else DIRT
        cols = (PAVE_DARK + PAVE_LIGHT) if mat == "paving_slab" else (DIRT_DARK + DIRT_LIGHT)
        _ribbon(m, cell, bid, [door, mid, foot], w, mat, tint, RIBBON_Z, step, r, fine, cols)
        if fine:                                       # concrete landing slab by the door
            vx, vy = -uy, ux
            cx, cy = door[0] + ux * 1.15, door[1] + uy * 1.15
            q = [(cx + sx * 0.55 * ux + sy * 0.75 * vx,
                  cy + sx * 0.55 * uy + sy * 0.75 * vy)
                 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            poly = Polygon(q).difference(keep)
            if not poly.is_empty and poly.area >= 0.8:
                m.drape("concrete", poly, RIBBON_Z + 0.02, 2,
                        r.choice(("#aca89d", "#b1ada2", "#b6b2a7")))
    for bid, p0, p1, w in DRIVES:
        r = rng(bid, "drive")
        _ribbon(m, cell, bid, [p0, p1], w, "gravel", DIRT, RIBBON_Z - 0.01, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if not fine:
        return
    clip = cell_box(cell).buffer(1.5)
    for i, quad in enumerate(APRONS):
        r = rng(("apron", i), "apron")
        g = Polygon(quad).difference(keep).intersection(clip)
        if g.is_empty or g.area < 1.0:
            continue
        m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
        for _ in range(2):                             # oil stains and patched pours
            cx, cy = r.uniform(quad[0][0], quad[2][0]), r.uniform(quad[0][1], quad[2][1])
            s = r.uniform(0.3, 0.8)
            poly = shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7).intersection(g)
            if poly.is_empty or poly.area < 0.3:
                continue
            m.drape("concrete", poly, APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
    for bid, door, foot in WALLPLOTS:
        _wall(m, bid, door, foot, rng(bid, "wall"))
    for p0, p1 in CLOTHESLINES:
        _clothesline(m, p0, p1, rng(p0, "line"))


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", -4323.2, -2514.6, 213),   # under the big tree (-4324.8,-2515.8)
        ("furniture/bench", -4367.3, -2465.7, 296),        # under tree (-4368.9,-2466.9)
        ("furniture/bench_iron", -4273.7, -2510.4, 118),   # under tree (-4275.3,-2511.6)
        ("furniture/bench", -4294.1, -2480.8, 42),         # under tree (-4295.7,-2482.0)
        ("furniture/bin_steel", -4294.6, -2428.6, 0),      # garage block w489162279
        ("furniture/bin_steel", -4203.2, -2404.6, 90),     # garage block m1579517588
        ("furniture/bin_steel", -4295.2, -2484.2, 180),    # garage w489162278, by the wall
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()