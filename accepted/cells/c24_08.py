"""Cell c24_08 — villa & garden district around bul. "Св. Наум" (Lozenets).

Low 1930s–70s plastered blocks with big shared back courts. The courts are
mown grass with worn dirt shortcuts, a few clotheslines, and one kindergarten
playground in the ДГ №141 yard. Nothing tall stands in the courts; villa
gardens get low hedges along the pavement.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box
from ks import roads as R

MUTED = ("#c9c2b2", "#b9a98f", "#a8b0ae", "#c4b39a", "#9aa39c", "#d0c8b8")


def _court(S, x, y):
    """True when (x,y) lies on open ground (yard/grass) of a big court."""
    for k in ("yard", "grass"):
        g = S.get(k)
        if g is not None and g.contains(Point(x, y)):
            return True
    return False


def _near_buildings():
    """Union of every building footprint near this cell (same set the checker uses)."""
    bx = cell_box("c24_08").buffer(15)
    return shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(bx)]) or shapely.Point(1e7, 1e7)


def _open(S, x, y, margin=1.2, B=None):
    """Free spot for a standing object: not in a lane, not inside a building, on ground."""
    if R.in_lane(x, y, margin):
        return False
    if B is None:
        B = _near_buildings()
    if B.buffer(-.3).contains(Point(x, y)):
        return False
    return True


def _worn(S, m, pts, w=1.3, dz=.09):
    """Worn dirt shortcut: soil ribbon draped just above the grass."""
    line = LineString(pts).simplify(.5).buffer(w / 2, cap_style=2, join_style=2)
    g = S.get("yard")
    if g is not None:
        line = line.intersection(g)
    if line.is_empty:
        return
    m.drape("soil", line, dz=dz, step=2.0)


def _hedge(m, x, y, w, h, rot, crossed=True):
    """A clipped hedge: two crossed leaf cards (the material is double-sided)."""
    a = math.radians(rot)
    z0 = ground(x, y)
    for i, da in enumerate((0.0, math.pi / 2 if crossed else 0.0)):
        dx, dy = math.cos(a + da), math.sin(a + da)
        m.quad("hedge",
               (x - dx * w / 2, y - dy * w / 2, z0),
               (x + dx * w / 2, y + dy * w / 2, z0),
               (x + dx * w / 2, y + dy * w / 2, z0 + h),
               (x - dx * w / 2, y - dy * w / 2, z0 + h),
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def _clothesline(m, x, y, rot, r, n_cloths=4):
    """Two steel posts, a wire sagging between them, a few cloths."""
    a = math.radians(rot)
    dx, dy = math.cos(a), math.sin(a)
    L = 6.0 + r.uniform(0, 2.5)
    z0 = ground(x, y)
    p0, p1 = (x - dx * L / 2, y - dy * L / 2), (x + dx * L / 2, y + dy * L / 2)
    for px, py in (p0, p1):
        m.tube("metal", [(px, py, z0), (px, py, z0 + 1.8)], .035, sides=6)
    # wire with a slight sag
    n = 6
    wire = []
    for i in range(n + 1):
        t = i / n
        px = p0[0] + (p1[0] - p0[0]) * t
        py = p0[1] + (p1[1] - p0[1]) * t
        wire.append((px, py, z0 + 1.75 - .18 * math.sin(math.pi * t)))
    m.tube("metal_dark", wire, .008, sides=4)
    for i in range(n_cloths):
        t = .12 + .76 * (i + r.uniform(-.05, .05)) / n_cloths
        if t <= 0 or t >= 1:
            continue
        px = p0[0] + (p1[0] - p0[0]) * t
        py = p0[1] + (p1[1] - p0[1]) * t
        pz = z0 + 1.72 - .18 * math.sin(math.pi * t)
        h = r.uniform(.7, 1.1)
        wd = r.uniform(.5, .8)
        col = MUTED[r.randrange(len(MUTED))]
        # cloth hangs in the plane across the wire, waving a little
        sway = r.uniform(-.15, .15)
        m.quad("fabric",
               (px - dx * wd / 2, py - dy * wd / 2, pz),
               (px + dx * wd / 2, py + dy * wd / 2, pz),
               (px + dx * wd / 2 + sway * dy, py + dy * wd / 2 - sway * dx, pz - h),
               (px - dx * wd / 2 + sway * dy, py - dy * wd / 2 - sway * dx, pz - h),
               color=col)


def build(cell, m, lod):
    if lod > 0:
        return                                     # the courts carry no far-lod detail
    S = surfaces(cell)
    B = _near_buildings()
    r = rng(cell, "details")

    # ---- sand under the kindergarten playground (the yard itself is plain grass)
    for cx, cy, rr in [(3043.0, 30.5, 5.5), (3049.0, 29.0, 5.0), (3053.5, 32.0, 4.0)]:
        m.drape("sand", shapely.Point(cx, cy).buffer(rr, resolution=12), dz=.07, step=2.0)

    # ---- worn dirt shortcuts through the two big back courts
    _worn(S, m, [(3092, 70), (3089, 58), (3085, 48), (3087, 38), (3091, 28), (3089, 17)])
    _worn(S, m, [(3046, 122), (3062, 118), (3080, 116), (3098, 114), (3112, 110), (3120, 104)])
    _worn(S, m, [(3060, 117), (3057, 126), (3061, 134)])          # spur to a back door
    _worn(S, m, [(3173, 26), (3176, 18), (3180, 13)], w=1.1)      # small yard off Милин камък

    # ---- clotheslines in the sunny courts (away from service lanes and houses)
    for x, y, rot in [(3078, 44, 15), (3101, 30, -20), (3094, 24, 80), (3070, 126, 5), (3096, 130, -75),
                      (3106, 122, 30), (3084, 108, -60)]:
        a = math.radians(rot)
        L = 8.0
        pts = [(x + math.cos(a) * t * L / 2, y + math.sin(a) * t * L / 2) for t in (-1, -.5, 0, .5, 1)]
        if all(_open(S, px, py, 1.0, B) and 2 < px < 3198 and 2 < py < 198 for px, py in pts):
            _clothesline(m, x, y, rot, r, n_cloths=r.randrange(3, 6))

    # ---- flowerbed strip along the Св. Наум pavement in front of the shops
    g = S.get("pavement")
    if g is not None:
        for x0, x1 in [(3050, 3062), (3098, 3112), (3140, 3152)]:
            bed = box(x0, 78.2, x1, 79.4).intersection(g.buffer(1.5))
            if not bed.is_empty:
                m.drape("soil", bed, dz=.10, step=2.0)
                for i in range(int((x1 - x0) / 1.1)):
                    px = x0 + .6 + i * 1.1
                    if g.buffer(2.5).contains(Point(px, 78.8)) and _open(S, px, 78.8, 1.5, B):
                        _hedge(m, px, 78.8, .8, .55, r.uniform(-8, 8), crossed=False)


def place(cell):
    """Benches, bins and the kindergarten playground."""
    S = surfaces(cell)
    B = _near_buildings()
    r = rng(cell, "place")
    out = []

    def ok(x, y, margin=1.0):
        return _open(S, x, y, margin, B)

    # benches on the Св. Наум pavement (north and south sides), facing the street;
    # a bin beside every second bench
    x = 3044.0
    n = 0
    while x < 3194 and n < 6:
        for y, rot in ((78.6, 180.0), (64.4, 0.0)):
            if n < 6 and x > 3090 and _open(S, x, y, .8, B):
                out.append(("furniture/bench_iron" if r.random() < .5 else "furniture/bench",
                            x, y, ground(x, y), rot + r.uniform(-6, 6), .92 + .16 * r.random()))
                out.append(("furniture/bin_steel", x + 2.2, y, ground(x + 2.2, y), r.uniform(0, 360), 1.0))
                n += 1
        x += 14.0 + r.uniform(0, 8)

    # ---- kindergarten playground in the southern part of the ДГ yard
    # (building sits at y 45..60, yard runs down to y ~15)
    zx, zy = 3047.0, 30.0
    if ok(zx, zy, 2.0):
        items = [("furniture/slide", -5.0, 1.5, 20), ("furniture/swing", 4.5, 2.0, -35),
                 ("furniture/climbing_frame", 1.0, 5.5, 90), ("furniture/spring_rider", 6.0, -2.5, 140),
                 ("furniture/seesaw", -2.0, -3.5, 65)]
        for name, dx, dy, rot in items:
            x, y = zx + dx, zy + dy
            if ok(x, y, 2.5):
                out.append((name, x, y, ground(x, y), rot + r.uniform(-8, 8), .95 + .1 * r.random()))
        # benches for the teachers along the south fence, and a bin
        for x, y in [(3036, 19.5), (3058, 19.0)]:
            if ok(x, y, 1.0):
                out.append(("furniture/bench", x, y, ground(x, y), 0.0, 1.0))
        out.append(("furniture/bin_steel", 3062.5, 24.0, ground(3062.5, 24.0), 40.0, 1.0))
        # shrubs screening the playground from the flat behind
        x = 3029.0
        while x < 3072:
            y = 16.8
            if ok(x, y, .8):
                out.append(("trees/shrub", x, y, ground(x, y), r.uniform(0, 360), .8 + .5 * r.random()))
            x += r.uniform(1.6, 2.6)
    return out