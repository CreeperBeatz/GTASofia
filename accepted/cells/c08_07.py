"""Courtyards, playgrounds and street life of c08_07 (Krasno selo, blk. 2 and the Gotse Delchev row).

What the generic modules leave empty and this file fills:
- worn dirt paths where residents actually walk: blk. 2 courtyard + the park strip north of it,
  the kindergarten yard, the garage-and-sheds yard by the service lane;
- sandboxes and play equipment at the three mapped playground points (the furniture module
  only knows playground *areas*, these are points);
- the fenced yard of DG #93 "Chuden svt" (area w313090266): wooden picket fence, rubber play
  mat, sandbox, a couple of benches;
- the cafe terrace south of house 29 (area w1577990566): tables, planters;
- flowerbeds at the park entrance and the Hubscha corner;
- a clothes line in the shed yard, a vending machine by the crossing.
Nothing on carriageways or inside buildings; every height from ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString, box
from ks import D, ground, rng, surfaces, cell_box

DIRT_DZ = 0.075        # worn paths sit 1.5 cm above the grass sheet (0.06) - no z-fight, no lip
KG_TURF_DZ = 0.085     # turf over the whole kindergarten plot: covers the yard paving patches
KG_PATH_DZ = 0.115     # KG paths and mat sit 3 cm above the turf
PATH_W = 1.5
FENCE_H = 1.7

# ------------------------------------------------------------------ helpers
def _sf(cell):
    return surfaces(cell)


def _dirt(cell, sf=None):
    """surfaces a worn path may cross: grass and yard only"""
    sf = sf or _sf(cell)
    gs = [sf[k] for k in ("grass", "yard") if sf.get(k) is not None and not sf[k].is_empty]
    g = shapely.union_all(gs) if gs else None
    if g is not None: shapely.prepare(g)
    return g


def _worn_path(m, cell, pts, w=PATH_W, dirt=None, dz=DIRT_DZ):
    """a worn dirt path along pts, clipped so it never touches pavement or buildings"""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    if dirt is not None: g = g.intersection(dirt)
    if g.is_empty: return
    parts = [g] if g.geom_type == "Polygon" else list(g.geoms)
    for q in parts:
        if q.geom_type != "Polygon" or q.area < 0.5: continue
        m.drape("soil", q, dz, 4, "#b7a98f")


def _box(m, mat, c, s, color=None, rot=0.0):
    m.box(mat, c, s, rot, color)


def _sandbox(m, cell, x, y, side=2.6, h=0.32):
    """wood-edged sand pit standing on the ground at x, y"""
    z = float(ground(x, y))
    r = rng(x, y, "sandbox")
    rot = r.uniform(-8, 8)
    t = 0.09                                     # board thickness
    hw = side / 2
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def pt(u, v): return (x + ca * u - sa * v, y + sa * u + ca * v)
    sand = Polygon([pt(-hw + t, -hw + t), pt(hw - t, -hw + t), pt(hw - t, hw - t), pt(-hw + t, hw - t)])
    m.drape("sand", sand, h - 0.07, 2)
    for (u, v, su, sv) in ((0, -hw + t / 2, side, t), (0, hw - t / 2, side, t),
                           (-hw + t / 2, 0, t, side - 2 * t), (hw - t / 2, 0, t, side - 2 * t)):
        cx, cy = pt(u, v)
        m.box("wood", (cx, cy, z + h / 2), (su, sv, h), rot, r.choice(["#8a6a4a", "#7d6046", "#96754f"]))


def _clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot)
        dx, dy = ca * w / 2, sa * w / 2
        m.quad("plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


FLOWERS = ["#b04a3a", "#c9a13b", "#a85a8f", "#d9d2c0", "#7a4a8f", "#c96a3a", "#b83a5a"]


def _flowerbed(m, cell, x, y, rx, ry, rot=0.0, n=None):
    """oval soil bed with a low kerb ring and flower clumps"""
    z = float(ground(x, y))
    r = rng(x, y, "bed")
    ring = []
    for a in np.linspace(0, 2 * math.pi, 14, endpoint=False):
        u, v = math.cos(a) * rx, math.sin(a) * ry
        ring.append((x + math.cos(rot) * u - math.sin(rot) * v, y + math.sin(rot) * u + math.cos(rot) * v))
    poly = Polygon(ring)
    m.drape("soil", poly, 0.03, 2)
    m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, .2), (-.05, .2)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys) + .02, caps=False)
    n = n or max(8, int(poly.area * 1.2))
    for _ in range(n):
        cx, cy = r.uniform(x - rx, x + rx), r.uniform(y - ry, y + ry)
        if poly.contains(Point(cx, cy)):
            _clump(m, cx, cy, z + 0.03, r.uniform(.4, .8), r.uniform(.2, .38), r.choice(FLOWERS))


def _picket_fence(m, pts, closed=True, gap=None, gate=1.6):
    """wooden picket fence: posts + 3 rails along a polyline, points every ~2 m.
    gap: fraction 0..1 along the line where the gate opening is left."""
    r = rng(pts[0][0], pts[0][1], "fence")
    wood = r.choice(["#8a7355", "#7d6a4e", "#94805f"])
    line = LineString(pts if closed else pts)
    total = line.length
    step = 2.0
    n = max(2, int(total / step))
    prev = None
    for i in range(n + (1 if closed else 0)):
        t = i / n
        if gap is not None and abs(t - gap) * total < gate / 2: 
            prev = None; continue
        p = line.interpolate(t, normalized=True)
        if prev is not None:
            a, b = np.array(prev), np.array((p.x, p.y))
            d = b - a; L = float(np.hypot(*d))
            if L > 0.1:
                ang = math.degrees(math.atan2(d[1], d[0]))
                za, zb = float(ground(*a)), float(ground(*b))
                zm = (za + zb) / 2
                for h in (0.35, 0.95, 1.55):
                    m.box("wood", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, zm + h), (L, 0.045, 0.11), ang, wood)
        # post
        m.box("wood", (p.x, p.y, float(ground(p.x, p.y)) + FENCE_H / 2), (0.09, 0.09, FENCE_H), 0, wood)
        prev = (p.x, p.y)
    if gap is not None:                          # gate posts + leaf
        for s in (-1, 1):
            t = gap + s * gate / 2 / total
            p = line.interpolate(min(max(t, 0), 1), normalized=True)
            m.box("wood", (p.x, p.y, float(ground(p.x, p.y)) + (FENCE_H + .2) / 2), (0.12, 0.12, FENCE_H + .2), 0, wood)


def _table(m, x, y, rot=0.0):
    """small cafe table: round top, single metal leg"""
    z = float(ground(x, y))
    m.revolve("tiles", [(0, 0), (.05, 0), (.05, .72), (.45, .74), (.45, .78), (0, .78)], (x, y, z), sides=10, color="#d8d4c8")
    for a in (rot, rot + 120, rot + 240):
        ar = math.radians(a)
        m.tube("metal_dark", [(x, y, z + .02), (x + math.cos(ar) * .3, y + math.sin(ar) * .3, z)], .015, 4)


def _chair(m, x, y, rot=0.0):
    z = float(ground(x, y)); r = rng(x, y, "chair")
    c = r.choice(["#5f6e78", "#7a5a3a", "#4a5a68"])
    m.box("plastic", (x, y, z + .44), (.42, .42, .05), rot, c)
    m.box("plastic", (x - .19 * math.cos(math.radians(rot)), y - .19 * math.sin(math.radians(rot)), z + .68), (.05, .42, .48), rot, c)
    for su, sv in ((.16, .16), (-.16, .16), (.16, -.16), (-.16, -.16)):
        m.tube("metal_dark", [(x + su, y + sv, z), (x + su, y + sv, z + .42)], .012, 4)


def _clothesline(m, x, y, dx, dy, n=2):
    """two poles with a wire and a few hanging cloths"""
    z0 = float(ground(x, y)); z1 = float(ground(x + dx, y + dy))
    L = math.hypot(dx, dy)
    for (px, py, pz) in ((x, y, z0), (x + dx, y + dy, z1)):
        m.tube("metal_dark", [(px, py, pz), (px, py, pz + 2.1)], .03, 5)
    for k in range(n):
        o = (k + 1) / (n + 1)
        m.tube("metal", [(x + dx * o, y + dy * o, z0 + (z1 - z0) * o + 1.95),
                         (x + dx * (o + .45 / L), y + dy * (o + .45 / L), z0 + (z1 - z0) * (o + .45 / L) + 1.9)], .006, 3)
    r = rng(x, y, "cloth")
    cols = ["#b8b4a8", "#7a8894", "#b06a5a", "#c9c2b0", "#5f7465"]
    for k in range(3):
        o = r.uniform(.1, .8)
        cx, cy = x + dx * o, y + dy * o
        cz = z0 + (z1 - z0) * o + 1.9
        h = r.uniform(.7, 1.1)
        m.quad("fabric", (cx - .35, cy, cz), (cx + .35, cy, cz), (cx + .35, cy, cz - h), (cx - .35, cy, cz - h), r.choice(cols))


def _vending(m, x, y, rot=0.0):
    """tall vending machine on a small concrete pad"""
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + .03), (1.1, .9, .06), rot)
    m.box("metal", (x, y, z + .95), (.85, .7, 1.8), rot, "#3f6a8a")
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    fx, fy = x + ca * .36, y + sa * .36
    m.box("glass", (fx, fy, z + 1.15), (.02, .5, .9), rot, "#2a3a44")
    m.box("plastic", (fx, fy, z + .45), (.02, .4, .25), rot, "#d9d2c0")


# ------------------------------------------------------------------ the build
def build(cell, m, lod):
    sf = _sf(cell)
    dirt = _dirt(cell, sf)
    cb = cell_box(cell)

    # ---- worn paths: blk. 2 courtyard, the park strip, kindergarten, shed yard
    paths = [
        # courtyard: from the far (east) playground point to the bench grove and the two inner plays
        ([(-52.4, -136.9), (-58, -131), (-67, -123), (-76, -115), (-83.9, -109.2)], 1.7),
        ([(-83.9, -109.2), (-87, -117), (-84.5, -124), (-81.5, -129)], 1.4),
        ([(-92.9, -105), (-97, -98), (-103, -90), (-107.1, -80.8)], 1.5),
        ([(-107.1, -80.8), (-111, -75), (-116, -71)], 1.3),
        # the benches under the trees
        ([(-79.5, -102.1), (-89.8, -102.5)], 1.2),
        # shed-and-garage yard by the service lane
        ([(-46, -82), (-42, -78.5), (-37.5, -75.5)], 1.2),
    ]
    for pts, w in paths:
        _worn_path(m, cell, pts, w, dirt)

    # ---- kindergarden yard: the terrain draws it as worn paving patches near the building;
    # drape turf over the whole free plot first so it reads as a garden, then the paths above it
    kg_free = _kindergarten_free(cell)
    if kg_free is not None and not kg_free.is_empty:
        m.drape("grass_dry", kg_free, KG_TURF_DZ, 4)
        for pts, w in [([(-128, -120), (-135, -125.5), (-143, -130.5), (-150, -135)], 1.4),
                       ([(-135, -125.5), (-131, -131), (-126.5, -136.5)], 1.2)]:
            _worn_path(m, cell, pts, w, kg_free, KG_PATH_DZ)

    if lod >= 1:
        return                                   # lod 1: paths are enough

    # ---- sandboxes at the mapped playground points
    for (x, y) in ((-83.9, -109.2), (-52.4, -136.9)):
        _sandbox(m, cell, x + 2.2, y - 1.5)

    # ---- kindergarten plot: fence, play mat, sandbox
    if kg_free is not None and not kg_free.is_empty and kg_free.area > 60:
        ring = list(kg_free.exterior.coords)
        # gate on the south-east side, near the building
        _picket_fence(m, ring, closed=True, gap=0.3, gate=1.8)
        c = kg_free.representative_point()
        cx, cy = c.x - 4, c.y + 3
        mat = Polygon([(cx - 4, cy - 3), (cx + 4, cy - 3), (cx + 4, cy + 3), (cx - 4, cy + 3)])
        mat = mat.intersection(kg_free.buffer(-1.2))
        if not mat.is_empty:
            m.drape("rubber", mat, KG_PATH_DZ, 2, "#8a4a3a")
        _sandbox(m, cell, cx + 6.5, cy - 1, side=2.2)

    # ---- flowerbeds
    _flowerbed(m, cell, -100.5, -96.5, 1.6, 1.0, rot=2.36)      # park entrance by the path
    _flowerbed(m, cell, -145.5, -22.2, 1.3, 1.0, rot=0.75, n=12)  # Hubscha corner by the mural
    _flowerbed(m, cell, -110.0, -55.0, 1.4, 0.9, rot=2.36, n=10)  # by the pharmacy kiosk

    # ---- cafe terrace south of house 29 (outdoor_seating w1577990566)
    terr = _terrace_free(cell)
    if terr is not None and not terr.is_empty:
        for (x, y, a) in ((-28.3, -93.2, 15), (-25.6, -90.3, 40), (-30.2, -95.8, 70), (-23.8, -86.9, 105)):
            if terr.contains(Point(x, y)):
                _table(m, x, y, a)
                _chair(m, x + .8 * math.cos(math.radians(a + 90)), y + .8 * math.sin(math.radians(a + 90)), a + 90)
                _chair(m, x - .8 * math.cos(math.radians(a + 90)), y - .8 * math.sin(math.radians(a + 90)), a + 270)
        # planters along the outer edge
        for (x, y) in ((-21.5, -84.6), (-33.5, -97.5)):
            if terr.contains(Point(x, y)):
                z = float(ground(x, y))
                m.box("concrete", (x, y, z + .25), (1.2, .5, .5), 30, "#a29a89")
                r = rng(x, y, "planter")
                for k in range(5):
                    _clump(m, x + r.uniform(-.45, .45), y + r.uniform(-.15, .15), z + .5, .45, .3, r.choice(FLOWERS))

    # ---- shed yard: clothes line and a vending machine by the crossing
    if (sf.get("yard") is not None and shapely.covers(sf["yard"], Point(-42.5, -83.5))):
        _clothesline(m, -44.0, -84.0, 3.0, 1.5)
    _vending(m, -45.0, -85.1, rot=115)


# ------------------------------------------------------------------ data helpers
def _kindergarten_free(cell):
    """the free ground of the DG #93 plot inside our focus box (largest piece)"""
    a = next((a for a in D.in_cell("areas", cell) if a["id"] == "w313090266"), None)
    if a is None: return None
    F = Polygon(a["ring"]).intersection(box(-160, -147, -115, -110))
    F = F.difference(Polygon(D.by_id["w444819892"].ring))
    sf = surfaces(cell)
    for k in ("building", "carriageway", "parking", "pavement", "path_paved", "cut", "water"):
        g = sf.get(k)
        if g is not None: F = F.difference(g)
    F = shapely.make_valid(F)
    parts = [F] if F.geom_type == "Polygon" else [g for g in F.geoms if g.geom_type == "Polygon"]
    if not parts: return None
    return max(parts, key=lambda g: g.area)


