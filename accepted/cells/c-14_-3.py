"""c-14_-3 Knyazhevo NE, Полк. Стойно Бачийски west end: the village edge -
low rural fences with a gate gap in front of the houses, worn paths from the
gate to the door, clothes lines in the side yards, one picnic table. The houses
themselves are gen/arch/house.py with the cell overrides."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import Mesh, Wall, D, ground, rng, surfaces, cell_box
from ks import roads as R

FENCE_D = 3.0            # fence line this far out from the house wall towards the road
FENCE_H = 1.0            # post height
GATE_W = 1.7             # gap in the fence for the path
POST_W = .09
WIRE = (.52, .92)        # wire heights
CLOTH_W, CLOTH_H = .65, .85
CLOTH = ["#c8c2b4", "#9db0c0", "#b78f7a", "#8fa08c", "#cbb59a"]
FENCED = ["w177091673", "w177091662", "w444664412", "w177092039", "w177092035", "w177092044"]
LINES = [(-4500.0, -2170.5, 55.0), (-4431.0, -2153.0, 55.0)]     # clothes lines, x, y, angle deg


def _fence(m, cell, bid, r):
    b = D.by_id.get(bid)
    if b is None: return None
    e = b.main_edge() or max(b.edges, key=lambda e: e["len"] * (1 - e["party"]))
    ring = b.ring; p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    w = Wall(p, q, 0, 1)
    CB = cell_box(cell)
    for off in (FENCE_D, FENCE_D - 1.0):
        pf = (p[0] + w.n[0] * off, p[1] + w.n[1] * off); qf = (q[0] + w.n[0] * off, q[1] + w.n[1] * off)
        mx, my = (pf[0] + qf[0]) / 2, (pf[1] + qf[1]) / 2
        if not R.in_lane(mx, my, .3): break
    else:
        return None
    # keep the fence inside the cell box
    ln = LineString([pf, qf]).intersection(CB)
    parts = [g for g in (ln.geoms if ln.geom_type.startswith("Multi") else [ln]) if g.geom_type == "LineString" and g.length > 1.9]
    if not parts: return None
    ln = max(parts, key=lambda g: g.length)
    pf, qf = ln.coords[0], ln.coords[-1]
    L = ln.length
    d = ((qf[0] - pf[0]) / L, (qf[1] - pf[1]) / L)
    ang = math.degrees(math.atan2(d[1], d[0]))
    # posts, skipping the gate gap in the middle
    u = 0.0
    while u <= L:
        if not (L / 2 - GATE_W / 2 < u < L / 2 + GATE_W / 2):
            px, py = pf[0] + d[0] * u, pf[1] + d[1] * u
            z = ground(px, py)
            m.box("wood", (px, py, z + FENCE_H / 2 - .05), (POST_W, POST_W, FENCE_H), rot=ang, color="#8a7a5f")
        u += 2.4
    u = .12                                                     # wooden pickets, gate gap left open
    while u < L:
        if not (L / 2 - GATE_W / 2 - .15 < u < L / 2 + GATE_W / 2 + .15):
            px, py = pf[0] + d[0] * u, pf[1] + d[1] * u
            z = ground(px, py)
            m.box("wood", (px, py, z + .47), (.13, .04, .94), rot=ang, color=r.choice(["#9a8468", "#8a7a5f", "#a59074"]))
        u += .21
    for su in (L / 2 - GATE_W / 2, L / 2 + GATE_W / 2):        # gate posts
        px, py = pf[0] + d[0] * su, pf[1] + d[1] * su
        z = ground(px, py)
        m.box("concrete", (px, py, z + .55), (.14, .14, 1.1), rot=ang, color="#a8a49c")
    for h in WIRE:                                            # two wire strands, gap at the gate
        for u0, u1 in ((0.0, L / 2 - GATE_W / 2), (L / 2 + GATE_W / 2, L)):
            z0 = ground(pf[0] + d[0] * u0, pf[1] + d[1] * u0); z1 = ground(pf[0] + d[0] * u1, pf[1] + d[1] * u1)
            m.quad("metal_dark",
                   (pf[0] + d[0] * u0, pf[1] + d[1] * u0, z0 + h), (pf[0] + d[0] * u1, pf[1] + d[1] * u1, z1 + h),
                   (pf[0] + d[0] * u1, pf[1] + d[1] * u1, z1 + h + .02), (pf[0] + d[0] * u0, pf[1] + d[1] * u0, z0 + h + .02),
                   color="#6b665e")
    # worn path from the gate to the house
    gx, gy = pf[0] + d[0] * L / 2, pf[1] + d[1] * L / 2
    hx, hy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    if not R.in_lane(gx, gy, .3):
        m.drape("gravel", LineString([(gx, gy), (hx, hy)]).buffer(.5, cap_style=2), .02, 2.0)
    return (gx, gy, ang)


def _clothesline(m, x, y, ang, r):
    if R.in_lane(x, y, .4): return
    a = math.radians(ang); d = (math.cos(a), math.sin(a)); n = (-d[1], d[0])
    for s in (-1, 1):
        px, py = x + d[0] * 2.3 * s, y + d[1] * 2.3 * s
        m.box("wood", (px, py, ground(px, py) + 1.0), (POST_W, POST_W, 2.0), color="#8a7a5f")
    z = ground(x, y)
    for s0, s1 in ((-2.3, 0.0), (0.0, 2.3)):
        m.quad("metal_dark", (x + d[0] * s0, y + d[1] * s0, z + 1.95),
               (x + d[0] * s1, y + d[1] * s1, z + 1.95),
               (x + d[0] * s1, y + d[1] * s1, z + 1.935),
               (x + d[0] * s0, y + d[1] * s0, z + 1.935), color="#5f5a52")
    for u in (-1.3, .1, 1.5):
        if r.random() < .3: continue
        cx, cy = x + d[0] * u, y + d[1] * u
        col = r.choice(CLOTH)
        sway = n[0] * .07, n[1] * .07
        m.quad("fabric", (cx - d[0] * CLOTH_W / 2, cy - d[1] * CLOTH_W / 2, z + 1.95),
               (cx + d[0] * CLOTH_W / 2, cy + d[1] * CLOTH_W / 2, z + 1.95),
               (cx + d[0] * CLOTH_W / 2 + sway[0], cy + d[1] * CLOTH_W / 2 + sway[1], z + 1.95 - CLOTH_H),
               (cx - d[0] * CLOTH_W / 2 + sway[0], cy - d[1] * CLOTH_W / 2 + sway[1], z + 1.95 - CLOTH_H), color=col)
        m.quad("fabric", (cx - d[0] * CLOTH_W / 2, cy - d[1] * CLOTH_W / 2, z + 1.95),
               (cx - d[0] * CLOTH_W / 2 + sway[0], cy - d[1] * CLOTH_W / 2 + sway[1], z + 1.95 - CLOTH_H),
               (cx + d[0] * CLOTH_W / 2 + sway[0], cy + d[1] * CLOTH_W / 2 + sway[1], z + 1.95 - CLOTH_H),
               (cx + d[0] * CLOTH_W / 2, cy + d[1] * CLOTH_W / 2, z + 1.95), color=col)


def build(cell, m, lod):
    if cell != "c-14_-3" or lod > 0: return
    r = rng(cell, "detail")
    for bid in FENCED:
        _fence(m, cell, bid, r)
    for x, y, a in LINES:
        _clothesline(m, x, y, a, r)


def place(cell):
    if cell != "c-14_-3": return
    x, y = -4494.0, -2168.0
    if R.in_lane(x, y, .3): return
    yield "furniture/picnic_table", x, y, ground(x, y), 25.0, 1.0