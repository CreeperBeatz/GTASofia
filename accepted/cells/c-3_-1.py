"""c-3_-1: the Еровете quarter, east Gardova glava. Old village streets turned residential:
sett road along Еровете, worn dirt paths from house doors, courtyard clothes lines, small
fenced flower beds, a live construction site fenced with wire mesh, benches under the trees.
Nothing here invents buildings - only the ground-level life between them."""
import math
import numpy as np
import shapely
from shapely.ops import nearest_points
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-3_-1"
BOX = cell_box(CELL)
# the construction plot mapped as landuse=construction (w1214616774)
SITE = [[-2355.98, -1744.09], [-2354.99, -1737.85], [-2355.97, -1722.02],
        [-2374.11, -1719.0], [-2380.83, -1744.51], [-2376.44, -1747.42]]
SITE_GATE = (2, 3)          # the edge index we leave open for the site entrance

WORN_W = 1.6                # width of a worn path from a door to the road
FENCE_H = 1.9               # wire-mesh site fence height
POST_R = 0.024
POST_STEP = 2.6
WIRE_R = 0.006

SOIL = "#8a7358"
WOOD = "#6b4a33"
FABRIC = ["#a8b0b8", "#b8a48e", "#8fa3b0", "#c2b2a0", "#96a48c"]


def _surf():
    return surfaces(CELL)


def _free(m2, p, surfaces=None, kinds=("yard", "grass", "bare"), pad=0.0):
    """True where p stands on one of `kinds` and is not a building / carriageway."""
    for k in kinds:
        g = surfaces.get(k)
        if g is not None and g.contains(p):
            return True
    return False


def _clear(pts, bld, road, buf=0.6):
    """True where every point (x, y) is inside the cell, off the buildings and off the road."""
    for x, y in pts:
        p = Point(x, y)
        if not BOX.contains(p) or bld.buffer(buf).contains(p):
            return False
        if road is not None and road.buffer(buf).contains(p):
            return False
    return True


