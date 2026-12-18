"""c24_22 — Centre, Vazrazhdane East: streets and courtyards.

The cell is an old central quarter: pre-war low houses, 4-7 floor co-op blocks and
2000s flats around four quiet courts, plus the campus of the tourism gymnasium along
bul. Сливница. The generic modules draw the streets; this file fills what they leave
empty: worn dirt paths where people actually walk, a fenced kitchen garden, clothes
lines, flower beds at the school, a mural on Бачо Киро 53, benches, bins and the
waste-container groups on the pavements.

Only lod 0 gets geometry (lod 1: none). Everything stands on ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces, Mesh, Wall
from ks import roads as R

CELL = "c24_22"

# ---- sizes (m) ------------------------------------------------------------------
PATH_W = 1.8           # worn courtyard / schoolyard path width
PATH_DZ = 0.085        # dirt of a worn path above the terrain (yard/grass sit at .06)
POLE_H = 2.3           # clothes-line poles
FENCE_H = 1.1          # low wire fence around the kitchen garden
MURAL = (2.45, 3.35)   # frieze band bottom / top above the pavement


# ---- small helpers (kept in this file: cell files stand alone) ------------------
def _cls_at(sf, x, y):
    for k in ("building", "carriageway", "pavement", "pitch", "grass", "yard", "water", "path_paved", "path_unpaved"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)): return k
    return "yard"


def _path(m, pts, w=PATH_W, mat="soil", tint=None, dz=PATH_DZ):
    """A worn path: polyline buffered flat and draped on the terrain."""
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step=2.0, color=tint)


def _bed(m, cx, cy, a, b, dz=0.10):
    """An oval flower bed: soil inside, a low kerb ring around it."""
    th = np.linspace(0, 2 * math.pi, 20, endpoint=False)
    outer = [(cx + (a + .12) * math.cos(t), cy + (b + .12) * math.sin(t)) for t in th]
    inner = [(cx + a * math.cos(t), cy + b * math.sin(t)) for t in th]
    z = ground(cx, cy)
    m.drape("soil", Polygon([(cx + a * math.cos(t), cy + b * math.sin(t)) for t in th]), dz, step=1.0, color="#6d5844")
    m.prism("kerb", outer, z + dz - .02, z + dz + .13, holes=[inner], top=True, bottom=False, color="#a8a49a")


def _horseshoe(m, cx, cy, r0, r1, dz=0.10, a0=10.0, a1=170.0):
    """A horseshoe bed (open to the south) hugging a monument that stands at a wall."""
    th = np.radians(np.arange(a0, a1 + .1, 8.0))
    outer = [(cx + r1 * math.cos(t), cy + r1 * math.sin(t)) for t in th]
    inner = [(cx + r0 * math.cos(t), cy + r0 * math.sin(t)) for t in th]
    z = ground(cx, cy)
    m.drape("soil", Polygon(outer + inner[::-1]), dz, step=1.0, color="#6d5844")
    for ring in (outer, inner):                                   # kerb strips, both sides visible
        for i in range(len(ring) - 1):
            (ax, ay), (bx, by) = ring[i], ring[i + 1]
            za, zb = z + dz - .02, z + dz + .13
            m.quad("kerb", (ax, ay, za), (bx, by, za), (bx, by, zb), (ax, ay, zb), color="#a8a49a")
            m.quad("kerb", (ax, ay, zb), (bx, by, zb), (bx, by, za), (ax, ay, za), color="#a8a49a")
    for po, pi in ((outer[0], inner[0]), (outer[-1], inner[-1])):  # end caps
        za, zb = z + dz - .02, z + dz + .13
        m.quad("kerb", (po[0], po[1], za), (pi[0], pi[1], za), (pi[0], pi[1], zb), (po[0], po[1], zb), color="#a8a49a")
        m.quad("kerb", (po[0], po[1], zb), (pi[0], pi[1], zb), (pi[0], pi[1], za), (po[0], po[1], za), color="#a8a49a")


def _garden(m, x0, y0, x1, y1, trees):
    """A kitchen garden: soil plot, low wire fence on steel posts, a few bushes."""
    r = rng(x0, y0, "garden")
    z0 = ground((x0 + x1) / 2, (y0 + y1) / 2)
    m.drape("soil", sbox(x0, y0, x1, y1), .075, step=1.0, color="#75604a")
    # fence: posts every ~1.8 m along the perimeter, three wires between them
    per = []
    for (ax, ay, bx, by) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
        L = math.hypot(bx - ax, by - ay); n = max(1, round(L / 1.8))
        per += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n)]
    per = [(px, py) for (px, py) in per if all(math.hypot(px - tx, py - ty) > .9 for tx, ty in trees)]
    for (px, py) in per:
        m.box("metal_dark", (px, py, ground(px, py) + FENCE_H / 2), (.05, .05, FENCE_H), color="#5a5f63")
    for i in range(len(per)):
        (ax, ay), (bx, by) = per[i], per[(i + 1) % len(per)]
        if math.hypot(bx - ax, by - ay) > 3.2: continue                  # a gap (gate or a missing post span)
        za, zb = ground(ax, ay), ground(bx, by)
        for h in (.35, .7, 1.02):
            m.quad("metal_dark", (ax, ay, za + h), (bx, by, za + h), (bx, by, zb + h), (ax, ay, zb + h), color="#6a6f73")
    # a few bush cards inside
    for i in range(5):
        px = x0 + .8 + r.random() * (x1 - x0 - 1.6); py = y0 + .8 + r.random() * (y1 - y0 - 1.6)
        s = .5 + .3 * r.random(); z = ground(px, py) + .07
        m.quad("leaf", (px - s, py, z), (px + s, py, z), (px + s, py, z + s * 1.5), (px - s, py, z + s * 1.5),
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)], color="#77855f")
        m.quad("leaf", (px, py - s, z), (px, py + s, z), (px, py + s, z + s * 1.5), (px, py - s, z + s * 1.5),
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)], color="#6d7c58")


def _clothesline(m, p, q):
    """Two poles and a sagging line between them."""
    r = rng(*p, "line")
    for (px, py) in (p, q):
        z = ground(px, py)
        m.tube("metal_dark", [(px, py, z), (px, py, z + POLE_H)], .03, sides=5, color="#63686c")
    za, zb = ground(*p), ground(*q)
    n = 6
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        sag = lambda t: -.16 * math.sin(math.pi * t)
        x0, y0 = p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0
        x1, y1 = p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1
        m.quad("metal", (x0, y0, za + POLE_H + sag(t0)), (x1, y1, za + POLE_H + sag(t1) + (zb - za) * t1),
               (x1, y1, za + POLE_H + sag(t1) + (zb - za) * t1 + .012), (x0, y0, za + POLE_H + sag(t0) + .012),
               color="#8e8f8c")
    # one piece of laundry, because it is Wednesday
    t = .3 + .4 * r.random()
    lx, ly = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    lz = za + POLE_H + (zb - za) * t - .16 * math.sin(math.pi * t)
    w = .55 + .3 * r.random()
    m.quad("fabric", (lx - w / 2, ly, lz), (lx + w / 2, ly, lz), (lx + w / 2, ly, lz - .8), (lx - w / 2, ly, lz - .8),
           color=r.choice(["#b9c0c4", "#c9b8a0", "#8fa2ad", "#d3cdc0"]))


def _mural(m):
    """The mapped mural on Бачо Киро 53 (w305420000, edge 2): a faded painted frieze above
    the ground-floor window and one narrow panel beside it. The road runs hard against this
    wall and the lane buffer only clears t 0.3-3.0, and the tree covers t < 1.2 up to z 3.5,
    so the mural lives in the band between the window head (z 2.35) and the floor cornice
    (z 3.52), plus a slim panel to the right of the window (t 0.86-2.27)."""
    b = D.by_id["w305420000"]
    e = b.edges[2]; i = e["i"]; Rg = b.ring
    p = np.array(Rg[i], float); q = np.array(Rg[(i + 1) % len(Rg)], float)
    d = q - p; u = d / float(np.hypot(*d)); n = np.array([u[1], -u[0]])
    zg = float(ground(*(p + u * 1.6 + n * .03)))
    off = .03
    cols = ["#ad6a52", "#c7a76e", "#6f958c", "#d9cfb8", "#83544a"]
    # frieze band above the window: t 1.25-2.88, z 2.45-3.35 (the lane edge starts at t 2.92)
    xs = np.linspace(1.25, 2.88, 6)
    for k in range(len(xs) - 1):
        a = p + u * xs[k] + n * off; c = p + u * xs[k + 1] + n * off
        lo = zg + MURAL[0] + (.06 if k % 2 else 0.0)
        hi = zg + MURAL[1] - (.18 if k == 2 else 0.0)
        m.quad("plaster", (a[0], a[1], lo), (c[0], c[1], lo), (c[0], c[1], hi), (a[0], a[1], hi),
               color=cols[k % len(cols)])
    # slim panel beside the window: t 2.32-2.88, z 0.95-2.40
    a = p + u * 2.32 + n * off; c = p + u * 2.88 + n * off
    m.quad("plaster", (a[0], a[1], zg + .95), (c[0], c[1], zg + .95),
           (c[0], c[1], zg + 2.40), (a[0], a[1], zg + 2.40), color="#6f958c")


# ---- the build ------------------------------------------------------------------
def build(cell, m, lod):
    if lod > 0: return                                          # far away: nothing extra
    sf = surfaces(cell)
    trees = [(t["x"], t["y"]) for t in D.points.get("tree", []) if t["cell"] == cell]

    # -- schoolyard of the tourism gymnasium (amenity=school, along Сливница) ------
    # along the south facade, then down the east side towards the college and the pitch
    _path(m, [(3074.5, 2967.8), (3095, 2965.2), (3112, 2963.0), (3125.2, 2961.4)])
    _path(m, [(3125.2, 2961.4), (3122, 2952), (3118, 2946), (3115.5, 2942.5)])
    _path(m, [(3114, 2930.2), (3111.5, 2932), (3109, 2934), (3106, 2935.5)], w=1.6)   # pitch corner
    _path(m, [(3121, 2952), (3115.2, 2951.0)])                 # spur to the college gate
    _bed(m, 3085, 2964.3, 2.6, 1.1)                            # flower beds by the facade path
    _bed(m, 3106, 2960.9, 2.6, 1.1)
    _horseshoe(m, 3100.9, 2985.0, 1.1, 1.9)                    # bed around the memorial (wall to the south)

    # -- court S (between Бачо Киро, Св.Св.Кирил и Методий, Будапеща, Поп Богомил) --
    # the worn line runs through the slot between the two south blocks, then across the courts
    _path(m, [(3084, 2846), (3091, 2842.0), (3105, 2841.8), (3112, 2844.5), (3125, 2846.5), (3138, 2849)], w=1.6)
    _path(m, [(3112, 2845.5), (3116, 2852), (3118.5, 2858), (3119, 2864), (3120, 2870.5)], w=1.4)
    _clothesline(m, (3103.5, 2860.5), (3112.5, 2862.0))
    _clothesline(m, (3117.5, 2862.5), (3123.5, 2864.5))

    # -- court W (Бачо Киро / Поп Богомил / the old houses) ------------------------
    _path(m, [(3073, 2853.2), (3060, 2854.0), (3046, 2852.8), (3043.5, 2852.2)], w=1.6)
    _garden(m, 3046.5, 2840.5, 3056.5, 2846.5, trees)

    # -- the mural on Бачо Киро 53 ---------------------------------------------------
    _mural(m)


# ---- props -----------------------------------------------------------------------
_PAVE = ("pavement", "path_paved", "cycleway", "steps")
_SOFT = ("grass", "yard", "wood", "playground", "pitch", "flowerbed")


def place(cell):
    sf = surfaces(cell)

    def z(x, y):
        k = _cls_at(sf, x, y)
        return float(ground(x, y)) + (.13 if k in _PAVE else .06 if k in _SOFT else .02)

    def ok(x, y):
        return not R.in_lane(x, y, .35)

    # benches: under the trees of the school grove, by the gates and the courts
    for x, y, rot in ((3077.5, 2944.5, 160), (3122.5, 2959.8, 262), (3109.5, 2933.8, 300),
                      (3104, 2866.5, 55), (3111, 2847.5, 185), (3052, 2854.3, 95)):
        if ok(x, y): yield "furniture/bench_iron" if (x * 7 + y) % 3 < 1.5 else "furniture/bench", x, y, z(x, y), rot, .95
    # bins by the doors and the court gates
    for x, y in ((3124.2, 2960.2), (3085.5, 2848.2), (3055.5, 2854.8), (3119.5, 2962.8)):
        if ok(x, y): yield "furniture/bin_steel", x, y, z(x, y), rng(x, y, "bin").uniform(0, 360), 1.0
    # bike racks at the school door (south facade, by Поп Богомил)
    for x, y, rot in ((3126.8, 2961.6, 8), (3124.9, 2960.8, 8)):
        if ok(x, y): yield "furniture/bike_rack", x, y, z(x, y), rot, 1.0
    # shrubs planted in the two oval beds by the facade path
    for bx, by in ((3085, 2964.3), (3106, 2960.9)):
        for dx in (-1.65, 0.05, 1.7):
            x, y = bx + dx, by + (dx * .13)
            yield "trees/" + ("shrub" if (dx * 10) % 2 else "shrub_b"), x, y, float(ground(x, y)) + .08, \
                  rng(x, y, "shrub").uniform(0, 360), rng(x, y, "shrks").uniform(.62, .92)
    # the school's memorial stands exactly on the building outline, where the shared
    # furniture pass reads class 'building' and skips it; place the statue here instead
    for p in D.points.get("memorial", ()):
        if p["cell"] == CELL and ok(p["x"], p["y"]):
            yield "furniture/statue", p["x"], p["y"], float(ground(p["x"], p["y"])) + .06, 90, 1.0
    # waste-container groups on the pavements, aligned with the road
    for (x, y, ang) in ((3083.2, 2809.5, 93), (3158.2, 2830.5, -82)):
        if not ok(x, y): continue
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for i in range(2):
            xx, yy = x + ca * 1.7 * i, y + sa * 1.7 * i
            if ok(xx, yy): yield "furniture/container", xx, yy, z(xx, yy), ang + rng(xx, yy, "wd").uniform(-4, 4), 1.0