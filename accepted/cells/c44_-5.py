"""c44_-5 - Mladost 1 south-west, between бл. 48 and бл. 48А.

What the generic modules leave empty: the worn gravel desire-lines of the park
wedge between the slab blocks, the trodden strips to the staircase entrances of
бл. 48 / 48А, the fenced kindergarten school-yard with its gate, bench under the
trees, the playground, transformer huts and small flower beds.
"""
import math
from shapely.geometry import LineString, Point, box as sbox
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- named sizes (m) ----------------------------------------------------------
PATH_W = 1.8          # worn gravel desire-line
PATH_DZ = 0.09        # stands above grass (0.06), below pavement (0.13)
FENCE_H = 1.15        # kindergarten yard fence
FENCE_POST = 2.6      # post spacing
GATE_W = 3.0          # gate gap in the fence
HUT_W, HUT_D, HUT_H = 2.6, 1.7, 2.25      # transformer hut
SAND_R = 2.6          # playground sand disc
TINTS = ["#cfc9bd", "#c7c1b5", "#d3cdc1", "#c4beb2"]


def _keep(sf):
    """Ground a worn path may cover: not carriageway, pavement, buildings, parking, water."""
    bad = []
    for k in ("carriageway", "pavement", "path_paved", "building", "water", "parking"):
        g = sf.get(k)
        if g is not None and not g.is_empty:
            bad.append(g.buffer(0.3) if k == "carriageway" else g)
    return shapely.unary_union(bad) if bad else None


def _path(m, pts, w, keep, tint):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=2)
    if keep is not None:
        g = g.difference(keep)
    for q in getattr(g, "geoms", [g]):
        if q.geom_type == "Polygon" and q.area > 0.4:
            m.drape("gravel", q, PATH_DZ, 2.0, tint)


def _blob(m, x, y, r, keep, tint):
    g = Point(x, y).buffer(r, 12)
    if keep is not None:
        g = g.difference(keep)
    for q in getattr(g, "geoms", [g]):
        if q.geom_type == "Polygon" and q.area > 0.3:
            m.drape("gravel", q, PATH_DZ, 2.0, tint)


def _fence(m, a, b, gate_t=None):
    """Metal-tube yard fence: posts and two rails following the ground, gap for a gate."""
    line = LineString([a, b]); L = line.length
    n = max(1, int(L / FENCE_POST))
    pts = [line.interpolate(i / n, normalized=True) for i in range(n + 1)]
    for i, p in enumerate(pts):
        if gate_t is not None and abs(i / n - gate_t) * L < GATE_W / 2 + 0.4:
            continue
        z = ground(p.x, p.y)
        m.box("metal_dark", (p.x, p.y, z + FENCE_H / 2 - 0.05), (0.06, 0.06, FENCE_H))
    for i in range(n):
        p, q = pts[i], pts[i + 1]
        if gate_t is not None and abs((i + .5) / n - gate_t) * L < GATE_W / 2 + 0.4:
            continue
        d = math.hypot(q.x - p.x, q.y - p.y)
        ang = math.degrees(math.atan2(q.y - p.y, q.x - p.x))
        zm = (ground(p.x, p.y) + ground(q.x, q.y)) / 2
        for zz in (FENCE_H - 0.04, FENCE_H * 0.55):
            m.box("metal_dark", ((p.x + q.x) / 2, (p.y + q.y) / 2, zm + zz), (d, 0.05, 0.07), rot=ang)


