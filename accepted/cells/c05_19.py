"""c05_19: Krasno pole 1, bl. 16/17 courtyards, the Tintyava kindergarten branch and the
old house row along Bratin dol. Worn gravel paths between the slab entrances and the
zebra crossing, a sand playground where the map says one, clothes lines and small
fenced garden plots by the houses, benches and waste containers at the block ends."""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m) ----------------------------------------------------------------
PATH_W = 1.8          # worn path
PATH_DZ = 0.085       # lies on the yard (patches <= 0.06) and over the grass (0.06)
SAND_DZ = 0.07
PAD_KERB_H = 0.12
LINE_H = 2.1          # clothes line post height
FENCE_H = 0.9         # low wire garden fence
TINTS = ("#c9c5bb", "#bfbab0", "#d2cec4")          # dusty gravel, tints only darken
FABRIC = ("#b9c2b0", "#d8ad7e", "#c3ccd2", "#cd9f7c", "#e0d8c2", "#8fa3b0")

_s = {}
def _site(cell):
    if cell not in _s:
        sf = surfaces(cell)
        bx = D.cells[cell]["bounds"]
        inner = sbox(bx[0] + 1.5, bx[1] + 1.5, bx[2] - 1.5, bx[3] - 1.5)
        keep = shapely.union_all([g for k in ("yard", "grass", "bare", "path_unpaved")
                                  if (g := sf.get(k)) is not None])
        lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - 0.1, cap_style=2)
                                  for r in R.drivable() if not r.get("tunnel") and not r.get("bridge")])
        _s[cell] = (inner, keep.difference(lane.buffer(0.5)))
    return _s[cell]

def _parts(g):
    if g.is_empty: return []
    return [q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > 3.0]

def paths(m, cell, segs, w=PATH_W, mat="gravel", dz=PATH_DZ):
    """Worn paths following the ground, only where people walk: clipped off roads,
    buildings and the paved surfaces the ground module already draws."""
    inner, keep = _site(cell)
    for a, b in segs:
        g = LineString([a, b]).buffer(w / 2, cap_style=2, join_style=2)
        for q in _parts(g.intersection(inner).intersection(keep)):
            r = rng(a[0], a[1], q.area, "path")
            m.drape(mat, q, dz, 4, r.choice(TINTS))

def z_at(x, y):
    sf = surfaces("c05_19")
    for k in ("pavement", "path_paved", "cycleway", "steps"):
        g = sf.get(k)
        if g is not None and g.covers(Point(x, y)): return float(ground(x, y)) + 0.13
    return float(ground(x, y)) + 0.06

def play_pad(m, cx, cy, w, h, rot=0.0):
    """Sand playground with a low kerb ring, on the ground."""
    a = math.radians(rot); C, S = math.cos(a), math.sin(a)
    ring = [(cx + u * C - v * S, cy + u * S + v * C) for u, v in
            ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    z = [float(ground(*p)) for p in ring]
    m.prism("kerb", ring, min(z) - 0.05, min(z) + PAD_KERB_H, top=False, color="#b6b0a4")
    m.drape("sand", Polygon(ring), SAND_DZ, 3, "#e6e2d6")

def clothesline(m, x, y, length, rot=0.0, seed="cl"):
    """Two wooden posts, a wire and a few pieces of laundry, as in every panel yard."""
    r = rng(x, y, seed)
    z = float(ground(x, y))
    a = math.radians(rot); dx, dy = math.cos(a) * length / 2, math.sin(a) * length / 2
    for s in (-1, 1):
        m.box("wood", (x + s * dx, y + s * dy, z + LINE_H / 2), (0.09, 0.09, LINE_H), rot, "#7a6a52")
    m.box("metal", (x, y, z + LINE_H - 0.05), (length, 0.014, 0.014), rot, "#4a4a48")
    for i in range(r.randrange(2, 5)):                       # laundry on the line
        t = (i + 0.5) / r.randrange(3, 6) * length - length / 2
        px, py = x + math.cos(a) * t, y + math.sin(a) * t
        wd, ht = r.uniform(0.7, 1.1), r.uniform(0.9, 1.3)
        m.box("fabric", (px, py, z + LINE_H - 0.08 - ht / 2), (wd, 0.03, ht), rot + 90, r.choice(FABRIC))

def garden_plot(m, x0, y0, x1, y1, seed):
    """Small fenced garden plot: thin posts, two wire rails, a few soil beds."""
    r = rng(x0, y0, seed)
    z = float(ground((x0 + x1) / 2, (y0 + y1) / 2))
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        L = math.dist(p, q); n = max(1, round(L / 2.2))
        for k in range(n + 1):
            t = k / n
            px, py = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            m.box("wood", (px, py, z + FENCE_H / 2), (0.06, 0.06, FENCE_H), 0, "#6f6046")
        for h in (0.45, 0.8):
            m.box("metal", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + h),
                  (L, 0.01, 0.01), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), "#55524c")
    for k in range(3):                                        # beds
        t = (k + 0.5) / 3
        bx = x0 + 0.8 + (x1 - x0 - 1.6) * t
        m.box("soil", (bx, (y0 + y1) / 2, z + 0.09), (0.9, (y1 - y0) - 1.6, 0.12), 0)

