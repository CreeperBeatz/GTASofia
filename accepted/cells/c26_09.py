"""c26_09: Lozenets NE, the big 1950s-60s quarter between bul. Христо Смирненски,
Кръстьо Сарафов, Миджур and Янко Софийски войвода, up to пл. Журналист.

Cell detail: worn paths and yard life in the large courtyards, clotheslines,
a small playground on the grass by the Миджур rows, and benches on the paved
strip north of the tram at the journalist square memorials.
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

    # ---- worn paths through the courtyards ---------------------------------------
    _yard_paths(m, yard, [
        ((3462, 240), (3545, 256)),        # middle yard, Sarafinov -> Smirnenski
        ((3500, 222), (3506, 310)),        # middle yard, north-south
        ((3410, 232), (3456, 252)),        # south-west yard
        ((3410, 312), (3520, 330)),        # west yard along the Midzhur rows
        ((3460, 300), (3466, 366)),        # west yard, north
        ((3556, 252), (3590, 264)),        # east yard between the two boulevards
        ((3560, 300), (3576, 342)),        # east yard, north
        ((3415, 362), (3500, 368)),        # north yard under the Krivolak blocks
    ])
    _yard_paths(m, grass, [
        ((3478, 332), (3496, 340)),        # playground spur
    ], width=1.6, dz=0.09)

    # ---- clotheslines in the courtyards ------------------------------------------
    _clothesline(m, (3500, 264), (3509, 267))
    _clothesline(m, (3568, 296), (3577, 299))
    _clothesline(m, (3450, 336), (3459, 339))
    _clothesline(m, (3428, 366), (3439, 368))


def place(cell):
    """yard life; every spot checked against lanes and building footprints"""
    # small playground on the grass between the Midzhur rows
    yield "furniture/swing", 3480.0, 336.0, ground(3480.0, 336.0) + 0.06, 160, 1.0
    yield "furniture/slide", 3491.0, 338.5, ground(3491.0, 338.5) + 0.06, 250, 1.0
    yield "furniture/bench_iron", 3485.0, 341.0, ground(3485.0, 341.0) + 0.06, 70, 1.0

    # waste bins by the block entrances
    for x, y in ((3508, 240), (3448, 325), (3560, 310), (3590, 300),
                 (3425, 250), (3470, 372), (3554, 262), (3584, 330)):
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.05, rng(x, y, "bin").uniform(0, 360), 1.0

    # container groups at two entrances
    yield "furniture/container", 3494.0, 300.0, ground(3494.0, 300.0) + 0.05, 8, 1.0
    yield "furniture/container", 3430.0, 240.0, ground(3430.0, 240.0) + 0.05, 100, 1.0
    yield "furniture/container_green", 3556.0, 246.0, ground(3556.0, 246.0) + 0.05, 12, 1.0

    # пл. Журналист: benches on the paved strip north of the tram, by the memorials
    for x, y, rot in ((3550, 395, 270), (3564, 396, 270)):
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.05, rot, 1.0

    # courtyard benches
    for x, y, rot in ((3504, 262, 300), (3466, 318, 120), (3583, 288, 180)):
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.05, rot, 1.0

    # shrubs softening the courtyard corners
    for x, y in ((3520, 300), (3556, 352), (3498, 222), (3585, 360), (3440, 300)):
        yield "trees/shrub", x, y, ground(x, y) + 0.04, rng(x, y, "shrub").uniform(0, 360), \
            0.9 + 0.4 * rng(x, y, "shrks").random()