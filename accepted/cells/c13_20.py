"""c13_20 - Centre / Vazrazhdane West, Sofia.

Hand-made details for the cell: the open-air stalls of "Pazar Dimitar Petkov"
along the street, the yard of OU "Lyuben Karavelov" (flagpole, flowerbeds),
courtyard clotheslines in the west block and small garden plots by the sheds.
Stall spots were chosen to stay clear of every traffic lane and building.
"""
import math
from ks import ground, rng

# ------------------------------------------------------------------ market stalls
CANOPY = [("#9d4a3f", "#cfc8b4"), ("#7a7d52", "#c9c2a8"), ("#8a5f43", "#cfc8b4"), ("#6b7d8a", "#c9c2a8")]
# (x, y, rotation deg) - each footprint verified free of lanes and buildings
STALLS = [(975, 2512, 0), (970, 2513, 8), (973, 2516, -6), (969, 2517, 4), (972, 2520, -8), (976, 2521, 6),
          (971, 2524, 0), (975, 2525, -5), (985, 2563, 0), (980, 2564, 7), (988, 2572, -4), (981, 2574, 5),
          (990, 2581, 0), (983, 2583, -7)]
PRODUCE = ["#5f7a3d", "#a84a3a", "#c9a227", "#6d8a45"]


def stall(m, x, y, z, rot, ci):
    """One market stall: four posts, a table with crates, striped fabric canopy."""
    r = rng("c13_20", "stall", x, y)
    a, b = CANOPY[ci % len(CANOPY)]
    C, S = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v: (x + u * C - v * S, y + u * S + v * C)
    for u, v in ((-1.05, -0.7), (1.05, -0.7)):
        m.box("wood", (*P(u, v), z + 1.0), (0.06, 0.06, 2.0), rot, "#6e5a44")
    for u, v in ((1.05, 0.7), (-1.05, 0.7)):
        m.box("wood", (*P(u, v), z + 1.21), (0.06, 0.06, 2.42), rot, "#6e5a44")
    m.box("wood", (*P(0, -0.15), z + 0.78), (2.1, 0.8, 0.05), rot, "#8a7355")          # table top
    m.box("wood", (*P(0, -0.53), z + 0.6), (2.1, 0.04, 0.3), rot, "#7d684e")           # skirt board
    for u in (-0.6, 0.1, 0.75):
        m.box("wood", (*P(u, -0.15), z + 0.9), (0.36, 0.3, 0.18), rot, "#9a8465")      # crate
        m.box("grass", (*P(u, -0.15), z + 1.0), (0.3, 0.24, 0.06), rot, r.choice(PRODUCE))
    n = 6
    for i in range(n):                                                                  # sloped striped canopy
        u0, u1 = -1.15 + 2.3 * i / n, -1.15 + 2.3 * (i + 1) / n
        col = a if i % 2 == 0 else b
        m.quad("fabric", (*P(u0, -0.85), z + 1.98), (*P(u1, -0.85), z + 1.98),
               (*P(u1, 0.85), z + 2.42), (*P(u0, 0.85), z + 2.42), col)
        m.quad("fabric", (*P(u0, -0.85), z + 1.98), (*P(u1, -0.85), z + 1.98),
               (*P(u1, -0.85), z + 1.74), (*P(u0, -0.85), z + 1.74), col)              # valance


# ------------------------------------------------------------------ school yard
def flagpole(m, x, y, z):
    m.box("concrete", (x, y, z + 0.08), (0.5, 0.5, 0.16), 0, "#b7b2a4")
    m.tube("metal", [(x, y, z + 0.1), (x, y, z + 9.0)], 0.05, 6, "#b8bcbe")
    for i, col in enumerate(("#e8e6e0", "#2f7a4d", "#b03a30")):                        # tricolour, hanging
        za, zb = z + 8.9 - i * 0.22, z + 8.68 - i * 0.22
        m.quad("fabric", (x + 0.06, y, za), (x + 1.26, y, za - 0.03), (x + 1.26, y, zb - 0.03), (x + 0.06, y, zb), col)


def flowerbed(m, x, y, z, rot, col):
    """Concrete planter with a few shrub clumps and a ring of flowers."""
    r = rng("c13_20", "bed", x, y)
    m.box("concrete", (x, y, z + 0.18), (1.5, 0.7, 0.36), rot, "#b7b2a4")
    m.box("soil", (x, y, z + 0.37), (1.34, 0.54, 0.04), rot, "#5d4a38")
    for i in range(3):                                                                  # shrub clumps
        bx = x - 0.42 + i * 0.42 + r.uniform(-0.05, 0.05)
        h = r.uniform(0.22, 0.34)
        m.box("grass", (bx, y, z + 0.40 + h / 2), (r.uniform(0.3, 0.42), 0.34, h), rot,
              r.choice([col, "#6d8a45", "#556b35"]))
    for i in range(4):                                                                 # flowers along the rim
        fx = x - 0.55 + i * 0.37 + r.uniform(-0.06, 0.06)
        m.box("grass", (fx, y + (0.2 if i % 2 else -0.2), z + 0.44), (0.1, 0.1, 0.1), rot,
              r.choice(["#b0524a", "#c9a227", "#8a6b7d"]))


