"""c33_06 - the Iztok plateau: the 1965 ribbon office, blk. 58 and a mapped playground
point in the wood edge. The office and the block come from gen/arch; this file adds the
playground itself (sand bed under the mapped point) and, through place(), the equipment
the point promises: a swing, a slide and a spring rider."""
import math
from ks import ground, rng


def _blob(cx, cy, rad, r, sq=.85, ang=0.0, n=14, wob=.18):
    """an irregular sandy patch, like the ones the ground module paints"""
    from shapely.geometry import Polygon
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = rad * (1 + r.uniform(-wob, wob))
        x, y = math.cos(a) * rr, math.sin(a) * rr * sq
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return Polygon(pts)


def build(cell, m, lod):
    r = rng(cell, "play")
    step = 2.0 if lod == 0 else 6.0
    # sand bed under the mapped leisure point, pale and cool like the other beds here
    bed = _blob(4812.0, -209.3, 6.0, r, sq=.9, ang=.4)
    m.drape("sand", bed, .08, step, r.choice(["#dfe1da", "#d7dad3", "#e2e3dc"]))
    if not lod:                                    # low kerb ring, like the mapped beds
        m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, .16), (-.05, .16)],
                list(bed.exterior.coords), closed=True, z=lambda xs, ys: ground(xs, ys))
    if lod == 0:                                   # the walked-on patches, a shade cooler
        for k in range(3):
            p = _blob(4812.0 + r.uniform(-2.5, 2.5), -209.3 + r.uniform(-2.5, 2.5),
                      r.uniform(2.2, 3.6), r, sq=r.uniform(.6, .9), ang=r.uniform(0, 3.14))
            p = p.intersection(bed)
            if p.area > 6:
                m.drape("sand", p, .105, 4.0, r.choice(["#cfd2cb", "#c8ccc6"]))


def place(cell):
    r = rng("4812,-209", "play")
    z = ground(4812.0, -209.3) + .08
    yield "furniture/swing", 4809.6, -208.4, z, r.uniform(160, 220), .92
    yield "furniture/slide", 4814.3, -210.2, z, r.uniform(20, 80), .92
    yield "furniture/spring_rider", 4811.6, -211.9, z, r.uniform(0, 360), .92