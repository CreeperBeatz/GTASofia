"""c46_11 - the rail edge north of the yards: warehouses, a village lane, a footpath.

A freight line (w20104156) crosses the cell diagonally from the south-east; two more
clips cross the NE corner. No shared ground module draws rail_rail on the ground, so
the cell draws them itself: ballast bed, wooden sleepers, rail heads (the same
approach as the tram module, standard gauge). Alongside: the service road of
Боян Магесник with its gravel aprons at the sheds and halls, the footway that serves
the village houses at the west, a fenced yard and flower beds by the four-storey
modern house, and worn dirt spurs from the road to every door. Nothing is placed in
a traffic lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union

from ks import D, ground, rng
from ks.data import cell_box

X0, Y0, X1, Y1 = 7400.0, 600.0, 7600.0, 800.0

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
SOIL_DZ, GRAVEL_DZ = 0.08, 0.06            # >= 2 cm apart, both above the road (0.006)
BED_DZ = 0.11                              # flower beds
PAD_DZ = 0.05                              # concrete entrance pad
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
    # --- ballast bed: one union so parallel tracks merge where they are close
    bed = unary_union([p.buffer(BED_HALF, cap_style=1, join_style=1) for _, p in jobs])
    m.drape("ballast", bed, BALLAST_DZ, 4 if lod == 0 else 8)
    if lod != 0:
        return
    # --- sleepers on a pitch grid of the arc length, per-sleeper stain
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
            # end grain of the two heads that stick out of the ballast
            m.quad("wood", (*Q(-w, l), zt), (*Q(w, l), zt), (*Q(w, l), zb), (*Q(-w, l), zb), color=col)
            m.quad("wood", (*Q(w, -l), zt), (*Q(-w, -l), zt), (*Q(-w, -l), zb), (*Q(w, -l), zb), color=col)
    # --- rail heads: flat dark strips at +/- RAIL_OFF, sampled every RAIL_SEG
    for lid, p in jobs:
        n = max(2, int(p.length / RAIL_SEG) + 1)
        pts = [(q.x, q.y) for q in (p.interpolate(s) for s in np.linspace(0, p.length, n))]
        z = lambda xs, ys: ground(xs, ys) + RAIL_Z
        for sgn in (1, -1):
            m.ribbon("rail", pts, RAIL_W, z, offset=sgn * RAIL_OFF, color=RAIL_TINT)


def _strip(m, pts, w, dz, step, tints, key):
    """A worn strip along a polyline of (x, y) points, rounded ends."""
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


def _road(rid):
    """The LineString of a mapped road, or None (all clearances stay data-driven)."""
    for r in D.roads:
        if r["id"] == rid:
            return LineString(r["pts"])
    return None


def _bld(bid):
    for b in D.buildings:
        if b.id == bid:
            return shapely.Polygon(b.poly())
    return None


def build(cell, m, lod):
    _rails_for(cell, m, lod)
    r = rng(cell, "detail")
    st = 2 if lod == 0 else 4          # drape step for the small worn strips
    ag = 4 if lod == 0 else 8          # drape step for the gravel aprons

    # --- the seam path to the warehouse apron in c47_11: from the Боян Магесник
    # service road east; our half stops 2.4 m short of the c47_11 half so the two
    # round caps never overlap across the cell seam (a short grass break between).
    _strip(m, [(7577.2, 618.2), (7590, 617.9), (7597.5, 618.0)], 2.4, SOIL_DZ, st, SOIL, "seam-path")

    # --- gravel apron south of hall w306128484 and the guard hut w413188516,
    # kept off the loop road w413188521 and off both buildings.
    apron = sbox(7512, 605, 7547, 619.5)
    for g in (_bld("w306128484"), _bld("w413188516")):
        if g:
            apron = apron.difference(g.buffer(0.3))
    loop = _road("w413188521")
    if loop:
        apron = apron.difference(loop.buffer(2.2))
    m.drape("gravel", apron, GRAVEL_DZ, ag, color=r.choice(GRAVEL))

    # --- apron along the south face of hall w166204221, off the service road
    # w221453926 that runs just south of it
    ap = LineString([(7450.5, 637.2), (7466.5, 639.3)]).buffer(1.8, cap_style=1)
    svc = _road("w221453926")
    if svc:
        ap = ap.difference(svc.buffer(2.2))
    b = _bld("w166204221")
    if b:
        ap = ap.difference(b.buffer(0.3))
    m.drape("gravel", ap, GRAVEL_DZ, ag, color=r.choice(GRAVEL))

    # --- apron along the SW face of hall w166204200
    ap = LineString([(7448.2, 733.7), (7460.5, 706)]).buffer(1.8, cap_style=1)
    b = _bld("w166204200")
    if b:
        ap = ap.difference(b.buffer(0.3))
    m.drape("gravel", ap, GRAVEL_DZ, ag, color=r.choice(GRAVEL))

    # --- yard of shed w166204127 on its south side, with the door path from the
    # footway (the path cap only touches the footway edge, never covers it)
    yard = sbox(7416, 708, 7438, 714.5)
    b = _bld("w166204127")
    if b:
        yard = yard.difference(b.buffer(0.3))
    m.drape("gravel", yard, GRAVEL_DZ, ag, color=r.choice(GRAVEL))
    _strip(m, [(7437, 737.4), (7436.4, 731.8)], 2.4, SOIL_DZ, st, SOIL, "shed-door")

    # --- gravel collar between the footway and the wall of office w413188517
    ap = LineString([(7407.5, 736), (7436, 740.5)]).buffer(1.6, cap_style=1)
    fw = _road("w306128483")
    if fw:
        ap = ap.difference(fw.buffer(1.5))
    b = _bld("w413188517")
    if b:
        ap = ap.difference(b.buffer(0.3))
    m.drape("gravel", ap, GRAVEL_DZ, ag, color=r.choice(GRAVEL))

    # --- the village lane: footway w306128483 serves the houses; worn spurs run
    # from its edge to every door, each cap touching the footway edge only.
    # four-storey modern house m2745620768: spur through the yard gate, fence with
    # flower beds; the fence runs parallel 6 m south of the house wall.
    _strip(m, [(7457.6, 744.8), (7456.5, 754.4), (7456.8, 757.6)], 2.0, SOIL_DZ, st, SOIL, "spur-m2745620768")
    if lod == 0:
        _fence(m, (7438, 751.5), (7476, 757.5), gate=(18.72, 1.3))
    for bx0, by0, bx1, by1 in ((7443.5, 756.4, 7445.5, 757.8), (7460, 759.2, 7462, 760.6)):
        m.drape("soil", sbox(bx0, by0, bx1, by1), BED_DZ, ag, color=rng("bed%d" % bx0, "tint").choice(SOIL))
    # two-storey brick house m2743220797: spur from the footway past the shed
    # corner, clothes line in the alley between it and m2744320803 (next cell)
    _strip(m, [(7438.2, 741.5), (7436.5, 755), (7435.5, 769)], 1.8, SOIL_DZ, st, SOIL, "spur-m2743220797")
    if lod == 0:
        for x, y in ((7441.7, 776), (7439.7, 797)):
            m.tube("wood", [(x, y, ground(x, y) - 0.05), (x, y, ground(x, y) + 1.7)], 0.05, 5, color=WOOD)
        m.tube("metal_dark", [(7441.7, 776, ground(7441.7, 776) + 1.62), (7439.7, 797, ground(7439.7, 797) + 1.62)],
               0.012, 4, color="#8f8b84")
    # --- spurs from the service road / loop road to the small houses and sheds
    _strip(m, [(7521.4, 623.4), (7513.5, 623)], 2.2, SOIL_DZ, st, SOIL, "spur-m2750920623")
    _strip(m, [(7518.8, 643.3), (7510.2, 641.8)], 2.2, SOIL_DZ, st, SOIL, "spur-w166203779")
    _strip(m, [(7476.3, 622.9), (7477, 630), (7477.2, 634.5)], 2.2, SOIL_DZ, st, SOIL, "spur-m2747820642")
    _strip(m, [(7505.2, 674.6), (7502.5, 674.8)], 2.0, SOIL_DZ, st, SOIL, "spur-m2749920675")
    # --- three-storey brick building w166203875 at the NE: the service road
    # w1428265347 runs parallel 6 m off its NW wall (wall line P0->P0+d*12, d at
    # 48 deg). Spur from the road edge to a concrete entrance pad laid 1.5 m out
    # from the wall, long axis along it, so neither touches the footprint.
    _strip(m, [(7553.90, 787.16), (7555.74, 784.89)], 2.0, SOIL_DZ, st, SOIL, "spur-w166203875")
    pad = sbox(-1.8, -1.1, 1.8, 1.1)
    pad = shapely.affinity.rotate(pad, 48, origin=(0, 0))
    pad = shapely.affinity.translate(pad, xoff=7555.96, yoff=784.69)
    m.drape("concrete", pad, PAD_DZ, 2, color="#b9b5ac")
    # --- modern house w166204491 at the road bend: no worn path in front of its
    # SE face - the road edge runs 0.6 m off the wall there, no room for a strip;
    # the entrance is reached straight from the asphalt, bin beside the corner.


def place(cell):
    r = rng(cell, "place")
    # benches by the footway that serves the village houses
    yield "furniture/bench_iron", 7420.5, 736.0, ground(7420.5, 736.0) + 0.05, 90, 1.0
    yield "furniture/bench_iron", 7444.5, 739.0, ground(7444.5, 739.0) + 0.05, 90, 1.0
    # waste container by the hall w166204221, out of the road and off the apron
    yield "furniture/container_green", 7469.5, 637.5, ground(7469.5, 637.5) + 0.05, 15, 1.0
    yield "furniture/trashbag", 7470.7, 638.0, ground(7470.7, 638.0) + 0.05, 130, 1.0
    # roadside shrubs
    for x, y, s in ((7519, 634, 1.2), (7514.5, 620, 0.9), (7479.5, 630, 1.0), (7585, 616, 1.3)):
        yield "trees/shrub" if s < 1 else "trees/shrub_b", x, y, ground(x, y) + 0.05, r.uniform(0, 360), s
    # yard of the modern house: picnic table, bin, fruit tree, shrubs along the wall
    yield "furniture/picnic_table", 7448, 756.2, ground(7448, 756.2) + 0.05, 10, 1.0
    yield "furniture/bin_steel", 7464, 756.8, ground(7464, 756.8) + 0.05, 200, 1.0
    yield "trees/fruit", 7442, 755.2, ground(7442, 755.2) + 0.05, r.uniform(0, 360), 1.0
    for x, y in ((7443.5, 757.3), (7455, 759.3), (7468, 761.3)):
        yield "trees/shrub", x, y, ground(x, y) + 0.05, r.uniform(0, 360), r.uniform(0.8, 1.1)
    # house m2743220797: shrubs by its spur and west wall
    for x, y, s in ((7434.5, 749.5, 1.1), (7432.8, 776.5, 0.9)):
        yield "trees/shrub", x, y, ground(x, y) + 0.05, r.uniform(0, 360), s
    # bins by the entrances
    yield "furniture/bin_steel", 7556.2, 785.3, ground(7556.2, 785.3) + 0.05, 300, 1.0   # w166203875, on the pad
    yield "furniture/bin_steel", 7548.9, 787.4, ground(7548.9, 787.4) + 0.05, 120, 1.0   # w166204491
    yield "furniture/bin_steel", 7430, 713.5, ground(7430, 713.5) + 0.05, 45, 1.0         # w166204127 yard
    # shrub at the yard corner of w166204127
    yield "trees/shrub_b", 7436.5, 712.5, ground(7436.5, 712.5) + 0.05, r.uniform(0, 360), 0.8