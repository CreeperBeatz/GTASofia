"""c26_18 hand-made details: the antique & souvenir market (Антикварен и сувенирен пазар)
in the Оборище garden south ofпл. Св. Александър Невски, and the flag poles in the
Св. София garden. Everything stays inside the cell box [3400,2000]-[3600,2200].

The market is an open-air one: rows of small 3.4 x 3.0 m timber stalls with canvas
awnings and goods crates, standing on the grass with a metre of gap between rows.
Flag poles: mapped points, 9 m white poles with the small Bulgarian tricolour.
Standalone file: no imports from other gen/cells files."""
import math
from ks import ground, rng

# ---- market (mapped amenity=marketplace box 3425,2018.3 - 3484,2057.5)
MX = (3429.0, 3481.0)                 # stall band, west..east
MY_ROWS = (2027.0, 2040.0)            # two rows, 13 m apart (aisle between)
STALL_W, STALL_D = 3.4, 3.0           # m
PITCH = 6.8                          # stall spacing along a row
POST_H, EAVE_H, RIDGE_H = 2.30, 2.10, 2.55
WOOD = "#8a6f52"
WOOD_D = "#6f573f"
CANVAS = ["#8a5245", "#5a7050", "#4a6377", "#9a8756", "#6f6280", "#527a72"]
CRATE = ["#9a8f76", "#7d6a4e", "#84776a"]
GOODS = ["#b8563e", "#c9a13e", "#5f7d94", "#7a9a6a", "#a8688f", "#cfc4a8"]

# mapped trees inside the market plot: stalls keep 3 m clear of them
TREES = [(3426, 2044), (3451, 2020), (3462, 2021), (3464, 2012), (3466, 2038),
         (3469, 2031), (3473, 2017), (3478, 2017), (3478, 2033), (3479, 2043),
         (3486, 2024), (3487, 2057), (3421, 2028), (3455, 2005), (3443, 2095)]

# ---- flag poles (mapped points)
FLAGS = [(3467.0, 2084.0), (3465.0, 2085.0), (3463.0, 2085.0), (3516.0, 2073.0)]
POLE_H = 9.0
TRICOL = ("#f2efe6", "#3f7a52", "#b8433a")     # white / green / red


