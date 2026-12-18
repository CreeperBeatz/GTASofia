"""c53_-22 (Gorublyane east, railway side): the little hut by the track gets a gravel working pad
and a worn dirt path along the north side of the track; the lattice pylon stands in the wood
clearing at the south. No cables - no power line is mapped through this tower."""
import math
import shapely
from shapely.geometry import LineString, Polygon, box as SBox
from ks import D, ground, rng

HUT = [(8952.1, -5860.0), (8946.2, -5860.7), (8946.7, -5864.9), (8952.6, -5864.2)]
GRAVEL = "#a49e93"          # crushed gravel working pad
DIRT = "#948a74"            # worn dirt along the track
PYL = (8910.0, -5957.0)
STEEL = "#8e9498"


def _drape(m, g, dz, mat, color, step=2):
    if g.is_empty or g.area < .02: return
    m.drape(mat, g, dz, step, color)


def pylon(m, x, y, lod):
    """Hand-built lattice pylon: four tapered legs, rings and X bracing, two arm levels."""
    z0 = ground(x, y)
    zs = [0.0, 9.0, 16.0, 22.0, 28.0]
    hw = [2.3, 1.75, 1.15, 0.8, 0.5]
    co = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    sid = 4 if lod == 0 else 3
    for cx, cy in co:
        m.tube("metal_dark", [[x + cx * hw[i], y + cy * hw[i], z0 + zs[i]] for i in range(5)],
               .12 if lod == 0 else .15, sides=sid, color=STEEL, caps=False)
    if lod == 0:
        for i in range(4):
            for f in range(4):
                a, b = co[f], co[(f + 1) % 4]
                m.tube("metal_dark", [[x + a[0] * hw[i], y + a[1] * hw[i], z0 + zs[i]],
                                      [x + b[0] * hw[i], y + b[1] * hw[i], z0 + zs[i]]], .06, sides=3, color=STEEL, caps=False)
                m.tube("metal_dark", [[x + a[0] * hw[i], y + a[1] * hw[i], z0 + zs[i]],
                                      [x + b[0] * hw[i + 1], y + b[1] * hw[i + 1], z0 + zs[i + 1]]], .05, sides=3, color=STEEL, caps=False)
                m.tube("metal_dark", [[x + b[0] * hw[i], y + b[1] * hw[i], z0 + zs[i]],
                                      [x + a[0] * hw[i + 1], y + a[1] * hw[i + 1], z0 + zs[i + 1]]], .05, sides=3, color=STEEL, caps=False)
    for az, aw in ((20.5, 2.9), (24.5, 2.4)):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            tip = [x + dx * aw, y + dy * aw, z0 + az]
            m.tube("metal_dark", [[x + dx * .9, y + dy * .9, z0 + az], tip], .07, sides=3, color=STEEL, caps=False)
            m.tube("metal_dark", [[x + dx * 1.5, y + dy * 1.5, z0 + az - 2.2], tip], .05, sides=3, color=STEEL, caps=False)
    m.tube("metal_dark", [[x, y, z0 + 22.0], [x, y, z0 + 29.2]], .08, sides=4, color=STEEL, caps=False)


def build(cell, m, lod):
    cb = SBox(*D.cells[cell]["bounds"])
    g = Polygon(HUT)
    # gravel working pad around the hut, worn dirt at its door side
    _drape(m, g.buffer(4.5).intersection(cb), .05, "gravel", GRAVEL, 2 if lod == 0 else 4)
    _drape(m, g.buffer(1.5).intersection(cb), .07, "soil", DIRT, 2)
    # worn path from the hut along the north side of the track, west into the wood
    for pts, w in (([(8946.0, -5861.5), (8936.0, -5862.5), (8924.0, -5865.0)], 2.2),
                   ([(8952.8, -5862.0), (8958.0, -5861.0), (8966.0, -5862.0)], 1.8)):
        gg = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(cb)
        _drape(m, gg, .07, "soil", DIRT, 2)
    pylon(m, PYL[0], PYL[1], lod)


def place(cell):
    r = rng(cell, "track")
    out = []
    x, y = 8943.2, -5862.4                      # an old car left by the hut, off the track
    out.append(("vehicles/vaz", x, y, round(ground(x, y) + .05, 2), 105.0, 1.0))
    out.append(("furniture/bin_steel", 8954.2, -5862.6, round(ground(8954.2, -5862.6) + .05, 2), 200.0, 1.0))  # at the east end, not in front of the door
    out.append(("furniture/trashbag", 8944.5, -5864.9, round(ground(8944.5, -5864.9) + .05, 2), r.uniform(0, 360), 1.0))
    out.append(("furniture/trashbag", 8953.6, -5861.2, round(ground(8953.6, -5861.2) + .05, 2), r.uniform(0, 360), 1.0))
    return out