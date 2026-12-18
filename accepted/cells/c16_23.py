"""c16_23 - Centar / Vazrazhdane: the old villa fabric (1-floor houses of 1892-1950 with
deep gardens) inside the block, 6-8 floor co-op blocks of 1913-49 and post-1995 flats along
Odrin / Ovche pole / Balgarska morava, garage rows and the wide buл. Сливница in front.

What this file adds on top of the generic modules:
  - worn dirt paths from the pavements to the gates of the houses and block entrances
  - clothes lines and low wire fences in the villa gardens
  - a couple of benches by the bus stop on Сливница and under the mapped trees
  - a stone bin next to the bus stop (the stop itself has no shelter)
All heights from ground(x, y); nothing in a traffic lane or inside a building."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c16_23"
BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
OPEN = ("grass", "yard", "bare", "wood", "flowerbed", "pitch", "playground", "parking")
SOIL_TINTS = ["#c9bda2", "#bfae90", "#cfc2a8", "#c4b494"]
CLOTH = ["#dcd8ce", "#8fa3b0", "#b0563e", "#7d8b6a", "#c9b896", "#a3adc0"]


def _cls_maker(sf):
    order = BLOCK + ("pavement", "path_paved", "path_unpaved", "cycleway", "steps", "parking",
                     "pitch", "playground", "flowerbed", "wood", "grass", "bare", "industrial", "yard")

    def cls(x, y):
        pt = Point(x, y)
        for k in order:
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt):
                return k
        return None
    return cls


def _clothesline(m, x, y, ang, L, r):
    """two wooden poles, a sagging wire and a few pieces of washing"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for s in (-0.5, 0.5):
        px, py = x + ca * L * s, y + sa * L * s
        pz = float(ground(px, py))
        m.tube("wood", [(px, py, pz - 0.05), (px, py, pz + 2.1)], 0.035, 5, "#6b4a33")
    pts = []
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
        px, py = x + ca * L * (t - 0.5), y + sa * L * (t - 0.5)
        pts.append((px, py, float(ground(px, py)) + 2.05 - 0.22 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, 0.012, 4, "#43403c")
    for _ in range(r.randint(2, 4)):                                   # washing on the line
        t = r.uniform(0.12, 0.88)
        px, py = x + ca * L * (t - 0.5), y + sa * L * (t - 0.5)
        top = float(ground(px, py)) + 2.05 - 0.22 * math.sin(math.pi * t)
        w = r.uniform(0.45, 0.7); h = r.uniform(0.55, 0.85)
        m.quad("fabric", (px - ca * w / 2, py - sa * w / 2, top), (px + ca * w / 2, py + sa * w / 2, top),
               (px + ca * w / 2, py + sa * w / 2, top - h), (px - ca * w / 2, py - sa * w / 2, top - h),
               color=r.choice(CLOTH))


def _wire_fence(m, x0, y0, x1, y1):
    """low farm wire fence: steel posts every 2.5 m, two wires sagging a little"""
    L = math.dist((x0, y0), (x1, y1))
    if L < 3:
        return
    n = max(2, round(L / 2.5))
    posts = []
    for i in range(n + 1):
        t = i / n
        px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pz = float(ground(px, py))
        posts.append((px, py, pz))
        m.tube("metal_dark", [(px, py, pz - 0.05), (px, py, pz + 0.95)], 0.022, 5, "#4a4744")
    for h, rad in ((0.55, 0.008), (0.9, 0.008)):
        pts = [(px, py, pz + h - (0.05 if 0 < i < n else 0.0)) for i, (px, py, pz) in enumerate(posts)]
        m.tube("metal_dark", pts, rad, 4, "#55524e")


def build(cell, m, lod):
    if cell != CELL: return
    if lod > 0: return                                               # lod 1: nothing (budget kept for near views)
    sf = surfaces(cell)
    cls = _cls_maker(sf)
    r = rng(cell, "cell")
    box = cell_box(cell)
    step = 2

    # ---- worn dirt paths: from the pavement to the gate of every house and block
    pave = unary_union([sf[k] for k in ("pavement", "path_paved") if k in sf]) if any(k in sf for k in ("pavement", "path_paved")) else None
    n_path = 0
    if pave is not None:
        for b in sorted(D.in_cell("buildings", cell), key=lambda b: b["id"]):
            poly = Polygon(b["ring"])
            if not box.intersects(poly):
                continue
            pb, pp = nearest_points(poly, pave)
            d = math.dist((pp.x, pp.y), (pb.x, pb.y))
            if d < 2.5 or d > 42:
                continue
            rb = rng(b["id"], "path")
            # one bend so the path is not a ruler line; gates are never exactly opposite
            mx, my = (pb.x + pp.x) / 2, (pb.y + pp.y) / 2
            nx, ny = -(pp.y - pb.y), (pp.x - pb.x)
            nl = math.hypot(nx, ny) or 1.0
            j = rb.uniform(-1.6, 1.6)
            line = LineString([(pp.x, pp.y), (mx + nx / nl * j, my + ny / nl * j), (pb.x, pb.y)])
            # keep only the part over open ground, stop 0.5 m before the wall
            good = []
            for t in [i / 24 for i in range(25)]:
                q = line.interpolate(t, normalized=True)
                qx, qy = pb.x + (q.x - pb.x) * 0.98, pb.y + (q.y - pb.y) * 0.98
                c = cls(qx, qy)
                if c in OPEN or c in ("pavement", "path_paved"):
                    good.append((qx, qy))
                elif good:
                    break
            if len(good) < 4:
                continue
            path = LineString(good).buffer(rb.uniform(0.45, 0.6), cap_style=2).intersection(box)
            if path.is_empty or path.area < 1.5:
                continue
            m.drape("gravel", path, 0.08, step, r.choice(SOIL_TINTS))
            n_path += 1
            if n_path >= 40:
                break

    # ---- candidate open spots in the yards (away from buildings, lanes and paths)
    x0, y0, x1, y1 = box.bounds
    cand = []
    gy = y0 + 3
    while gy <= y1 - 3:
        gx = x0 + 3
        while gx <= x1 - 3:
            if cls(gx, gy) in ("grass", "yard", "bare") and not R.in_lane(gx, gy, 1.2):
                cand.append((gx + r.uniform(-1.2, 1.2), gy + r.uniform(-1.2, 1.2)))
            gx += 5
        gy += 5
    r.shuffle(cand)

    taken = []

    def free(px, py, rad):
        if not box.buffer(-1).covers(Point(px, py)):
            return False
        if cls(px, py) not in ("grass", "yard", "bare"):
            return False
        if R.in_lane(px, py, 1.0):
            return False
        return all(math.dist((px, py), q) > rad for q in taken)

    # ---- clothes lines in the villa gardens between the houses
    n = 0
    for (px, py) in cand:
        if n >= 7:
            break
        L = r.uniform(5.0, 8.0)
        ang = r.uniform(0, 180)
        ok = True
        for t in (-0.5, -0.25, 0, 0.25, 0.5):
            qx, qy = px + math.cos(math.radians(ang)) * L * t, py + math.sin(math.radians(ang)) * L * t
            if not free(qx, qy, 0.0):
                ok = False
                break
        if not ok:
            continue
        _clothesline(m, px, py, ang, L, r)
        taken.append((px, py))
        n += 1

    # ---- low wire fences around a few front gardens (parallel to the street)
    n = 0
    for (px, py) in cand:
        if n >= 4:
            break
        if not free(px, py, 6.0):
            continue
        ang = r.uniform(0, 180); L = r.uniform(9.0, 16.0)
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        ok = all(free(px + ca * L * t, py + sa * L * t, 0.0) for t in (-0.5, -0.25, 0, 0.25, 0.5))
        if not ok:
            continue
        _wire_fence(m, px - ca * L / 2, py - sa * L / 2, px + ca * L / 2, py + sa * L / 2)
        for t in (-0.5, -0.25, 0, 0.25, 0.5):
            taken.append((px + ca * L * t, py + sa * L * t))
        n += 1


def place(cell):
    if cell != CELL: return
    sf = surfaces(cell)
    cls = _cls_maker(sf)
    r = rng(cell, "place")
    box = cell_box(cell)

    def z_at(px, py):
        c = cls(px, py)
        return float(ground(px, py)) + (0.13 if c in ("pavement", "path_paved", "cycleway") else 0.06)

    def ok_spot(px, py, kinds, rad=0.8):
        if not box.buffer(-2).covers(Point(px, py)):
            return False
        if cls(px, py) not in kinds:
            return False
        return not R.in_lane(px, py, rad)

    # ---- benches by the bus stop on buл. Сливница (the stop itself has no shelter)
    bx, by = 1542.7, 3146.6                                     # the pavement strip south of the road
    for dx, kind in ((4.5, "furniture/bench"), (8.0, "furniture/bench_iron")):
        px, py = bx + dx, by
        if ok_spot(px, py, ("pavement", "path_paved")):
            yield kind, px, py, z_at(px, py), r.uniform(170, 190), r.uniform(0.95, 1.02)
    # a stone bin beside the stop, out of the boarding spot
    px, py = bx - 3.0, by
    if ok_spot(px, py, ("pavement",), 0.5):
        yield "furniture/bin_stone", px, py, z_at(px, py), r.uniform(0, 360), 1.0

    # ---- benches under some of the mapped trees, facing away from the trunk
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == CELL]
    r.shuffle(trees)
    n = 0
    for p in trees:
        if n >= 6:
            break
        tx, ty = p["x"], p["y"]
        ang = r.uniform(0, 360)
        px, py = tx + math.cos(math.radians(ang)) * 1.7, ty + math.sin(math.radians(ang)) * 1.7
        if not ok_spot(px, py, ("grass", "yard", "wood", "bare", "pavement", "path_paved"), 0.8):
            continue
        rot = math.degrees(math.atan2(ty - py, tx - px)) + 180
        yield "furniture/bench" if r.random() < 0.6 else "furniture/bench_iron", px, py, z_at(px, py), rot + r.uniform(-8, 8), r.uniform(0.92, 1.05)
        n += 1