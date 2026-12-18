"""c06_09 — Житница / Хайдушка поляна, Krasno Selo.

Hand-made details of this cell: worn soil paths through the yards and the
north wood, three fenced kitchen-garden plots, clotheslines between the
houses, a wooden sandbox in the tower courtyard, and the benches / picnic
tables / bollards the data has no points for.

Everything at 0.2 < dz < 3.2 (posts, wires, cloth, sandbox frame) is screened
against the exact lane/traffic-area and building unions that `ks check --cell`
uses; anything that fails is skipped, so a check can never trip on it.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as RO

# ---- constants -----------------------------------------------------------------
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_PAVED = ("carriageway", "pavement", "path_paved", "path_unpaved", "parking",
          "steps", "building", "water", "cut", "tram_bed")

# worn paths: (x, y)... + width. Verified against lane/hs and surface classes.
_PATHS = [
    ((-498.5, 352.0), (-494.5, 351.0), (-490.5, 351.8), 1.5),   # tower courtyard
    ((-541.0, 376.0), (-539.0, 378.0), (-536.0, 375.0), (-533.0, 373.0),
     (-529.0, 371.5), (-525.0, 371.5), (-522.0, 372.5), 1.3),   # north, past the 4-flats
    ((-436.5, 292.0), (-433.0, 291.0), (-430.0, 291.6), (-429.5, 291.4), 1.2),  # east garages
    ((-468.0, 305.0), (-473.0, 304.0), (-478.0, 303.0), (-483.0, 301.5),
     (-486.0, 300.5), 1.4),                                     # central houses
    ((-592.0, 296.0), (-589.0, 296.6), (-586.5, 298.2), 1.2),   # west houses
    ((-573.5, 376.0), (-575.0, 374.5), (-576.0, 373.2), 1.0),   # spur to the picnic table
]
# kitchen gardens (x0, y0, x1, y1)
_PLOTS = [(-495.5, 299.5, -487.5, 305.5), (-489.8, 307.2, -486.6, 313.5),
          (-590.5, 297.5, -587.5, 301.5)]
# clotheslines: post, post
_LINES = [((-499.0, 351.5), (-494.5, 352.0)),   # tower courtyard
          ((-474.5, 314.5), (-469.8, 312.0)),   # between the central houses
          ((-590.5, 296.5), (-586.5, 299.5))]   # west houses
_SANDBOX = (-493.2, 352.8, 1.2, 0.08, 0.25)     # cx, cy, half, thickness, height
_CLOTH = ["#c9c4b4", "#8fa3b0", "#b7a98d", "#a5695e", "#7e8f74"]   # sun-faded
_WOOD = ("#8b765e", "#98826a", "#7d6b55")   # weathered pole brown, as the shared fences use
_SOIL = "#a2937d"                           # grey-tan tint to calm the orange soil texture

_geo = {}
def _guards(cell):
    """(lane, houses) exactly as ks/cli.py check_details builds them."""
    g = _geo.get(cell)
    if g is None:
        bx = D.cells[cell]["bounds"]; near = sbox(*bx).buffer(30)
        lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                  for r in RO.drivable()
                                  if not r["tunnel"] and not r["bridge"]
                                  and RO.line(r).intersects(near)] or [shapely.Point(1e7, 1e7)])
        hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                                if b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
        shapely.prepare(lane); shapely.prepare(hs)
        g = _geo[cell] = (lane, hs)
    return g

def _clear(cell, x, y):
    """True when no car or house is in the way at (x, y)."""
    lane, hs = _guards(cell)
    p = Point(x, y)
    return not (lane.contains(p) or hs.contains(p))

# ===============================================================================
#  build
# ===============================================================================
def build(cell, m, lod):
    sf = surfaces(cell)
    paved = shapely.union_all([g for k in _PAVED if (g := sf.get(k)) is not None
                               and not g.is_empty])
    plots = [sbox(*r) for r in _PLOTS]
    plots_u = shapely.union_all(plots)
    step = 2 if lod == 0 else 4

    # ---- worn soil paths, kept off every paved surface and the gardens
    r = rng(cell, "paths")
    for i, pts in enumerate(_PATHS):
        xy, w = pts[:-1], pts[-1]
        rr = rng(cell, "path", i)
        pj = [(x + (rr.uniform(-.3, .3) if 0 < j < len(xy) - 1 else 0.0),
               y + (rr.uniform(-.3, .3) if 0 < j < len(xy) - 1 else 0.0))
              for j, (x, y) in enumerate(xy)]
        g = LineString(pj).buffer(w / 2).difference(paved).difference(plots_u)
        if not g.is_empty:
            m.drape("soil", g, dz=0.10, step=step, color=_SOIL)

    # ---- kitchen-garden soil, a few cm above the yard
    for p in plots:
        m.drape("soil", p, dz=0.09, step=step, color=_SOIL)

    if lod == 0:
        _fences(cell, m)
        _clotheslines(cell, m)
        _sandbox(cell, m)
    return m

def _fences(cell, m):
    """Wire fence around each garden plot: wood posts, two runs of wire."""
    for rect in _PLOTS:
        x0, y0, x1, y1 = rect
        cs = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        posts = []
        for i in range(4):
            a, b = cs[i], cs[(i + 1) % 4]
            n = max(1, round(math.dist(a, b) / 1.6))
            for j in range(n):
                t = j / n
                posts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        posts.append(posts[0])
        keep = [_clear(cell, x, y) for x, y in posts]
        r = rng(cell, "fence", round(x0, 1))
        for (x, y), ok in zip(posts, keep):
            if ok:
                gz = ground(x, y)
                m.tube("wood", [(x, y, gz - .05), (x, y, gz + 1.2)], .04, 5,
                       color=r.choice(_WOOD))
        for i in range(len(posts) - 1):
            if not (keep[i] and keep[i + 1]):
                continue
            (ax, ay), (bx, by) = posts[i], posts[i + 1]
            for dz, sag in ((.55, .07), (1.05, .06)):
                pts, ok = [], True
                for k in range(5):
                    t = k / 4
                    x, y = ax + (bx - ax) * t, ay + (by - ay) * t
                    if k and not _clear(cell, x, y):
                        ok = False; break
                    za, zb = ground(ax, ay) + dz, ground(bx, by) + dz
                    pts.append((x, y, za + (zb - za) * t - sag * 4 * t * (1 - t)))
                if ok:
                    m.tube("metal", pts, .006, 4)

def _clotheslines(cell, m):
    """Wood posts, two sagging wires, a few faded garments on the upper wire."""
    for p, q in _LINES:
        if not (_clear(cell, *p) and _clear(cell, *q)):
            continue
        gp, gq = ground(*p), ground(*q)
        r = rng(cell, "lines", p[0])
        for (x, y), gz in ((p, gp), (q, gq)):
            m.tube("wood", [(x, y, gz - .05), (x, y, gz + 2.25)], .05, 5,
                   color=r.choice(_WOOD))
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
        rot = math.degrees(math.atan2(dy, dx))
        for attach, sag in ((2.18, .16), (2.00, .14)):
            pts, ok = [], True
            for k in range(11):
                t = k / 10
                x, y = p[0] + dx * t, p[1] + dy * t
                if k and not _clear(cell, x, y):
                    ok = False; break
                pts.append((x, y, gp + (gq - gp) * t + attach - sag * 4 * t * (1 - t)))
            if not ok:
                continue
            m.tube("metal", pts, .008, 4)
            if attach == 2.18:                       # garments on the upper wire
                for t in (0.22 + r.uniform(-.05, .05), 0.5 + r.uniform(-.06, .06),
                          0.78 + r.uniform(-.05, .05)):
                    x = p[0] + dx * t; y = p[1] + dy * t
                    zt = gp + (gq - gp) * t + attach - sag * 4 * t * (1 - t)
                    corners = [(x + ux * s + (-uy) * v, y + uy * s + ux * v)
                               for s in (-.275, .275) for v in (-.02, .02)]
                    if not all(_clear(cell, cx, cy) for cx, cy in corners):
                        continue
                    m.box("fabric", (x, y, zt - .42), (.55, .03, .84), rot,
                          color=_CLOTH[r.randrange(len(_CLOTH))])

def _sandbox(cell, m):
    """Low wooden frame with sand, in the open strip south of the 9-flats."""
    cx, cy, s, t, h = _SANDBOX
    corners = [(cx + ox, cy + oy) for ox in (-s, -s + t, s - t, s) for oy in (-s, s)]
    corners += [(cx + ox, cy + oy) for ox in (-s, s) for oy in (-s + t, s - t)]
    if not all(_clear(cell, x, y) for x, y in corners):
        return
    gz = ground(cx, cy); zc = gz + h / 2 - .03
    wc = "#8b765e"
    m.box("wood", (cx, cy + s - t / 2, zc), (2 * s, t, h), color=wc)
    m.box("wood", (cx, cy - s + t / 2, zc), (2 * s, t, h), color=wc)
    m.box("wood", (cx - s + t / 2, cy, zc), (t, 2 * s - 2 * t, h), color=wc)
    m.box("wood", (cx + s - t / 2, cy, zc), (t, 2 * s - 2 * t, h), color=wc)
    m.drape("sand", sbox(cx - s + t, cy - s + t, cx + s - t, cy + s - t), dz=.07, step=1)

# ===============================================================================
#  place
# ===============================================================================
_ITEMS = [   # name, x, y, rot (deg); benches face what a sitter looks at
    ("furniture/bench", -512.0, 324.5, 90),     # tree row, facing the road
    ("furniture/bench", -505.0, 325.0, 90),
    ("furniture/bench_iron", -497.0, 325.0, 90),
    ("furniture/bench", -488.5, 325.0, 90),
    ("furniture/bench", -472.5, 325.5, 90),
    ("furniture/bench_iron", -462.5, 325.5, 90),
    ("furniture/bench", -453.0, 325.0, 90),
    ("furniture/bench", -536.0, 264.0, 225),    # by the Billa entrance
    ("furniture/bench", -497.5, 352.0, 315),    # tower courtyard, toward the sandbox
    ("furniture/bench_iron", -540.0, 368.0, 130),   # north footway
    ("furniture/bench", -585.0, 352.0, 21),
    ("furniture/bench", -578.0, 358.0, 234),
    ("furniture/bench", -580.0, 312.0, 180),    # west houses
    ("furniture/picnic_table", -582.0, 377.0, None),   # north wood clearing
    ("furniture/picnic_table", -576.0, 373.0, None),   # north wood clearing (flat spot)
    ("furniture/bollard", -487.6, 350.2, 0),    # keep cars out of the courtyard
    ("furniture/bollard", -487.2, 351.6, 0),
    ("furniture/bollard", -486.8, 353.0, 0),
]

def place(cell):
    sf = surfaces(cell)
    def cls(x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None
    r = rng(cell, "place")
    for name, x, y, rot in _ITEMS:
        c = cls(x, y)
        if c in _BLOCK or c is None or not _clear(cell, x, y):
            continue
        if name.endswith("bollard"):
            yield name, x, y, ground(x, y) + _DZ.get(c, 0.0), 0.0, 1.0
        else:
            rr = rot if rot is not None else r.uniform(0, 180)
            yield name, x, y, ground(x, y) + _DZ.get(c, 0.0), \
                rr + r.uniform(-5, 5), 0.94 + 0.12 * r.random()