def _hut(m, x, y, rot):
    """Transformer hut: concrete box, steel door, vent grilles, light roof slab."""
    z = ground(x, y)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    m.box("concrete", (x, y, z + HUT_H / 2 - 0.08), (HUT_W, HUT_D, HUT_H), rot=rot, color="#b6b1a4")
    m.box("concrete", (x, y, z + HUT_H + 0.05), (HUT_W + 0.24, HUT_D + 0.24, 0.14), rot=rot, color="#a5a196")
    # door on the front, 2 cm out of the wall
    m.box("metal_dark", (x + c * (HUT_D / 2 + 0.02), y + s * (HUT_D / 2 + 0.02), z + 0.92),
          (1.15, 0.06, 1.85), rot=rot, color="#7d8480")
    # vent grilles on the back
    for dz in (1.5, 1.75):
        m.box("metal_dark", (x - c * (HUT_D / 2 + 0.02), y - s * (HUT_D / 2 + 0.02), z + dz),
              (1.2, 0.05, 0.16), rot=rot, color="#6f7672")


def _bed(m, x, y, rx, ry, rot):
    """Small flower bed: an oval of soil on the ground."""
    g = shapely.affinity.rotate(shapely.affinity.scale(Point(x, y).buffer(1, 14), xfact=rx, yfact=ry, origin=(x, y)), rot, origin=(x, y))
    m.drape("soil", g, 0.10, 2.0, "#d0c9bb")


def _edge_pt(b, ei, at):
    """Point on the wall at `at` metres along edge ei, plus the outward normal."""
    ring = b.ring; p, q = ring[ei], ring[(ei + 1) % len(ring)]
    L = math.dist(p, q); t = min(1.0, at / L)
    e = next(e for e in b.edges if e["i"] == ei)
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, e["normal"][0], e["normal"][1])


# ---- where people actually walk (from the map + the yard layout) --------------
PARK_PATHS = [
    [(7119, -2542), (7103, -2543), (7090, -2536), (7083, -2531)],      # road crossing -> playground
    [(7083, -2531), (7066, -2520), (7052, -2508), (7046, -2498)],      # playground -> park south-west
    [(7046, -2498), (7050, -2486), (7056, -2472)],                     # park south -> foot of бл. 48А
    [(7106, -2523), (7097, -2529), (7090, -2536)],                     # foot of 48А east end -> playground
]
SEC_STEP = 17.5   # section grid of the panel module (gen/arch/panel.py): walls without
                  # staircases in the data get their entrances at (j+.5)*L/ns, ns=L/SEC_STEP
