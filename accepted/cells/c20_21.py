"""Cell c20_21 - Vazrazhdane East, centre Sofia. All low-rise: 1900-1940 villas, 3-5 floor
brick and co-op blocks, workshops with dirty yards. The buildings come from the archetypes;
this file adds the ground life that makes the yards read as lived-in: worn dirt paths across
the big yards, low yard and garden fences, clothes lines, two small fenced kitchen gardens
and a transformer kiosk in the enclosed pocket. Every piece is validated at build time
against the traffic lanes and the building footprints and skipped when it does not fit.

lod 0: paths, fences, clothes lines, gardens, kiosk.  lod 1: paths only (2500 tri budget).
place(): benches under the street trees, shrubs, a bike rack by the school bus stop,
a postbox near the Tsar Simeon junction.
"""
import math
from shapely.geometry import Polygon, LineString, Point, box
from ks import D, ground, rng, surfaces, Wall, Opening

# ------------------------------------------------------------------ named sizes
PATH_DZ = 0.075         # worn path just above the yard patches (0.045-0.06) and the aprons (0.08)
PATH_STEP = 5.0         # drape triangulation step, lod 0
PATH_STEP_FAR = 14.0    # lod 1
FENCE_H = 1.05          # yard rail fence height
PICKET_H = 1.15         # garden picket fence height
POST_STEP = 2.1         # fence post spacing
CLOTHES_H = 1.8         # clothes line height
KIOSK = (2.1, 1.6, 2.35)   # transformer kiosk: length, depth, height
# the soil texture is russet underneath; cool tints (as the ground terrain uses) keep it a
# dusty grey earth instead of saturated orange-brown
SOIL_TINT = "#a0b8cc"
MUD_TINT = "#94aac0"
BED_TINT = "#98aec2"
GRAVEL_TINT = "#d8d6d0"

# worn paths: (x1, y1, x2, y2, width) - corridors across the big yards towards the street gaps.
# Every line was checked against the eroded open-ground corridors (see the scan scripts).
PATHS = [
    (2212, 2712, 2252, 2712, 2.0),      # SW block: W-E corridor between the workshops
    (2238, 2686, 2238, 2736, 1.8),      # SW block: N-S corridor
    (2240, 2663.5, 2264, 2663.5, 1.6),  # SW block: south corridor towards Balkan
    (2340, 2604, 2340, 2656, 2.0),      # S block: N-S between the blocks
    (2317, 2610.5, 2350, 2610.5, 1.6),  # S block: W-E towards Chiprovtsi
    (2328, 2720, 2356, 2720, 1.6),      # central block: W-E corridor
    (2352, 2762, 2392, 2762, 1.8),      # NE yard: E-W towards Miladinovi
    (2366.5, 2742, 2366.5, 2774, 1.6),  # NE yard: N-S corridor
]
MUD = [(2238, 2712, 2.6, 1.4), (2340, 2611, 2.4, 1.4), (2366.5, 2762, 2.4, 1.4),
       (2352, 2720, 2.2, 1.3)]
# fence candidates: (x1, y1, x2, y2, kind)  "rail" = posts + two rails, "picket" = garden fence
FENCES = [
    (2224, 2663.5, 2248, 2663.5, "rail"),    # SW block: workshop yard edge
    (2265.5, 2680, 2265.5, 2704, "picket"),  # SW block: along the block side
    (2344, 2633.5, 2368, 2633.5, "rail"),    # S block: yard edge
    (2360, 2678.3, 2388, 2678.3, "picket"),  # central block: garden fence towards the yard
    (2306.6, 2777, 2306.6, 2794, "rail"),    # NW strip: towards the bus stop
]
# clothes lines: (x1, y1, x2, y2)
LINES = [
    (2240, 2700, 2240, 2707),
    (2330, 2726, 2337, 2726),
    (2347, 2640, 2354, 2637),
]
# kitchen gardens: rectangle (x0, y0, x1, y1) - fenced, with soil beds inside
GARDENS = [
    (2307.6, 2613.7, 2321.6, 2621.7),     # S block, back towards Chiprovtsi
    (2348.8, 2681.5, 2358.8, 2688.5),     # central block yard
]
KIOSK_AT = (2261.0, 2706.0, 200.0)        # x, y, door direction (deg, CCW from east)
BENCHES = [                               # under the street trees, facing into the yard
    (2264.6, 2727.3, 250.0),
    (2279.6, 2718.6, 200.0),
    (2342.8, 2655.6, 320.0),
]
SHRUBS = [                                # garden corners and by the kiosk
    (2309.0, 2615.0), (2320.2, 2620.3),
    (2350.0, 2682.8), (2357.6, 2687.2),
    (2263.2, 2708.6),
]

