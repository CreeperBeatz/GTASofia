"""c18_09 cell details: the courtyard playground on the mapped point (no playground
polygon there), two clotheslines in the block yard, the roadside billboard, the
"Паркинг Витоша" underground entrance on its service drive, and the y-dough cafe
terrace on the pavement of Димитър Манов.  All sizes in metres, z from ground()."""
import math
from ks import ground, rng
from signs import sign_uv

STEEL = "#79837c"
STEEL_D = "#4a4f4c"
CONC = "#a19d92"
CONC_D = "#8b877d"
SAND = "#d6cdb6"
CLOTH = ("#9fb0a8", "#b0a49a", "#8fa3b8", "#c2b7a4", "#a8b4c0", "#7d8a94", "#c9c2b2")


def _u_az(az):
    a = math.radians(az)
    return math.cos(a), math.sin(a)


def _clothesline(m, x, y, az, r):
    """two steel poles, a sagging wire and a few hung sheets"""
    ux, uy = _u_az(az)
    zs = []
    for s in (-1.7, 1.7):
        px, py = x + ux * s, y + uy * s
        gz = ground(px, py)
        zs.append(gz)
        m.tube("metal", [(px, py, gz - 0.05), (px, py, gz + 2.3)], 0.035, sides=6, color=STEEL)
    z0 = min(zs)
    mid = (x, y, z0 + 2.3 - 0.16)
    m.tube("metal", [(x - ux * 1.7, y - uy * 1.7, z0 + 2.28), mid,
                     (x + ux * 1.7, y + uy * 1.7, z0 + 2.28)], 0.012, sides=4)
    for i in range(r.randrange(2, 5)):                                   # hung sheets
        t = 0.22 + 0.56 * (i + 0.5) / 4.0 + r.uniform(-0.05, 0.05)
        w, h = r.uniform(0.45, 0.8), r.uniform(0.65, 1.0)
        u = (t - 0.5) * 3.4
        zz = z0 + 2.28 - (0.16 if abs(u) < 0.2 else 0.16 * (1 - abs(u) / 1.7))
        a = (x + ux * (u - w / 2), y + uy * (u - w / 2), zz)
        b = (x + ux * (u + w / 2), y + uy * (u + w / 2), zz)
        m.quad("fabric", a, b, (b[0], b[1], zz - h), (a[0], a[1], zz - h),
               color=r.choice(CLOTH))


def _pad(m, x, y, w, h, az):
    """sand pad with a low kerb, for a playground that has no mapped polygon"""
    ux, uy = _u_az(az)
    nx, ny = -uy, ux
    z = ground(x, y) + 0.10
    c = [(x + ux * w / 2 + nx * h / 2, y + uy * w / 2 + ny * h / 2),
         (x + ux * w / 2 - nx * h / 2, y + uy * w / 2 - ny * h / 2),
         (x - ux * w / 2 - nx * h / 2, y - uy * w / 2 - ny * h / 2),
         (x - ux * w / 2 + nx * h / 2, y - uy * w / 2 + ny * h / 2)]
    m.quad("sand", (c[0][0], c[0][1], z), (c[3][0], c[3][1], z),
           (c[2][0], c[2][1], z), (c[1][0], c[1][1], z), color=SAND)
    gz = ground(x, y)
    for i in range(4):                                                   # kerb stones
        p, q = c[i], c[(i + 1) % 4]
        cx, cy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        ln = math.dist(p, q)
        m.box("concrete", (cx, cy, gz + 0.06), (ln, 0.12, 0.12),
              rot=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), color=CONC)


def _billboard(m, x, y, az, key, r):
    """steel post billboard with one poster from the sign atlas"""
    ux, uy = _u_az(az)
    nx, ny = -uy, ux
    z0 = ground(x, y)
    for s in (-1.5, 1.5):
        m.tube("metal_dark", [(x + ux * s, y + uy * s, z0 - 0.1),
                              (x + ux * s, y + uy * s, z0 + 3.0)], 0.09, sides=6, color=STEEL_D)
    m.box("metal", (x, y, z0 + 3.95), (3.3, 0.16, 2.1), rot=az, color=STEEL_D)
    uv = sign_uv(key)
    lo, hi = z0 + 3.0, z0 + 4.85
    f = (x + nx * 0.1, y + ny * 0.1)
    m.quad("sign", (f[0] - ux * 1.55, f[1] - uy * 1.55, lo), (f[0] + ux * 1.55, f[1] + uy * 1.55, lo),
           (f[0] + ux * 1.55, f[1] + uy * 1.55, hi), (f[0] - ux * 1.55, f[1] - uy * 1.55, hi), uv=uv)
    b = (x - nx * 0.1, y - ny * 0.1)
    m.quad("metal", (b[0] + ux * 1.55, b[1] + uy * 1.55, lo), (b[0] - ux * 1.55, b[1] - uy * 1.55, lo),
           (b[0] - ux * 1.55, b[1] - uy * 1.55, hi), (b[0] + ux * 1.55, b[1] + uy * 1.55, hi),
           color="#6d6a64")


