"""c42_-10: the north-west end of zh.k. Mladost 2 - bl. 231 (two 1976 ЕПЖС slabs on
Малкият принц), DG 186 "Denitsa", and the head of park "100 godini Sofia" with its two
ponds, playgrounds and the small community garden plots at the south-west corner.

What the shared modules leave empty and this file fills (lod 0 only):
  - worn dirt desire-lines across the grass: the shortcuts residents really take from
    the stairwell doors to the pavement, the playground and the pond benches;
  - the two leisure=garden plots at the south-west: a wire fence of tyre-post clothes
    lines, hanging laundry and two vegetable beds each;
  - picnic tables on the grass at the pond edge, waste containers and bins at the
    stairwell doors of bl. 231 (place()).
Nothing is put in a traffic lane, on water or inside a building; heights from ground()."""
import math
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "pitch": .06, "flowerbed": .06, "bare": .02}
_WALK = ("grass", "yard", "wood", "path_unpaved", "playground", "pitch")
_CLOTH = ["#b9b3a6", "#8fa0a8", "#c9b896", "#a8603f", "#7d8a92", "#d8d2c2"]   # sun-faded laundry


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and g.covers(p):
            return k
    return None


def _ok(sf, x, y):
    """grass-like ground a person can walk across, never a lane / water / building"""
    c = _cls(sf, x, y)
    return c in _WALK and not R.in_lane(x, y, .3)


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _worn(m, sf, pts, w=.85):
    """a worn dirt path: keep only the stretches that cross grass, drape them 4 cm
    below the grass top so they read as a rut, not as paving"""
    line = LineString(pts)
    run = []
    for i in range(int(line.length) + 1):
        p = line.interpolate(min(i, line.length)); x, y = p.x, p.y
        if _ok(sf, x, y):
            run.append((x, y))
        elif len(run) > 3:
            m.drape("soil", LineString(run).buffer(w / 2, cap_style=2), .015, 3.0)
            run = []
        else:
            run = []
    if len(run) > 3:
        m.drape("soil", LineString(run).buffer(w / 2, cap_style=2), .015, 3.0)


def _clothesline(m, sf, p, q, r):
    """two posts, a wire and a few pieces of laundry between them"""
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
        h = r.uniform(.65, .95)
        w = r.uniform(.5, .8)
        m.quad("fabric", (cx - ux * w / 2 - uy * .03, cy - uy * w / 2 + ux * .03, cz + 1.32),
               (cx + ux * w / 2 - uy * .03, cy + uy * w / 2 + ux * .03, cz + 1.32),
               (cx + ux * w / 2 + uy * .03, cy + uy * w / 2 - ux * .03, cz + 1.32 - h),
               (cx - ux * w / 2 + uy * .03, cy - uy * w / 2 - ux * .03, cz + 1.32 - h),
               color=r.choice(_CLOTH))


def _bed(m, sf, x, y, w, h, rot):
    """a small vegetable bed: soil box a little above the grass"""
    if not _ok(sf, x, y):
        return
    m.box("soil", (x, y, ground(x, y) + .10), (w, h, .16), rot=rot)


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    r = rng(cell, "detail")
    # desire-lines: stairwell doors -> pavement -> playground / pond benches
    for pts in (
        [(6668, -3508), (6660, -3496), (6652, -3488)],
        [(6700, -3520), (6694, -3510), (6688, -3502)],
        [(6712, -3528), (6706, -3536), (6700, -3542)],
        [(6770, -3540), (6762, -3548), (6756, -3552)],
        [(6790, -3524), (6786, -3530), (6782, -3534)],
        [(6624, -3582), (6620, -3570), (6616, -3560)],
        [(6663, -3524), (6655, -3530), (6648, -3536)],
    ):
        _worn(m, sf, pts)
    # community garden plots at the south-west corner
    _clothesline(m, sf, (6621, -3585), (6628, -3580), r)
    _clothesline(m, sf, (6617, -3593), (6624, -3589), r)
    _bed(m, sf, 6622, -3583, 4.0, 1.2, 12)
    _bed(m, sf, 6621, -3590, 4.0, 1.2, 12)
    _bed(m, sf, 6626, -3582, 1.2, 3.0, 0)
    # a gravel spread and a bench-free lawn edge by the big pond
    _worn(m, sf, [(6760, -3578), (6770, -3576), (6780, -3572)], w=1.6)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    # picnic tables on the grass at the pond edge
    for (x, y, rot) in ((6756, -3577, 20), (6768, -3584, -15), (6798, -3543, 60), (6752, -3552, 90)):
        if _ok(sf, x, y) and not R.in_lane(x, y, .5):
            yield "furniture/picnic_table", x, y, _z(sf, x, y), rot, 1.0
    # waste containers and bins at the stairwell doors of bl. 231 (both halves)
    for bid in ("w298462953", "w166111216"):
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
            yield "furniture/bin_steel", px + 2.0, py + 1.0, _z(sf, px + 2.0, py + 1.0), r.uniform(0, 360), 1.0
            n += 1