_cache = {}


def _data(cell):
    """Everything the validators need, computed once per cell."""
    if cell in _cache: return _cache[cell]
    from ks import roads as RO
    bx = D.cells[cell]["bounds"]
    cb = box(*bx)
    sf = surfaces(cell)
    # every building that touches this cell or comes within 5 m of it
    near = cb.buffer(5.0)
    bld = [b.poly() for b in D.buildings if b.poly().intersects(near)]
    open_g = None
    for k in ("yard", "grass", "bare"):
        g = sf.get(k)
        if g is not None: open_g = g if open_g is None else open_g.union(g)
    for k in ("carriageway", "tram_bed", "pavement", "path_paved", "path_unpaved", "parking"):
        g = sf.get(k)
        if g is not None and open_g is not None: open_g = open_g.difference(g)
    d = dict(bx=bx, bld=bld, open=open_g, cls=sf, lane=RO.in_lane,
             cb=cb, inner=cb.buffer(-1.0), aprons=None, bbuf={})
    # paths and beds must keep clear of the 0.7 m concrete apron the terrain lays round buildings
    import shapely
    d["aprons"] = shapely.union_all([b.buffer(0.85) for b in bld]) if bld else Polygon()
    from shapely import prepare
    prepare(d["open"]); prepare(d["inner"]); prepare(d["aprons"])
    d["openp"] = d["open"].buffer(0.05); prepare(d["openp"])
    allb = shapely.union_all(bld) if bld else Polygon()
    for pad in (0.0, 0.1, 0.15, 0.2):               # precomputed building masks per pad
        g = allb.buffer(pad) if not allb.is_empty else Polygon()
        prepare(g); d["bbuf"][pad] = g
    _cache[cell] = d
    return d


def _free(x, y, d, pad=0.0, ground_ok=True):
    """A point is usable: inside the cell, out of the traffic lane, outside every building.
    ground_ok: also require open ground (yard/grass/bare), not pavement."""
    p = Point(x, y)
    if not d["inner"].contains(p): return False
    if d["lane"](x, y, 0.35): return False
    if d["bbuf"].get(pad, d["bbuf"][0.0]).contains(p): return False
    if ground_ok:
        return bool(d["openp"].contains(p))
    return True


def _surface_z(x, y, d):
    """z a prop stands at: ground + the dz of the surface class under it."""
    z = ground(x, y); p = Point(x, y)
    for k, add in (("pavement", 0.13), ("path_paved", 0.13), ("cycleway", 0.13), ("steps", 0.13)):
        g = d["cls"].get(k)
        if g is not None and g.contains(p): return z + add
    return z + 0.06


def np_lerp(p, q, t):
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


# ------------------------------------------------------------------ pieces
def _paths(m, cell, d, lod):
    """Worn dirt paths: corridor buffers clipped to the open ground (and clear of the
    building aprons), draped just above it."""
    g = None
    for x1, y1, x2, y2, w in PATHS:
        c = LineString([(x1, y1), (x2, y2)]).buffer(w / 2, cap_style=2)
        g = c if g is None else g.union(c)
    g = g.intersection(d["open"]).difference(d["aprons"])
    if g.is_empty: return
    m.drape("soil", g, PATH_DZ, PATH_STEP if lod == 0 else PATH_STEP_FAR, SOIL_TINT)
    if lod == 0:   # darker mud where the paths cross the yard corners
        for x, y, w, h in MUD:
            if not _free(x, y, d, 0.2): continue
            q = box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
            q = q.intersection(d["open"]).difference(d["aprons"])
            if not q.is_empty and q.area > 1:
                m.drape("soil", q, PATH_DZ + 0.012, 2.0, MUD_TINT)


def _rail(m, pts, zs, v, th, color):
    """Horizontal rails segment by segment so they follow the terrain between the posts."""
    for (p0, p1, z0, z1) in zip(pts, pts[1:], zs, zs[1:]):
        L = math.dist(p0, p1)
        if L < 0.05: continue
        ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
        m.box("metal_dark", ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (z0 + z1) / 2 + v),
              (L + 0.03, th, th), ang, color, bottom=False)


