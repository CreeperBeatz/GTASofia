"""c23_22 - centre Sofia, "Vazrazhdane East": the Maria Luiza tram avenue with its
median, the sett street Pop Bogomil, 1930s plaster blocks with shopfronts, and the
last old-house court (behind Lidl) with garages, clotheslines and worn dirt paths.

Details added here (nothing arch/brick can know):
  * cafe terraces on the pavement (Shawarma on Pop Bogomil, Fantastic Food and
    cafe "1920" by Love Bridge square): round tables, plastic chairs, parasols
  * worn dirt paths through the old-house court and along the west lawn
  * clotheslines with faded laundry in the court
  * a low metal yard fence along the court's south edge
  * planters flanking two cafe entrances
  * benches and a bin near the tram stops and the square (place())
"""
import math
import numpy as np
from shapely.geometry import Point, LineString
from ks import Mesh, ground, rng, surfaces, D
from ks import roads

# ---------------------------------------------------------------- constants
PAV = ("pavement", "path_paved")        # surface classes a person can stand on
PAV_DZ = 0.13                           # top of the pavement above terrain
YARD_DZ = 0.06
PATH_DZ = 0.10                          # worn dirt path, a few cm above the yard
TABLE_R = 0.36                          # round cafe table
TABLE_H = 0.74
CHAIR_W = 0.42
PARASOL_R = 1.05
PARASOL_H = 2.25
LINE_H = 2.25                           # clothesline posts
FENCE_H = 1.15
FENCE_POST_STEP = 2.4
PLANTER = (1.15, 0.45, 0.42)            # length, width, height
FABRICS = ("#b9c0c6", "#cfc4b2", "#a8b3ad", "#c9b7b0", "#b5b9a8", "#d3cec2")   # faded laundry
PARASOLS = ("#a8574d", "#cbb9a0", "#7d8a80")                                    # dusty red / cream / green
TRASH = "#8f9294"


# ---------------------------------------------------------------- helpers (standalone; copied, not imported)
def _pav_cache(cell):
    sf = surfaces(cell)
    polys = [g for k in PAV for g in getattr(sf.get(k), "geoms", [sf.get(k)]) if g is not None and not g.is_empty]
    kinds = {k: sf.get(k) for k in ("building", "yard", "grass")}
    return polys, kinds


def _on(kinds, key, x, y):
    g = kinds.get(key)
    return bool(g is not None and g.contains(Point(x, y)))


def _free(polys, x, y, margin=0.15):
    """On pavement (a little shrunk) and out of the traffic lanes."""
    p = Point(x, y)
    if not any(g.contains(p) for g in polys): return False
    return not roads.in_lane(x, y, margin)


def _ring_spots(bid, off, kinds, step=1.2):
    """Points `off` metres outside every wall of a building that stand on the pavement."""
    b = next((x for x in D.buildings if x["id"] == bid), None)
    if b is None: return []
    ring = b["ring"]; n = len(ring); out = []
    for i in range(n):
        p = np.array(ring[i]); q = np.array(ring[(i + 1) % n])
        L = float(np.hypot(*(q - p)))
        if L < 2.0: continue
        u = (q - p) / L; nrm = np.array([u[1], -u[0]])            # outward for a CCW ring
        for s in np.arange(0.8, L - 0.6, step):
            pt = p + u * s + nrm * off
            if not _on(kinds, "building", *pt):
                out.append((i, float(s), float(pt[0]), float(pt[1])))
    return out


def _spread(spots, n, sep=2.6):
    """n spots along the wall, at least `sep` apart, evenly-ish spread."""
    if not spots: return []
    spots = sorted(spots, key=lambda t: (t[0], t[1]))
    if len(spots) <= n: return spots
    idx = [round(t * (len(spots) - 1)) for t in np.linspace(0, 1, n)]
    out, seen = [], set()
    for i in idx:
        if i in seen: continue
        seen.add(i); out.append(spots[i])
    # keep them apart
    keep = []
    for s in out:
        if all(math.hypot(s[2] - t[2], s[3] - t[3]) > sep for t in keep): keep.append(s)
    return keep


def _near_pav(polys, kinds, x, y, rmax=7.0, step=0.6, clear=1.4):
    """Nearest pavement point to (x, y) within rmax, at least `clear` from taken points."""
    best = None
    for rr in np.arange(1.0, rmax, step):
        for a in np.arange(0, 2 * math.pi, 2 * math.pi / max(8, rr * 6)):
            xx, yy = x + rr * math.cos(a), y + rr * math.sin(a)
            if _free(polys, xx, yy) and not _on(kinds, "building", xx, yy):
                d = math.hypot(xx - x, yy - y)
                if best is None or d < best[0]: best = (d, xx, yy)
        if best: break
    return best


