"""c46_-10 — Младост 3, east end: blk 304 / 389 / 390, the Kaufland box and the
small "Гранд Каньон" garden by blk 303's east wall.

Hand-made details the shared modules do not cover:
  * concrete door slabs in front of every mapped entrance
  * the mapped playground point (7555.1,-3507.1) has no area record: sand bed + kerb + a small set
  * the 37 m2 leisure=garden gets soil beds, a kerb, flower clumps and a bench
  * worn dirt paths in the block courtyards, "П" signs at the parking entrances
Standalone file: helpers are copied in, nothing is imported from other cell files.
"""
import math
import numpy as np
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union

from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from signs import sign_uv

CELL = "c46_-10"

_BLD = None
def _bld():
    """Union of all building footprints in the cell: nothing may stand inside them."""
    global _BLD
    if _BLD is None:
        _BLD = unary_union([Polygon(b["ring"]) for b in D.in_cell("buildings", CELL)])
    return _BLD

PLAYGROUND = (7555.1, -3507.1)          # mapped playground point, no area record
PARKING_ENTRANCES = [(7568.4, -3479.8), (7552.8, -3542.8), (7593.3, -3417.2), (7549.4, -3479.2), (7597.9, -3473.0)]
WORN = [  # worn dirt in the courtyards of blk 389 / 304 / 390 and around the playground
    (7562, -3505, 2.6), (7566, -3512, 2.2), (7558, -3517, 2.4), (7568, -3520, 2.0),
    (7513, -3560, 2.6), (7517, -3566, 2.2), (7509, -3570, 2.2),
    (7550, -3457, 2.4), (7554, -3463, 2.0),
]
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]


def blob(cx, cy, r, rr, n=11, wob=.5, sq=1.0, ang=0.0):
    """Soft noisy ellipse polygon (same recipe as ground/areas)."""
    a0 = rr.uniform(0, 2 * math.pi); ca, sa = math.cos(ang), math.sin(ang); pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad = r * (1 + wob * (rr.random() * 2 - 1))
        x, y = rad * math.cos(a), rad * math.sin(a) * sq
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return Polygon(pts)


def _door(b, e):
    """World position + outward normal of one mapped entrance of building b."""
    ed = b.edges[e["edge"]]; ring = b.ring; i = ed["i"] % len(ring)
    p0 = np.asarray(ring[i], float); p1 = np.asarray(ring[(i + 1) % len(ring)], float)
    d = p1 - p0; L = float(np.hypot(*d)) or 1.0
    at = min(max(float(e.get("at", 0)), 0.0), L)
    return p0 + d / L * at, np.asarray(ed["normal"], float)


def _slab_dz(x, y):
    S = surfaces(CELL)
    for cl, dz in (("pavement", .13), ("path_paved", .13), ("parking", 0.0), ("carriageway", 0.0),
                   ("yard", .06), ("grass", .06), ("bare", .06)):
        g = S.get(cl)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return dz + .025
    return None


def _free_spot(x, y, r, classes):
    S = surfaces(CELL); B = _bld()
    for rad in (r * .5, r, r * 1.5):
        for i in range(8):
            a = math.radians(i * 45.0)
            xx, yy = x + rad * math.cos(a), y + rad * math.sin(a)
            if any((g := S.get(cl)) is not None and not g.is_empty and g.contains(Point(xx, yy)) for cl in classes) \
                    and not B.contains(Point(xx, yy)) and not R.in_lane(xx, yy, .4):
                return xx, yy
    return None


def _clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: a coloured flower clump (recipe from ground/areas)."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        for flip in (1, -1):                                  # both sides visible
            a, b = (x - dx, y - dy), (x + dx, y + dy)
            if flip < 0: a, b = b, a
            m.quad("plastic", (a[0], a[1], z), (b[0], b[1], z), (b[0], b[1], z + h), (a[0], a[1], z + h), color=color)


# ===============================================================================
#  geometry
# ===============================================================================

def _p_sign(m, x, y, rot):
    """A blue "П" parking sign on a single post, facing rot degrees."""
    z = float(ground(x, y)) + .13
    m.tube("metal", [(x, y, z), (x, y, z + 2.3)], .04, 6, color="#6b675f")
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    t = (-sa, ca)                                              # along the sign face
    s = .26
    m.box("metal_dark", (x, y, z + 2.0), (.05, .62, .62), rot=rot, color="#3c4043")
    m.quad("sign", (x - s * t[0] + .04 * ca, y - s * t[1] + .04 * sa, z + 1.69),
           (x + s * t[0] + .04 * ca, y + s * t[1] + .04 * sa, z + 1.69),
           (x + s * t[0] + .04 * ca, y + s * t[1] + .04 * sa, z + 2.31),
           (x - s * t[0] + .04 * ca, y - s * t[1] + .04 * sa, z + 2.31), uv=sign_uv("parking_p"))


def _playground(m, lod):
    x, y = PLAYGROUND
    rr = rng(CELL, "play")
    bed = blob(x, y, 7.0, rr, n=13, wob=.35).intersection(cell_box(CELL)).difference(_bld())
    if bed.is_empty: return
    m.drape("sand", bed, .085, 4, "#dfe3e0")                   # pale cool sand over the yard (.06)
    if lod: return
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .11), (-.06, .11)], list(bed.exterior.coords),
            closed=True, z=lambda xs, ys: ground(xs, ys) + .085, caps=False)
    for k in range(3):                                         # worn patches on the bed
        p = blob(x + rr.uniform(-3, 3), y + rr.uniform(-3, 3), rr.uniform(1.8, 3.0), rr, sq=.8).intersection(bed)
        if p.area > 3: m.drape("sand", p, .11, 4, "#d3d9d6")