def _terrace_free(cell):
    a = next((a for a in D.in_cell("areas", cell) if a["id"] == "w1577990566"), None)
    if a is None: return None
    return Polygon(a["ring"]).difference(Polygon(D.by_id["w340294793"].ring))


# ------------------------------------------------------------------ props
def place(cell):
    r = rng(cell, "cellprops")
    # play equipment at the three mapped playground points (offset clear of the sandboxes)
    for name, (x, y), rot in (
        ("swing", (-83.9, -113.0), 20), ("slide", (-88.5, -106.5), 330),
        ("climbing_frame", (-107.1, -78.0), 150), ("seesaw", (-103.5, -84.0), 60),
        ("spring_rider", (-49.5, -134.5), 240)):
        if surfaces(cell).get("building") is None or not shapely.covers(surfaces(cell)["building"], Point(x, y)):
            yield "furniture/" + name, x, y, float(ground(x, y)) + .06, rot, 1.0
    # kindergarten yard equipment
    F = _kindergarten_free(cell)
    if F is not None and not F.is_empty:
        for name, (x, y), rot in (("swing", (-133.0, -124.5), 45), ("slide", (-139.0, -129.0), 125),
                                  ("seesaw", (-144.0, -133.0), 135)):
            if F.buffer(-1.5).contains(Point(x, y)):
                yield "furniture/" + name, x, y, float(ground(x, y)) + .06, rot, 1.0
    # a couple of extra benches under the trees of the park strip
    for (x, y, rot) in ((-95.5, -99.5, 100), (-77.0, -112.0, 250)):
        yield "furniture/bench", x, y, float(ground(x, y)) + .06, rot, 1.0
    # cafe tables are built geometry; chairs come with them