def _stall(m, cx, cy, rot, r):
    """One market stall at (cx, cy), facing +x rotated by rot degrees."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)

    def P(u, v, z):                        # local (along row, depth) -> world
        return (cx + ca * u - sa * v, cy + sa * u + ca * v, z)

    z0 = ground(cx, cy)
    hw, hd = STALL_W / 2, STALL_D / 2
    canvas = r.choice(CANVAS)
    # four posts
    for u, v in ((-hw, -hd), (hw, -hd), (-hw, hd), (hw, hd)):
        m.prism("wood", [P(u - .05, v - .05, 0), P(u + .05, v - .05, 0),
                         P(u + .05, v + .05, 0), P(u - .05, v + .05, 0)],
                z0, z0 + POST_H, color=WOOD_D)
    # low back panel (knee-high boards, never a wall) and a front counter board
    m.prism("wood", [P(-hw, hd - .05, 0), P(hw, hd - .05, 0), P(hw, hd + .05, 0), P(-hw, hd + .05, 0)],
            z0 + .2, z0 + .95, color=WOOD)
    m.prism("wood", [P(-hw + .2, -hd + .1, 0), P(hw - .2, -hd + .1, 0), P(hw - .2, -hd + .7, 0), P(-hw + .2, -hd + .7, 0)],
            z0, z0 + .95, color=WOOD_D)
    # gabled canvas awning: ridge along u, two sloped quads, wide overhang
    ov = .5
    for s in (1, -1):
        m.quad("fabric",
               P(-hw - ov, s * (hd + ov), z0 + EAVE_H - .08), P(hw + ov, s * (hd + ov), z0 + EAVE_H - .08),
               P(hw + ov, 0, z0 + RIDGE_H), P(-hw - ov, 0, z0 + RIDGE_H), color=canvas)
        # scalloped valance hanging from the eaves
        nv = 5
        for i in range(nv):
            u0 = -hw - ov + (2 * hw + 2 * ov) * i / nv
            u1 = -hw - ov + (2 * hw + 2 * ov) * (i + 1) / nv
            sag = .16 + .06 * ((i * 7 + int(abs(cx)) + int(abs(cy))) % 3)
            m.quad("fabric", P(u0, s * (hd + ov), z0 + EAVE_H - .08), P(u1, s * (hd + ov), z0 + EAVE_H - .08),
                   P(u1, s * (hd + ov), z0 + EAVE_H - .08 - sag), P(u0, s * (hd + ov), z0 + EAVE_H - .08 - sag * .8),
                   color=canvas)
    m.quad("fabric", P(-hw - ov, 0, z0 + RIDGE_H), P(hw + ov, 0, z0 + RIDGE_H),
           P(hw + ov, 0, z0 + RIDGE_H - .12), P(-hw - ov, 0, z0 + RIDGE_H - .12), color=canvas)
    # goods: crates on the ground, small colourful piles on the counter
    for i in range(r.randrange(3)):
        u = r.uniform(-hw + .5, hw - .5)
        m.prism("wood", [P(u - .3, -hd - .8, 0), P(u + .3, -hd - .8, 0), P(u + .3, -hd - .2, 0), P(u - .3, -hd - .2, 0)],
                z0, z0 + r.uniform(.3, .55), color=r.choice(CRATE))
    for i in range(r.randrange(4)):
        u = r.uniform(-hw + .4, hw - .4)
        g = r.uniform(.12, .22)
        m.prism("flat", [P(u - g, -hd + .2, 0), P(u + g, -hd + .2, 0), P(u + g, -hd + .2 + g * 1.6, 0), P(u - g, -hd + .2 + g * 1.6, 0)],
                z0 + .95, z0 + .95 + r.uniform(.06, .16), color=r.choice(GOODS))


def _flagpole(m, cx, cy, r):
    z0 = ground(cx, cy)
    m.tube("metal", [(cx, cy, z0), (cx, cy, z0 + POLE_H)], .06, 6, "#e8e6df")
    m.tube("metal", [(cx, cy, z0 + POLE_H), (cx, cy, z0 + POLE_H + .35)], .02, 6, "#c9c7c0")
    # small tricolour, three horizontal bands, hanging slightly tilted
    fh, fw, tilt = .28, 1.4, r.uniform(-.25, -.1)
    for i, col in enumerate(TRICOL):
        za = z0 + POLE_H - .1 - (i + 1) * fh
        zb = za + fh
        m.quad("fabric", (cx + .07, cy, za), (cx + .07 + fw * math.cos(tilt), cy + fw * math.sin(tilt), za + tilt),
               (cx + .07 + fw * math.cos(tilt), cy + fw * math.sin(tilt), zb + tilt), (cx + .07, cy, zb), color=col)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng("c26_18", "market")
    if lod == 0:
        for y in MY_ROWS:
            x = MX[0]
            while x <= MX[1]:
                if all(math.hypot(x - t[0], y - t[1]) > 3.0 for t in TREES):
                    _stall(m, x, y, 0.0 if y == MY_ROWS[0] else 180.0, r)
                x += PITCH
        for fx, fy in FLAGS:
            _flagpole(m, fx, fy, rng(fx, fy, "flag"))
    else:                                   # lod 1: cheap boxes
        for y in MY_ROWS:
            x = MX[0]
            while x <= MX[1]:
                if all(math.hypot(x - t[0], y - t[1]) > 3.0 for t in TREES):
                    z0 = ground(x, y)
                    m.prism("flat", [(x - STALL_W / 2, y - STALL_D / 2, 0), (x + STALL_W / 2, y - STALL_D / 2, 0),
                                     (x + STALL_W / 2, y + STALL_D / 2, 0), (x - STALL_W / 2, y + STALL_D / 2, 0)],
                            z0, z0 + EAVE_H, color="#7a6f58")
                x += PITCH