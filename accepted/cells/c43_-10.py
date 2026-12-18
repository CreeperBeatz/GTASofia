"""c43_-10: zh.k. Mladost 2 north-east - bl. 225 and 226 (1974/76 ЕПЖС slabs), the
grounds of DG 28 "Yan Bibiyan" kindergarten, the park belt to the east and the
surface car park by the service road.

Filled here (lod 0 only): worn desire-lines from the stair doors and the kindergarten
gate across the grass to the footways; the table-tennis pitch gets its tables; the one
leisure=garden plot by bl. 225 gets a clothes line and beds; the car park gets an
entry booth; containers and bins at the stairwell doors (place())."""
import math
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "pitch": .06, "flowerbed": .06, "bare": .02}
_WALK = ("grass", "yard", "wood", "path_unpaved", "playground", "pitch")
_CLOTH = ["#b9b3a6", "#8fa0a8", "#c9b896", "#a8603f", "#7d8a92"]


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and g.covers(p):
            return k
    return None


def _ok(sf, x, y):
    c = _cls(sf, x, y)
    return c in _WALK and not R.in_lane(x, y, .3)


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _worn(m, sf, pts, w=.85):
    line = LineString(pts)
    run = []
    for i in range(int(line.length) + 1):
        p = line.interpolate(min(i, line.length)); x, y = p.x, p.y
        if _ok(sf, x, y):
            run.append((x, y))
        else:
            if len(run) > 3:
                m.drape("soil", LineString(run).buffer(w / 2, cap_style=2), .015, 3.0)
            run = []
    if len(run) > 3:
        m.drape("soil", LineString(run).buffer(w / 2, cap_style=2), .015, 3.0)


def _clothesline(m, sf, p, q, r):
    if not (_ok(sf, *p) and _ok(sf, *q)):
        return
    zp, zq = ground(*p), ground(*q)
    for (x, y, z) in (p + (zp,), q + (zq,)):
        m.tube("metal_dark", [(x, y, z), (x, y, z + 1.45)], .035, 6)
    m.tube("metal_dark", [(p[0], p[1], zp + 1.4), (q[0], q[1], zq + 1.4)], .007, 4)
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    for i in range(3):
        t = .22 + .28 * i + r.uniform(-.04, .04)
        cx, cy = p[0] + dx * t, p[1] + dy * t
        cz = zp + (zq - zp) * t
        h, w = r.uniform(.65, .95), r.uniform(.5, .8)
        m.quad("fabric", (cx - ux * w / 2 - uy * .03, cy - uy * w / 2 + ux * .03, cz + 1.32),
               (cx + ux * w / 2 - uy * .03, cy + uy * w / 2 + ux * .03, cz + 1.32),
               (cx + ux * w / 2 + uy * .03, cy + uy * w / 2 - ux * .03, cz + 1.32 - h),
               (cx - ux * w / 2 + uy * .03, cy - uy * w / 2 - ux * .03, cz + 1.32 - h),
               color=r.choice(_CLOTH))


def _bed(m, sf, x, y, w, h, rot):
    if _ok(sf, x, y):
        m.box("soil", (x, y, ground(x, y) + .10), (w, h, .16), rot=rot)


def _tt_table(m, x, y, rot):
    """table-tennis table on the mapped pitch: 2.74 x 1.53 m top at 0.76 m"""
    z = float(ground(x, y)) + .06
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def P(u, v):
        return (x + u * c - v * s, y + u * s + v * c)
    m.box("pvc", (x, y, z + .76), (2.74, 1.53, .04), rot=rot, color="#3f6e63")
    for (u, v) in ((-1.2, -.6), (1.2, -.6), (-1.2, .6), (1.2, .6)):
        px, py = P(u, v)
        m.box("metal_dark", (px, py, z + .37), (.06, .06, .74), rot=rot)
    a, b = P(0, -.76), P(0, .76)
    m.quad("plastic", (a[0], a[1], z + .76), (b[0], b[1], z + .76),
           (b[0], b[1], z + .9125), (a[0], a[1], z + .9125), color="#e8e6df")


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    r = rng(cell, "detail")
    for pts in (
        [(6830, -3470), (6826, -3480), (6823, -3490)],      # bl. 225 doors -> residential street
        [(6836, -3452), (6830, -3462), (6826, -3470)],
        [(6870, -3540), (6864, -3530), (6858, -3522)],      # bl. 226 -> service road
        [(6898, -3520), (6894, -3508), (6890, -3498)],
        [(6900, -3520), (6906, -3506), (6912, -3494)],      # kindergarten yard
        [(6946, -3462), (6952, -3450), (6958, -3440)],
        [(6978, -3470), (6972, -3458), (6966, -3448)],
        [(6868, -3444), (6862, -3436), (6856, -3428)],      # garden plot -> path
    ):
        _worn(m, sf, pts)
    _tt_table(m, 6886, -3589, 8)
    _clothesline(m, sf, (6865, -3447), (6871, -3443), r)
    _bed(m, sf, 6866, -3445, 3.6, 1.1, -20)
    _bed(m, sf, 6869, -3442, 1.1, 2.6, 0)
    # car-park entry booth where the service road meets the surface parking
    bx, by = 6974.0, -3549.0
    if _cls(sf, bx, by) not in ("building", "carriageway", "water"):
        z = float(ground(bx, by))
        m.box("concrete", (bx, by, z + 1.15), (1.8, 1.8, 2.3), rot=18)
        m.box("flat", (bx, by, z + 2.36), (2.0, 2.0, .12), rot=18)
        m.box("glass_shop", (bx + .55, by + .8, z + 1.5), (1.0, .06, .9), rot=18)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    for bid in ("w166111195", "w166111201"):
        b = D.by_id.get(bid)
        if b is None:
            continue
        n = 0
        for e in b.entrances:
            if e["kind"] != "staircase" or n >= 2:
                continue
            ed = b.edges[e["edge"]]
            p0, p1 = b.ring[e["edge"]], b.ring[(e["edge"] + 1) % len(b.ring)]
            t = e["at"] / ed["len"]
            px = p0[0] + (p1[0] - p0[0]) * t + ed["normal"][0] * 3.2
            py = p0[1] + (p1[1] - p0[1]) * t + ed["normal"][1] * 3.2
            if R.in_lane(px, py, .5) or _cls(sf, px, py) in ("building", "carriageway", "water"):
                continue
            ang = math.degrees(math.atan2(ed["normal"][1], ed["normal"][0]))
            yield "furniture/container", px, py, _z(sf, px, py), ang, 1.0
            yield "furniture/bin_steel", px + 1.8, py + 1.2, _z(sf, px + 1.8, py + 1.2), r.uniform(0, 360), 1.0
            n += 1