# ------------------------------------------------------------------ courtyards
def clothesline(m, x0, y0, x1, y1, z, key):
    """Two posts, a wire and a few pieces of laundry - every block has one."""
    r = rng("c13_20", key)
    for px, py in ((x0, y0), (x1, y1)):
        m.box("wood", (px, py, z + 0.65), (0.08, 0.08, 1.3), 0, "#7d684e")
    m.quad("metal_dark", (x0, y0, z + 1.28), (x1, y1, z + 1.28), (x1, y1, z + 1.25), (x0, y0, z + 1.25))
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    cols = ["#b0524a", "#6b7d8a", "#c9c2a8", "#7d8a6b", "#8a6b7d", "#4a5a6b"]
    t = 0.12
    while t < 0.88:
        w = min(r.uniform(0.4, 0.7) / L, 0.88 - t)        # cloth width in m, as a fraction of L
        xa, xb = x0 + ux * L * t, x0 + ux * L * (t + w)
        ya, yb = y0 + uy * L * t, y0 + uy * L * (t + w)
        h = r.uniform(0.55, 0.75)
        m.quad("fabric", (xa, ya, z + 1.24), (xb, yb, z + 1.24), (xb, yb, z + 1.24 - h), (xa, ya, z + 1.24 - h),
               r.choice(cols))
        t += w + r.uniform(0.12, 0.25) / L


def plot(m, x, y, z, w, h, key):
    """A small garden plot: four posts with two wire rails, two rows of planting."""
    r = rng("c13_20", key)
    for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        m.box("wood", (x + u, y + v, z + 0.45), (0.06, 0.06, 0.9), 0, "#7d684e")
    for zz in (0.45, 0.8):
        for a, b in (((x - w / 2, y - h / 2), (x + w / 2, y - h / 2)), ((x + w / 2, y - h / 2), (x + w / 2, y + h / 2)),
                     ((x + w / 2, y + h / 2), (x - w / 2, y + h / 2)), ((x - w / 2, y + h / 2), (x - w / 2, y - h / 2))):
            m.quad("metal_dark", (*a, z + zz + 0.015), (*b, z + zz + 0.015), (*b, z + zz - 0.015), (*a, z + zz - 0.015))
    for v in (-h / 4, h / 4):
        m.box("soil", (x, y + v, z + 0.11), (w - 1.0, 0.4, 0.22), 0, "#5d4a38")
        m.box("grass", (x, y + v, z + 0.25), (w - 1.1, 0.3, 0.08), 0, r.choice(["#5f7a3d", "#6d8a45", "#7a8a3d"]))


# ------------------------------------------------------------------ entry points
def build(cell, m, lod):
    if lod >= 1:
        return                                                                  # too far for stalls
    for i, (x, y, rot) in enumerate(STALLS):
        stall(m, x, y, ground(x, y), rot, i)
    flagpole(m, 912, 2501, ground(912, 2501))
    for x, col in ((905, "#5f7a3d"), (917, "#6d8a45"), (900, "#7a8a3d")):
        flowerbed(m, x, 2496, ground(x, 2496), 0, col)
    clothesline(m, 822, 2478, 834, 2478, ground(828, 2478), "line1")
    clothesline(m, 840, 2488, 850, 2488, ground(845, 2488), "line2")
    plot(m, 830, 2572, ground(830, 2572), 5, 3.4, "plot1")
    plot(m, 840, 2578, ground(840, 2578), 5, 3.4, "plot2")
    plot(m, 833, 2584, ground(833, 2584), 4, 3.0, "plot3")


def place(cell):
    g = lambda x, y, dz: ground(x, y) + dz
    return [
        ("furniture/bench", 912, 2500, g(912, 2500, .13), 90, 1),
        ("furniture/bench", 918, 2497, g(918, 2497, .06), 270, 1),
        ("furniture/bench", 906, 2498, g(906, 2498, .06), 90, 1),
        ("furniture/bike_rack", 895, 2497, g(895, 2497, .06), 0, 1),
        ("furniture/bike_rack", 899, 2497, g(899, 2497, .06), 0, 1),
        ("furniture/slide", 904, 2500, g(904, 2500, .13), 0, 1),
        ("furniture/swing", 908, 2501, g(908, 2501, .13), 90, 1),
        ("furniture/bin_steel", 913, 2497, g(913, 2497, .06), 0, 1),
        ("furniture/bin_steel", 968, 2512, g(968, 2512, .13), 0, 1),
        ("furniture/bin_steel", 983, 2518, g(983, 2518, .13), 0, 1),
        ("furniture/bench", 985, 2517, g(985, 2517, .06), 180, 1),
        ("furniture/bench_iron", 928, 2508, g(928, 2508, .06), 90, 1),
        ("furniture/bench_iron", 944, 2514, g(944, 2514, .06), 90, 1),
    ]