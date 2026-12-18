"""c27_27 - the ritual complex itself: crematorium forecourt with flowerbeds,
church forecourt with planters, and the paved memorial court at the gate with
the Stambolov bust. Paths, kerbs and trees come from the ground modules."""
import math
from shapely.geometry import Polygon, LineString, box as sbox
from shapely.ops import unary_union
from ks import ground, rng
from ks import roads as RO

PAV = "#b4afa7"
PAV2 = "#b0aaa0"
PAV3 = "#a29a8e"
MAT = "#9d968c"
STONE = "#b3aa99"
BRICK = "#8f6a52"
SOIL = "#6a5844"
HEDGE = "#5f7346"

CRE = [(3670.41, 3813.05), (3680.75, 3808.19), (3688.29, 3824.13), (3743.74, 3798.11),
       (3747.95, 3807.02), (3743.65, 3809.03), (3749.89, 3822.22), (3735.61, 3828.93),
       (3739.17, 3836.47), (3734.81, 3838.51), (3731.72, 3831.96), (3726.69, 3834.32),
       (3720.64, 3821.53), (3682.82, 3839.28)]
CHURCH = [(3693.51, 3944.67), (3694.11, 3944.41), (3695.44, 3944.3), (3696.91, 3944.67),
          (3697.85, 3945.22), (3698.92, 3946.4), (3699.39, 3947.47), (3699.57, 3948.68),
          (3699.27, 3950.31), (3698.9, 3951.07), (3697.77, 3952.28), (3697.21, 3952.58),
          (3698.94, 3956.3), (3677.9, 3966.12), (3670.73, 3950.86), (3691.78, 3941.06)]


def _box(cell):
    from ks.data import D
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return sbox(x0 - 2, y0 - 2, x1 + 2, y1 + 2)


def _lanes(cell):
    from ks.data import D
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    near = sbox(x0 - 30, y0 - 30, x1 + 30, y1 + 30)
    ls = []
    for r in RO.drivable():
        if r["bridge"] or r["tunnel"]:
            continue
        ln = LineString([p[:2] for p in r["pts"]])
        if ln.intersects(near):
            ls.append(ln.buffer(r["width"] / 2 + .3, cap_style=2))
    return unary_union(ls) if ls else None


def _circle(cx, cy, r, n=24):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _rect(cx, cy, L, W, ang=0.0):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return [(cx + u * ca - v * sa, cy + u * sa + v * ca) for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]


def _bed(m, cx, cy, ang, L=3.2, W=1.5):
    """Brick-rimmed flowerbed: rim, soil, low clipped hedge."""
    g = ground(cx, cy)
    outer = _rect(cx, cy, L, W, ang)
    inner = _rect(cx, cy, L - .34, W - .34, ang)
    m.prism("brick", outer, g - .3, g + .42, [inner], color=BRICK)
    m.polygon("soil", inner, g + .30, color=SOIL)
    m.prism("hedge", inner, g + .30, g + .60, color=HEDGE)


def build(cell, m, lod):
    if cell != "c27_27":
        return
    r = rng(cell, "complex")
    clip = _box(cell)
    lane = _lanes(cell)

    # ---- crematorium forecourt: the long southwest facade (edge 2)
    A, B = (3688.29, 3824.13), (3743.74, 3798.11)
    u = (0.9053, -0.4248); n = (-0.425, -0.905)
    ang = -25.1
    plaza = Polygon([A, B, (B[0] + n[0] * 13, B[1] + n[1] * 13), (A[0] + n[0] * 13, A[1] + n[1] * 13)])
    plaza = plaza.difference(Polygon(CRE).buffer(.1))
    if lane is not None:
        plaza = plaza.difference(lane)
    plaza = plaza.intersection(clip)
    if not plaza.is_empty:
        m.drape("paving", plaza, .10, 4, PAV)
    E = (3718.9, 3809.8)                                            # entrance point on the facade
    mat = Polygon(_rect(E[0] + n[0] * 2.0, E[1] + n[1] * 2.0, 3.0, 2.4, ang))
    m.drape("paving_slab", mat, .12, 2, MAT)
    if lod == 0:
        for s in (-4.6, 4.6):                                        # flowerbeds flanking the entrance
            _bed(m, E[0] + u[0] * s + n[0] * 3.2, E[1] + u[1] * s + n[1] * 3.2, ang)

    # ---- church forecourt on the southwest long side
    C, D = (3670.73, 3950.86), (3691.78, 3941.06)
    uc = (0.9065, -0.4220); nc = (-0.422, -0.907)
    cpl = Polygon([C, D, (D[0] + nc[0] * 8, D[1] + nc[1] * 8), (C[0] + nc[0] * 8, C[1] + nc[1] * 8)])
    cpl = cpl.difference(Polygon(CHURCH).buffer(.1))
    if lane is not None:
        cpl = cpl.difference(lane)
    cpl = cpl.intersection(clip)
    if not cpl.is_empty:
        m.drape("paving", cpl, .10, 4, PAV)
    if lod == 0:
        for s in (3.0, 20.0):                                        # stone planters with clipped hedge
            for t in (1.6, 6.4):
                px, py = C[0] + uc[0] * s + nc[0] * t, C[1] + uc[1] * s + nc[1] * t
                g = ground(px, py)
                m.box("stone", (px, py, g + .27), (1.1, 1.1, .55), -22.9, STONE)
                m.box("hedge", (px, py, g + .62), (.92, .92, .30), -22.9, HEDGE)

    # ---- memorial court at the gate: the Stambolov bust on a paved circle
    G = (3698.6, 3904.0)
    court = Polygon(_circle(*G, 5.0)).intersection(clip)
    if lane is not None:
        court = court.difference(lane)
    m.drape("paving", court, .10, 4, PAV2)
    m.drape("paving_slab", Polygon(_circle(*G, 2.4)), .12, 2, PAV3)
    if lod == 0:
        for a in (30, 150, 270):                                     # low stone seat walls
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            px, py = G[0] + ca * 3.7, G[1] + sa * 3.7
            m.box("stone", (px, py, ground(px, py) + .15), (2.4, .45, .5), a + 90, STONE)


def place(cell):
    if cell != "c27_27":
        return
    A, B = (3688.29, 3824.13), (3743.74, 3798.11)
    u = (0.9053, -0.4248); n = (-0.425, -0.905)
    E = (3718.9, 3809.8)
    C = (3670.73, 3950.86); uc = (0.9065, -0.4220); nc = (-0.422, -0.907)
    spots = [("furniture/bench", E[0] + n[0] * 3.0 + u[0] * 2.6, E[1] + n[1] * 3.0 + u[1] * 2.6, -25),
             ("furniture/bench", E[0] + n[0] * 3.0 - u[0] * 2.6, E[1] + n[1] * 3.0 - u[1] * 2.6, -25),
             ("furniture/bin_steel", E[0] + n[0] * 2.2 + u[0] * 1.9, E[1] + n[1] * 2.2 + u[1] * 1.9, 0),
             ("furniture/bench", C[0] + uc[0] * 6.0 + nc[0] * 5.0, C[1] + uc[1] * 6.0 + nc[1] * 5.0, -23),
             ("furniture/bench", C[0] + uc[0] * 16.0 + nc[0] * 5.0, C[1] + uc[1] * 16.0 + nc[1] * 5.0, -23)]
    for n_, x, y, rot in spots:
        if RO.in_lane(x, y, .3):
            q = RO.push_out(x, y, .6)
            if q is None:
                continue
            x, y = q
        yield n_, x, y, ground(x, y), rot, 1.0