def _garden(m, lod):
    """The small mapped garden by the blk-303 east wall: soil beds, kerb, flowers, one bench."""
    poly = None
    for a in D.areas:
        if a["cell"] == CELL and a["kind"] == "leisure=garden":
            poly = Polygon(a["ring"]).intersection(cell_box(CELL)); break
    if poly is None or poly.is_empty: return
    rr = rng(CELL, "garden")
    g0 = poly.buffer(-.8)
    if g0.is_empty: return
    for (ux, uy, r) in ((.32, .38, 1.9), (.68, .62, 2.0)):
        px = poly.bounds[0] + (poly.bounds[2] - poly.bounds[0]) * ux
        py = poly.bounds[1] + (poly.bounds[3] - poly.bounds[1]) * uy
        bed = blob(px, py, r, rr, sq=rr.uniform(.7, 1.0), ang=rr.uniform(0, 3.14)).intersection(poly).difference(_bld())
        if bed.area < 1: continue
        m.drape("soil", bed, .085, 2)
        if lod: continue
        m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, .14), (-.05, .14)], list(bed.exterior.coords),
                closed=True, z=lambda xs, ys: ground(xs, ys) + .085, caps=False)
        for _ in range(int(bed.area * 1.8)):                   # flower clumps
            q = Point(rr.uniform(bed.bounds[0], bed.bounds[2]), rr.uniform(bed.bounds[1], bed.bounds[3]))
            if not bed.contains(q): continue
            _clump(m, q.x, q.y, float(ground(q.x, q.y)) + .085, rr.uniform(.45, .7), rr.uniform(.35, .6), rr.choice(FLOWERS))


def build(cell, m, lod):
    if cell != CELL: return
    rr = rng(CELL, "detail")
    cb = cell_box(CELL)

    for (x, y, r) in WORN:                                     # worn dirt in the courtyards
        b = blob(x, y, r, rr, sq=rr.uniform(.6, 1.0), ang=rr.uniform(0, 3.14)).intersection(cb).difference(_bld())
        if b.area > 2: m.drape("soil", b, .085, 4, rr.choice(["#c9c2b4", "#c4bcae", "#cfc8ba"]))

    # concrete slab in front of every mapped entrance
    B = _bld()
    for b in D.in_cell("buildings", cell):
        b = D.by_id[b["id"]] if isinstance(b, dict) else b
        for e in (b.entrances or []):
            pos, n = _door(b, e)
            c = pos + n * 1.05
            if not cb.contains(Point(float(c[0]), float(c[1]))) or B.contains(Point(float(c[0]), float(c[1]))): continue
            dz = _slab_dz(float(c[0]), float(c[1]))
            if dz is None or dz > .2: continue                 # not onto the carriageway
            t = np.array([-n[1], n[0]])                        # along the wall
            ring = [(c[0] + t[0] * 1.2 + n[0] * .8, c[1] + t[1] * 1.2 + n[1] * .8),
                    (c[0] - t[0] * 1.2 + n[0] * .8, c[1] - t[1] * 1.2 + n[1] * .8),
                    (c[0] - t[0] * 1.2 - n[0] * .8, c[1] - t[1] * 1.2 - n[1] * .8),
                    (c[0] + t[0] * 1.2 - n[0] * .8, c[1] + t[1] * 1.2 - n[1] * .8)]
            m.drape("concrete", Polygon(ring), dz, 2, "#b9b5ac")

    for (ex, ey) in PARKING_ENTRANCES:                         # "П" sign at each parking entrance
        s = _free_spot(ex, ey, 3.0, ("pavement", "yard", "grass", "path_paved"))
        if s: _p_sign(m, s[0], s[1], math.degrees(math.atan2(ey - s[1], ex - s[0])))

    _playground(m, lod)
    _garden(m, lod)


# ===============================================================================
#  props
# ===============================================================================

def place(cell):
    if cell != CELL: return
    S = surfaces(CELL); B = _bld()

    def ok(x, y, classes):
        return any((g := S.get(cl)) is not None and not g.is_empty and g.contains(Point(x, y)) for cl in classes) \
            and not B.contains(Point(x, y)) and not R.in_lane(x, y, .35)

    # the small playground set on the sand bed (furniture module places none: no area record)
    x, y = PLAYGROUND
    for name, (dx, dy, rot) in (
        ("swing", (-2.6, 1.4, 340.0)), ("slide", (2.5, -1.6, 160.0)), ("spring_rider", (0.4, 3.1, 80.0)),
    ):
        xx, yy = x + dx, y + dy
        if ok(xx, yy, ("yard", "grass", "playground")):
            yield "furniture/" + name, xx, yy, float(ground(xx, yy)) + .09, rot, 0.9
    # a bench in the small garden, facing the beds
    if ok(7476.6, -3531.0, ("yard", "grass", "path_paved")):
        yield "furniture/bench_iron", 7476.6, -3531.0, float(ground(7476.6, -3531.0)) + .06, 300.0, 1.0