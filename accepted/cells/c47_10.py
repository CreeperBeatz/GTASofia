"""c47_10 - the industrial fringe south of the yards.

Offices and workshops along the Боян Магесник service road, a big hall on the east,
a kindergarten with a fenced yard at the south, two short rail clips at the NE corner
(no shared ground module draws rail_rail, so the cell draws them itself: ballast,
sleepers, rail heads). Dirt lanes and gravel aprons connect the sheds; nothing is
placed in a traffic lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng
from ks.data import cell_box

X0, Y0, X1, Y1 = 7600.0, 400.0, 7800.0, 600.0

# --- rails (standard gauge, the approach copied from ground/tram.py)
GAUGE = 1.435
RAIL_W = 0.07
RAIL_OFF = GAUGE / 2 + RAIL_W / 2          # rail centre from track centre: 0.7525
BED_HALF = 1.7                             # ballast half width
BALLAST_DZ = 0.14                          # bed above the grass / forest floor
SLEEP_L, SLEEP_W = 2.5, 0.24               # sleeper, long axis across the track
SLEEP_PITCH = 1.3
SLEEP_Z = 0.26                             # sleeper head above ground
RAIL_Z = 0.30                              # rail head ribbon above ground
RAIL_TINT = "#7d7469"                      # rusty web, toned head
SLEEP_BASE = (0xa2, 0x9d, 0x92)            # grey-brown timber, per-sleeper stain
RAIL_SEG = 6.0                             # sample step of the rail polylines

SOIL = ("#a89a80", "#b2a488", "#9d8f76")   # worn dirt on grass and forest floor
GRAVEL = ("#c8c2b6", "#bfb9ac", "#d0cabd")
SOIL_DZ, GRAVEL_DZ, SAND_DZ = 0.07, 0.06, 0.08
WOOD = "#7d6f5c"                           # weathered fence timber
WIRE = "#4d4a45"


def _tan(g, s):
    a, b = g.interpolate(max(0.0, s - 0.2)), g.interpolate(min(g.length, s + 0.2))
    d = np.array([b.x - a.x, b.y - a.y])
    return d / max(np.hypot(*d), 1e-9)


def _rails_for(cell, m, lod):
    """Ballast + sleepers + rail heads on every rail_rail line clipped to the cell."""
    bx = cell_box(cell)
    jobs = []
    for r in D.roads:
        if r.get("kind") != "rail_rail":
            continue
        g = LineString(r["pts"])
        if not g.intersects(bx):
            continue
        for p in shapely.get_parts(g.intersection(bx)):
            if p.geom_type == "LineString" and p.length > 4:
                jobs.append((r["id"], p))
    if not jobs:
        return
    bed = unary_union([p.buffer(BED_HALF, cap_style=1, join_style=1) for _, p in jobs])
    m.drape("ballast", bed, BALLAST_DZ, 4 if lod == 0 else 8)
    if lod != 0:
        return
    for lid, p in jobs:
        L = p.length
        for k in range(math.ceil(0.8 / SLEEP_PITCH), math.floor((L - 0.8) / SLEEP_PITCH) + 1):
            s = 0.4 + k * SLEEP_PITCH
            if s > L - 0.4:
                break
            q = p.interpolate(s)
            d = _tan(p, s)
            nrm = np.array([-d[1], d[0]])
            zt = ground(q.x, q.y) + SLEEP_Z
            zb = ground(q.x, q.y) + BALLAST_DZ - 0.02
            w, l = SLEEP_W / 2, SLEEP_L / 2
            Q = lambda a, b: (q.x + d[0] * a + nrm[0] * b, q.y + d[1] * a + nrm[1] * b)
            f = rng(lid + "#" + str(k), "slp").uniform(0.82, 1.08)
            col = "#%02x%02x%02x" % tuple(min(255, int(c * f)) for c in SLEEP_BASE)
            m.quad("wood", (*Q(-w, -l), zt), (*Q(w, -l), zt), (*Q(w, l), zt), (*Q(-w, l), zt), color=col)
            m.quad("wood", (*Q(-w, l), zt), (*Q(w, l), zt), (*Q(w, l), zb), (*Q(-w, l), zb), color=col)
            m.quad("wood", (*Q(w, -l), zt), (*Q(-w, -l), zt), (*Q(-w, -l), zb), (*Q(w, -l), zb), color=col)
    for lid, p in jobs:
        n = max(2, int(p.length / RAIL_SEG) + 1)
        pts = [(q.x, q.y) for q in (p.interpolate(s) for s in np.linspace(0, p.length, n))]
        z = lambda xs, ys: ground(xs, ys) + RAIL_Z
        for sgn in (1, -1):
            m.ribbon("rail", pts, RAIL_W, z, offset=sgn * RAIL_OFF, color=RAIL_TINT)


def _strip(m, pts, w, dz, step, tints, key):
    """A worn strip along a polyline of (x, y) points, flat ends."""
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    m.drape("soil" if tints is SOIL else "gravel", g, dz=dz, step=step,
            color=rng(key, "tint").choice(tints))


def _fence(m, a, b, gate=None):
    """Wood posts every ~2.5 m and two wire runs; gate=(s_centre, half_width) leaves a gap."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, round(L / 2.5))
    for i in range(n + 1):
        s = i * L / n
        if gate and abs(s - gate[0]) < gate[1] + 0.35:
            continue
        x, y = a[0] + (b[0] - a[0]) * s / L, a[1] + (b[1] - a[1]) * s / L
        gz = ground(x, y)
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.05)], 0.055, 5, color=WOOD)
    if gate:                                              # thicker posts frame the gate
        for gs in (gate[0] - gate[1], gate[0] + gate[1]):
            x, y = a[0] + (b[0] - a[0]) * gs / L, a[1] + (b[1] - a[1]) * gs / L
            gz = ground(x, y)
            m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.15)], 0.07, 5, color=WOOD)
    runs = [(0.0, L)]
    if gate:
        runs = [(0.0, gate[0] - gate[1]), (gate[0] + gate[1], L)]
    for s0, s1 in runs:
        if s1 - s0 < 0.3:
            continue
        p0 = (a[0] + (b[0] - a[0]) * s0 / L, a[1] + (b[1] - a[1]) * s0 / L)
        p1 = (a[0] + (b[0] - a[0]) * s1 / L, a[1] + (b[1] - a[1]) * s1 / L)
        for h in (0.55, 0.95):
            m.tube("metal_dark", [(*p0, ground(*p0) + h), (*p1, ground(*p1) + h)], 0.022, 4, color=WIRE)


