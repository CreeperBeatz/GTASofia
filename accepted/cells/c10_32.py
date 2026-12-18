"""c10_32 - Кубрат street: the small houses behind their hedges, the warehouses south of
them, and the steep footway/steps that climbs from the residential street down to the
service yard. What the street needs: lamp poles at the unmapped west end of Кубрат,
benches and bins along the footway, a steel handrail on the steps, containers by the
warehouse doors and bollards closing the cul-de-sac where the cars must turn.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, roads

# ------------------------------------------------------------------ helpers (standalone)
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "flowerbed": .06, "path_unpaved": .02}

def _sur(cell):
    s = _sur.__dict__.setdefault("c", {})
    if cell not in s:
        sf = surfaces(cell)
        for g in sf.values(): shapely.prepare(g)
        s[cell] = sf
    return s[cell]

def _cls(cell, x, y):
    pt = Point(x, y)
    for k, g in _sur(cell).items():
        if g.contains(pt): return k
    return None

def _ok(cell, x, y):
    return _cls(cell, x, y) not in _BLOCK

def _z(cell, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(cell, x, y), 0.0)

def _face(x, y, tx, ty):
    return math.degrees(math.atan2(ty - y, tx - x))

_KUBRAT = LineString([(239, 4959), (254, 4953), (296, 4942)])
_STEPS = LineString([(296, 4942), (315, 4912)])
_FOOT1 = LineString([(315, 4912), (321, 4897), (324, 4892)])
_FOOT2 = LineString([(332, 4878), (338, 4869), (353, 4851), (368, 4841)])

def _rail(cell, m, ln, side, off=1.55, h=.95, post_every=3.0, step=1.5, trim=2.0):
    """Steel handrail along a steep footway/steps: posts + two rails, z follows the ground.
    Both ends are trimmed so no post lands where the path meets a road."""
    a0, a1 = trim, ln.length - trim
    if a1 - a0 < 3: return
    n = int((a1 - a0) / step)
    pts, posts = [], []
    for i in range(n + 1):
        s = a0 + (a1 - a0) * i / n
        q = ln.interpolate(s)
        a = ln.interpolate(max(0, s - .5)); b = ln.interpolate(min(ln.length, s + .5))
        dx, dy = b.x - a.x, b.y - a.y; d = math.hypot(dx, dy) or 1
        x, y = q.x - dy * side * off, q.y + dx * side * off
        z = float(ground(x, y))
        pts.append((x, y, z))
        if i % max(1, round(post_every / step)) == 0 or i == n:
            posts.append((x, y, z))
    m.tube("metal", [(x, y, z + h) for x, y, z in pts], .022)
    m.tube("metal", [(x, y, z + h * .62) for x, y, z in pts], .02)
    for x, y, z in posts:
        m.tube("metal_dark", [(x, y, z - .05), (x, y, z + h)], .026)

def build(cell, m, lod):
    """Handrails on the steps and the steep footway below Кубрат street."""
    if lod > 0: return
    _rail(cell, m, _STEPS, +1, trim=4.0)      # east side of the steps
    _rail(cell, m, _FOOT1, +1)
    _rail(cell, m, _FOOT2, -1, trim=7.0)      # west side, well clear of the big road junction

def place(cell):
    r = rng(cell, "cells")

    # ---- lamp poles at the unmapped west end of Кубрат (data has none before x=307)
    for s, side in ((12, -1), (42, -1), (52, 1)):
        q = _KUBRAT.interpolate(s)
        a = _KUBRAT.interpolate(max(0, s - .5)); b = _KUBRAT.interpolate(min(_KUBRAT.length, s + .5))
        dx, dy = b.x - a.x, b.y - a.y; n = math.hypot(dx, dy) or 1; dx, dy = dx / n, dy / n
        x, y = q.x - dy * side * 4.2, q.y + dx * side * 4.2
        if _ok(cell, x, y) and not roads.in_lane(x, y, .25):
            yield "lights/lamp_steel", x, y, _z(cell, x, y), math.degrees(math.atan2(q.y - y, q.x - x)), .95

    # ---- benches + bins along the footway that runs down past the steps
    for bx, by, tx, ty in ((322.5, 4894.5, 320.0, 4896.0), (349.0, 4856.5, 353.0, 4851.0)):
        if not _ok(cell, bx, by): continue
        yield "furniture/bench_iron", bx, by, _z(cell, bx, by), _face(bx, by, tx, ty), 1.0
    for bxn, byn in ((325.0, 4893.0), (352.0, 4853.5), (306.0, 4928.0), (361.0, 4865.0)):
        if _ok(cell, bxn, byn):
            yield "furniture/bin_steel", bxn, byn, _z(cell, bxn, byn), r.uniform(0, 360), 1.0

    # ---- bollards closing the cul-de-sac where the steps begin
    e = _KUBRAT.coords[-1]
    a = _KUBRAT.interpolate(_KUBRAT.length - 1); b = _KUBRAT.interpolate(_KUBRAT.length)
    dx, dy = b.x - a.x, b.y - a.y; n = math.hypot(dx, dy) or 1; dx, dy = dx / n, dy / n
    for t in (-2.3, 0.0, 2.3):
        x, y = e[0] + dx * 1.2 - dy * t, e[1] + dy * 1.2 + dx * t
        if _ok(cell, x, y) and not roads.in_lane(x, y, .2):
            yield "furniture/bollard_stone", x, y, _z(cell, x, y), 0, 1.0

    # ---- waste containers by the warehouse doors and the small shop
    for gx, gy, ang in ((240.0, 4835.0, 0.0), (277.0, 4781.0, 90.0)):
        if not _ok(cell, gx, gy): continue
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for i in range(1 + int(r.random() < .5)):
            x, y = gx + ca * 1.7 * i, gy + sa * 1.7 * i
            if not _ok(cell, x, y) or roads.in_lane(x, y, .3): continue
            yield ("furniture/container_green" if r.random() < .25 else "furniture/container"), x, y, \
                  _z(cell, x, y), ang + r.uniform(-4, 4), 1.0
        for _ in range(r.choice((1, 2, 2))):
            u, v = r.uniform(-1, 1.5), r.choice((-1, 1)) * r.uniform(.8, 1.1)
            x, y = gx + ca * u - sa * v, gy + sa * u + ca * v
            if _ok(cell, x, y) and not roads.in_lane(x, y, .3):
                yield "furniture/trashbag", x, y, _z(cell, x, y), r.uniform(0, 360), r.uniform(.85, 1.15)

    # ---- hydrants: one on Кубрат, one at the foot of the steps
    for hx, hy in ((271.0, 4947.5), (331.0, 4845.5)):
        if _ok(cell, hx, hy) and not roads.in_lane(hx, hy, .3):
            yield "furniture/hydrant", hx, hy, _z(cell, hx, hy), 0, 1.0