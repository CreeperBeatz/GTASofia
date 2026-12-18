"""c24_20 Centre / Vazrazhdane East: the old low town between Искър, Бачо Киро, Екзарх Йосиф, Веслец.

Pre-war (1920-44) apartment blocks with shops, back yards behind the Искър row and between Бачо Киро and
Будапеща. What the generic modules leave empty here:
  - worn gravel footpaths through the five back yards (people cut them corner to corner)
  - the Nikolai Petrini memorial stone at the Бачо Киро / Искър corner (D.points names it)
  - clothes lines in the two service yards, benches under the yard trees, bins by the stairwells
  - bike racks at the two mapped bicycle_parking points (one stands in the office's entry passage)
Nothing here is in a traffic lane; every height comes from ground(x, y)."""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import Mesh, ground, rng, surfaces
from ks import roads as R

# --- worn paths: polyline, width -------------------------------------------------------
PATHS = [
    # A: back yard of the Искър row, behind Веслец / Искър 7-9 (gate at 3098,2544 south into it)
    ((3098, 2541), (3092, 2515), (3086, 2492), (3083, 2470), 1.8),
    ((3083, 2472), (3065, 2474), (3052, 2478), 1.4),
    ((3086, 2492), (3070, 2495), (3058, 2500), 1.4),
    # B: yard east of Бачо Киро between the 1930s rows and Будапеща 17 / Platinum
    ((3131, 2499), (3150, 2502), (3168, 2506), (3184, 2512), 1.8),
    ((3152, 2530), (3154, 2512), (3155, 2495), 1.5),
    ((3168, 2506), (3170, 2488), (3168, 2474), 1.4),
    # C: north of Екзарх Йосиф, west block
    ((3072, 2545), (3070, 2562), (3062, 2580), (3055, 2596), 1.6),
    ((3070, 2562), (3085, 2566), (3098, 2570), 1.3),
    # D: the hospital (Екзарх Йосиф 59) green
    ((3120, 2552), (3145, 2556), (3170, 2554), (3185, 2560), 1.8),
    ((3145, 2556), (3148, 2575), (3152, 2592), 1.4),
    # E: service yard south of Искър behind Бачо Киро 24 / Будапеща 13
    ((3145, 2440), (3165, 2436), (3185, 2432), 1.5),
    ((3165, 2436), (3168, 2420), (3170, 2404), 1.3),
    # F: front garden south of Искър at Веслец 14
    ((3068, 2408), (3066, 2420), (3062, 2432), 1.2),
    # G: west strip between the Веслец rows
    ((3020, 2445), (3015, 2470), (3010, 2500), 1.3),
]

# D.points: memorial "Николай Петрини" at (3107.55, 2472.66); the stone there would touch the
# wall of the Искър 11 hotel (w303876365, 0.01 m away), so it stands ~3 m off on open ground.
MEMORIAL = (3105.5, 2470.5)

# clothes lines: (x0, y0, x1, y1) across a yard, hung between two steel poles
LINES = [
    ((3156, 2494), (3164, 2498)),      # yard B
    ((3170, 2410), (3176, 2413)),      # yard E
]

# benches: x, y, facing deg (0 = +x), module name
BENCHES = [
    (3160, 2500.5, 180, "bench_iron"),   # yard B, under the trees
    (3149.5, 2510, 90, "bench"),
    (3172.5, 2492, 0, "bench_iron"),
    (3150, 2559.5, 180, "bench"),        # hospital green
    (3168, 2555.5, 180, "bench_iron"),
    (3094.5, 2479.5, 90, "bench"),       # church forecourt, facing the church
    (3083.5, 2492.0, 0, "bench_iron"),   # yard A, by the worn path
]

# bins by the stairwells / yard edges
BINS = [
    (3145, 2496.5, "bin_steel"), (3178.5, 2508, "bin_steel"),
    (3160, 2430, "bin_stone"), (3137.5, 2555.0, "bin_steel"),
    (3060.5, 2480.8, "bin_steel"),
]

# x, y, rot (None = mapped point, pushed out of the lane if needed)
BIKES = [
    (3140.68, 2457.78, None),             # D.points bicycle_parking, outdoor
    (3197.4, 2523.2, 90.0),               # entry passage of the Будапеща 17 office, by the
                                          # covered bicycle_parking point (3195.91, 2523.49)
]


