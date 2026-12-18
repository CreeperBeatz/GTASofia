"""c52_-22 (Gorublyane SW): the garage cluster at the NE - concrete apron by the garage walls,
worn dirt paths from the Михаил Греков service road to sheds and house, house forecourt, and the
lattice power pylon at the south end. The pylon carries the line 8428,-5982 -> 8772,-6004 ->
8781,-5959 -> 8688,-5556; the cable spans are cut exactly at the cell edge."""
import math
from shapely.geometry import LineString, Polygon, box as SBox
from ks import D, ground, rng

CONC = "#a9a49a"            # poured apron concrete, dusty
OIL = "#7e766a"             # oil-stained strip in front of the garage wall
DIRT = "#9a8d76"            # worn dirt path
PAVE = "#b6b1a6"            # forecourt slabs
STEEL = "#8e9498"           # galvanised pylon steel
WIRE = "#43474a"

GARAGE = [(8768.6, -5790.9), (8783.7, -5824.7), (8801.7, -5816.7), (8786.7, -5782.9)]
PYL = (8781.1, -5959.4)     # the tower D.point of this cell
T_W = (8428.7, -5982.8)     # tower west, in c51_-22
T_S = (8772.8, -6004.1)     # tower south, in c52_-23 (ring-road corner)
T_N = (8688.0, -5556.1)     # tower north, in c52_-20
ARM_Z = ((20.5, 2.9), (24.5, 2.4))


def _drape(m, g, dz, mat, color, step=2):
    if g.is_empty or g.area < .02: return
    m.drape(mat, g, dz, step, color)


def _path(m, pts, w, dz, color, cb):
    _drape(m, LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(cb), dz, "soil", color, 2)


def _clip_t(a, b, bx):
    """t-range (Liang-Barsky) of segment a->b inside the box shrunk a little for the tube radius."""
    x0, y0, x1, y1 = bx[0] + .05, bx[1] + .05, bx[2] - .05, bx[3] - .05
    dx, dy = b[0] - a[0], b[1] - a[1]
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if abs(p) < 1e-12:
            if q < 0: return None
            continue
        t = q / p
        if p < 0:
            if t > t1: return None
            if t > t0: t0 = t
        else:
            if t < t0: return None
            if t < t1: t1 = t
    return (t0, t1) if t1 > t0 else None


def cable(m, a, b, sag, lod, cb):
    """One conductor a->b with sag, kept only inside the cell box cb."""
    r = _clip_t(a, b, cb)
    if not r: return
    t0, t1 = r
    n = max(2, round((16 if lod == 0 else 6) * (t1 - t0)))
    pts = [[a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
            a[2] + (b[2] - a[2]) * t - sag * (1 - (2 * t - 1) ** 2)]
           for t in [t0 + (t1 - t0) * k / n for k in range(n + 1)]]
    m.tube("metal_dark", pts, .035, sides=3, color=WIRE, caps=False)


def pylon(m, x, y, lod):
    """Hand-built lattice pylon: four tapered legs, rings and X bracing, two arm levels."""
    z0 = ground(x, y)
    zs = [0.0, 9.0, 16.0, 22.0, 28.0]
    hw = [2.3, 1.75, 1.15, 0.8, 0.5]
    co = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    sid = 4 if lod == 0 else 3
    for cx, cy in co:
        m.tube("metal_dark", [[x + cx * hw[i], y + cy * hw[i], z0 + zs[i]] for i in range(5)],
               .12 if lod == 0 else .15, sides=sid, color=STEEL, caps=False)
    if lod == 0:
        for i in range(4):
            for f in range(4):
                a, b = co[f], co[(f + 1) % 4]
                m.tube("metal_dark", [[x + a[0] * hw[i], y + a[1] * hw[i], z0 + zs[i]],
                                      [x + b[0] * hw[i], y + b[1] * hw[i], z0 + zs[i]]], .06, sides=3, color=STEEL, caps=False)
                m.tube("metal_dark", [[x + a[0] * hw[i], y + a[1] * hw[i], z0 + zs[i]],
                                      [x + b[0] * hw[i + 1], y + b[1] * hw[i + 1], z0 + zs[i + 1]]], .05, sides=3, color=STEEL, caps=False)
                m.tube("metal_dark", [[x + b[0] * hw[i], y + b[1] * hw[i], z0 + zs[i]],
                                      [x + a[0] * hw[i + 1], y + a[1] * hw[i + 1], z0 + zs[i + 1]]], .05, sides=3, color=STEEL, caps=False)
    for az, aw in ARM_Z:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            tip = [x + dx * aw, y + dy * aw, z0 + az]
            m.tube("metal_dark", [[x + dx * .9, y + dy * .9, z0 + az], tip], .07, sides=3, color=STEEL, caps=False)
            m.tube("metal_dark", [[x + dx * 1.5, y + dy * 1.5, z0 + az - 2.2], tip], .05, sides=3, color=STEEL, caps=False)
    m.tube("metal_dark", [[x, y, z0 + 22.0], [x, y, z0 + 29.2]], .08, sides=4, color=STEEL, caps=False)
    return z0