def build(cell, m, lod):
    if lod != 0: return
    # ---- worn paths people actually take
    paths(m, cell, [
        ((-703, 2296), (-697, 2306)), ((-697, 2306), (-693, 2318)),      # bl.17 -> bl.16
        ((-690, 2350), (-684, 2362)), ((-684, 2362), (-681, 2372)),      # bl.16 -> zebra
        ((-681, 2372), (-676, 2352)), ((-676, 2352), (-675.5, 2330)),    # zebra -> DG gate
        ((-702, 2255), (-690, 2252)), ((-690, 2252), (-676, 2255)),      # bl.17 -> houses
        ((-676, 2255), (-662, 2260)),
        ((-735, 2262), (-722, 2258)), ((-722, 2258), (-717, 2260)),      # service road -> bl.17 west
    ], w=2.0)
    # ---- the mapped playground by bl. 16
    play_pad(m, -717.2, 2352.9, 16, 11, rot=12)
    # ---- clothes lines: west yard by the service road and between bl.17 and the houses
    clothesline(m, -724, 2264, 6, rot=8, seed="c1")
    clothesline(m, -725, 2256.5, 6, rot=8, seed="c2")
    clothesline(m, -697, 2264, 7, rot=95, seed="c3")
    # ---- small garden plots beside the old houses (behind / west of each)
    garden_plot(m, -691, 2257, -681, 2263, "g1")
    garden_plot(m, -655, 2266, -646, 2272, "g2")
    garden_plot(m, -648, 2263, -639, 2270, "g3")

def place(cell):
    def ok(x, y):
        return not R.in_lane(x, y, 0.2)
    # playground set on the sand pad (-717.2, 2352.9)
    for n, x, y, rot in (("furniture/swing", -722, 2350.5, 20), ("furniture/slide", -712.5, 2352, 200),
                         ("furniture/climbing_frame", -720.5, 2356, 110), ("furniture/seesaw", -713, 2356.5, 20)):
        if ok(x, y): yield n, x, y, float(ground(x, y)) + SAND_DZ, rot, 0.9
    # benches: block ends, crossing, clothes lines
    for n, x, y, rot, s in (("furniture/bench_iron", -686, 2325, 160, 1.0), ("furniture/bench", -675.5, 2370, 255, 1.0),
                            ("furniture/bench_iron", -704.5, 2299, 200, 1.0), ("furniture/bench", -727, 2260.5, 95, 0.95)):
        if ok(x, y): yield n, x, y, z_at(x, y), rot, s
    # waste containers at the ends of the slabs
    for n, x, y, rot in (("furniture/container", -700.5, 2300.5, 105), ("furniture/container_green", -684.5, 2318, 105)):
        if ok(x, y): yield n, x, y, z_at(x, y), rot, 1.0
    # bike racks by the kindergarten gate and by bl.16
    for n, x, y, rot in (("furniture/bike_rack", -674, 2326, 90), ("furniture/bike_rack", -687, 2331, 100)):
        if ok(x, y): yield n, x, y, z_at(x, y), rot, 1.0