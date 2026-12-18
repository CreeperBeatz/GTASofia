"""c27_08: Lozenets NE, around bul. Христо Смирненски / ул. Вишнева / бул. Арх. Йордан Миланов.

Cell detail: worn paths and yard life between the 1960s blocks, the interwar houses
along Vishneva, a fenced playground in the courtyard by the kindergarten "Детска къща",
the garage co-op apron, and benches at the park edge where Vishneva meets Борова гора.
Standalone: no imports from other gen/cells files.
"""
import math
import shapely
from shapely.geometry import LineString, box
from ks import Mesh, ground, rng, surfaces


# ---- helpers (copied into every cell file that needs them) ----------------------
def _yard_paths(m, sur, routes, width=2.2, mat="paving", dz=0.10, step=2):
    """worn paved routes across the mapped yard areas"""
    for a, b in routes:
        g = sur.intersection(LineString([a, b]).buffer(width / 2, cap_style=2))
        if not g.is_empty:
            m.drape(mat, g, dz=dz, step=step)


def _fence(m, a, b, h=1.5, color="#6f7a70", post=2.5):
    """rail fence following the terrain: steel posts + two sloped rails (quads)"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    if L < 0.3:
        return
    ang = math.degrees(math.atan2(dy, dx))
    n = max(1, int(round(L / post)))
    pts = [(a[0] + dx * i / n, a[1] + dy * i / n) for i in range(n + 1)]
    zs = [ground(x, y) for x, y in pts]
    zt = max(zs) + h                                # top rail over the highest ground
    for (x, y), zg in zip(pts, zs):
        m.box("metal", (x, y, zg + (zt - zg) / 2), (0.05, 0.05, zt - zg), rot=ang, color=color)
    for (x1, y1), (x2, y2), z1, z2 in zip(pts, pts[1:], zs, zs[1:]):
        for fz in (0.55, 0.97):                     # mid and top rail, 6 cm bands
            za, zb = z1 + h * fz, z2 + h * fz
            for flip in (False, True):              # both faces
                q = [(x1, y1, za), (x2, y2, zb), (x2, y2, zb - 0.06), (x1, y1, za - 0.06)]
                if flip:
                    q = q[::-1]
                m.quad("metal", *q, color=color)


def _clothesline(m, a, b, h=2.3):
    """two wooden posts with one wire between them, in a courtyard"""
    for p in (a, b):
        zg = ground(*p)
        m.box("wood", (p[0], p[1], zg + h / 2), (0.08, 0.08, h), color="#7a6547")
    za, zb = ground(*a) + h, ground(*b) + h
    for flip in (False, True):
        q = [(a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], zb - 0.02), (a[0], a[1], za - 0.02)]
        if flip:
            q = q[::-1]
        m.quad("metal_dark", *q, color="#4a4f52")


def build(cell, m, lod):
    if lod > 0:
        return
    sur = surfaces(cell)
    yard = sur.get("yard")
    grass = sur.get("grass")

    # ---- worn paths through the two big courtyards -------------------------------
    _yard_paths(m, yard, [
        ((3620, 45), (3688, 55)),          # between the 1960s blocks, Smirnenski side
        ((3650, 10), (3658, 62)),          # north from the boulevard doors
        ((3612, 96), (3662, 101)),         # along the Vishneva houses
        ((3628, 118), (3646, 146)),        # down towards the garage co-op
        ((3636, 158), (3641, 186)),        # towards the panel block at Milinov 26
    ])
    _yard_paths(m, grass, [
        ((3620, 112), (3630, 122)),        # spur to the courtyard playground
    ], width=1.6, dz=0.09)

    # ---- garage co-op: gravel apron in front of m2362520135 ----------------------
    m.drape("gravel", box(3617.5, 128.5, 3633.5, 141.5), dz=0.09, step=2)

    # ---- fenced playground in the courtyard west of the kindergarten -------------
    fx0, fx1, fy0, fy1 = 3616.5, 3632.5, 114.0, 124.0
    gate = (3622.0, 3626.0)                # gap in the south fence
    _fence(m, (fx0, fy0), (gate[0], fy0))
    _fence(m, (gate[1], fy0), (fx1, fy0))
    _fence(m, (fx1, fy0), (fx1, fy1))
    _fence(m, (fx1, fy1), (fx0, fy1))
    _fence(m, (fx0, fy1), (fx0, fy0))

    # ---- a few clotheslines in the courtyards (Sofia staple) ---------------------
    _clothesline(m, (3642, 38), (3650, 40))
    _clothesline(m, (3668, 30), (3676, 33))
    _clothesline(m, (3646, 52), (3654, 54))


def place(cell):
    """yard life; every spot checked against lanes and building footprints"""
    # courtyard playground (west of the kindergarten)
    yield "furniture/slide", 3626.0, 118.0, ground(3626.0, 118.0) + 0.06, 200, 1.0
    yield "furniture/swing", 3620.0, 116.0, ground(3620.0, 116.0) + 0.06, 20, 1.0
    yield "furniture/climbing_frame", 3632.0, 116.0, ground(3632.0, 116.0) + 0.06, 90, 1.0
    yield "furniture/bench_iron", 3620.0, 122.0, ground(3620.0, 122.0) + 0.06, 0, 1.0

    # waste bins by the block entrances
    for x, y in ((3660, 50), (3630, 100), (3660, 120), (3628, 60), (3656, 44)):
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.05, rng(x, y, "bin").uniform(0, 360), 1.0

    # one container group in the courtyard by the 1960s blocks
    yield "furniture/container", 3626.0, 64.0, ground(3626.0, 64.0) + 0.05, 96, 1.0

    # benches at the park edge next to the tram corner
    for x, y, rot in ((3704, 90, 180), (3712, 88, 200), (3708, 92, 150)):
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.05, rot, 1.0

    # bollards at the garage apron
    for y in (131.0, 134.5, 138.0):
        yield "furniture/bollard_stone", 3619.0, y, ground(3619.0, y) + 0.05, 0, 1.0

    # shrubs softening the courtyard corners
    for x, y in ((3612, 90), (3672, 88), (3617, 186), (3620, 110), (3644, 120)):
        yield "trees/shrub", x, y, ground(x, y) + 0.04, rng(x, y, "shrub").uniform(0, 360), \
            0.9 + 0.4 * rng(x, y, "shrks").random()