"""c52_-23 (ring-road corner): the trade lot by the Околовръстен - paved forecourt by the shop,
a kiosk apron with benches, a blank weathered billboard, a village guidepost and a destination
sign on the median, the lattice pylon at its exact tower point with the cable spans cut exactly
at the cell edge, and street lamps standing on the median between the two carriageways."""
import math
from shapely.geometry import box as SBox
from ks import D, ground, rng

SLAB = "#b9b5ac"            # forecourt slabs, dusty granite-grey
PANEL = "#b7b2a6"           # blank weathered billboard face
FRAME = "#6d6a63"
BLUE = "#2c508e"            # destination sign
STEEL = "#8e9498"
WIRE = "#43474a"

SHOP_FRONT = [SBox(8609.5, -6044.8, 8621.5, -6040.3), SBox(8609.5, -6040.5, 8613.3, -6032.6)]
KIOSK_APRON = SBox(8618.5, -6031.0, 8641.0, -6028.3)   # paved strip south of the kiosk row
PYL = (8772.8, -6004.1)     # the tower D.point of this cell, ring-road corner
T_W = (8428.7, -5982.8)     # tower west, in c51_-22
T_C = (8781.1, -5959.4)     # tower north, in c52_-22 (the garage cluster)
# the six street lamps, moved from the mapped carriageway shoulder onto the median centre
LAMP_PTS = [(8600.2, -6068.85), (8640.1, -6070.85), (8679.3, -6072.81),
            (8720.3, -6074.87), (8759.8, -6076.83), (8799.5, -6078.79)]
TREES = ("oak", "maple", "ash", "lime_b", "pine")


def _drape(m, g, dz, mat, color, step=2):
    if g.is_empty or g.area < .02: return
    m.drape(mat, g, dz, step, color)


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
    for az, aw in ((20.5, 2.9), (24.5, 2.4)):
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
    for az, aw in ((20.5, 2.9), (24.5, 2.4)):
        for s in (1, -1):
            cable(m, [px + nx * aw * s, py + ny * aw * s, pz + az],
                  [tx + nx * aw * s, ty + ny * aw * s, tz + az], sag, lod, cb)


def billboard(m, x, y, lod):
    """Blank weathered panel on two poles, walkway behind: no brand, no text."""
    z0 = ground(x, y)
    w, hb, ht = 6.4, 2.9, 5.5                  # panel width, bottom and top above ground
    for s in (-1, 1):
        m.tube("metal_dark", [[x + s * 2.6, y, z0 - .2], [x + s * 2.6, y, z0 + ht + .1]], .09, sides=5, color=FRAME, caps=False)
    if lod == 0:
        m.quad("flat", (x - w / 2, y, z0 + hb), (x + w / 2, y, z0 + hb), (x + w / 2, y, z0 + ht), (x - w / 2, y, z0 + ht), PANEL)
        m.quad("flat", (x + w / 2, y + .16, z0 + hb), (x - w / 2, y + .16, z0 + hb), (x - w / 2, y + .16, z0 + ht), (x + w / 2, y + .16, z0 + ht), "#a29d92")
        for zz in (hb, ht):
            m.quad("metal_dark", (x - w / 2, y, z0 + zz), (x + w / 2, y, z0 + zz), (x + w / 2, y + .16, z0 + zz), (x - w / 2, y + .16, z0 + zz), FRAME)
        for sx in (-1, 1):
            m.quad("metal_dark", (x + sx * w / 2, y, z0 + hb), (x + sx * w / 2, y + .16, z0 + hb), (x + sx * w / 2, y + .16, z0 + ht), (x + sx * w / 2, y, z0 + ht), FRAME)
        m.quad("concrete", (x - w / 2, y + .18, z0 + hb - .12), (x + w / 2, y + .18, z0 + hb - .12), (x + w / 2, y + .8, z0 + hb - .12), (x - w / 2, y + .8, z0 + hb - .12), "#9b968c")
        m.tube("metal_dark", [[x - w / 2, y + .8, z0 + hb + .9], [x + w / 2, y + .8, z0 + hb + .9]], .03, sides=3, color=FRAME, caps=False)
    else:
        m.box("flat", (x, y + .08, z0 + (hb + ht) / 2), (w, .16, ht - hb), color=PANEL)


def guidepost(m, x, y, r):
    """Village upateika: one post with a few white direction blades, all pointing into the
    northern half so no blade tip reaches either carriageway of the ring road."""
    z0 = ground(x, y)
    m.tube("metal", [[x, y, z0 - .1], [x, y, z0 + 2.7]], .055, sides=5, color="#7a746a", caps=False)
    for k in range(5):
        a = r.uniform(10, 170)
        m.box("flat", (x + math.cos(math.radians(a)) * .6, y + math.sin(math.radians(a)) * .6, z0 + 1.55 + k * .24),
              (1.2, .05, .24), rot=a, color="#e8e6df")


def build(cell, m, lod):
    bx = D.cells[cell]["bounds"]
    cb = SBox(*bx)
    r = rng(cell, "lot")
    # paved forecourt by the trade shop, and the kiosk apron south of the kiosk row
    for g in SHOP_FRONT:
        _drape(m, g.intersection(cb), .16, "paving_slab", SLAB, 2 if lod == 0 else 4)
    _drape(m, KIOSK_APRON.intersection(cb), .14, "paving_slab", SLAB, 2)
    billboard(m, 8697, -6042, lod)
    guidepost(m, 8648.9, -6085.5, r)
    # destination sign on the median between the two carriageways
    z0 = ground(8740, -6075.9)
    for s in (-1, 1):
        m.tube("metal_dark", [[8740 + s * .9, -6075.9, z0 - .1], [8740 + s * .9, -6075.9, z0 + 2.3]], .05, sides=4, color=FRAME, caps=False)
    m.box("flat", (8740, -6075.9, z0 + 1.9), (2.0, .07, 1.0), color=BLUE)
    # pylon at its exact tower point; the line 8428,-5982 -> 8772,-6004 -> 8781,-5959
    # enters and leaves through the cell edges, cut exactly there
    z = pylon(m, PYL[0], PYL[1], lod)
    _span(m, PYL[0], PYL[1], z, T_W[0], T_W[1], lod, bx)     # the long west-going span
    _span(m, PYL[0], PYL[1], z, T_C[0], T_C[1], lod, bx)     # stub up to the tower in c52_-22


def place(cell):
    r = rng(cell, "lot")
    out = []
    for x, y in LAMP_PTS:                                       # lamps on the ring-road median
        out.append(("lights/lamp_steel", x, y, round(ground(x, y) + .06, 2), 90.0, 1.0))
    out.append(("furniture/bench", 8625.0, -6029.6, round(ground(8625.0, -6029.6) + .14, 2), 180.0, 1.0))
    out.append(("furniture/bench", 8634.0, -6029.6, round(ground(8634.0, -6029.6) + .14, 2), 180.0, 1.0))
    out.append(("furniture/bin_steel", 8630.0, -6029.6, round(ground(8630.0, -6029.6) + .14, 2), 0.0, 1.0))
    x, y = 8615.5, -6042.6                                      # one car at the shop front
    out.append(("vehicles/hatch", x, y, round(ground(x, y) + .16, 2), 0.0, 1.0))
    for k in range(14):                                         # the wood south of the ring road
        x = r.uniform(8612, 8756); y = r.uniform(-6170, -6100)
        out.append(("trees/" + TREES[k % len(TREES)], round(x, 2), round(y, 2), round(ground(x, y) + .06, 2), round(r.uniform(0, 360), 1), round(r.uniform(.7, 1.25), 2)))
    return out