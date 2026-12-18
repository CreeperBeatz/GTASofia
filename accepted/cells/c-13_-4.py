"""c-13_-4 Knyazhevo NE: the village side of the cells - chesma with flower beds,
clothes lines in the Багра yards, worn paths from doors to the pavement, a couple
of extra benches by the park. Small, quiet details; the houses themselves are
gen/arch/house.py with the cell overrides."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import Mesh, Wall, D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- named sizes (m) ----
POST_H, POST_W = 2.05, .10          # clothes line posts
LINE_Z = 1.95                       # clothes line height
CLOTH_W, CLOTH_H = .65, .85         # hanging laundry
CHEX, CHEY = -4317, -2227           # chesma "Св. Георги" drinking water point
CHE_ROT = 18.0                      # its facing, deg
BEDS = [(-4317.5, -2224.2, 1.5), (-4321.5, -2229.0, 1.3), (-4312.8, -2225.6, 1.2)]   # flower beds around it
FLOWER = ["#a84a3a", "#b08a2e", "#96703c", "#9c6470", "#7c8a4a"]
CLOTH = ["#c8c2b4", "#9db0c0", "#b78f7a", "#8fa08c", "#cbb59a"]
PATHS = [((-4345, -2378), (-4345, -2369)), ((-4258, -2377), (-4258, -2369)),
         ((-4322, -2374), (-4322, -2368)), ((-4383, -2384), (-4383, -2369))]          # worn door-to-pavement
LINES = [(-4334, -2371.5, 0.0), (-4288, -2371.5, 0.0), (-4368, -2350.5, 0.0)]          # clothes lines, angle deg


def _post(m, x, y, w, h, mat, color):
    z = ground(x, y)
    m.box(mat, (x, y, z + h / 2 - .05), (w, w, h), color=color)


def _clothesline(m, x, y, ang, r):
    if R.in_lane(x, y, .4): return
    a = math.radians(ang); d = (math.cos(a), math.sin(a)); n = (-d[1], d[0])
    for s in (-1, 1):
        _post(m, x + d[0] * 2.3 * s, y + d[1] * 2.3 * s, POST_W, POST_H, "wood", "#8a7a5f")
    z = ground(x, y)
    for s0, s1 in ((-2.3, 0.0), (0.0, 2.3)):        # the line itself, two slight sags
        m.quad("metal_dark", (x + d[0] * s0, y + d[1] * s0, z + LINE_Z),
               (x + d[0] * s1, y + d[1] * s1, z + LINE_Z),
               (x + d[0] * s1, y + d[1] * s1, z + LINE_Z - .015),
               (x + d[0] * s0, y + d[1] * s0, z + LINE_Z - .015), color="#5f5a52")
    for u in (-1.3, .1, 1.5):      # laundry on the line
        if r.random() < .25: continue
        cx, cy = x + d[0] * u, y + d[1] * u
        sway = n[0] * .07, n[1] * .07
        col = r.choice(CLOTH)
        m.quad("fabric", (cx - d[0] * CLOTH_W / 2, cy - d[1] * CLOTH_W / 2, z + LINE_Z),
               (cx + d[0] * CLOTH_W / 2, cy + d[1] * CLOTH_W / 2, z + LINE_Z),
               (cx + d[0] * CLOTH_W / 2 + sway[0], cy + d[1] * CLOTH_W / 2 + sway[1], z + LINE_Z - CLOTH_H),
               (cx - d[0] * CLOTH_W / 2 + sway[0], cy - d[1] * CLOTH_W / 2 + sway[1], z + LINE_Z - CLOTH_H),
               color=col)
        m.quad("fabric", (cx - d[0] * CLOTH_W / 2, cy - d[1] * CLOTH_W / 2, z + LINE_Z),
               (cx - d[0] * CLOTH_W / 2 + sway[0], cy - d[1] * CLOTH_W / 2 + sway[1], z + LINE_Z - CLOTH_H),
               (cx + d[0] * CLOTH_W / 2 + sway[0], cy + d[1] * CLOTH_W / 2 + sway[1], z + LINE_Z - CLOTH_H),
               (cx + d[0] * CLOTH_W / 2, cy + d[1] * CLOTH_W / 2, z + LINE_Z),
               color=col)


def _chesma(m, r):
    x, y = CHEX, CHEY
    z = ground(x, y) + .02
    a = math.radians(CHE_ROT); d = (math.cos(a), math.sin(a)); n = (-d[1], d[0])
    stone = "#a29b91"; tile = "#96543f"
    m.box("stone", (x, y, z + .22), (1.7, 1.0, .44), rot=CHE_ROT, color=stone)          # base
    m.box("stone", (x, y, z + .56), (1.35, .72, .26), rot=CHE_ROT, color="#aaa398")      # basin
    m.box("water", (x, y, z + .70), (1.1, .5, .02), rot=CHE_ROT)                        # water in the basin
    for su in (-.72, .72):
        for sv in (-.42, .42):
            _post(m, x + d[0] * su + n[0] * sv, y + d[1] * su + n[1] * sv, .09, 1.25, "wood", "#7c6a54")
    # gabled tile cap, ridge along the long axis
    for s in (-1, 1):
        m.quad("roof_tile",
               (x - d[0] * .95 + n[0] * .62 * s, y - d[1] * .95 + n[1] * .62 * s, z + 1.22),
               (x + d[0] * .95 + n[0] * .62 * s, y + d[1] * .95 + n[1] * .62 * s, z + 1.22),
               (x + d[0] * .95, y + d[1] * .95, z + 1.62),
               (x - d[0] * .95, y + d[1] * .95, z + 1.62), color=tile)
    m.box("wood", (x, y, z + 1.62), (1.95, .10, .09), rot=CHE_ROT, color="#6e5a44")       # ridge beam
    m.box("metal_dark", (x + d[0] * .3, y + d[1] * .3, z + .52), (.05, .05, .12), color="#4a4a48")  # tap


def _beds(m, r):
    for bx, by, rad in BEDS:
        z = ground(bx, by)
        m.drape("soil", Point(bx, by).buffer(rad * .8), .05, 2.0, color="#6a5a42")
        for i in range(60):                                   # thin stem cards, read as a bed from afar
            t = r.random() * 2 * math.pi; rr = rad * .8 * math.sqrt(r.random())
            px, py = bx + math.cos(t) * rr, by + math.sin(t) * rr * .8
            h = .16 + .14 * r.random(); col = r.choice(FLOWER)
            m.quad("fabric", (px - .03, py, z + .05), (px + .03, py, z + .05),
                   (px + .03, py, z + .05 + h), (px - .03, py, z + .05 + h), color=col)
            m.quad("fabric", (px, py - .03, z + .05), (px, py + .03, z + .05),
                   (px, py + .03, z + .05 + h), (px, py - .03, z + .05 + h), color=col)


def build(cell, m, lod):
    if cell != "c-13_-4" or lod > 0: return
    r = rng(cell, "detail")
    _chesma(m, r)
    _beds(m, r)
    for x, y, a in LINES:
        _clothesline(m, x, y, a, r)
    for (x0, y0), (x1, y1) in PATHS:
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if R.in_lane(mx, my, .3): continue
        m.drape("gravel", LineString([(x0, y0), (x1, y1)]).buffer(.55, cap_style=2), .02, 2.0)


def place(cell):
    if cell != "c-13_-4": return
    for bx, by, look in [(-4320.6, -2228.6, (CHEX, CHEY)), (-4313.4, -2225.2, (CHEX, CHEY)), (-4315.0, -2302.0, (-4302, -2306))]:
        if R.in_lane(bx, by, .3): continue
        rot = math.degrees(math.atan2(look[1] - by, look[0] - bx))
        yield "furniture/bench", bx, by, ground(bx, by), rot, .95