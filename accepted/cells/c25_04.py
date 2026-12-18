# Cell c25_04 — Lozenets SE: the big co-op block yard between the 1970s rows.
# Worn gravel paths, two clothes lines, kitchen-garden beds with low fences and
# tyre planters, a shed, benches and bins where the map points leave gaps.
from ks import ground, rng, cell_box

X0, Y0, X1, Y1 = cell_box('c25_04').bounds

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
    """Kitchen garden: soil mound, low wooden fence, two tyre planters north."""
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


def _shed(m, cx, cy, rot=0.0):
    z = _g(cx, cy)
    m.box('plaster', (cx, cy, z + 1.2), (3.0, 2.0, 2.4), rot=rot, color='#b3aa99')
    m.box('roof_metal', (cx, cy, z + 2.47), (3.3, 2.3, 0.12), rot=rot, color='#6e6a66')
    m.box('door', (cx, cy - 1.01, z + 1.0), (0.8, 0.05, 1.9), rot=rot, color='#4a4238')


def build(cell, m, lod):
    r = rng(cell, 'c25_04')
    gy = lambda xs, ys: ground(xs, ys) + 0.09

    # worn gravel paths through the yard (between the two rows of blocks)
    m.ribbon('gravel', [(3203, -661), (3219, -661), (3235, -661), (3243, -657), (3263, -657)], 2.2, gy, color='#c9c0b0')
    if lod == 0:
        m.ribbon('gravel', [(3263, -657), (3267, -665), (3271, -671)], 1.8, gy, color='#c9c0b0')
        # kitchen gardens
        _bed(m, r, 3219, -655)
        _bed(m, r, 3255, -635)
        _bed(m, r, 3259, -693, 5.0, 3.4)
        # clothes lines in the gaps behind the blocks
        _clothes(m, r, 3268, 3274, -729)
        _clothes(m, r, 3209, 3214, -725)
        _shed(m, 3207, -745, rot=r.uniform(-6, 6))


def place(cell):
    r = rng(cell, 'c25_04-place')
    spots = [
        ('furniture/bench', 3221, -663, 180),
        ('furniture/bench_iron', 3245, -659, 175),
        ('furniture/bin_steel', 3250, -659, 0),
        ('furniture/bike_rack', 3260, -659, 90),
        ('furniture/bench', 3270, -727, 0),
        ('furniture/bin_steel', 3272.5, -731, 0),
        ('furniture/bin_steel', 3211, -723, 0),
        ('furniture/trashbag', 3233, -658, 0),
    ]
    for name, x, y, rot in spots:
        yield name, x, y, _g(x, y), rot + r.uniform(-8, 8), 1.0