"""c55_06: the working heart of the street - a big office block, two village houses that
kept their yards, sheds for the workshops. Details: gravel aprons on the walls that face
the service roads, a worn path from the office parking to the road, a low wire fence and
a clothes line in the first house's yard, bins and bags where the sheds stand."""
import math
from ks import D, ground, surfaces
from ks import roads as R

PATH_DZ = 0.10                      # worn paths sit above every ground sheet (grass .06, apron .08)
SOIL_COL = "#b3aca0"
GRAVEL_COL = "#d9d5cd"

OFF = "w1038078003"                 # the office at Nedelcho Bonchev 33
H1 = "m2925419700"
H2 = "m2931219729"


def _ribbon(m, pts, w, mat, col):
    """Worn strip following the terrain."""
    m.ribbon(mat, pts, w, lambda xs, ys: ground(xs, ys) + PATH_DZ, col)


def _wall_strip(m, bid, p_i, q_i, depth=1.3, width=3.0):
    """Gravel strip hugging one wall of a building, on the side away from the centre."""
    ring = D.by_id[bid]["ring"]
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)
    p, q = ring[p_i], ring[q_i]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    nx, ny = dy / L, -dx / L
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    if (mx + nx - cx) ** 2 + (my + ny - cy) ** 2 < (mx - nx - cx) ** 2 + (my - ny - cy) ** 2:
        nx, ny = -nx, -ny
    _ribbon(m, [(p[0] + nx * depth, p[1] + ny * depth), (q[0] + nx * depth, q[1] + ny * depth)], width, "gravel", GRAVEL_COL)


def _fence(m, pts, h=1.15):
    """Low wire fence: thin steel posts and two rails, follows the terrain."""
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        if L < 0.3:
            continue
        a = math.degrees(math.atan2(dy, dx))
        z0 = ground(x0, y0)
        z1 = ground(x1, y1)
        n = max(1, int(L / 2.6))
        for k in range(n + 1):
            t = k / n
            px, py = x0 + dx * t, y0 + dy * t
            m.box("metal_dark", (px, py, ground(px, py) + h / 2), (.06, .06, h), a)
        for zz in (.55, 1.02):
            m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 + zz), (L, .035, .045), a)


def build(cell, m, lod):
    if lod != 0:
        return
    # office: apron on the west wall + worn path from the parking to the road
    _wall_strip(m, OFF, 7, 0)
    _ribbon(m, [(9209.5, -270.0), (9205.5, -272.5)], 1.2, "soil", SOIL_COL)
    # house 1: apron on the south wall, wire fence around the yard with a gate gap,
    # clothes line in the yard corner
    _wall_strip(m, H1, 3, 0, width=2.4)
    _fence(m, [(9245.0, -309.5), (9251.0, -311.2)])
    _fence(m, [(9253.0, -311.6), (9260.0, -310.2)])
    _fence(m, [(9260.0, -310.2), (9261.5, -302.0)])
    for (px, py) in [(9262.5, -298.5), (9265.0, -296.5)]:
        z = ground(px, py)
        m.box("metal_dark", (px, py, z + 1.1), (.07, .07, 2.2), 0)
    m.tube("metal_dark", [(9262.5, -298.5, ground(9262.5, -298.5) + 2.1), (9265.0, -296.5, ground(9265.0, -296.5) + 2.1)], .012, 4)
    for i, col in enumerate(("#b9b5ac", "#8f9aa2", "#c4b8a8")):
        u = .25 + i * .3
        px, py = 9262.5 + (9265.0 - 9262.5) * u, -298.5 + (-296.5 + 298.5) * u
        z = ground(px, py)
        m.quad("fabric", (px, py, z + 2.05), (px + .5, py + .28, z + 2.05), (px + .46, py + .1, z + 1.35), (px - .04, py - .18, z + 1.35), color=col)
    # house 2: apron on the west wall
    _wall_strip(m, H2, 3, 0, width=2.2)
    # the two sheds on the east side: apron on the road-facing wall
    _wall_strip(m, "m2937419714", 3, 0, width=2.4)
    _wall_strip(m, "m2924919795", 3, 0, width=2.4)


def place(cell):
    # office parking between the road and the west wall
    yield "vehicles/logan", 9208.5, -270.0, ground(9208.5, -270.0), 70, 1.0
    yield "vehicles/punto", 9210.0, -262.0, ground(9210.0, -262.0), 70, 1.0
    # house yard
    yield "furniture/trashbag", 9259.5, -309.0, ground(9259.5, -309.0), 30, 1.0
    yield "furniture/bin_steel", 9256.5, -309.8, ground(9256.5, -309.8), 0, 1.0
    # house 2 and sheds
    yield "furniture/trashbag", 9306.5, -259.5, ground(9306.5, -259.5), 70, 1.0
    yield "furniture/bin_steel", 9369.0, -284.0, ground(9369.0, -284.0), 20, 1.0
    yield "furniture/trashbag", 9368.0, -286.5, ground(9368.0, -286.5), 110, 1.0