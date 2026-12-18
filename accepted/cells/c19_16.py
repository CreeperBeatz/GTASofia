"""Cell details for c19_16 (Centre / Krasno Selo North): Дебърска градина park.

The park has a playground POI at (2069, 1711) but no leisure=playground surface, so
neither ground/areas nor props/furniture places anything there. This module lays the
sand play surface with its low kerb, one flowerbed along the Greek church's west wall,
and places the playground equipment plus a litter bin. (Worn dirt paths were tried and
dropped: two real barrier=wall lines cut across the lawn and a worn path ending at a
2 m wall reads as a bug, not as history.)

build: drape at every lod; kerbs and flower clumps only at lod 0.
place: slide, swing, climbing frame, spring rider, bin on the sand.
"""
import math
import shapely
from shapely.geometry import Point, Polygon

from ks import D, ground, rng, surfaces, cell_box

CELL = "c19_16"

PX, PY = 2069.0, 1711.0          # the playground POI
R_PLAY = 5.5                     # sand surface radius, m
SOIL_DZ = .08                    # sand / dirt above the grass drape (.06): 2 cm clear
KERB_H = .18                     # same kerb as ground/areas flowerbeds
BED = (2055.0, 1757.8, 4.6, 1.4, 10.0)    # cx, cy, length, width, angle: by the Greek church
SAND = "#b9905e"                 # woodchips/sand tint, as ground/areas playgrounds
FLOWERS = ["#a8524a", "#b8923f", "#cfc4b0", "#6f5488", "#b06a44", "#96465e", "#a89648"]   # muted, not poster paint


def _rect(cx, cy, L, W, ang):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return Polygon([(cx + u * ca - v * sa, cy + u * sa + v * ca)
                    for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))])


def _clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: a flower clump (same look as ground/areas)."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        a, b = (x - dx, y - dy, z), (x + dx, y + dy, z)
        c, d = (x + dx, y + dy, z + h), (x - dx, y - dy, z + h)
        m.quad("plastic", a, b, c, d, color)
        m.quad("plastic", d, c, b, a, color)


def _kerb(m, g):
    for p in shapely.get_parts(g) if g.geom_type != "Polygon" else [g]:
        if p.is_empty or p.length < 1: continue
        m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, KERB_H), (-.05, KERB_H)],
                list(p.exterior.coords), closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)


def build(cell, m, lod):
    if cell != CELL: return
    S = surfaces(cell)
    grass = S.get("grass") or Polygon()
    box = cell_box(cell)

    # ---- playground sand (the POI, no surface in the data)
    play = Point(PX, PY).buffer(R_PLAY, quad_segs=12).intersection(grass).intersection(box)
    if not play.is_empty:
        m.drape("sand", play, SOIL_DZ, 4, SAND)
        if lod == 0: _kerb(m, play)

    # ---- flowerbed along the Greek church's west wall
    bed = _rect(*BED).intersection(grass).intersection(box)
    if not bed.is_empty:
        m.drape("soil", bed, SOIL_DZ, 4)
        if lod == 0:
            _kerb(m, bed)
            r = rng(PX, PY, "bed")
            inner = bed.buffer(-.25)
            for _ in range(24):
                x0, y0, x1, y1 = inner.bounds
                for _ in range(6):
                    cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
                    if inner.contains(Point(cx, cy)): break
                else: continue
                _clump(m, cx, cy, ground(cx, cy) + SOIL_DZ,
                       r.uniform(.3, .55), r.uniform(.15, .28), r.choice(FLOWERS))


def place(cell):
    if cell != CELL: return
    S = surfaces(cell)
    grass = S.get("grass") or Polygon()
    paths = shapely.union_all([S.get(k) for k in ("path_paved", "path_unpaved", "pavement", "steps")
                               if k in S])
    bld = shapely.union_all([b.poly() for b in D.buildings if b.get("cell") == cell]) or Polygon()
    r = rng(PX, PY, "kit")
    z = ground(PX, PY) + SOIL_DZ

    def ok(x, y):
        p = Point(x, y)
        return (not paths.contains(p) and not bld.contains(p)
                and grass.contains(p.buffer(.4)))

    kit = [("furniture/slide", PX - 2.2, PY + .8, 250),
           ("furniture/swing", PX + 2.4, PY - 1.4, -40),
           ("furniture/climbing_frame", PX + 2.6, PY + 2.2, 140),
           ("furniture/spring_rider", PX + .2, PY + 3.9, 30),
           ("furniture/bin_steel", PX - 3.4, PY + 2.6, 180)]
    for name, x, y, rot in kit:
        if not ok(x, y): continue
        yield name, x, y, z, rot + r.uniform(-6, 6), 1.0