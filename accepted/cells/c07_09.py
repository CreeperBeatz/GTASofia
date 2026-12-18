"""c07_09 - Lagera / Zhитница corner south of bul. Tsar Boris III.

Hand-made details of the courtyards between the 1970-80s co-op rows: worn dirt
shortcuts people actually take, clothes lines between the blocks, small fenced
gardens, the little playground's sandbox, concrete aprons in front of the garages
and a few flower beds. Props (benches, playground equipment, shrubs, parked cars)
are placed on the ground here.
"""
import math
from ks import D, ground, rng, surfaces

YARD_DZ = 0.06          # yard / playground surface above terrain
PATH_DZ = 0.02          # worn unpaved path

# worn dirt shortcuts: [(points, width)]
PATHS = [
    ([(-348, 340), (-347, 332), (-346, 326)], 1.5),      # playground -> Съвет на Европа pavement
    ([(-283, 316), (-284, 300), (-285, 288), (-286, 280)], 1.6),   # along the service road
    ([(-316, 288), (-302, 290), (-290, 288), (-284, 286)], 1.4),   # cross-cut through the middle court
    ([(-305, 252), (-303, 266), (-302, 278)], 1.4),      # Каварна pavement -> middle court
    ([(-238, 355), (-226, 360), (-214, 364), (-206, 366)], 1.8),   # through the garage cluster
    ([(-336, 214), (-318, 212), (-300, 214), (-284, 212)], 1.5),   # south row, between the houses
    ([(-383, 222), (-372, 225), (-362, 224), (-354, 222)], 1.6),   # bus stop -> the kiosk cluster
]

# clothes lines: (x0, y0, x1, y1) poles at both ends, line along
LINES = [(-363, 336, -356, 336), (-299, 364, -292, 364), (-270, 342, -263, 342)]

# small fenced gardens: (x0, y0, x1, y1, gate side 0..3)
GARDENS = [(-382, 236, -374, 242, 1), (-262, 340, -255, 346, 0),
           (-225, 260, -218, 266, 2), (-300, 282, -293, 287, 3)]

# concrete aprons in front of the garages: (cx, cy, sx, sy)
APRONS = [(-243.4, 349.5, 7.0, 3.0), (-235.8, 355.5, 6.0, 3.0), (-210.2, 366.0, 6.0, 3.0)]

# flower beds: (x0, y0, x1, y1)
BEDS = [(-352, 336, -349, 337.4), (-347, 356, -344, 357.4), (-341, 330, -338, 331.4)]

SAND = (-352.5, 343.5, -348.5, 347.5)     # sandbox in the playground

CLOTH = ["#d8d2c4", "#b9c0c4", "#c9b8a0", "#e0dcd2"]


def _tube(m, pts, r, mat="metal", color=None):
    m.tube(mat, pts, r, sides=5, color=color)