def _parking(m, x, y, az, r):
    """underground garage drive: cheek walls, dark mouth, barrier, P sign"""
    ux, uy = _u_az(az)
    nx, ny = -uy, ux
    z0 = ground(x, y)
    for s in (-2.3, 2.3):
        m.box("concrete", (x + nx * s, y + ny * s, z0 + 0.65), (3.2, 0.35, 1.3),
              rot=az, color=CONC)
    m.quad("asphalt", (x - nx * 2.1 + ux * 1.3, y - ny * 2.1 + uy * 1.3, z0 + 0.02),
           (x + nx * 2.1 + ux * 1.3, y + ny * 2.1 + uy * 1.3, z0 + 0.02),
           (x + nx * 2.1 - ux * 1.3, y + ny * 2.1 - uy * 1.3, z0 + 0.02),
           (x - nx * 2.1 - ux * 1.3, y - ny * 2.1 - uy * 1.3, z0 + 0.02), color="#232527")
    bx, by = x + nx * 2.8, y + ny * 2.8                                 # barrier booth
    m.box("concrete", (bx, by, z0 + 0.5), (0.55, 0.55, 1.0), rot=az, color=CONC_D)
    m.tube("metal", [(bx, by, z0 + 1.0), (bx + ux * 0.5, by + uy * 0.5, z0 + 2.3)], 0.04, sides=6,
           color="#a03a28")                                             # boom, raised
    sx, sy = x - ux * 2.2 + nx * 2.6, y - uy * 2.2 + ny * 2.6           # P sign post
    m.tube("metal_dark", [(sx, sy, z0 - 0.05), (sx, sy, z0 + 2.3)], 0.05, sides=6)
    uv = sign_uv("parking_p")
    s = 0.6
    m.quad("sign", (sx - nx * s / 2, sy - ny * s / 2, z0 + 1.7), (sx + nx * s / 2, sy + ny * s / 2, z0 + 1.7),
           (sx + nx * s / 2, sy + ny * s / 2, z0 + 2.3), (sx - nx * s / 2, sy - ny * s / 2, z0 + 2.3), uv=uv)


def _table(m, x, y, fa, r):
    """round cafe table, the two chairs beside it along the facade (the pavement is
    narrow: nothing may swing out towards the lane)"""
    z0 = ground(x, y)
    ux, uy = _u_az(fa)
    m.tube("metal", [(x, y, z0), (x, y, z0 + 0.72)], 0.05, sides=6)
    m.tube("metal", [(x, y, z0), (x, y, z0 + 0.04)], 0.24, sides=8, color=STEEL_D)
    m.tube("plastic", [(x, y, z0 + 0.72), (x, y, z0 + 0.76)], 0.42, sides=10, color="#8f8a80")
    for s in (1, -1):
        cx, cy = x + ux * 0.78 * s, y + uy * 0.78 * s
        m.box("plastic", (cx, cy, z0 + 0.44), (0.4, 0.42, 0.05), rot=fa, color="#66736b")
        m.box("plastic", (cx + ux * 0.18 * s, cy + uy * 0.18 * s, z0 + 0.66),
              (0.05, 0.42, 0.42), rot=fa, color="#66736b")
        m.tube("metal", [(cx, cy, z0), (cx, cy, z0 + 0.42)], 0.035, sides=5)


def _aboard(m, x, y, az):
    """A-frame menu board"""
    z0 = ground(x, y)
    ux, uy = _u_az(az)
    for s in (-1, 1):
        a = (x + ux * 0.09 * s, y + uy * 0.09 * s, z0)
        b = (x + ux * 0.24 * s, y + uy * 0.24 * s, z0 + 0.78)
        m.quad("pvc", a, (a[0] + ux * 0.5, a[1] + uy * 0.5, a[2]),
               (b[0] + ux * 0.5, b[1] + uy * 0.5, b[2]), b,
               color="#3f463e" if s > 0 else "#8a8578")      # chalkboard face
        m.tube("metal_dark", [(a[0] + ux * 0.5, a[1] + uy * 0.5, a[2]),
                              (b[0] + ux * 0.5, b[1] + uy * 0.5, b[2])], 0.02, sides=4)


def build(cell, m, lod):
    r = rng(cell, "detail")
    _pad(m, 1897.6, 331.8, 9.0, 7.0, 12)
    _clothesline(m, 1910.0, 330.0, 18, r)
    _clothesline(m, 1905.0, 345.0, 60, r)
    _billboard(m, 1982.3, 366.2, 49, ("poster_sale", "poster_concert", "poster_loto")[r.randrange(3)], r)
    _parking(m, 1977.9, 360.1, 145, r)
    for tx, ty in ((1817.4, 312.4), (1820.3, 315.2), (1823.3, 318.0)):   # on the pavement
        _table(m, tx, ty, 44, r)
    _aboard(m, 1815.6, 310.6, 52)


def place(cell):
    g = ground
    yield "furniture/slide", 1896.2, 330.4, g(1896.2, 330.4), 200, 1.0
    yield "furniture/swing", 1899.6, 333.2, g(1899.6, 333.2), 15, 1.0
    yield "furniture/climbing_frame", 1897.6, 334.6, g(1897.6, 334.6), 90, 1.0
    yield "furniture/bench", 1894.6, 332.6, g(1894.6, 332.6), 65, 1.0
    yield "furniture/bench", 1900.6, 331.4, g(1900.6, 331.4), 250, 1.0
    yield "furniture/bike_rack", 1878.0, 242.0, g(1878.0, 242.0), 40, 1.0