"""c27_18 hand-made details: two rectangular flowerbeds with clipped boxwood edges on the
mapped grass strip north of the cathedral (пл. Св. Александър Невски east half),
plus short trimmed hedge runs framing them towards the path. The mapped areas,
trees, benches, lamps and the Квадрат 500 forecourt lawn come from the shared
ground/props modules; this file only adds what the data does not carry.
Standalone file: no imports from other gen/cells files."""
import math
from ks import ground, rng, kit

# ---- two flowerbeds on the mapped grass strip (3612.8,2098.3)-(3681.3,2133.4)
BEDS = [(3626.0, 2108.0, 3640.0, 2118.0), (3656.0, 2108.0, 3670.0, 2118.0)]
HEDGE_H = .62                          # boxwood edge height, m
SOIL_DZ = .10                          # soil surface above the grass drape
FLOWERS = ["#a8433a", "#c19a3e", "#a85a72", "#cfc9b8", "#7c4f8e"]   # muted geraniums etc.
SOIL = "#7d6a52"


def _blotch(m, cx, cy, rad, z, col, r):
    """One irregular flower blotch: a fan of triangles around the centre."""
    n = 9
    ring = []
    for t in range(n):
        a = t / n * 2 * math.pi
        rr = rad * r.uniform(.75, 1.25)
        ring.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        m.tri("plaster", [(cx, cy, z), (*p, z), (*q, z)], None, col)


def _flowerbed(m, x0, y0, x1, y1, r, lod):
    z0 = ground((x0 + x1) / 2, (y0 + y1) / 2) + SOIL_DZ
    # soil surface
    m.polygon("soil", [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, color=SOIL)
    # clipped boxwood edge: closed ring of the shared kit hedge (rounded body + twigs)
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    kit.hedge(m, ring, [ground(*p) for p in ring], HEDGE_H, lod, r, half=.17)
    # seasonal colour inside
    for _ in range(5):
        cx = r.uniform(x0 + 1.4, x1 - 1.4)
        cy = r.uniform(y0 + 1.4, y1 - 1.4)
        _blotch(m, cx, cy, r.uniform(.8, 1.5), z0 + .03, r.choice(FLOWERS), r)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng("c27_18", "beds")
    for x0, y0, x1, y1 in BEDS:
        _flowerbed(m, x0, y0, x1, y1, r, lod)
        if lod == 0:
            # frame towards the path: two short clipped hedge runs
            for hx0, hx1 in ((x0 - .3, (x0 + x1) / 2 - 1.2), ((x0 + x1) / 2 + 1.2, x1 + .3)):
                run = [(hx0, y0 - 1.7), (hx1, y0 - 1.7)]
                kit.hedge(m, run, [ground(*p) for p in run], .55, lod, r, half=.19)