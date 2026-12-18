"""c29_20 - Oborishte Northwest (Chataldzha / Bialo more / Stara Planina / Dondukov).

What the generic modules leave empty here, filled by hand:
  - the courtyard between the 1930s Chataldzha row and the Stara Planina row:
    worn gravel path, two fenced kitchen gardens, clothes lines, a bench, waste containers;
  - the green belt behind the Dondukov row: a dirt footpath, one more clothes line, containers;
  - the pocket park north of Stara Planina: gravel walks from the round plaza,
    flower beds with shrubs, a fountain, benches, park lamps;
  - the wedge park north of Chataldzha: a winding walk, benches, bins;
  - the terrace of the "Pri Doktora" snack on Stara Planina: two tables, parasol, chairs.
Sizes in metres. Everything sits on ground(x, y) + the surface height of its class.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, box
from ks import D, ground, rng, surfaces
from ks import roads as R

BOX = box(4000, 2400, 4200, 2600)                      # the cell box; nothing leaves it

# ---- surface heights (contract: yard/grass .06, pavement .13, unpaved path .02)
DZ_YARD, DZ_GRASS, DZ_PAVE, DZ_PATH = .06, .06, .13, .02
PATH_DZ = .17        # worn paths sit clearly above the grass drape (render bias eats < ~.15)

CLOTH = ["#c8b8a0", "#7a8894", "#a06a5a", "#8a9478", "#b7c3cc"]
METAL = "#5a5e56"
WIRE = "#8a8d88"


def _site(cell):
    S = surfaces(cell)
    bld = S.get("building")
    if bld is None or bld.is_empty: bld = Polygon()
    shapely.prepare(bld)
    return bld


def _free(bld, x, y, r=.35):
    """True if a small thing may stand here: inside the cell, out of buildings, out of lanes."""
    if not BOX.contains(Point(x, y)): return False
    if bld.buffer(r).contains(Point(x, y)): return False
    if R.in_lane(x, y, .3): return False
    return True


def _zg(x, y, dz=DZ_GRASS):
    return ground(x, y) + dz


def _ribbon(m, pts, w, dz=PATH_DZ, mat="gravel", color=None):
    """A worn footpath draped on the terrain. Points densified to ~2.5 m so the strip
    follows the ground like the surface drapes do (long flat quads sink below grass)."""
    p = [tuple(q[:2]) for q in pts]
    dense = [p[0]]
    for a, b in zip(p, p[1:]):
        L = math.dist(a, b); n = max(1, int(L / 2.5))
        dense += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
    m.ribbon(mat, dense, w, lambda xs, ys: ground(xs, ys) + dz, color=color)


def _post(m, x, y, h, r=.025, z0=None, mat="metal_dark", color=METAL):
    z0 = _zg(x, y) if z0 is None else z0
    m.tube(mat, [(x, y, z0), (x, y, z0 + h)], r, 6, color)


def _clothesline(m, p, q, n_cloth=3, seed="line"):
    """Two poles and a sagging wire with laundry hanging on it."""
    r = rng("c29_20", seed)
    z0 = _zg(*p); z1 = _zg(*q)
    h = 2.25
    _post(m, p[0], p[1], h, z0=z0)
    _post(m, q[0], q[1], h, z0=z1)
    a = (p[0], p[1], z0 + h); b = (q[0], q[1], z1 + h)
    pts = []
    for t in [k / 6 for k in range(7)]:
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        pts.append((x, y, a[2] + (b[2] - a[2]) * t - .22 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .008, 4, WIRE)
    for k in range(n_cloth):
        t = .18 + .64 * (k + r.random() * .5) / n_cloth
        i = min(5, int(t * 6)); x, y, z = pts[i]
        wd = .5 + r.random() * .35; hh = .65 + r.random() * .5
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        dx, dy = math.cos(ang) * wd / 2, math.sin(ang) * wd / 2
        m.quad("fabric", (x - dx, y - dy, z), (x + dx, y + dy, z),
               (x + dx, y + dy, z - hh), (x - dx, y - dy, z - hh),
               color=r.choice(CLOTH))


def _garden(m, x0, y0, x1, y1, seed):
    """A small fenced kitchen garden: soil bed, low wire fence on posts."""
    r = rng("c29_20", seed)
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    z = _zg((x0 + x1) / 2, (y0 + y1) / 2, DZ_YARD)
    m.polygon("soil", ring, lambda xs, ys: ground(xs, ys) + DZ_YARD + .12)   # draped, slightly mounded bed
    corners = [ring[0], ring[1], ring[2], ring[3]]
    posts = []
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        L = math.dist(a, b); n = max(1, round(L / 2.0))
        for k in range(n):
            t = k / n
            posts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    for x, y in posts:
        _post(m, x, y, .95, r=.022, mat="metal_dark", color=METAL)
    for h in (.35, .62, .88):
        pts = [(x, y, _zg(x, y, DZ_YARD) + h) for x, y in posts] + [(posts[0][0], posts[0][1], _zg(*posts[0], DZ_YARD) + h)]
        m.tube("metal_dark", pts, .006, 4, WIRE)
    return r


def _table(m, x, y, z):
    """Round cafe table: base, stem, top."""
    m.revolve("metal_dark", [(.0, 0), (.20, 0), (.20, .03), (.045, .05), (.045, .72)], (x, y, z), 10, METAL)
    m.revolve("metal", [(.0, .72), (.42, .72), (.42, .755), (.0, .755)], (x, y, z), 12, "#8a8d88")


def _chair(m, x, y, z, rot):
    """Simple plastic chair, 0.42 seat, facing +rot."""
    a = math.radians(rot); c, s = math.cos(a), math.sin(a)
    def P(dx, dy, dz): return (x + dx * c - dy * s, y + dx * s + dy * c, z + dz)
    col = "#7a8894"
    m.box("plastic", P(0, 0, .43), (.40, .40, .045), rot, col)             # seat
    m.box("plastic", P(-.185, 0, .62), (.03, .38, .38), rot, col)          # back
    m.box("plastic", P(0, -.16, .21), (.36, .03, .42), rot, col)
    m.box("plastic", P(0, .16, .21), (.36, .03, .42), rot, col)


def _parasol(m, x, y, z):
    m.tube("wood", [(x, y, z), (x, y, z + 2.35)], .025, 6, "#6a5a44")
    m.revolve("fabric", [(1.25, 2.02), (.55, 2.28), (.03, 2.38)], (x, y, z), 10, "#a06a5a")


def build(cell, m, lod):
    bld = _site(cell)
    if lod >= 2: return

    # ================= worn paths (all lods <= 1) =================
    # courtyard between the Chataldzha 1930s row and the Stara Planina row
    _ribbon(m, [(4005, 2496), (4018, 2497), (4032, 2500), (4048, 2504), (4062, 2506), (4078, 2507), (4092, 2508), (4100, 2510)], 1.5)
    # spur to the Bialo more pavement at the east end
    _ribbon(m, [(4092, 2508), (4098, 2512), (4101, 2514)], 1.2)
    # dirt footpath along the green belt behind the Dondukov row
    _ribbon(m, [(4010, 2430), (4028, 2432), (4046, 2435), (4062, 2436), (4076, 2435)], 1.2, mat="soil")
    if lod >= 1: return

    # ================= pocket park north of Stara Planina =================
    plaza = (4057, 2555)
    _ribbon(m, [(4048, 2553), (4036, 2551), (4022, 2550), (4008, 2548), (4003, 2547)], 1.4)     # west walk
    _ribbon(m, [(4065, 2550), (4076, 2546), (4088, 2543), (4100, 2540)], 1.4)                    # south-east walk
    _ribbon(m, [(4054, 2563), (4050, 2567), (4046, 2569)], 1.2)                                  # north stub
    # flower beds ringing the plaza (ellipses of soil with a curb)
    for k, ang in enumerate((20, 75, 130, 205, 260, 315)):
        a = math.radians(ang)
        cx, cy = plaza[0] + 11.5 * math.cos(a), plaza[1] + 11.5 * math.sin(a)
        if not _free(bld, cx, cy, .2): continue
        rr = [(cx + 1.7 * math.cos(t), cy + .95 * math.sin(t)) for t in [i * math.pi / 8 for i in range(16)]]
        z = _zg(cx, cy)
        m.prism("stone", rr, z, z + .16, color="#9a958a")
        m.polygon("soil", [(cx + 1.5 * math.cos(t), cy + .8 * math.sin(t)) for t in [i * math.pi / 8 for i in range(16)]], lambda xs, ys: ground(xs, ys) + DZ_GRASS + .17)

    # ================= wedge park north of Chataldzha =================
    _ribbon(m, [(4112, 2484), (4126, 2494), (4142, 2505), (4158, 2516), (4174, 2526), (4186, 2531)], 1.5)

    # ================= courtyard: gardens, clothes lines =================
    if _free(bld, 4009, 2490, 1.5): _garden(m, 4004.5, 2487, 4014.5, 2494.5, "gA")
    if _free(bld, 4038, 2494, 1.5): _garden(m, 4033.5, 2491, 4043.5, 2498, "gB")
    if _free(bld, 4026, 2493) and _free(bld, 4031, 2494): _clothesline(m, (4023, 2492.5), (4031, 2493.5), 3, "la")
    if _free(bld, 4051, 2500) and _free(bld, 4060, 2501): _clothesline(m, (4048, 2499.5), (4057, 2500.5), 2, "lb")
    if _free(bld, 4044, 2435) and _free(bld, 4052, 2436): _clothesline(m, (4041, 2434.5), (4050, 2435.5), 3, "lc")

    # ================= snack terrace on Stara Planina =================
    tx, ty = 4050.5, 2541.0
    if _free(bld, tx, ty, .5) and not R.in_lane(tx, ty, .4):
        z = _zg(tx, ty, DZ_PAVE)
        _table(m, tx, ty, z); _parasol(m, tx, ty, z)
        _chair(m, tx - .75, ty, z, 10); _chair(m, tx + .75, ty + .1, z, 190)
        tx2, ty2 = tx + 3.0, ty + .3
        if _free(bld, tx2, ty2, .5):
            z2 = _zg(tx2, ty2, DZ_PAVE)
            _table(m, tx2, ty2, z2)
            _chair(m, tx2 - .75, ty2, z2, 20); _chair(m, tx2 + .7, ty2 + .2, z2, 200)

    # ================= a few street bits =================
    # low metal railing along the courtyard edge towards the service lane (keeps bikes out)
    for x0, x1, y in ((4082, 4096, 2516.5),):
        n = max(1, round((x1 - x0) / 2.4))
        for k in range(n + 1):
            x = x0 + (x1 - x0) * k / n
            if _free(bld, x, y, .2): _post(m, x, y, 1.0, r=.025, mat="metal", color="#6a7068")
        m.tube("metal", [(x0, y, _zg(x0, y) + .95), (x1, y, _zg(x1, y) + .95)], .018, 5, "#6a7068")
        m.tube("metal", [(x0, y, _zg(x0, y) + .55), (x1, y, _zg(x1, y) + .55)], .012, 5, "#6a7068")


def place(cell):
    """Props that the data does not name but the place needs."""
    bld = _site(cell)
    r = rng("c29_20", "place")

    def ok(x, y, rad=.5):
        return _free(bld, x, y, rad)

    def put(name, x, y, rot, k=1.0, dz=DZ_GRASS):
        if not ok(x, y): return
        yield name, x, y, ground(x, y) + dz, rot, k

    # ---- benches: towards what they face; the two in the wedge park stand with their
    # long axis E-W (the kit bench is long along y at rot 0) so they sit flat on the
    # bowl-shaped ground that slopes north here
    for x, y, rot in ((4044, 2549.5, 25), (4068, 2561.5, 213), (4050.5, 2565.5, 300),
                      (4026.5, 2495.8, 8), (4128, 2496.5, 270), (4160, 2518, 260)):
        yield from put("furniture/bench", x, y, rot, dz=DZ_GRASS if y > 2535 or x > 4110 else DZ_YARD)
    # ---- fountain in the middle of the round plaza
    if ok(4057, 2555, 1.2): yield "furniture/fountain", 4057, 2555, ground(4057, 2555) + DZ_PAVE, 0, 1.0
    # ---- bins
    for x, y in ((4022, 2496.5), (4060.5, 2551), (4145, 2507.5), (4053, 2540.2)):
        yield from put("furniture/bin_steel", x, y, r.uniform(0, 360), dz=DZ_PAVE if (y > 2535 and x < 4100) else DZ_YARD)
    # ---- waste containers, two groups at the courtyard and belt ends
    for x, y in ((4097, 2506), (4099.3, 2506.6), (4051.5, 2438), (4054, 2438.4)):
        yield from put("furniture/container", x, y, r.uniform(-8, 8), dz=DZ_YARD)
    # ---- electric cabinets
    for x, y in ((4019, 2490), (4060.5, 2434.5)):
        yield from put("furniture/cabinet", x, y, r.uniform(0, 20), dz=DZ_YARD)
    # ---- park lamps
    for x, y in ((4036, 2556.5), (4069, 2548.5), (4150, 2510.5)):
        yield from put("lights/lamp_park", x, y, 0, dz=DZ_GRASS)
    # ---- park trees filling the open middle of the pocket park (data trees hug the edges)
    for name, x, y, k in (("trees/lime", 4044, 2562, .68), ("trees/chestnut", 4069, 2561, .62),
                          ("trees/maple", 4063, 2567.5, .75), ("trees/lime_b", 4049.5, 2563, .55),
                          ("trees/shrub_b", 4072, 2554, 1.0), ("trees/shrub_b", 4043, 2556, .9)):
        yield from put(name, x, y, r.uniform(0, 360), k=k)
    # ---- rows of vegetables in the kitchen gardens (breaks the bare soil)
    for (x0, y0, x1, y1), seed in (((4004.5, 2487, 4014.5, 2494.5), "va"), ((4033.5, 2491, 4043.5, 2498), "vb")):
        rr = rng("c29_20", seed)
        ny = max(2, int((y1 - y0 - 1.2) // 1.7))
        for j in range(ny):
            y = y0 + 1.0 + j * 1.7 + rr.uniform(-.12, .12)
            nx = max(2, int((x1 - x0 - 1.2) // 1.35))
            for i in range(nx):
                x = x0 + 1.0 + i * 1.35 + rr.uniform(-.15, .15)
                yield from put("trees/shrub" if (i + j) % 3 else "trees/shrub_b", x, y,
                               rr.uniform(0, 360), k=.20 + rr.random() * .10, dz=DZ_YARD)
    # ---- shrubs in the flower beds and by the gardens
    for ang in (20, 75, 130, 205, 260, 315):
        a = math.radians(ang)
        for k in range(3):
            cx = 4057 + 11.5 * math.cos(a) + r.uniform(-.9, .9)
            cy = 2555 + 11.5 * math.sin(a) + r.uniform(-.45, .45)
            yield from put("trees/shrub", cx, cy, r.uniform(0, 360), k=.45 + r.random() * .3)
    for x, y in ((4005.5, 2488), (4013.5, 2493.5), (4034.5, 2492), (4042.5, 2497)):
        yield from put("trees/shrub", x, y, r.uniform(0, 360), k=.4 + r.random() * .25, dz=DZ_YARD)