KINDER_FENCE_A = (7043, -2524)
KINDER_FENCE_B = (7104, -2582)
KINDER_GATE_T = 0.32


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    keep = _keep(sf)
    r = rng(cell, "walks")

    # park desire-lines
    for pts in PARK_PATHS:
        _path(m, pts, PATH_W, keep, r.choice(TINTS))

    # trodden strips to the staircase entrances of the two slab blocks
    for bid, edges_at in (("w166111898", [(2, 8.0), (2, 20.4), (2, 37.9), (2, 50.2)]),
                          ("w166111897", [(4, 8.5), (4, 27.3), (4, 45.2), (6, 9.2), (6, 28.4)])):
        b = D.by_id[bid]
        tint = r.choice(TINTS)
        groups = {}
        for ei, at in edges_at:
            groups.setdefault(ei, []).append((ei, at))
        for ei, lst in groups.items():
            pts = []
            for ei2, at in lst:
                x, y, nx, ny = _edge_pt(b, ei2, at)
                pts.append((x + nx * 4.0, y + ny * 4.0))
                _blob(m, x + nx * 1.4, y + ny * 1.4, 1.5, keep, tint)
            if len(pts) > 1:
                _path(m, pts, PATH_W, keep, tint)

    # park side of 48А: no staircases in the data, so the panel module invents them on
    # its 17.5 m section grid - draw the worn walk that leads to those doors
    b = D.by_id["w166111897"]
    tint = r.choice(TINTS)
    ents = []
    for ei in (0, 2):
        ring = b.ring
        L = math.dist(ring[ei], ring[(ei + 1) % len(ring)])
        ns = max(1, round(L / SEC_STEP))
        for j in range(ns):
            ents.append(_edge_pt(b, ei, (j + .5) * L / ns))
    _path(m, [(x + nx * 3.0, y + ny * 3.0) for x, y, nx, ny in ents], PATH_W, keep, tint)
    for x, y, nx, ny in ents:
        _blob(m, x + nx * 1.4, y + ny * 1.4, 1.5, keep, tint)
        _path(m, [(x + nx * 3.0, y + ny * 3.0), (x + nx * 1.2, y + ny * 1.2)], 1.2, keep, tint)

    # kindergarten school-yard: fence to the park with a gate, paths through the yard
    _fence(m, KINDER_FENCE_A, KINDER_FENCE_B, KINDER_GATE_T)
    line = LineString([KINDER_FENCE_A, KINDER_FENCE_B])
    gate = line.interpolate(KINDER_GATE_T, normalized=True)
    kg = D.by_id["r2213315"]
    near = min(kg.ring, key=lambda p: math.dist(p, (gate.x, gate.y)))
    _path(m, [(gate.x, gate.y), ((gate.x + near[0]) / 2 + 2, (gate.y + near[1]) / 2 + 1), near], 1.6, keep, r.choice(TINTS))
    _path(m, [(gate.x, gate.y), (gate.x - 14, gate.y - 8), (7016, -2566), (7006, -2570)], 1.6, keep, r.choice(TINTS))

    # playground: sand disc under the swings
    px, py = 7082.76, -2530.67
    m.drape("sand", Point(px, py).buffer(SAND_R, 14), 0.10, 2.0, "#d8cfae")

    # flower beds: soil patches by the kindergarten gate and the school porch
    for x, y, rx, ry, rot in [(gate.x - 3, gate.y + 2, 2.2, 1.0, 40), (7008, -2574, 2.0, 0.9, 40),
                              (7152, -2556, 2.4, 1.0, 135)]:
        _bed(m, x, y, rx, ry, rot)

    # transformer huts at the courtyard edges
    for x, y, rot in [(7121, -2546, 135), (7021, -2577, 20)]:
        q = R.push_out(x, y, 1.2)
        if q:
            x, y = q
        _hut(m, x, y, rot)


# ---- props: benches, playground, shrubs ---------------------------------------
BENCHES = [
    (7101, -2541, 205), (7086, -2534, 160), (7064, -2506, 215),
    (7076, -2487, 315), (7156, -2549, 225), (7055, -2578, 45),
]
SHRUBS = [
    (7079, -2527, 0.7), (7086, -2536, 0.8), (7050, -2496, 0.9), (7074, -2485, 1.0),
    (7157, -2548, 0.9), (7144, -2540, 1.0), (7066, -2546, 0.8), (7069, -2549, 1.0),
]


_POLYS = None


def _in_building(x, y):
    """True when the point sits inside (or hugging) any building footprint."""
    global _POLYS
    if _POLYS is None:
        _POLYS = [b.poly().buffer(-0.3) for b in D.buildings]
    p = Point(x, y)
    return any(q.contains(p) for q in _POLYS)


def place(cell):
    for x, y, rot in BENCHES:
        if _in_building(x, y):
            continue
        if R.in_lane(x, y, 0.3):
            q = R.push_out(x, y, 0.6)
            if q is None or math.dist(q, (x, y)) > 3:
                continue
            x, y = q
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0
    # playground set at the mapped playground point
    px, py = 7082.76, -2530.67
    yield "furniture/swing", px - 1.6, py + 0.8, ground(px, py) + 0.06, 90, 1.0
    yield "furniture/slide", px + 1.4, py - 1.0, ground(px, py) + 0.06, -90, 1.0
    for x, y, k in SHRUBS:
        if _in_building(x, y):
            continue
        yield "trees/shrub_b" if k > 0.9 else "trees/shrub", x, y, ground(x, y) + 0.06, 0, k
    # picnic tables in the kindergarten inner courtyard
    for x, y, rot in [(7054, -2579, 30), (7057, -2582, 120)]:
        if _in_building(x, y):
            continue
        yield "furniture/picnic_table", x, y, ground(x, y) + 0.06, rot, 1.0