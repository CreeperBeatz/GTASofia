"""c19_09 cell details: the playground on the mapped point (no polygon there), the
school gates (flag poles, worn paths from the zebra, bike racks), two clotheslines in
the бл.74-76 courtyard.  Sizes in metres, z from ground()."""
import math
from ks import ground, rng

STEEL = "#79837c"
STEEL_D = "#4a4f4c"
CONC = "#a19d92"
SAND = "#d6cdb6"
CLOTH = ("#9fb0a8", "#b0a49a", "#8fa3b8", "#c2b7a4", "#a8b4c0", "#7d8a94", "#c9c2b2")
FLAG = ("#e8e6e0", "#4a7a4e", "#a84a36")          # white, green, red - Bulgarian flag


def _u_az(az):
    a = math.radians(az)
    return math.cos(a), math.sin(a)


def _clothesline(m, x, y, az, r):
    ux, uy = _u_az(az)
    zs = []
    for s in (-1.7, 1.7):
        px, py = x + ux * s, y + uy * s
        gz = ground(px, py)
        zs.append(gz)
        m.tube("metal", [(px, py, gz - 0.05), (px, py, gz + 2.3)], 0.035, sides=6, color=STEEL)
    z0 = min(zs)
    m.tube("metal", [(x - ux * 1.7, y - uy * 1.7, z0 + 2.28), (x, y, z0 + 2.12),
                     (x + ux * 1.7, y + uy * 1.7, z0 + 2.28)], 0.012, sides=4)
    for i in range(r.randrange(2, 5)):
        t = 0.22 + 0.56 * (i + 0.5) / 4.0 + r.uniform(-0.05, 0.05)
        w, h = r.uniform(0.45, 0.8), r.uniform(0.65, 1.0)
        u = (t - 0.5) * 3.4
        zz = z0 + 2.28 - (0.16 if abs(u) < 0.2 else 0.16 * (1 - abs(u) / 1.7))
        a = (x + ux * (u - w / 2), y + uy * (u - w / 2), zz)
        b = (x + ux * (u + w / 2), y + uy * (u + w / 2), zz)
        m.quad("fabric", a, b, (b[0], b[1], zz - h), (a[0], a[1], zz - h), color=r.choice(CLOTH))


def _pad(m, x, y, w, h, az):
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
    for i in range(4):
        p, q = c[i], c[(i + 1) % 4]
        ln = math.dist(p, q)
        m.box("concrete", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, gz + 0.06), (ln, 0.12, 0.12),
              rot=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), color=CONC)


def _flagpole(m, x, y, r):
    """pole with the tricolour, hung limp (no wind): stripes read from the street"""
    z0 = ground(x, y)
    m.tube("metal", [(x, y, z0 - 0.1), (x, y, z0 + 7.5)], 0.06, sides=6)
    w, h = 1.15, 0.21
    for i, col in enumerate(FLAG):
        z1 = z0 + 7.42 - i * h
        m.quad("fabric", (x, y, z1), (x + w, y, z1), (x + w, y, z1 - h), (x, y, z1 - h), color=col)


def _worn(m, x0, y0, x1, y1, w):
    """the shortcut everyone walks: a bare strip over the grass"""
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy)
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    z = ground(x0, y0) + 0.09
    m.quad("soil", (x0 - nx, y0 - ny, z), (x1 - nx, y1 - ny, z),
           (x1 + nx, y1 + ny, z), (x0 + nx, y0 + ny, z), color="#a79c8b")


def build(cell, m, lod):
    r = rng(cell, "detail")
    _pad(m, 2027.1, 234.6, 8.0, 6.0, 30)
    _flagpole(m, 2105.0, 296.0, r)
    _flagpole(m, 2090.0, 318.0, r)
    _worn(m, 2116.0, 285.0, 2106.0, 296.0, 1.4)
    _worn(m, 2113.0, 286.0, 2093.0, 315.0, 1.4)
    _clothesline(m, 2047.0, 262.0, 15, r)
    _clothesline(m, 2052.0, 258.0, 80, r)


def place(cell):
    g = ground
    yield "furniture/slide", 2025.0, 232.0, g(2025.0, 232.0), 210, 1.0
    yield "furniture/swing", 2029.0, 236.0, g(2029.0, 236.0), 30, 1.0
    yield "furniture/climbing_frame", 2027.0, 237.0, g(2027.0, 237.0), 120, 1.0
    yield "furniture/seesaw", 2030.0, 233.0, g(2030.0, 233.0), 60, 1.0
    yield "furniture/bench", 2112.0, 288.0, g(2112.0, 288.0), 100, 1.0
    yield "furniture/bike_rack", 2116.0, 285.0, g(2116.0, 285.0), 0, 1.0
    yield "furniture/bike_rack", 2114.0, 287.0, g(2114.0, 287.0), 12, 1.0