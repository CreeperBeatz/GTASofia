"""c25_20 - Centre / Oborishte NW: dense pre-1940 perimeter blocks around Rakovski,
Iskar, Eksarch Josif, Benkovski and Budapest streets.

The generic modules leave the block interiors as empty grass. What lives there in
reality: worn dirt shortcuts between the street and the yard gates, a couple of
benches in the tree shade, a clothes line between the old houses, and the private
parking of the big civic block closed by a boom barrier with a guard booth.

lod 0: paths, barrier, booth, clothes line (a few thousand triangles).
lod 1: nothing.  props: benches, bins under and beside the mapped trees.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- named sizes (m) ----------------------------------------------------------------
PATH_W = 1.7          # worn shortcut: two feet plus margin
PATH_DZ = 0.10        # above terrain (yard surface sits at 0.06)
BAR_L = 3.4           # boom barrier length
BAR_H = 1.05          # boom height
POLE_R = 0.06
BOOTH = (1.6, 1.6, 2.5)          # guard booth w, d, h
LINE_H = 2.1           # clothes line height
LINE_SAG = 0.12

# worn shortcuts, waypoints street -> yard (clipped to the yard/grass surfaces)
PATHS = [
    [(3301, 2416), (3315, 2428), (3330, 2440), (3345, 2448), (3358, 2452)],   # south yard: Benkovski gate to Iskar corner
    [(3293, 2489), (3284, 2494), (3272, 2502), (3264, 2512)],                 # parking gate west into the NW yard
    [(3256, 2487), (3262, 2500), (3268, 2516), (3270, 2532), (3266, 2548)],   # NW yard: past the old houses to Benkovski
    [(3357, 2496), (3356, 2520), (3357, 2545), (3360, 2570)],                 # NE strip between the blocks and Rakovski
]
# bench: near a mapped tree, in the yard shade
BENCHES = [(3324.9, 2449.1), (3296.3, 2429.5), (3347.7, 2441.3),
           (3266.6, 2505.4), (3253.3, 2530.4), (3356.0, 2524.8)]
# clothes line between the old Iskar 23 houses
LINE = ((3257.5, 2485.0), (3261.5, 2493.0))
# private parking of the civic block: the service road ends at (3296, 2493); the gate
# stands just past its end on the parking, heading 55 deg, bar up (gate open)
GATE = (3297.2, 2494.2)
GATE_ROT = 55.0


def _surf_z(sf, x, y):
    """terrain + the dz of the surface that covers the point (pavement 0.13, yard/grass 0.06)."""
    z = float(ground(x, y))
    pt = Point(x, y)
    for k in ("pavement", "path_paved", "cycleway", "steps"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return z + 0.13
    for k in ("yard", "grass", "parking"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return z + (0.0 if k == "parking" else 0.06)
    return z


def build(cell, m, lod):
    if lod:
        return
    sf = surfaces(cell)
    yard = shapely.union_all([g for g in (sf.get("yard"), sf.get("grass")) if g is not None and not g.is_empty])
    r = rng(cell, "paths")

    # ---- worn dirt shortcuts, clipped to the free ground of the yards
    for pts in PATHS:
        line = LineString(pts)
        strip = line.buffer(PATH_W / 2 * r.uniform(.85, 1.1), cap_style=2, join_style=2)
        q = shapely.intersection(strip, yard)
        if q.is_empty or q.area < 4:
            continue
        for g in shapely.get_parts(q):
            if g.geom_type != "Polygon" or g.area < 3:
                continue
            # soil texture is russet underneath and the tint multiplies: keep it near white
            m.drape("soil", g, PATH_DZ, step=2, color=r.choice(["#ece8de", "#e2ded2", "#f2eee4", "#dcd8cc"]))

    # ---- boom barrier + guard booth at the private parking gate (bar raised: gate open)
    a = math.radians(GATE_ROT)
    dx, dy = math.cos(a), math.sin(a)            # along the service road
    px, py = -dy, dx                             # across it
    gx, gy = GATE
    z = _surf_z(sf, gx, gy)
    # post beside the road end
    m.box("concrete", (gx + px * 1.4, gy + py * 1.4, z + .5), (.28, .28, 1.0), GATE_ROT, "#9c968a")
    m.tube("metal", [(gx + px * 1.4, gy + py * 1.4, z + .95), (gx + px * 1.4, gy + py * 1.4, z + .95 + BAR_L)], .05, 6, "#a5432f")
    m.tube("metal", [(gx + px * 1.4, gy + py * 1.4, z + 1.0), (gx + px * 1.4 - dx * .6, gy + py * 1.4 - dy * .6, z + .55)], .03, 5, "#b8b2a6")
    # guard booth beside the road
    bx, by = gx + px * 3.4 + dx * .6, gy + py * 3.4 + dy * .6
    bz = _surf_z(sf, bx, by)
    m.box("plaster", (bx, by, bz + BOOTH[2] / 2), BOOTH, GATE_ROT, "#cfc6b2")
    m.box("glass", (bx + px * (BOOTH[0] / 2 + .01), by + py * (BOOTH[0] / 2 + .01), bz + 1.55), (.06, BOOTH[1] - .5, .8), GATE_ROT, "#5f6f7c")
    m.box("flat", (bx, by, bz + BOOTH[2] + .06), (BOOTH[0] + .3, BOOTH[1] + .3, .12), GATE_ROT, "#8b8a86")

    # ---- a clothes line between the two old houses of the NW yard
    (x0, y0), (x1, y1) = LINE
    z0 = _surf_z(sf, x0, y0)
    z1 = _surf_z(sf, x1, y1)
    for (px0, py0, pz) in ((x0, y0, z0), (x1, y1, z1)):
        m.tube("metal", [(px0, py0, pz), (px0, py0, pz + LINE_H)], .035, 5, "#8a8f94")
    n = 6
    for k in range(1, 3):                                   # two lines, slight sag each
        off = .35 * k
        ox, oy = -(y1 - y0), (x1 - x0)
        L = math.hypot(ox, oy) or 1
        ox, oy = ox / L * off, oy / L * off
        pts = [(x0 + ox + (x1 - x0) * t / n + ox * 0, y0 + oy + (y1 - y0) * t / n,
                z0 + (z1 - z0) * t / n + LINE_H - LINE_SAG * math.sin(math.pi * t / n)) for t in range(n + 1)]
        m.tube("flat", pts, .008, 4, "#d9d5cb")


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    for i, (tx, ty) in enumerate(BENCHES):
        # stand the bench 2.2 m from the trunk, facing away from it
        ang = math.atan2(ty - 2430, tx - 3320) + r.uniform(-.6, .6)
        x, y = tx + 2.2 * math.cos(ang), ty + 2.2 * math.sin(ang)
        if R.in_lane(x, y, .3):
            continue
        pt = Point(x, y)
        g = sf.get("yard")
        if g is None or not shapely.covers(g, pt):
            continue
        yield "furniture/bench_iron", x, y, _surf_z(sf, x, y), math.degrees(ang) + 180 + r.uniform(-6, 6), r.uniform(.92, 1.05)
    # bins: one by each Iskar bus stop, one at the shop row of Iskar 28; pushed out of the lane
    for (x, y) in ((3364.75, 2446.69), (3367.28, 2514.62)):
        q = R.push_out(x, y, .5)
        if q is None or math.dist(q, (x, y)) > 4:
            continue
        if R.in_lane(q[0], q[1], .3):
            continue
        yield "furniture/bin_steel", q[0], q[1], ground(*q) + .13, r.uniform(0, 360), 1.0