def build(cell, m, lod):
    _rails_for(cell, m, lod)
    r = rng(cell, "detail")
    st = 2 if lod == 0 else 4          # drape step for the small worn strips
    ag = 4 if lod == 0 else 8          # drape step for the gravel aprons

    # --- kindergarten w166203502 at the south: fenced yard on its north side.
    # Building north edge (7656.9,420.9)->(7706.3,411.5); the north fence bends at
    # M=(7678,425.5) to pass just south of the w363230371 tip at (7676.4,428.4);
    # the main path from the road end crosses the east fence half at its gate and
    # runs to the door at (7681.5,416.3).
    if lod == 0:
        _fence(m, (7659.3, 433.7), (7678, 425.5))                       # north west half
        _fence(m, (7678, 425.5), (7708.7, 424.3), gate=(13.6, 1.5))     # north east half, gate
        _fence(m, (7656.9, 420.9), (7659.3, 433.7))                     # west return
        _fence(m, (7706.3, 411.5), (7708.7, 424.3))                     # east return
    _strip(m, [(7706.9, 433.4), (7693, 425.5), (7683, 420), (7681.5, 416.5)], 2.2, SOIL_DZ, st, SOIL, "kg-path")
    _strip(m, [(7683, 420), (7674, 422.5), (7667.5, 423.3)], 1.8, SOIL_DZ, st, SOIL, "kg-branch")
    m.drape("sand", sbox(7660, 424.5, 7666.5, 429.5), SAND_DZ, ag, color=r.choice(("#c9b98e", "#c2b287")))
    # --- dirt lane from the Боян Магесник road past the sheds to the office yard
    _strip(m, [(7604.8, 468.3), (7603, 500), (7603, 522), (7604.2, 527), (7605.5, 530.5)], 2.6, SOIL_DZ, st, SOIL, "lane-a")
    # --- dirt track east of the offices up to the shed at the cell edge
    _strip(m, [(7611, 556), (7611.5, 562), (7610.5, 568), (7609.5, 576), (7614, 588), (7622, 594.5)], 2.2, SOIL_DZ, st, SOIL, "track-b")

    # --- gravel aprons hugging the walls
    off1 = shapely.Polygon([(7607.9, 534.4), (7608.4, 553.5), (7595.8, 553.8), (7595.3, 534.7)])
    shed1 = shapely.Polygon([(7607.3, 524.9), (7612.1, 524.9), (7612.0, 532.0), (7607.2, 531.9)])
    ap = LineString([(7599.9, 532.9), (7607.5, 532.6)]).buffer(1.6, cap_style=1)
    m.drape("gravel", ap.difference(off1.buffer(0.3)).difference(shed1.buffer(0.3)), GRAVEL_DZ, ag, color=r.choice(GRAVEL))
    off2 = shapely.Polygon([(7597.3, 574.9), (7597.1, 564.2), (7606.1, 564.0), (7606.3, 574.8)])
    ap = LineString([(7607.0, 565.5), (7607.0, 573.5)]).buffer(1.1, cap_style=1)
    m.drape("gravel", ap.difference(off2.buffer(0.3)), GRAVEL_DZ, ag, color=r.choice(GRAVEL))
    w20 = shapely.Polygon([(7587.8, 431.4), (7624.0, 434.5), (7622.7, 449.5), (7591.0, 447.0)])
    ap = LineString([(7600.6, 449.6), (7622.5, 451.7)]).buffer(2.0, cap_style=1)
    m.drape("gravel", ap.difference(w20.buffer(0.3)), GRAVEL_DZ, ag, color=r.choice(GRAVEL))
    hall = shapely.Polygon([(7632.4, 577.6), (7631.1, 559.5), (7682.9, 555.8), (7681.5, 536.3), (7632.6, 539.7),
                            (7631.3, 522.6), (7700.4, 517.7), (7704.3, 572.5), (7645.6, 576.5)])
    ap = LineString([(7633, 520.9), (7697, 516.2)]).buffer(2.0, cap_style=1)
    m.drape("gravel", ap.difference(hall.buffer(0.3)), GRAVEL_DZ, ag, color=r.choice(GRAVEL))
    # gravel turn-around where the Боян Магесник road dead-ends at the utility building
    u = shapely.Polygon([(7700.9, 524.6), (7705.1, 519.6), (7736.6, 550.6), (7731.8, 555.2)])
    fan = sbox(7699, 512.2, 7715, 526).difference(u.buffer(0.3)).difference(hall.buffer(0.3))
    m.drape("gravel", fan, GRAVEL_DZ, ag, color=r.choice(GRAVEL))

    # --- house spurs from the service road to the two village sheds, with flower beds
    _strip(m, [(7645, 478), (7645, 505)], 2.2, SOIL_DZ, st, SOIL, "spur-1")
    _strip(m, [(7626, 473.3), (7626, 509.3)], 2.2, SOIL_DZ, st, SOIL, "spur-2")
    for bx0, by0, bx1, by1 in ((7642.2, 503.6, 7643.8, 505.0), (7646.2, 503.6, 7647.8, 505.0),
                               (7623.6, 507.6, 7625.0, 509.0), (7627.0, 507.6, 7628.4, 509.0)):
        m.drape("soil", sbox(bx0, by0, bx1, by1), 0.09, ag, color=rng("bed%d" % bx0, "tint").choice(SOIL))
    # clothes lines north of the three sheds (posts 1.7 m, one sagging wire)
    for (cx0, cx1, cy) in ((7641, 7648, 515.5), (7623, 7630, 518.5), (7610, 7617, 549.5)):
        if lod != 0:
            continue
        for x in (cx0, cx1):
            m.tube("wood", [(x, cy, ground(x, cy) - 0.05), (x, cy, ground(x, cy) + 1.7)], 0.05, 5, color=WOOD)
        m.tube("metal_dark", [(cx0, cy, ground(cx0, cy) + 1.62), (cx1, cy, ground(cx1, cy) + 1.62)], 0.012, 4, color="#8f8b84")

    # --- footpath from the road end east to the little house w363230373
    _strip(m, [(7749.4, 403.7), (7755, 403.8), (7760.5, 403.5)], 1.8, SOIL_DZ, st, SOIL, "house-path")


