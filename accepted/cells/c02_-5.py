"""c02_-5: park slope between the museum and the service road - a house with its
garden and a shed with a gravel apron, both on the north edge near the lane.

Photo context (Sofia villa quarters): single-storey house, dark gable roof, low
garden fence, dirt shortcut from the lane to the door; the shed has a worked
gravel yard in front.

build(): dirt path from the service road to house and shed, garden fence with
hedge cards, gravel aprons.
place(): a bench and a picnic corner in the house garden.
"""
import math

from shapely.geometry import Point

from ks import ground, rng, surfaces
from ks import roads as R

PATH_W = 1.5
PATH_DZ = 0.10               # 2 cm above the gravel aprons, 4 cm above the grass
GRAVEL_DZ = 0.08
FENCE_H = 1.1


def _z(x, y, dz):
    return ground(x, y) + dz


def build(cell, m, lod):
    r = rng(cell, "garden")
    sf = surfaces(cell)

    # ---- dirt shortcut: from the service lane (y ~ -2481) north to shed and house,
    # ending at the garden gates
    paths = [
        [(-1231.0, -2479.0), (-1238.0, -2465.0), (-1246.0, -2450.0), (-1250.5, -2434.0), (-1250.5, -2431.0)],
        [(-1238.0, -2465.0), (-1226.0, -2452.0), (-1214.0, -2440.0), (-1208.5, -2434.0), (-1208.5, -2431.0)],
    ]
    for pts in paths:
        m.ribbon("gravel", pts, PATH_W, lambda x, y: _z(x, y, PATH_DZ), color="#b3a68e")

    # ---- gravel aprons in front of the shed and the house door
    for ring in ([(-1259.0, -2430.0), (-1243.0, -2430.0), (-1243.0, -2414.0), (-1259.0, -2414.0)],
                 [(-1215.0, -2430.5), (-1201.0, -2430.5), (-1201.0, -2412.0), (-1215.0, -2412.0)]):
        m.drape("gravel", _poly(ring), dz=GRAVEL_DZ, step=4.0, color="#b0a894")

    # ---- garden fence around the house + shed strip.
    # The house touches the cell edge on the east, so its wall is the east side:
    # the fence runs north, west and south, with a gate where each path arrives.
    fx0, fx1 = -1257.5, -1200.5        # along the cell edge on the east
    fy0, fy1 = -2431.5, -2410.5
    GATES = {0: [-1250.5], 2: [-1208.5]}          # side index -> gate positions (metres along side)
    bld = sf.get("building")
    inside = (lambda x, y: (bld is not None and bld.contains(Point(x, y)))) if bld is not None else (lambda x, y: False)
    sides = [[(fx0, fy1), (fx1, fy1)], [(fx0, fy1), (fx0, fy0)], [(fx0, fy0), (fx1, fy0)]]
    GAP = 1.4

    def segments(a, b, gates):
        """Side split into fenced pieces, gates left open."""
        L = math.dist(a, b); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        ts = []
        for g in gates:
            t = g - a[0]
            ts += [(max(0.0, t - GAP / 2), min(L, t + GAP / 2))]
        out, s = [], 0.0
        for t0, t1 in sorted(ts):
            if t0 > s + 0.05:
                out.append((s, t0))
            s = max(s, t1)
        if s < L - 0.05:
            out.append((s, L))
        return [(a[0] + ux * t0, a[1] + uy * t0, a[0] + ux * t1, a[1] + uy * t1) for t0, t1 in out]

    if lod == 0:
        for k, (a, b) in enumerate(sides):
            for x0, y0, x1, y1 in segments(a, b, GATES.get(k, [])):
                n = max(1, round(math.dist((x0, y0), (x1, y1)) / 2.2))
                for i in range(n + 1):
                    t = i / n
                    x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                    if inside(x, y):
                        continue
                    m.box("metal", (x, y, ground(x, y) + FENCE_H / 2), (0.08, 0.08, FENCE_H), 0, "#6d7073")
                for h in (0.48, 0.92):              # two board rails
                    m.sweep("metal", [(-0.02, h - 0.05), (0.02, h - 0.05), (0.02, h + 0.05), (-0.02, h + 0.05)],
                            [(x0, y0), (x1, y1)], z=lambda x, y: ground(x, y), color="#7a7d80", caps=False)
        # hedge cards along the north fence line, gap at the shed gate
        x = fx0 + 0.8
        while x < fx1 - 0.8:
            if abs(x - (-1250.5)) > 1.8:
                h = r.uniform(0.9, 1.3); w = 1.15
                zt = ground(x, fy1) + 0.06
                m.quad("hedge", (x - w / 2, fy1, zt), (x + w / 2, fy1, zt), (x + w / 2, fy1, zt + h), (x - w / 2, fy1, zt + h),
                       uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
            x += 1.3
    else:
        for a, b in sides:
            m.tube("metal", [(a[0], a[1], ground(*a) + 0.92), (b[0], b[1], ground(*b) + 0.92)], 0.04, sides=4, color="#7a7d80")


def _poly(ring):
    from shapely.geometry import Polygon
    return Polygon(ring)


def place(cell):
    r = rng(cell, "garden-props")
    # one bench under the house window, facing the garden gate
    x, y = -1206.0, -2411.0
    yield "furniture/bench", x, y, ground(x, y) + 0.13, 180.0, 1.0
    # a bin at the shed gate
    x, y = -1248.0, -2430.0
    yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, r.uniform(0, 360), 1.0