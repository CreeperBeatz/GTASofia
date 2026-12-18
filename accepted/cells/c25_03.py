# Cell c25_03 — Lozenets SE: the 19-storey tower's yard, clothes lines between
# the 1980s rows, a kitchen garden, and the construction site's track and fence.
from math import atan2, degrees
from ks import ground, rng, cell_box

X0, Y0, X1, Y1 = cell_box('c25_03').bounds

CLOTH = ("#8fa3b8", "#c9c2b2", "#a34a3f", "#7d8a6a")


def _g(x, y):
    return float(ground(x, y))


def _clothes(m, r, x0, x1, y, h=1.9):
    za, zb = _g(x0, y), _g(x1, y)
    for x, z in ((x0, za), (x1, zb)):
        m.tube('metal_dark', [(x, y, z), (x, y, z + h)], 0.045, 4, color='#565b60')
    m.tube('metal_dark', [(x0, y, za + h), (x1, y, zb + h)], 0.015, 3, color='#565b60')
    for k, t in enumerate((0.3, 0.65)):
        cx = x0 + (x1 - x0) * t
        cz = _g(cx, y)
        m.box(r.choice(('plastic', 'fabric')), (cx, y, cz + h - 0.52),
              (0.75, 0.04, 1.0), color=CLOTH[(k + int(abs(x0))) % len(CLOTH)])


def _bed(m, r, cx, cy, sx=6.0, sy=3.6):
    z = _g(cx, cy)
    m.box('soil', (cx, cy, z + 0.09), (sx, sy, 0.18))
    hw, hh = sx / 2 + 0.15, sy / 2 + 0.15
    corners = [(cx - hw, cy - hh), (cx + hw, cy - hh), (cx + hw, cy + hh), (cx - hw, cy + hh)]
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        L = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
        n = max(2, round(L / 1.6))
        za, zb = _g(*a), _g(*b)
        for k in range(n + 1):
            t = k / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            zg = _g(x, y)
            m.tube('wood', [(x, y, zg), (x, y, zg + 1.0)], 0.035, 4, color='#8a6f52')
        m.tube('wood', [(a[0], a[1], za + 0.95), (b[0], b[1], zb + 0.95)], 0.03, 3, color='#8a6f52')
        m.tube('wood', [(a[0], a[1], za + 0.55), (b[0], b[1], zb + 0.55)], 0.025, 3, color='#7d6448')
    for k in range(2):
        tx, ty = cx - sx / 4 + k * sx / 2, cy + sy / 2 + 0.8
        zt = _g(tx, ty)
        m.revolve('rubber', [(0.30, 0), (0.35, 0.05), (0.35, 0.22), (0.30, 0.27),
                             (0.22, 0.27), (0.20, 0.20), (0.20, 0.07), (0.22, 0)],
                  (tx, ty, zt), 10)


def _site_fence(m, a, b, h=1.9):
    """Metal site fence panel between a and b: posts every ~2.5 m, one panel box."""
    L = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
    n = max(1, round(L / 2.5))
    za, zb = _g(*a), _g(*b)
    for k in range(n + 1):
        t = k / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        zg = _g(x, y)
        m.tube('metal_dark', [(x, y, zg), (x, y, zg + h)], 0.05, 4)
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    mz = (_g(mx, my) + za + zb) / 3
    rot = degrees(atan2(b[1] - a[1], b[0] - a[0]))
    m.box('metal', (mx, my, mz + h / 2 + 0.1), (L, 0.05, h - 0.2), rot=rot, color='#7a7f82')


def build(cell, m, lod):
    r = rng(cell, 'c25_03')
    gy = lambda xs, ys: ground(xs, ys) + 0.09

    # worn path from the parking strip to the tower's entrance
    m.ribbon('gravel', [(3237, -906), (3236, -916), (3232, -926), (3230, -931)], 2.0, gy, color='#c9c0b0')
    if lod == 0:
        # clothes lines in the gap between the rows
        _clothes(m, r, 3222.5, 3227.5, -841)
        _clothes(m, r, 3232, 3236, -837)
        # kitchen gardens
        _bed(m, r, 3215, -867)
        _bed(m, r, 3245, -841, 5.0, 3.4)
        # construction site: gravel track + fence along the east edge of the bare lot
        m.ribbon('gravel', [(3359, -869), (3363, -861), (3367, -853), (3363, -845)], 3.0,
                 lambda xs, ys: ground(xs, ys) + 0.08, color='#c4bbac')
        _site_fence(m, (3373, -873), (3373, -853))
        _site_fence(m, (3373, -853), (3368, -848))
        _site_fence(m, (3352, -848), (3368, -848))


def place(cell):
    r = rng(cell, 'c25_03-place')
    spots = [
        ('furniture/bench', 3232, -929, 90),
        ('furniture/bin_steel', 3237, -921, 0),
        ('furniture/bike_rack', 3225, -919, 0),
        ('furniture/bench', 3226, -843, 180),
        ('furniture/bin_steel', 3216, -864, 0),
        ('furniture/bin_steel', 3267, -905, 0),
        ('furniture/container', 3352, -858, 25),
        ('furniture/trashbag', 3356, -855, 0),
    ]
    for name, x, y, rot in spots:
        yield name, x, y, _g(x, y), rot + r.uniform(-8, 8), 1.0