def place(cell):
    r = rng(cell, "place")
    # kindergarten: bin by the door, play equipment inside the fence, shrubs along the wall
    yield "furniture/bin_steel", 7684.2, 417.2, ground(7684.2, 417.2) + 0.05, 200, 1.0
    yield "furniture/swing", 7669.0, 428.0, ground(7669.0, 428.0) + 0.05, 15, 1.0
    yield "furniture/slide", 7672.5, 426.5, ground(7672.5, 426.5) + 0.05, 250, 1.0
    yield "furniture/bench_iron", 7676.0, 424.8, ground(7676.0, 424.8) + 0.05, 20, 1.0
    for x, y in ((7665.2, 420.7), (7676, 418.9), (7695.2, 414.9)):
        yield "trees/shrub", x, y, ground(x, y) + 0.05, r.uniform(0, 360), r.uniform(0.8, 1.2)
    # sheds and offices
    yield "furniture/bin_steel", 7646.5, 478.5, ground(7646.5, 478.5) + 0.05, 90, 1.0
    yield "furniture/bin_steel", 7627.5, 473.5, ground(7627.5, 473.5) + 0.05, 270, 1.0
    yield "furniture/container_green", 7622.0, 556.5, ground(7622.0, 556.5) + 0.05, 8, 1.0
    yield "furniture/trashbag", 7623.3, 556.9, ground(7623.3, 556.9) + 0.05, 130, 1.0
    # trees along the lane and the track
    for x, y, s in ((7642.5, 479.5, 1.0), (7623.5, 474.5, 0.9), (7601.5, 489, 1.2),
                    (7601.8, 510, 1.0), (7606, 556, 0.9)):
        yield "trees/shrub" if s < 1 else "trees/shrub_b", x, y, ground(x, y) + 0.05, r.uniform(0, 360), s