def _free(cell):
    """Yard + grass + parking inside the cell: where a footpath may lie."""
    s = surfaces(cell)
    parts = [s[k] for k in ("yard", "grass", "parking") if k in s]
    f = shapely.union_all(parts) if parts else shapely.GeometryCollection()
    return f.intersection(box(*[v for v in _bounds(cell)])) if parts else f


def _bounds(cell):
    from ks.data import D
    return D.cells[cell]["bounds"]


def build(cell, m, lod):
    if lod > 0:
        return                                            # lod 1: nothing, the yards read fine from far
    free = _free(cell)
    if free.is_empty:
        return
    # --- worn paths, clipped to the free ground so they never cross a building or a lane
    for e in PATHS:
        pts, w = e[:-1], e[-1]
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(free)
        if g.is_empty or g.area < 1.0:
            continue
        m.drape("gravel", g, 0.02, 2.0)
    # --- memorial stone at the corner of Бачо Киро and Искър
    mx, my = MEMORIAL
    if not free.contains(Point(mx, my)):
        q = R.push_out(mx, my, .4)
        if q is None:
            return
        mx, my = q
    z = ground(mx, my)
    r = rng(cell, "memorial")
    rot = 12.0 + r.uniform(-6, 6)
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)

    def put(mat, cx, cy, z0, z1, sx, sy, color=None):
        """A box in the memorial's local frame (rotated by rot)."""
        wx = mx + cx * ca - cy * sa
        wy = my + cx * sa + cy * ca
        m.box(mat, (wx, wy, (z0 + z1) / 2), (sx, sy, z1 - z0), rot=rot, color=color)

    m.drape("paving_slab", Point(mx, my).buffer(2.2, resolution=8).intersection(free), 0.05, 2.0)
    put("stone", 0, 0, z, z + .45, 1.5, .9, color="#a29a8e")        # pedestal, weathered granite
    put("stone", 0, 0, z + .45, z + 1.55, .95, .34, color="#b3aa9d")  # stele
    put("metal_dark", 0, -.18, z + .75, z + 1.35, .62, .03, color="#4a3f36")  # bronze plaque (front face)
    put("concrete", 0, 0, z + 1.55, z + 1.62, 1.05, .44, color="#8f877b")  # cap slab
    # --- clothes lines: two poles and a sagging line, a couple of cloths on one
    for (x0, y0), (x1, y1) in LINES:
        if not (free.contains(Point(x0, y0)) and free.contains(Point(x1, y1))):
            continue
        z0, z1 = ground(x0, y0), ground(x1, y1)
        L = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        for px, py, pz in ((x0, y0, z0), (x1, y1, z1)):
            m.tube("metal_dark", [(px, py, pz), (px, py, pz + 2.3)], .035, 6, color="#767268")
        n = 7
        pts = []
        for i in range(n + 1):
            t = i / n
            pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        z0 + (z1 - z0) * t + 2.22 - .18 * math.sin(math.pi * t)))
        m.tube("metal", pts, .008, 4, color="#55524c")
        if (x0, y0) == LINES[0][0]:
            for k, col in ((2, "#b9c2c8"), (4, "#c8b48e")):        # two cloths, muted
                t = k / n
                cx, cy, cz = pts[k]
                m.quad("fabric", (cx - .3, cy, cz), (cx + .3, cy, cz), (cx + .3, cy, cz - .75), (cx - .3, cy, cz - .75), color=col)


def place(cell):
    g = ground
    for x, y, rot, name in BENCHES:
        yield "furniture/" + name, x, y, g(x, y), rot, 1.0
    for x, y, name in BINS:
        yield "furniture/" + name, x, y, g(x, y), rng(cell, x, y).uniform(0, 360), 1.0
    for x, y, rot in BIKES:
        if rot is None:
            if R.in_lane(x, y, .3):
                q = R.push_out(x, y, .6)
                if q is None or math.dist(q, (x, y)) > 4:
                    continue
                x, y = q
            rot = rng(cell, x, y).uniform(-20, 20)
        yield "furniture/bike_rack", x, y, g(x, y), rot, 1.0
    # one grey container group at the service yard behind Бачо Киро 24
    yield "furniture/container_green", 3171.5, 2421.5, g(3171.5, 2421.5), 8, 1.0
    yield "furniture/trashbag", 3174.6, 2421.8, g(3174.6, 2421.8), 0, 1.0