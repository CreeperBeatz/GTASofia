"""Cell c26_22 (Centre / Oborishte NW, around СSKM 6-26, Дунав, Чумерна, Ангиста):
worn paved ribbons through the old-house courtyard between СSKM and Ангиста, a dirt
lane to the garage row, paths past the ministry and into the Чумерна 34 garden,
Clothes lines in the courts, a sheet-metal fence around the bare east plot, and the
Lukoil forecourt: the pale canopy deck on its posts, oil-stained concrete apron,
a van parked beside the drive. Nothing tall goes near a carriageway or into a
building footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # paved path surface above terrain, same as ground/paths
DIRT_Z = 0.10        # dirt lane: above the 0.06 yard, below the pavement
APRON_Z = 0.05       # concrete apron on the parking asphalt, slightly raised

# worn paths: polyline, width, material, base tint, dz
PATHS = [
    # central court: west gate between СSKM 18/20 and the block edge, then along
    # the strip's east side up to the tower apron (the south row seals the court)
    ([(3451.0, 2854.0), (3456.0, 2862.0), (3462.0, 2870.0), (3467.0, 2876.0),
      (3474.0, 2878.5), (3481.0, 2878.5), (3487.0, 2877.5)],
     1.4, "paving_slab", "#c6c2b8", PAVE_Z),
    # the strip's east corridor, north to the tower apron
    ([(3487.0, 2877.5), (3487.5, 2885.0), (3487.5, 2898.0), (3487.5, 2911.0),
      (3488.0, 2922.0), (3489.0, 2930.0)],
     1.5, "paving_slab", "#c6c2b8", PAVE_Z),
    # north apron in front of the Ангиста towers, between the houses and the tower line
    ([(3452.0, 2930.0), (3464.0, 2931.0), (3476.0, 2931.0), (3489.0, 2930.0),
      (3500.0, 2931.5), (3508.0, 2930.0), (3517.0, 2928.5)],
     1.8, "paving_slab", "#c8c4ba", PAVE_Z),
    # east gap between Чумерна 33's neighbours, out to the garden lane
    ([(3487.5, 2898.0), (3495.0, 2900.0), (3503.0, 2901.0), (3510.0, 2902.0), (3517.0, 2903.0)],
     1.2, "paving_slab", "#c9c5bb", PAVE_Z),
    # ministry: north side toward the СSKM pavement
    ([(3470.0, 2837.0), (3486.0, 2840.0), (3502.0, 2843.0)],
     1.5, "paving_slab", "#c7c3b9", PAVE_Z),
]
# dirt lanes: same tuple shape, "gravel"
DIRT = [
    # yard lane in the strip behind the СSKM 11/24/7 row, west in to the garage doors
    ([(3401.0, 2861.0), (3406.0, 2862.5), (3412.0, 2864.0), (3416.0, 2865.0)],
     1.5, "gravel", "#c3b9a3", DIRT_Z),
    # Чумерна garden pocket left as the paved sidewalk it is; no dirt lane there
    # approach to the fenced plot gate, north through the garden
    ([(3557.5, 2878.0), (3559.0, 2890.0), (3560.0, 2900.0)],
     1.4, "gravel", "#c3b9a3", DIRT_Z),
]

# concrete aprons: (x0, y0, x1, y1)  [Lukoil canopy, garage row]
APRONS = [
    ((3497.5, 2983.0), (3513.5, 2994.0)),   # under the fuel canopy
    ((3408.0, 2860.5), (3423.0, 2866.5)),   # in front of the garage doors
]

CLOTHESLINES = [
    ((3459.0, 2890.0), (3464.0, 2893.0)),   # west court, by the trees
    ((3490.0, 2926.0), (3496.0, 2928.0)),   # north apron
    ((3537.5, 2913.5), (3543.0, 2915.0)),   # between Чумерна 32 and 34
]

# sheet-metal construction fence around the bare plot; gate gap on the west side
FENCE = [
    (3560.0, 2885.0), (3584.0, 2885.0), (3584.0, 2922.0), (3560.0, 2922.0), (3560.0, 2885.0),
]
FENCE_GATE = (2899.0, 2904.5)               # y range of the opening in the west run

# worn dirt / gravel where the grass has died: open ground only, low drapes
# (x0, y0, x1, y1) boxes; the court, the garage yard, the aprons and the lot
YARD = [
    ((3452.0, 2858.0), (3467.0, 2878.0)),   # court, west gap wedge
    ((3450.5, 2856.0), (3462.0, 2866.0)),   # court, south of the gate
    ((3452.0, 2872.0), (3467.0, 2884.0)),   # court, north of the gate
    ((3485.8, 2882.0), (3489.5, 2896.0)),   # strip east corridor, worn by feet
    ((3452.0, 2924.0), (3468.0, 2934.0)),   # apron west, by the house row
    ((3494.0, 2924.0), (3508.0, 2930.0)),   # apron east, under the trees
    ((3402.0, 2857.0), (3409.0, 2868.0)),   # garage yard, west end
    ((3416.0, 2861.0), (3424.0, 2867.0)),   # garage yard, by the doors
    ((3538.0, 2969.5), (3550.0, 2976.0)),   # emergency centre front
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")
SHEET = ("#8f9aa0", "#98a2a7", "#87929a", "#a2aa9e", "#9a938a")     # dusty galvanised / faded panels
OIL = ("#5f5b52", "#6a665c", "#575349")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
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
        col = r.choice(patch_cols)
        m.drape(mat, poly, dz + 0.02, 2, col)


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


def _sheet_fence(m, run, gate, r):
    """Corrugated-look sheet panels on a low concrete base, posts every 2.5 m.
    run: closed polyline of the plot; gate: (y0, y1) opening in the west (x-min) run."""
    H, BASE = 2.0, 0.25                             # panel height, base height
    gx0 = min(p[0] for p in run)
    for i in range(len(run) - 1):
        (x0, y0), (x1, y1) = run[i], run[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 0.1:
            continue
        n = max(1, round(L / 2.5))
        gz0, gz1 = ground(x0, y0), ground(x1, y1)
        # base strip
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            ax, ay = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0
            bx, by = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1
            za, zb = gz0 + (gz1 - gz0) * t0, gz0 + (gz1 - gz0) * t1
            if abs(x0 - gx0) < 0.01 and abs(x1 - gx0) < 0.01 and gate[0] < min(ay, by) and max(ay, by) < gate[1]:
                continue                            # gate opening: no base, no panel
            m.quad("concrete", (ax, ay, za - 0.05), (bx, by, zb - 0.05),
                   (bx, by, zb + BASE), (ax, ay, za + BASE), "#a9a59c")
            m.quad("concrete", (bx, by, zb - 0.05), (ax, ay, za - 0.05),
                   (ax, ay, za + BASE), (bx, by, zb + BASE), "#a9a59c")
            col = r.choice(SHEET)
            za2, zb2 = za + BASE, zb + BASE
            m.quad("metal", (ax, ay, za2), (bx, by, zb2),
                   (bx, by, zb2 + H - BASE), (ax, ay, za2 + H - BASE), col)
            m.quad("metal", (bx, by, zb2), (ax, ay, za2),
                   (ax, ay, za2 + H - BASE), (bx, by, zb2 + H - BASE), col)
            m.tube("metal_dark", [(ax, ay, za2 - 0.05), (ax, ay, za2 + H - BASE + 0.03)], 0.045, 5, "#6e6a62")
        # last post
        m.tube("metal_dark", [(x1, y1, gz1 + BASE - 0.05), (x1, y1, gz1 + BASE + H - BASE + 0.03)], 0.045, 5, "#6e6a62")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint, dz in PATHS:
        _ribbon(m, pts, w, mat, tint, dz, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    for pts, w, mat, tint, dz in DIRT:
        _ribbon(m, pts, w, mat, tint, dz, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for (x0, y0), (x1, y1) in YARD:
            # worn lawn / dirt pours: flat irregular quads, never over the ribbons
            for _ in range(4):
                cx = r.uniform(x0 + 1.0, x1 - 1.0)
                cy = r.uniform(y0 + 1.0, y1 - 1.0)
                sx, sy = r.uniform(1.2, 2.6), r.uniform(1.0, 2.0)
                a = r.uniform(0, math.pi)
                ca, sa = math.cos(a), math.sin(a)
                q = [(cx + sx * (dx * ca - dy * sa), cy + sy * (dx * sa + dy * ca))
                     for dx, dy in ((-1, -0.7), (1, -0.9), (0.9, 0.8), (-0.8, 1))]
                mat, cols = ("grass_dry", DIRT_LIGHT) if r.random() < 0.5 else ("gravel", DIRT_DARK + DIRT_LIGHT)
                m.drape(mat, shapely.Polygon(q), 0.06 if mat == "grass_dry" else 0.07, 2, r.choice(cols))
        for (x0, y0), (x1, y1) in APRONS:
            g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
            m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
        for _ in range(7):                          # oil stains around the pumps and the drive
            cx = r.uniform(3498.5, 3512.5)
            cy = r.uniform(2984.0, 2992.5)
            s = r.uniform(0.25, 0.7)
            m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                    APRON_Z + 0.02, 2, r.choice(OIL))
        for _ in range(3):                          # stains on the garage apron
            cx = r.uniform(3410.0, 3421.0)
            cy = r.uniform(2861.5, 2865.5)
            s = r.uniform(0.25, 0.6)
            m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                    APRON_Z + 0.02, 2, r.choice(OIL))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)
        _sheet_fence(m, FENCE, FENCE_GATE, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, on_path in (
        ("furniture/bench_iron", 3462.0, 2871.5, 160, False),   # west court, under the tree
        ("furniture/bench_iron", 3490.5, 2930.5, 20, True),     # north apron, by the tree
        ("furniture/bench", 3541.0, 2972.0, 90, False),         # emergency centre front
        ("furniture/bench", 3546.0, 2972.0, 90, False),
        ("furniture/bin_steel", 3465.0, 2873.0, 0, True),      # west court, by the bench
        ("furniture/bin_steel", 3419.0, 2865.0, 0, True),       # garage apron
        ("furniture/bin_steel", 3531.0, 2984.0, 0, False),      # EMS drive corner
        ("furniture/bin_steel", 3451.5, 2990.3, 0, True),       # Сточна гара bus stop
        ("furniture/bench", 3449.3, 2989.6, 90, True),          # bus stop bench
        ("furniture/container", 3577.5, 2918.0, 0, False),      # construction site office
        ("furniture/block", 3561.8, 2898.3, 15, False),         # gate flanks
        ("furniture/block", 3562.2, 2905.0, -10, False),
        ("furniture/trashbag", 3567.0, 2909.0, 0, False),       # rubble inside the plot
        ("furniture/trashbag", 3573.0, 2915.5, 0, False),
        ("vehicles/ducato", 3517.5, 2988.0, 0, False),         # van parked beside the canopy
    ):
        z = ground(x, y) + (PAVE_Z if on_path else 0.0)
        yield n, x, y, z, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()


# positions checked by the dev validator (not used by the build)
CHECK = [
    ("ribbon", "P_west_gate", [(3451.0, 2854.0), (3456.0, 2862.0), (3462.0, 2870.0), (3467.0, 2876.0),
                               (3474.0, 2878.5), (3481.0, 2878.5), (3487.0, 2877.5)], 1.4),
    ("ribbon", "P_corridor", [(3487.0, 2877.5), (3487.5, 2885.0), (3487.5, 2898.0), (3487.5, 2911.0),
                              (3488.0, 2922.0), (3489.0, 2930.0)], 1.5),
    ("ribbon", "P_north", [(3452.0, 2930.0), (3464.0, 2931.0), (3476.0, 2931.0), (3489.0, 2930.0),
                           (3500.0, 2931.5), (3508.0, 2930.0), (3517.0, 2928.5)], 1.8),
    ("ribbon", "P_east", [(3487.5, 2898.0), (3495.0, 2900.0), (3503.0, 2901.0), (3510.0, 2902.0),
                          (3517.0, 2903.0)], 1.2),
    ("ribbon", "P_min_n", [(3470.0, 2837.0), (3486.0, 2840.0), (3502.0, 2843.0)], 1.5),
    ("ribbon", "D_garage", [(3401.0, 2861.0), (3406.0, 2862.5), (3412.0, 2864.0), (3416.0, 2865.0)], 1.5),
    ("ribbon", "D_garden", [(3536.0, 2834.0), (3532.0, 2835.5), (3529.5, 2836.5)], 1.4),
    ("ribbon", "D_site", [(3557.5, 2878.0), (3559.0, 2890.0), (3560.0, 2900.0)], 1.4),
    ("pt", "bench_court", 3462.0, 2871.5, 0.4),
    ("pt", "bench_apron", 3490.5, 2930.5, 0.4),
    ("pt", "bench_ems1", 3541.0, 2972.0, 0.4),
    ("pt", "bench_ems2", 3546.0, 2972.0, 0.4),
    ("pt", "bin_court", 3465.0, 2873.0, 0.35),
    ("pt", "bin_garage", 3419.0, 2865.0, 0.35),
    ("pt", "bin_ems", 3531.0, 2984.0, 0.35),
    ("pt", "bin_bus", 3451.5, 2990.3, 0.35),
    ("pt", "bus_bench", 3449.3, 2989.6, 0.4),
    ("pt", "container_site", 3577.5, 2918.0, 1.6),
    ("pt", "block1", 3561.8, 2898.3, 0.6),
    ("pt", "block2", 3562.2, 2905.0, 0.6),
    ("pt", "trashbag1", 3567.0, 2909.0, 0.4),
    ("pt", "trashbag2", 3573.0, 2915.5, 0.4),
    ("pt", "van_station", 3517.5, 2988.0, 1.1),
]