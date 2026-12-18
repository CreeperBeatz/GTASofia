"""c-4_-2: Грамос / Прохлада streets, east Gardova glava. A row of low 1960s-80s flat blocks
and 2000s houses in biggardens: worn paths from the flat-block doors to the sidewalk,
gravel aprons in front of the garage rows, clothes lines in the side yards, benches under
the roadside trees, waste containers by the new 5-storey block on Грамос 12."""
import math
import numpy as np
import shapely
from shapely.ops import nearest_points
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-4_-2"
BOX = cell_box(CELL)

WORN_W = 1.6
FABRIC = ["#a8b0b8", "#b8a48e", "#96a48c", "#c2b2a0"]
WOOD = "#6b4a33"


def _surf():
    return surfaces(CELL)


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

    # ---- 1. worn paths from the flat-block and house doors --------------------
    worn = ["w1171249960", "w170846247", "w170844920", "w170846226", "w170845207",
            "w170846236", "w170846238", "w1171249961", "w488549496", "w170846224",
            "w170846246", "w170845151", "w170844922", "w430861031", "w170846233",
            "w170845169", "w170845014", "w170846243"]
    for bid in worn:
        b = D.by_id.get(bid)
        if b is None or b.cell != CELL:
            continue
        e = b.main_edge()
        if not e:
            continue
        i = e["i"]
        p, q = np.array(b.ring[i]), np.array(b.ring[(i + 1) % len(b.ring)])
        mid = (p + q) / 2
        n = np.array(e["normal"], float)
        d0 = e.get("road_dist") or 0
        if not (1.0 < d0 < 18):
            continue
        a = mid + n * 0.4
        c = mid + n * max(1.2, d0 - 1.0)
        strip = LineString([a, c]).buffer(WORN_W / 2, cap_style="flat")
        strip = strip.difference(bld).difference(road.buffer(0.3) if road is not None else shapely.Polygon()).intersection(BOX)
        if strip.is_empty:
            continue
        m.drape("soil", strip, 0.05, 2.0, color="#a08c6a")

    # ---- 2. gravel aprons in front of the garage rows -------------------------
    for bid in ("w430869468", "w430861001"):
        b = D.by_id.get(bid)
        if b is None:
            continue
        e = b.main_edge()
        if not e:
            continue
        i = e["i"]
        p, q = np.array(b.ring[i]), np.array(b.ring[(i + 1) % len(b.ring)])
        mid = (p + q) / 2
        n = np.array(e["normal"], float)
        t = np.array([-n[1], n[0]])
        c = [mid + n * 0.3 - t * 3.5, mid + n * 0.3 + t * 3.5,
             mid + n * 4.5 + t * 3.5, mid + n * 4.5 - t * 3.5]
        g = shapely.Polygon(c).intersection(BOX).difference(bld)
        if not g.is_empty:
            m.drape("gravel", g, 0.02, 2.0)

    # ---- 3. clothes lines in the side yards -----------------------------------
    for x, y, rot in [(-2545.0, -1945.0, 10), (-2467.0, -1882.0, 95), (-2530.0, -1837.0, 40),
                      (-2443.0, -1939.0, 60), (-2587.0, -1891.0, 120)]:
        a = math.radians(rot)
        dx, dy = math.cos(a), math.sin(a)
        L = 7.0
        ends = [(x - dx * L / 2, y - dy * L / 2), (x + dx * L / 2, y + dy * L / 2)]
        if not _clear([(x, y), *ends], bld, road, 0.8):
            continue
        zs = [ground(*e) for e in ends]
        for (ex, ey), z in zip(ends, zs):
            m.tube("wood", [(ex, ey, z), (ex, ey, z + 2.1)], 0.045, 6, WOOD)
        zline = max(zs) + 1.9
        m.tube("wood", [(ends[0][0], ends[0][1], zline), (ends[1][0], ends[1][1], zline)], 0.008, 4, "#d8d2c4")
        for k in range(3):
            t2 = 0.25 + 0.25 * k
            px, py = ends[0][0] + (ends[1][0] - ends[0][0]) * t2, ends[0][1] + (ends[1][1] - ends[0][1]) * t2
            nx, ny = -dy * 0.55, dx * 0.55
            m.quad("fabric", (px - nx, py - ny, zline - 0.05), (px + nx, py + ny, zline - 0.05),
                   (px + nx, py + ny, zline - 1.15), (px - nx, py - ny, zline - 1.15),
                   color=FABRIC[(k + int(x)) % len(FABRIC)])

    # ---- 4. small fenced flower beds ------------------------------------------
    for x, y, rot in [(-2503.0, -1841.0, 90), (-2458.0, -1878.0, 90), (-2491.0, -1871.0, 0),
                      (-2440.0, -1878.0, 0), (-2585.0, -1868.0, 90)]:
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
            m.tube("wood", [(*p0, z + 0.02), (*p1, z + 0.02)], 0.05, 4, WOOD)
        for k in range(5):
            t = (k + 0.5) / 5
            bx, by = x + dx * (-L / 2 + L * t), y + dy * (-L / 2 + L * t)
            m.box("flat", (bx, by, z + 0.22), (0.42, 0.42, 0.30), rot=r.random() * 180,
                  color=r.choice(["#5d7a45", "#6b8452", "#77905c"]))


def place(cell):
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

    # benches: collect every spot on the verge first, then prefer the ones
    # nearest the carriageway so they line Прохлада / Грамос, not the border
    cands = []
    for gx in np.arange(-2596, -2404, 6):
        for gy in np.arange(-1996, -1804, 6):
            p = Point(gx, gy)
            if bld is not None and bld.contains(p):
                continue
            if road is not None and road.buffer(0.8).contains(p):
                continue
            if road is None or not (2.6 < road.distance(p) < 9.0):
                continue
            if not any(g.contains(p) for g in (S.get("grass"), S.get("yard")) if g is not None):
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

    # waste containers at Грамос 12 (the new 5-storey) and the Прохлада row
    for bid in ("w170846226", "w170844920"):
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
        yield "furniture/bin_steel", x + 1.5, y + 0.5, ground(x + 1.5, y + 0.5), float(rng(bid, "rot2").randrange(0, 360)), 1.0
        for k in range(2):
            bx, by = x + 2.3 + k * 0.8, y + 1.1 - k * 0.7
            yield "furniture/trashbag", bx, by, ground(bx, by), float(rng(bid, k).randrange(0, 360)), 1.0