def build(cell, m, lod):
    if lod > 0:
        return
    S = _surf()
    r = rng(CELL, "details")
    bld, road = S.get("building"), S.get("carriageway")
    if bld is None:
        return

    # ---- 1. worn dirt paths from house doors to the road ----------------------
    # houses whose front edge looks at a street get a trodden strip to the kerb
    worn_ids = ["w430861014", "w430861021", "w1214612299", "w430867150", "w430867122",
                "w430867208", "m1763218266", "w430861015", "w430867164", "w430861009",
                "w430861036", "w430867113", "w430867148", "w430867152", "w430861007"]
    for bid in worn_ids:
        b = D.by_id.get(bid)
        if b is None or b.cell != CELL:
            continue
        e = b.main_edge()
        if not e:
            continue
        i = e["i"]
        p, q = np.array(b.ring[i]), np.array(b.ring[(i + 1) % len(b.ring)])
        mid = (p + q) / 2
        n = np.array(e["normal"], float)          # outwards
        d0 = e.get("road_dist") or 0
        if not (1.0 < d0 < 18):
            continue
        a = mid + n * 0.4
        c = mid + n * max(1.2, d0 - 1.0)
        line = LineString([a, c])
        strip = line.buffer(WORN_W / 2, cap_style="flat")
        strip = strip.difference(bld).difference(road.buffer(0.3)).intersection(BOX)
        if strip.is_empty:
            continue
        m.drape("soil", strip, 0.05, 2.0, color="#a08c6a")

    # ---- 2. the construction site: wire-mesh fence, gate, gravel apron --------
    ring = [np.array(p) for p in SITE]
    zgate = None
    for k in range(len(ring)):
        p, q = ring[k], ring[(k + 1) % len(ring)]
        L = float(np.hypot(*(q - p)))
        if L < 0.5:
            continue
        u = (q - p) / L
        n = max(1, round(L / POST_STEP))
        pts = [p + u * (L * j / n) for j in range(n + 1)]
        gate = (k == SITE_GATE[0])
        for j, pt in enumerate(pts):
            if gate and 0 < j < n:               # open the gate edge
                continue
            z = ground(pt[0], pt[1])
            m.tube("metal_dark", [(pt[0], pt[1], z), (pt[0], pt[1], z + FENCE_H)], POST_R, 5, "#4a4d50")
            if not gate:
                for hz in (0.35, 0.9, 1.45, FENCE_H - 0.05):
                    if j < n:
                        q2 = pts[j + 1]
                        m.tube("metal_dark", [(pt[0], pt[1], ground(pt[0], pt[1]) + hz),
                                              (q2[0], q2[1], ground(q2[0], q2[1]) + hz)], WIRE_R, 4, "#55585b")
                if j % 2 == 0 and j + 1 < n and not gate:
                    q2 = pts[j + 1]
                    z1, z2 = ground(pt[0], pt[1]) + 0.15, ground(q2[0], q2[1]) + FENCE_H - 0.15
                    m.tube("metal_dark", [(pt[0], pt[1], z1), (q2[0], q2[1], z2)], WIRE_R, 4, "#55585b")
        if gate:
            zgate = ground(*pts[n // 2])
    # gravel apron inside the site entrance
    if zgate is not None:
        gp = ring[SITE_GATE[0]]
        apron = sbox(gp[0] - 4, gp[1] - 5, gp[0] + 4, gp[1] - 0.5)
        m.drape("gravel", apron, 0.02, 2.0)
    # bare earth inside the plot, trodden flat
    plot = shapely.Polygon(SITE)
    m.drape("soil", plot, 0.02, 4.0, color="#93805f")

    # ---- 3. courtyard clothes lines -------------------------------------------
    lines = [(-2317.5, -1766.0, 15), (-2298.0, -1698.0, 80), (-2246.0, -1732.0, 120),
             (-2280.0, -1726.0, 30), (-2260.0, -1660.0, 100)]
    for x, y, rot in lines:
        a = math.radians(rot)
        dx, dy = math.cos(a), math.sin(a)
        L = 7.0
        ends = [(x - dx * L / 2, y - dy * L / 2), (x + dx * L / 2, y + dy * L / 2)]
        if not _clear([ (x, y), *ends ], bld, road, 0.8):
            continue
        zs = [ground(*e) for e in ends]
        for (ex, ey), z in zip(ends, zs):
            m.tube("wood", [(ex, ey, z), (ex, ey, z + 2.1)], 0.045, 6, WOOD)
        zline = max(zs) + 1.9
        m.tube("wood", [(ends[0][0], ends[0][1], zline), (ends[1][0], ends[1][1], zline)], 0.008, 4, "#d8d2c4")
        for k in range(3):
            t = 0.25 + 0.25 * k
            px, py = ends[0][0] + (ends[1][0] - ends[0][0]) * t, ends[0][1] + (ends[1][1] - ends[0][1]) * t
            col = FABRIC[(k + int(x)) % len(FABRIC)]
            w = 1.1
            nx, ny = -dy * w / 2, dx * w / 2
            m.quad("fabric", (px - nx, py - ny, zline - 0.05), (px + nx, py + ny, zline - 0.05),
                   (px + nx, py + ny, zline - 1.15), (px - nx, py - ny, zline - 1.15), color=col)

    # ---- 4. small fenced flower beds at two front doors -----------------------
    beds = [(-2363.0, -1652.5, 25), (-2227.5, -1752.0, -100), (-2340.0, -1638.0, 25), (-2270.0, -1770.0, 95)]
    for x, y, rot in beds:
        a = math.radians(rot)
        dx, dy = math.cos(a), math.sin(a)
        nx, ny = -dy, dx
        L, W = 3.2, 1.0
        c = [(x + dx * L / 2 + nx * W / 2, y + dy * L / 2 + ny * W / 2),
             (x + dx * L / 2 - nx * W / 2, y + dy * L / 2 - ny * W / 2),
             (x - dx * L / 2 - nx * W / 2, y - dy * L / 2 - ny * W / 2),
             (x - dx * L / 2 + nx * W / 2, y - dy * L / 2 + ny * W / 2)]
        if not _clear(c, bld, road, 0.5):
            continue
        z = ground(x, y)
        m.drape("soil", shapely.Polygon(c), 0.10, 2.0, color="#6f5a41")
        for k in range(4):
            p0, p1 = c[k], c[(k + 1) % 4]
            m.tube("wood", [(*p0, z + 0.02), (*p1, z + 0.02)], 0.05, 4, WOOD)   # low rail rim
        for k in range(5):                       # low shrubs / flowers as dusty green boxes
            t = (k + 0.5) / 5
            bx, by = x + dx * (-L / 2 + L * t), y + dy * (-L / 2 + L * t)
            m.box("flat", (bx, by, z + 0.22), (0.42, 0.42, 0.30), rot=r.random() * 180,
                  color=r.choice(["#5d7a45", "#6b8452", "#77905c"]))


def place(cell):
    """Benches under the roadside trees, waste containers by the blocks, the site cabin."""
    S = _surf()
    bld, road = S.get("building"), S.get("carriageway")
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == CELL]
    tpts = np.array([[t["x"], t["y"]] for t in trees]) if trees else np.zeros((0, 2))

    def nearest_tree(x, y):
        if not len(tpts):
            return None
        d = np.hypot(tpts[:, 0] - x, tpts[:, 1] - y)
        i = int(d.argmin())
        return (tpts[i][0], tpts[i][1], d[i])

    # benches: on grass close to the carriageway, under a tree, 25 m apart.
    # collect every spot first, then prefer the ones nearest the street so the
    # benches line the roads the eye actually travels, not the cell border.
    cands = []
    for gx in np.arange(-2396, -2204, 6):
        for gy in np.arange(-1796, -1604, 6):
            p = Point(gx, gy)
            if bld is not None and bld.contains(p):
                continue
            if road is not None and road.buffer(0.8).contains(p):
                continue
            if not _free(None, p, S, kinds=("grass", "yard")):
                continue
            if road is None or not (2.6 < road.distance(p) < 9.0):
                continue
            if R.in_lane(gx, gy, margin=1.0):
                continue
            t = nearest_tree(gx, gy)
            if t is None or t[2] > 6:
                continue
            near = nearest_points(road, p)[0]
            rot = math.degrees(math.atan2(near.y - gy, near.x - gx))
            cands.append((abs(road.distance(p) - 4.5), gx, gy, rot))
    cands.sort()
    used = []
    for _k, gx, gy, rot in cands:
        if len(used) >= 5:
            break
        if any((u[0] - gx) ** 2 + (u[1] - gy) ** 2 < 25 ** 2 for u in used):
            continue
        used.append((gx, gy))
        yield "furniture/bench_iron", gx, gy, ground(gx, gy), rot, 1.0

    # waste containers at the corner of the two taller blocks
    for bid in ("w430867101", "w430867187"):
        b = D.by_id.get(bid)
        if b is None:
            continue
        e = b.main_edge()
        if not e:
            continue
        i = e["i"]
        p, q = np.array(b.ring[i]), np.array(b.ring[(i + 1) % len(b.ring)])
        mid = (p + q) / 2 + np.array(e["normal"], float) * 3.0
        x, y = float(mid[0]), float(mid[1])
        pp = Point(x, y)
        if bld.contains(pp) or (road is not None and road.contains(pp)):
            continue
        yield "furniture/container", x, y, ground(x, y), float(rng(bid, "rot").randrange(0, 360)), 1.0
        yield "furniture/bin_steel", x + 1.6, y + 0.4, ground(x + 1.6, y + 0.4), float(rng(bid, "rot2").randrange(0, 360)), 1.0
        for k in range(2):
            bx, by = x + 2.4 + k * 0.8, y + 1.0 - k * 0.7
            yield "furniture/trashbag", bx, by, ground(bx, by), float(rng(bid, k).randrange(0, 360)), 1.0

    # site cabin container at the gate of the construction plot
    gx, gy = -2366.0, -1745.5
    if not (bld is not None and bld.contains(Point(gx, gy))):
        yield "furniture/container", gx, gy, ground(gx, gy), 25.0, 1.0