def _fence(m, cell, d, p, q, kind):
    """One fence run, validated point by point; skipped entirely when any sample fails."""
    L = math.dist(p, q)
    if L < 1.2: return
    n = max(2, int(round(L / 0.5)))
    pts = [np_lerp(p, q, i / n) for i in range(n + 1)]
    if not all(_free(x, y, d, 0.15) for x, y in pts): return
    r = rng(cell, "fence", round(p[0]), round(p[1]))
    zs = [ground(x, y) for x, y in pts]
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    if kind == "picket":
        h = PICKET_H + r.uniform(-0.05, 0.05)
        k = max(1, int(round(L / POST_STEP)))
        for i in range(k + 1):                      # posts every ~2 m
            x, y = np_lerp(p, q, i / k)
            m.box("wood", (x, y, ground(x, y) + h / 2 - 0.1), (0.09, 0.09, h + 0.2), ang, "#8a7355", bottom=False)
        # two rails, segment by segment over the validated samples
        for v in (0.3, h - 0.2):
            _rail(m, pts, zs, v, 0.07, "#93805f")
        npk = max(2, int(L / 0.24))                 # close pickets
        for i in range(npk + 1):
            t = (i + 0.5) / (npk + 1); x, y = np_lerp(p, q, t)
            c = r.choice(["#9c8a68", "#8f7d5e", "#a5946f", "#87755a"])
            m.box("wood", (x, y, ground(x, y) + h / 2 - 0.12), (0.11, 0.035, h + 0.1), ang + 90, c, bottom=False)
    else:
        h = FENCE_H + r.uniform(-0.04, 0.06)
        conc = r.random() < 0.4                     # concrete posts instead of wood, some runs
        k = max(1, int(round(L / POST_STEP)))
        for i in range(k + 1):
            x, y = np_lerp(p, q, i / k)
            m.box("concrete" if conc else "wood", (x, y, ground(x, y) + h / 2 - 0.15),
                  (0.12, 0.12, h + 0.3), ang, "#a09c92" if conc else "#7d6a4e", bottom=False)
        for v in (0.45, h - 0.12):
            _rail(m, pts, zs, v, 0.06, "#565a5c")


def _clothesline(m, cell, d, p, q):
    L = math.dist(p, q)
    if L < 3: return
    n = max(2, int(round(L / 0.5)))
    pts = [np_lerp(p, q, i / n) for i in range(n + 1)]
    if not all(_free(x, y, d, 0.2) for x, y in pts): return
    r = rng(cell, "line", round(p[0]), round(p[1]))
    za, zb = ground(*p), ground(*q)
    for (x, y, zz) in ((p[0], p[1], za), (q[0], q[1], zb)):
        m.tube("wood", [(x, y, zz - 0.1), (x, y, zz + CLOTHES_H)], 0.045, 5, "#8a7355")
    m.tube("metal_dark", [(p[0], p[1], za + CLOTHES_H), (q[0], q[1], zb + CLOTHES_H)], 0.008, 4, "#6a6d66")
    k = r.randint(2, 3)
    cols = ["#b8c4cc", "#cfc8bc", "#c9b0ac", "#aebfae", "#b9c0cd"]
    ang = math.atan2(q[1] - p[1], q[0] - p[0])
    for i in range(k):
        t = min(0.92, max(0.08, (i + 1) / (k + 1) + r.uniform(-0.06, 0.06)))
        x, y = np_lerp(p, q, t); zz = za + (zb - za) * t + CLOTHES_H
        w = r.uniform(0.7, 1.1); h = r.uniform(0.8, 1.2)
        dx, dy = math.cos(ang) * w / 2, math.sin(ang) * w / 2
        m.quad("fabric", (x - dx, y - dy, zz), (x + dx, y + dy, zz),
               (x + dx, y + dy, zz - h), (x - dx, y - dy, zz - h), r.choice(cols))


def _garden(m, cell, d, rect):
    """A small fenced kitchen garden: picket fence with a gate gap on the south side,
    three raised soil beds with wood edging, ground plants in two corners."""
    x0, y0, x1, y1 = rect
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    pts = []
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        n = max(2, int(math.dist(p, q) / 0.5))
        pts += [np_lerp(p, q, j / n) for j in range(n)]
    if not all(_free(x, y, d, 0.2) for x, y in pts): return
    r = rng(cell, "garden", round(x0), round(y0))
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        if i == 0:                                  # south side: 1.2 m gate gap in the middle
            gt = 0.6 / math.dist(p, q)
            _fence(m, cell, d, p, np_lerp(p, q, 0.5 - gt), "picket")
            _fence(m, cell, d, np_lerp(p, q, 0.5 + gt), q, "picket")
        else:
            _fence(m, cell, d, p, q, "picket")
    for k in range(3):                              # raised beds along the garden
        v = y0 + 1.3 + k * (y1 - y0 - 2.6) / 2.0
        bw = 0.9
        bed = box(x0 + 1.2, v - bw / 2, x1 - 1.2, v + bw / 2).intersection(box(x0, y0, x1, y1).buffer(-0.6))
        if bed.is_empty or bed.area < 2: continue
        m.drape("soil", bed, 0.16, 1.5, BED_TINT)
        for s in (-1, 1):                           # wood edging on the long sides
            m.box("wood", ((x0 + x1) / 2, v + s * bw / 2, ground(x0, v) + 0.10),
                  (x1 - x0 - 2.4, 0.06, 0.24), 0, "#7d6a4e", bottom=False)
    for (sx, sy) in ((x0 + 1.0, y1 - 1.0), (x1 - 1.0, y0 + 1.0)):   # ground plants
        if _free(sx, sy, d, 0.2):
            m.drape("leaves_ground", Point(sx, sy).buffer(r.uniform(0.5, 0.8)), 0.09, 1.0, "#7d9464")