# ---------------------------------------------------------------- small furniture builders
def _table(m, x, y, z, rot, r):
    m.prism("plastic", [(x + r * math.cos(a), y + r * math.sin(a)) for a in np.arange(0, 2 * math.pi, math.pi / 4)],
            z + TABLE_H - 0.04, z + TABLE_H, color="#d9d4c6")
    m.tube("metal_dark", [(x, y, z + 0.03), (x, y, z + TABLE_H - 0.04)], 0.045, sides=6)
    m.prism("metal_dark", [(x + 0.22 * math.cos(a), y + 0.22 * math.sin(a)) for a in np.arange(0, 2 * math.pi, math.pi / 3)],
            z + 0.01, z + 0.05)


def _chair(m, x, y, z, toward):
    """One plastic chair, seat facing `toward` (radians)."""
    c, s = math.cos(toward), math.sin(toward)
    def P(u, v): return (x + u * c - v * s, y + u * s + v * c)
    col = "#7d8a80"
    m.box("plastic", (*P(0, 0), z + 0.44), (CHAIR_W, CHAIR_W, 0.05), rot=math.degrees(toward), color=col)
    m.box("plastic", (*P(-CHAIR_W / 2 + 0.03, 0), z + 0.66), (0.06, CHAIR_W - 0.04, 0.40), rot=math.degrees(toward), color=col)
    for v in (-1, 1):
        m.box("plastic", (*P(0, v * (CHAIR_W / 2 - 0.03)), z + 0.22), (CHAIR_W - 0.1, 0.05, 0.44), rot=math.degrees(toward), color=col)


def _parasol(m, x, y, z, col):
    m.tube("wood", [(x, y, z + 0.02), (x, y, z + PARASOL_H)], 0.03, sides=6)
    ring = [(x + PARASOL_R * math.cos(a), y + PARASOL_R * math.sin(a)) for a in np.arange(0, 2 * math.pi, math.pi / 4) + math.pi / 8]
    m.prism("fabric", ring, z + PARASOL_H - 0.10, z + PARASOL_H, color=col)


def _terrace(m, bid, n, polys, kinds, r):
    """Cafe tables with chairs and parasols on the pavement outside one building."""
    spots = _spread(_ring_spots(bid, 1.7, kinds), n)
    for k, (_ei, _s, x, y) in enumerate(spots):
        z = ground(x, y)
        if z < PAV_DZ - 0.02: z = PAV_DZ
        _table(m, x, y, z, r.uniform(0, 6.28), TABLE_R)
        a0 = r.uniform(0, 2 * math.pi)
        for j in range(2):
            a = a0 + j * math.pi + r.uniform(-0.4, 0.4)
            cx, cy = x + 0.85 * math.cos(a), y + 0.85 * math.sin(a)
            if _on(kinds, "building", cx, cy): continue
            _chair(m, cx, cy, z, a + math.pi)
        if r.random() < 0.75:
            _parasol(m, x, y, z, PARASOLS[k % len(PARASOLS)])


def _clothesline(m, p, q, z0, z1, r):
    """Two wooden posts with a sagging line and a few pieces of laundry between."""
    for (x, y) in (p, q):
        m.tube("wood", [(x, y, z0), (x, y, z0 + LINE_H)], 0.04, sides=6)
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z0 + LINE_H - 0.18)
    pts = [(p[0], p[1], z0 + LINE_H), mid, (q[0], q[1], z0 + LINE_H)]
    m.tube("metal_dark", pts, 0.012, sides=4, caps=False)
    for t in np.arange(0.18, 0.9, 0.2):
        if r.random() < 0.3: continue
        x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
        zz = z0 + LINE_H - 0.18 * (1 - abs(2 * t - 1))
        w = 0.34 if r.random() < 0.5 else 0.5; h = 0.55 + 0.35 * r.random()
        m.quad("fabric", (x - w / 2, y, zz), (x + w / 2, y, zz), (x + w / 2, y, zz - h), (x - w / 2, y, zz - h),
               color=r.choice(FABRICS))


def _fence(m, p, q, z, kinds=None):
    """Low metal yard fence: square posts and two rails. Stops before a building."""
    if kinds is not None:                                   # clip the run at the first building
        n = max(2, int(math.hypot(q[0] - p[0], q[1] - p[1]) * 2))
        last = 0.0
        for i in range(1, n + 1):
            t = i / n
            if _on(kinds, "building", p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t):
                q = (p[0] + (q[0] - p[0]) * last, p[1] + (q[1] - p[1]) * last); break
            last = t
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    if L < 1.5: return
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    n = max(1, int(L // FENCE_POST_STEP))
    for i in range(n + 1):
        t = i / n
        m.box("metal_dark", (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z + FENCE_H / 2),
              (0.07, 0.07, FENCE_H), rot=ang, color="#6a6e70")
    for h in (0.35, FENCE_H - 0.08):
        m.box("metal_dark", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + h),
              (L, 0.045, 0.05), rot=ang, color="#6a6e70")


def _planter(m, x, y, z, rot):
    L, W, H = PLANTER
    m.box("concrete", (x, y, z + H / 2), (L, W, H), rot=rot, color="#b9b4a6")
    m.box("hedge", (x, y, z + H + 0.10), (L - 0.12, W - 0.12, 0.26), rot=rot, color="#5f7050")


def _path(m, pts, width, dz, step):
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=2)
    m.drape("soil", g, dz, step=step)


