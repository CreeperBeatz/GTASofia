"""Cell c54_-5 (Druzhba 2 south + Prof. Tzvetan Lazarov blvd): the courts of
bl.207/208/209/210 get worn paving and gravel ribbons, the L between 206 and
207 gets its entrance apron and a path down to the service road, the church /
St. Prorok Iliya chapel court gets a link path, the two mapped playgrounds
(swing set in the SE court, small fitness corner west of 206) get their gear,
the two bus stops on Maria Neikova / the blvd get shelters, signs, bins and
concrete pads, and the InsaOil station and the transport sheds get aprons."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng
from ks import roads as R

PAVE_Z = 0.13        # worn paving, same as a pavement
DIRT_Z = 0.08        # gravel court path, above the 0.06 grass
APRON_Z = 0.13       # concrete apron

# courtyard ribbons: polyline, width, material, base tint
PATHS = [
    # L-court: down the east face of 207 (west of the Maria Neikova carriageway)
    ([(9053, -2508), (9054, -2522), (9055, -2534), (9055, -2544)], 2.0, "paving_slab", "#c6c2b8"),
    # spur east through the church court towards the chapel and the church door
    ([(9096, -2525), (9108, -2524), (9122, -2524), (9138, -2527)], 1.8, "paving_slab", "#c9c5bb"),
    # SE court (208 / 209 / 210) worn gravel line through to the playground
    ([(9096, -2582), (9112, -2586), (9131, -2590), (9148, -2587)], 2.2, "gravel", "#c3b9a3"),
    # spur from the playground to the 209 staircases
    ([(9131, -2589), (9134, -2582), (9136, -2578)], 1.6, "gravel", "#c3b9a3"),
    # along the south face of 206, west end towards the 207 court
    ([(9002, -2508), (9020, -2507), (9038, -2506), (9052, -2506)], 2.0, "paving_slab", "#c4c0b6"),
    # link 206 apron to the L-court path head
    ([(9052, -2506), (9053, -2512), (9053, -2520)], 1.6, "paving_slab", "#c6c2b8"),
]

# concrete aprons: 206 south face (kept inside the cell, x >= 9000), InsaOil
# forecourt, bus-stop pads, transport sheds west side
APRONS = [
    ((9000.0, -2510.0), (9046.0, -2504.5)),   # blk.206 staircases (edge 11)
    ((9142.0, -2468.0), (9167.0, -2458.0)),   # InsaOil w441843100 forecourt
    ((9060.5, -2434.5), (9065.5, -2424.5)),   # bus stop "bl. 206" (9062,-2429)
    ((9097.0, -2484.0), (9104.0, -2478.0)),   # bus stop (9100,-2478), south of the blvd carriageway
    ((9172.0, -2476.0), (9176.0, -2452.0)),   # transport sheds m2918617538/18 west
]

CLOTHESLINES = [
    ((9100.0, -2595.0), (9106.0, -2590.0)),   # SE court
    ((9118.0, -2598.0), (9124.0, -2593.0)),   # SE court, second line
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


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
        top1 = tuple(top0[k] + (b[k] - top0[k]) * 0.55 for k in range(3))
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
    for pts, w, mat, tint in PATHS:
        cols = DIRT_DARK + DIRT_LIGHT if mat == "gravel" else PATCH_DARK + PATCH_LIGHT
        dz = DIRT_Z if mat == "gravel" else PAVE_Z
        _ribbon(m, pts, w, mat, tint, dz, step, r, fine, cols)
    if fine:
        for (x0, y0), (x1, y1) in APRONS:
            g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
            m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
            for _ in range(2):
                cx = r.uniform(min(x0, x1) + 0.4, max(x0, x1) - 0.4)
                cy = r.uniform(min(y0, y1) + 0.4, max(y0, y1) - 0.4)
                s = r.uniform(0.3, 0.8)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        # bus stops (both mapped shelter=yes, bin=yes, ref 0160 / 0159)
        ("furniture/shelter", 9063.0, -2429.5, 0),
        ("furniture/bus_sign", 9061.5, -2427.0, 0),
        ("furniture/bin_steel", 9063.5, -2432.0, 0),
        ("furniture/shelter", 9100.5, -2481.5, 55),
        ("furniture/bus_sign", 9099.0, -2479.5, 55),
        ("furniture/bin_steel", 9102.5, -2483.0, 55),
        # mapped waste and recycling
        ("furniture/container", 9076.0, -2554.0, 0),
        ("furniture/container_green", 9118.0, -2492.0, 0),
        # playground (9131,-2590), SE court
        ("furniture/swing", 9128.5, -2590.5, 20),
        ("furniture/slide", 9133.5, -2591.0, 200),
        ("furniture/climbing_frame", 9130.5, -2586.5, 90),
        ("furniture/bench", 9127.0, -2594.0, 180),
        # small playground corner (9001,-2531) west of blk.206
        ("furniture/seesaw", 8999.5, -2531.0, 10),
        ("furniture/spring_rider", 9003.0, -2532.0, 160),
        ("furniture/fitness", 9000.5, -2528.5, 90),
        # church and chapel court
        ("furniture/bench_iron", 9130.0, -2528.0, 250),
        ("furniture/bench_iron", 9108.0, -2522.5, 250),
        # courts and street side
        ("furniture/bench", 9005.0, -2507.5, 180),       # blk.206 front
        ("furniture/bin_steel", 9002.0, -2506.0, 0),
        ("furniture/bin_steel", 9055.0, -2540.0, 0),      # L-court path
        ("furniture/bike_rack", 9065.5, -2470.0, 90),     # dm / retail row
        ("furniture/bin_steel", 9050.0, -2448.0, 0),      # blvd shops (315771237)
        ("furniture/bin_steel", 9090.0, -2443.0, 0),      # Aquachem / 861 corner
        ("furniture/bollard", 9142.5, -2457.0, 0),        # InsaOil forecourt edge
        ("furniture/bollard", 9166.5, -2457.0, 0),
        ("furniture/trashbag", 9077.5, -2554.5, 0),       # by the SE court container
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()