def _kiosk(m, cell, d):
    """Transformer kiosk (TP): plastered box, louvre steel door, warning sign, gravel pad."""
    x, y, door_deg = KIOSK_AT
    L, W, H = KIOSK
    a = math.radians(door_deg); ca, sa = math.cos(a), math.sin(a)
    ring = [(x + u * ca - v * sa, y + u * sa + v * ca)
            for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
    if not all(_free(cx, cy, d, 0.1) for cx, cy in ring):
        return
    zg = ground(x, y)
    pad = Point(x, y).buffer(1.5, quad_segs=8).intersection(d["open"])
    if not pad.is_empty:
        m.drape("gravel", pad, 0.05, 2.0, GRAVEL_TINT)
    col = "#c6c4b6"
    for i in range(4):
        w = Wall(ring[i], ring[(i + 1) % 4], zg - 0.1, zg + H)
        if w.L < 0.4: continue
        if i == 0:                                  # front wall: louvre door + warning sign
            wd = min(1.5, w.L - 0.7); u = (w.L - wd) / 2; h = min(2.0, H - 0.4)
            m.wall("plaster", w, [Opening(u, 0.1, wd, h, 0.15)], col)
            m.block("concrete", w, u - 0.1, 0.08, wd + 0.2, 0.12, -0.14, 0.02, "#8f8b81")   # surround
            m.panel("metal", w, u, 0.1, wd, h, -0.1, "#66716d")
            nsl = max(4, int(h / 0.26))
            for j in range(nsl):                    # louvre slats
                m.block("metal_dark", w, u + 0.05, 0.2 + j * h / nsl, wd - 0.1, h / nsl * 0.55,
                        -0.09, 0.02, "#4c544f" if j % 2 else "#5d6660")
            su = u + wd + 0.35
            if su + 0.5 < w.L:                      # yellow warning triangle with a bolt
                m.tri("sign", [w.at(su, 1.15, 0.04), w.at(su + 0.5, 1.15, 0.04), w.at(su + 0.25, 1.6, 0.04)], None, "#d8b52a")
                m.quad("metal_dark", w.at(su + 0.24, 1.24, 0.05), w.at(su + 0.30, 1.24, 0.05),
                       w.at(su + 0.22, 1.5, 0.05), w.at(su + 0.27, 1.5, 0.05), color="#2c2c2c")
        else:
            m.wall("plaster", w, [], col)
    m.polygon("roof_bitumen", ring, zg + H, color="#8b8a86")
    for i in range(4):                              # low parapet cap
        w = Wall(ring[i], ring[(i + 1) % 4], zg + H, zg + H + 0.18)
        if w.L > 0.3:
            m.block("plaster", w, 0, 0, w.L, 0.18, -0.02, 0.14, "#cfccbe")


# ------------------------------------------------------------------ contract
def build(cell, m, lod):
    d = _data(cell)
    _paths(m, cell, d, lod)
    if lod > 0: return          # lod 1: paths only
    for x1, y1, x2, y2, kind in FENCES:
        _fence(m, cell, d, (x1, y1), (x2, y2), kind)
    for x1, y1, x2, y2 in LINES:
        _clothesline(m, cell, d, (x1, y1), (x2, y2))
    for rect in GARDENS:
        _garden(m, cell, d, rect)
    _kiosk(m, cell, d)


def place(cell):
    d = _data(cell)
    for x, y, rot in BENCHES:
        if _free(x, y, d, 0.1):
            yield "furniture/bench", x, y, _surface_z(x, y, d), rot, 1.0
    for x, y in SHRUBS:
        if _free(x, y, d, 0.1):
            yield "trees/shrub", x, y, _surface_z(x, y, d), 0.0, 0.9
    bx, by = 2310.3, 2788.0                          # bike rack by the school bus stop
    if _free(bx, by, d, 0.1, ground_ok=False):
        yield "furniture/bike_rack", bx, by, _surface_z(bx, by, d), 90.0, 1.0
    px, py = 2318.0, 2738.0                          # postbox at the Tsar Simeon junction
    if _free(px, py, d, 0.1, ground_ok=False):
        yield "furniture/postbox", px, py, _surface_z(px, py, d), 167.0, 1.0