# ---------------------------------------------------------------- cell build
def build(cell, m, lod):
    r = rng(cell, "details")
    polys, kinds = _pav_cache(cell)

    if lod == 0:
        # --- cafe terraces on the pavement
        _terrace(m, "w305333837", 3, polys, kinds, r)          # shavarma on Pop Bogomil
        _terrace(m, "w305324546", 2, polys, kinds, r)          # Fantastic Food / cafe by the square
        _terrace(m, "w305333839", 2, polys, kinds, r)          # cafe 1920 at Love Bridge square

        # --- worn dirt paths through the old-house court (behind Lidl)
        _path(m, [(2911, 2917), (2918, 2922), (2926, 2926), (2934, 2930), (2941, 2933), (2950, 2937), (2958, 2941)], 1.6, PATH_DZ, 2.5)
        _path(m, [(2926, 2926), (2930, 2920), (2936, 2918)], 1.2, PATH_DZ, 2.5)
        _path(m, [(2941, 2933), (2944, 2939), (2950, 2943)], 1.2, PATH_DZ, 2.5)
        # --- and along the west lawn between the old houses
        _path(m, [(2806, 2854), (2807, 2862), (2806, 2872), (2809, 2882), (2811, 2890)], 1.1, PATH_DZ, 2.5)

        # --- clotheslines in the court (posts stand on the yard, away from lanes)
        for p, q in (((2924.0, 2931.5), (2933.0, 2930.0)),
                     ((2936.5, 2936.5), (2943.5, 2938.0)),
                     ((2918.5, 2922.5), (2926.0, 2921.0))):
            if all(not _on(kinds, "building", *pt) for pt in (p, q)) and not roads.in_lane(*p) and not roads.in_lane(*q):
                _clothesline(m, p, q, ground(*p) + YARD_DZ, ground(*q) + YARD_DZ, r)

        # --- low yard fence along the court's south edge
        fp, fq = (2912.0, 2918.4), (2933.0, 2917.2)
        if not roads.in_lane(*fp) and not roads.in_lane(*fq):
            _fence(m, fp, fq, ground(*fp) + YARD_DZ, kinds)

        # --- planters flanking the two big cafe entrances
        for x, y, rot in ((2871.9, 2982.6, 90), (2871.9, 2985.6, 90), (2896.4, 2990.0, 0)):
            if _free(polys, x, y):
                _planter(m, x, y, ground(x, y), rot)
    else:
        # far view: only the worn paths survive
        _path(m, [(2911, 2917), (2918, 2922), (2926, 2926), (2934, 2930), (2941, 2933), (2950, 2937), (2958, 2941)], 1.6, PATH_DZ, 4.0)
        _path(m, [(2806, 2854), (2807, 2862), (2806, 2872), (2809, 2882), (2811, 2890)], 1.1, PATH_DZ, 4.0)


# ---------------------------------------------------------------- placed props
def place(cell):
    polys, kinds = _pav_cache(cell)
    taken = []

    def give(name, x, y, rot=0.0, k=1.0):
        if not _free(polys, x, y, 0.2) or _on(kinds, "building", x, y): return
        if any(math.hypot(x - tx, y - ty) < 1.3 for tx, ty in taken): return
        taken.append((x, y))
        yield_ = None
        return name, x, y, ground(x, y) + PAV_DZ, rot, k

    # --- benches by the two tram stops ("пл. Лъвов мост") and on the square
    for sx, sy in ((2874, 2944), (2887, 2989), (2872.5, 2984.0), (2895.0, 2990.5)):
        hit = _near_pav(polys, kinds, sx, sy)
        if not hit: continue
        _, x, y = hit
        # face the tram line / road: away from the stop point
        rot = math.degrees(math.atan2(sy - y, sx - x)) + 180
        g = give("furniture/bench_iron", x, y, rot, 0.95 + 0.1 * rng(x, y, "bench").random())
        if g: yield g

    # --- a bin where the shavarma terrace is, a bike rack at the north stop
    hit = _near_pav(polys, kinds, 2893.5, 2916.0)
    if hit:
        g = give("furniture/bin_steel", hit[1], hit[2], rng(hit[1], hit[2], "bin").uniform(0, 360))
        if g: yield g
    hit = _near_pav(polys, kinds, 2895.8, 2987.5)
    if hit:
        g = give("furniture/bike_rack", hit[1], hit[2], 90.0)
        if g: yield g