def _span(m, px, py, pz, tx, ty, lod, cb):
    """Four conductors from one pylon arm to the next tower (sag by span length), cut at the cell."""
    L = math.hypot(tx - px, ty - py)
    if L < 1: return
    sag = max(.6, L / 45.)
    ux, uy = (tx - px) / L, (ty - py) / L
    nx, ny = -uy, ux
    tz = ground(tx, ty)
    for az, aw in ARM_Z:
        for s in (1, -1):
            cable(m, [px + nx * aw * s, py + ny * aw * s, pz + az],
                  [tx + nx * aw * s, ty + ny * aw * s, tz + az], sag, lod, cb)


def build(cell, m, lod):
    bx = D.cells[cell]["bounds"]
    cb = SBox(*bx)
    g = Polygon(GARAGE)
    # concrete apron around the garage block, cut at the cell edge
    _drape(m, g.buffer(5.0).intersection(cb), .10, "concrete", CONC, 2 if lod == 0 else 4)
    # oil-stained strip along the SW wall (the face this cell sees), 1..4 m out from the wall
    p0, p1 = GARAGE[0], GARAGE[1]
    d = ((p1[0] - p0[0]) / 37.0, (p1[1] - p0[1]) / 37.0)
    n = (d[1], -d[0])                                   # outward normal (ring is CCW)
    strip = Polygon([(p0[0] + n[0] * 1.0, p0[1] + n[1] * 1.0), (p1[0] + n[0] * 1.0, p1[1] + n[1] * 1.0),
                     (p1[0] + n[0] * 4.0, p1[1] + n[1] * 4.0), (p0[0] + n[0] * 4.0, p0[1] + n[1] * 4.0)]).intersection(cb)
    _drape(m, strip, .12, "concrete", OIL, 2)
    # worn dirt paths off the service road: to the cluster, the house, the little shed
    _path(m, [(8718, -5796), (8740, -5800), (8760, -5805)], 3.0, .085, DIRT, cb)
    _path(m, [(8760, -5805), (8767, -5810)], 2.4, .085, DIRT, cb)
    _path(m, [(8748, -5810), (8749, -5833)], 2.2, .085, DIRT, cb)
    _path(m, [(8762, -5806), (8776, -5816), (8790, -5820)], 2.4, .085, DIRT, cb)
    # house forecourt
    _drape(m, SBox(8763.5, -5812.5, 8770.5, -5808.5).intersection(cb), .12, "paving_slab", PAVE, 2)
    # pylon and the cable spans that cross this cell, cut exactly at the cell box
    z0 = pylon(m, PYL[0], PYL[1], lod)
    _span(m, PYL[0], PYL[1], z0, T_N[0], T_N[1], lod, bx)        # on to the tower north
    _span(m, T_S[0], T_S[1], ground(*T_S), PYL[0], PYL[1], lod, bx)   # in from the ring-road corner
    _span(m, T_W[0], T_W[1], ground(*T_W), T_S[0], T_S[1], lod, bx)   # the long west-going span


def place(cell):
    r = rng(cell, "yard")
    out = []
    p0, p1 = GARAGE[0], GARAGE[1]
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    d = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
    n = (d[1], -d[0])                                   # outward normal: cars stand off the wall
    ang = math.degrees(math.atan2(d[1], d[0]))
    # the house m2877014190 blocks the middle of this face - cars only at the two open ends;
    # the first slot sits just past the cell edge (t=10) so it stands on the oil strip, not grass
    for t, name, rot in ((11.5, "logan", ang + 90), (28.5, "punto", ang - 90)):
        x = p0[0] + d[0] * t + n[0] * 3.1
        y = p0[1] + d[1] * t + n[1] * 3.1
        out.append(("vehicles/" + name, round(x, 2), round(y, 2), round(ground(x, y) + .10, 2), round(rot, 1), 1.0))
    x, y = 8790.0, -5826.5                              # one along the south face, off the shed
    out.append(("vehicles/wagon", x, y, round(ground(x, y) + .10, 2), 24.0, 1.0))
    x, y = 8779.3, -5823.4                              # the ducato by the SW corner of the apron
    out.append(("vehicles/ducato", x, y, round(ground(x, y) + .06, 2), -66.0, 1.0))
    out.append(("furniture/bin_steel", 8753.5, -5830.5, round(ground(8753.5, -5830.5) + .05, 2), 30.0, 1.0))
    out.append(("furniture/trashbag", 8750.6, -5833.6, round(ground(8750.6, -5833.6) + .05, 2), r.uniform(0, 360), 1.0))
    out.append(("furniture/trashbag", 8751.5, -5834.3, round(ground(8751.5, -5834.3) + .05, 2), r.uniform(0, 360), 1.0))
    return out