def build(cell, m, lod):
    r = rng(cell, "c07_09")
    g = lambda x, y: ground(x, y)

    if lod >= 1:
        # far away only the worn paths read at all: cheap ribbons
        for pts, w in PATHS:
            m.ribbon("soil", pts, w, lambda x, y: ground(x, y) + PATH_DZ)
        return

    # ---- worn dirt paths
    for i, (pts, w) in enumerate(PATHS):
        m.ribbon("soil" if i % 3 else "gravel", pts, w, lambda x, y: ground(x, y) + PATH_DZ)

    # ---- clothes lines: two steel poles, two sagging lines, a few cloths
    for (x0, y0, x1, y1) in LINES:
        z0, z1 = g(x0, y0), g(x1, y1)
        for (px, py, pz) in ((x0, y0, z0), (x1, y1, z1)):
            _tube(m, [(px, py, pz), (px, py, pz + 2.2)], 0.035, color="#787c80")
        for h, sag in ((2.05, 0.12), (1.65, 0.18)):
            mid = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 + h - sag)
            _tube(m, [(x0, y0, z0 + h), mid, (x1, y1, z1 + h)], 0.008, color="#8f9294")
        # cloths hanging on the lower line
        for k in range(2 + int(r.random() * 2)):
            t = 0.2 + 0.6 * r.random()
            px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            pz = z0 + (z1 - z0) * t + 1.65 - 0.16
            w, h = 0.55 + 0.25 * r.random(), 0.7 + 0.3 * r.random()
            dx, dy = (x1 - x0), (y1 - y0)
            L = math.hypot(dx, dy) or 1.0
            ux, uy = dx / L * w / 2, dy / L * w / 2
            m.quad("fabric", (px - ux, py - uy, pz), (px + ux, py + uy, pz),
                   (px + ux, py + uy, pz - h), (px - ux, py - uy, pz - h),
                   color=r.choice(CLOTH))

    # ---- small fenced gardens: steel posts, two wires, soil inside
    for (x0, y0, x1, y1, gate) in GARDENS:
        corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        posts = []
        for k in range(4):
            a, b = corners[k], corners[(k + 1) % 4]
            n = max(1, round(math.dist(a, b) / 2.4))
            for j in range(n):
                t = j / n
                posts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        for (px, py) in posts:
            pz = g(px, py)
            _tube(m, [(px, py, pz), (px, py, pz + 1.05)], 0.03, color="#6d7276")
        for h in (0.5, 0.92):
            ring = [(*p, g(*p) + h) for p in corners]
            _tube(m, ring + [ring[0]], 0.012, color="#9a9c9e")
        m.polygon("soil", corners, lambda xs, ys: ground(xs, ys) + 0.04)

    # ---- sandbox in the playground: wooden edge, sand inside
    x0, y0, x1, y1 = SAND
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    zs = [g(*p) for p in ring]
    m.prism("wood", ring, min(zs) - 0.1, max(zs) + 0.28, top=False, color="#7b5b3a")
    m.polygon("sand", ring, lambda xs, ys: ground(xs, ys) + YARD_DZ + 0.05, color="#d3bd92")

    # ---- concrete aprons in front of the garages
    for (cx, cy, sx, sy) in APRONS:
        ring = [(cx - sx / 2, cy - sy / 2), (cx + sx / 2, cy - sy / 2),
                (cx + sx / 2, cy + sy / 2), (cx - sx / 2, cy + sy / 2)]
        m.polygon("concrete", ring, lambda xs, ys: ground(xs, ys) + 0.03)

    # ---- flower beds: soil inside a low concrete edge
    for (x0, y0, x1, y1) in BEDS:
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        m.polygon("soil", ring, lambda xs, ys: ground(xs, ys) + YARD_DZ + 0.02)
        zs = [g(*p) for p in ring]
        m.prism("concrete", ring, min(zs) - 0.05, max(zs) + 0.12, top=False)


def place(cell):
    g = lambda x, y: ground(x, y) + YARD_DZ
    # benches: by the playground, in the middle court, by the kiosk cluster
    for (x, y, rot) in [(-350, 339, 180), (-345, 344, 90), (-357, 350, 0),
                        (-295, 290, 0), (-270, 292, 0), (-360, 331, 90)]:
        yield "furniture/bench", x, y, g(x, y), rot, 1.0
    # picnic tables: playground and middle court
    for (x, y, rot) in [(-344, 347, 20), (-349, 352, -30), (-296, 288, 60)]:
        yield "furniture/picnic_table", x, y, g(x, y), rot, 1.0
    # playground equipment
    yield "furniture/swing", -352, 352, g(-352, 352), 0, 1.0
    yield "furniture/slide", -346, 350, g(-346, 350), 180, 1.0
    yield "furniture/spring_rider", -349, 346, g(-349, 346), 40, 1.0
    yield "furniture/bin_steel", -346, 341, g(-346, 341), 0, 1.0
    yield "furniture/bin_steel", -352, 227, g(-352, 227), 0, 1.0
    # shrubs: garden corners and courtyard edges
    for (x, y) in [(-381, 237), (-375, 241), (-251, 344), (-216, 268),
                   (-217, 258), (-273, 344), (-302, 284), (-286, 284),
                   (-360, 333), (-343, 357)]:
        yield "trees/shrub", x, y, g(x, y), rng(x, y, "shr").uniform(0, 360), rng(x, y, "shr2").uniform(0.8, 1.3)
    # parked cars: the two parking lots
    for (x, y, rot, name) in [(-263, 206, 90, "saloon_silver"), (-259, 206, 90, "hatch_grey"),
                              (-255, 206, 90, "estate_blue"), (-330, 330, 0, "saloon_white"),
                              (-324, 330, 0, "suv_grey"), (-318, 330, 0, "old_beige")]:
        yield f"vehicles/{name}", x, y, ground(x, y), rot, 1.0