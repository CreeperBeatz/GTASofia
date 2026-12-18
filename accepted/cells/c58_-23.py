"""c58_-23 - the ring-road valley cell: school, sheds and the old cemetery, plus three
things the map has but no module draws.

The cemetery (w436635110) is a bare lawn: it gets its metal railing fence on the part
of the ring that lies in this cell (posts every 2.6 m, two rails, bars every metre) and
a sparse field of weathered headstones on a jittered 3.1 x 4.6 m grid, rows turned 68
degrees with the long axis of the plot, clear of the pylon footing.

The 110 kV line w363030056 stands on one tower inside the cell at (9841.58,-6078.31):
a 28 m lattice pylon, four legs converging from a 3 m base, two crossarm levels,
porcelain insulators and eight conductor stubs clipped at the cell edge, hanging on
the catenary of the 223 m and 393 m spans to the towers outside.

The brook (w436635112 into w1067244715) runs down to the ring road and is piped under
the dual carriageway: water and dry bank are drawn on the open stretch south of the
roads, ending at a small concrete culvert headwall; where the bed climbs back out of
the terrain north of the road the water reappears as a short sliver.

The five mapped street lamps of the ring road (category street_lamp, which the lights
module ignores) stand here, pushed 6.4 m off the carriageway centreline, plus two bins
by the school yard and the track.
"""
import math
import numpy as np
import shapely
from shapely.geometry import box as shbox
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box

# --- the 110 kV pylon and its line -------------------------------------------------
TWR = (9841.58, -6078.31)
UE = (0.99987, 0.01579)          # along the line, east
PERP = (-UE[1], UE[0])
UW = (-0.99991, -0.01436)        # along the line, west
SPANS = ((UE, 393.21, 4.2, 157.94), (UW, 223.52, 3.2, 41.08))   # dir, span, sag, drawn length
LEVELS = ((0.0, 3.0), (16.0, 1.15), (21.5, 0.95), (25.5, 0.90))
PEAK = 28.0
ARMS = ((21.5, 0.95, 3.5, 22.0), (25.5, 0.90, 3.0, 26.0))       # z, root half-width, tip, tip z
INS = 0.75
CORNERS = ((1, 1), (1, -1), (-1, -1), (-1, 1))

# --- the cemetery ------------------------------------------------------------------
RING = [(9757.37, -6082.64), (9827.96, -6107.02), (9844.76, -6106.59), (9862.01, -6045.44),
        (9860.33, -6042.82), (9786.56, -6011.06), (9784.13, -6017.97), (9778.45, -6021.02),
        (9768.21, -6048.61), (9761.39, -6050.12), (9760.35, -6073.88), (9757.76, -6073.77)]
RUNS = [[(9800.0, -6097.35), (9824.5, -6105.85)],        # ring inside this cell; three streets
        [(9857.5, -6060.0), (9860.9, -6049.0)],          # ring the plot (w857671618 south,
        [(9836.0, -6034.3), (9802.2, -6018.0)]]          # w36357751 east, w36357749 north-east)
# so the railing covers only the edges with open ground outside
FH = 1.05                                                                 # railing height
STONES = ((3.1, 4.6), (9836.4, -6106.8), 68.0)                           # spacing, origin, row angle
STONE_COL = ("#b6b1a5", "#a5a196", "#c2bdb0", "#948f85", "#aca79b")

# --- the brook under the dual carriageway -----------------------------------------
STREAM_S = [(9899.39, -6200.00, -6.66), (9902.06, -6196.19, -6.62), (9924.25, -6161.21, -5.26),
            (9927.13, -6152.70, -5.75), (9927.35, -6150.60, -5.82)]
STREAM_N = [(9929.15, -6111.50, -7.06), (9929.37, -6107.16, -7.22)]
PORTAL = (9927.35, -6150.70)

LAMPS = ((9801.15, -6124.78), (9842.30, -6127.31), (9881.62, -6130.29),
         (9920.42, -6133.22), (9959.72, -6135.70))


def _dense(pts, step=7.0):
    """Polyline (x, y, z) resampled every step metres, z interpolated."""
    P = np.asarray(pts, float)
    d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]
    s = np.r_[0.0, np.arange(step, d[-1] - 1e-6, step), d[-1]]
    return np.column_stack([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])]), np.interp(s, d, P[:, 2])


def _wx(tw, a, b):
    """Local (along line, across line) metres -> world x, y."""
    return TWR[0] + a * tw[0] + b * PERP[0], TWR[1] + a * tw[1] + b * PERP[1]


def _pylon(m, lod):
    g = ground(*TWR)
    steel, dark = "#90969c", "#7a8086"      # galvanized: light enough to silhouette at distance
    if lod:
        for sa, sb in CORNERS:                                   # legs only, one tube each
            x0, y0 = _wx(UE, sa * LEVELS[0][1], sb * LEVELS[0][1])
            x1, y1 = _wx(UE, sa * LEVELS[2][1], sb * LEVELS[2][1])
            m.tube("metal_dark", [(x0, y0, g), (x1, y1, g + LEVELS[2][0])], .12, 4, steel)
        for z, root, tip, tz in ARMS:
            for s in (1, -1):
                x0, y0 = _wx(UE, 0, s * root); x1, y1 = _wx(UE, 0, s * tip)
                m.tube("metal_dark", [(x0, y0, g + z), (x1, y1, g + tz)], .08, 4, dark)
    else:
        rings = [[_wx(UE, sa * w, sb * w) for sa, sb in CORNERS] for z, w in LEVELS]
        for ci in range(4):                                       # four legs, corner to peak level
            pts = [(*rings[k][ci], g + LEVELS[k][0]) for k in range(4)]
            m.tube("metal_dark", pts, .12, 4, steel)
        for k in range(1, 4):                                     # horizontals at each level
            for ci in range(4):
                a, b = rings[k][ci], rings[k][(ci + 1) % 4]
                m.tube("metal_dark", [(*a, g + LEVELS[k][0]), (*b, g + LEVELS[k][0])], .065, 4, dark)
        for k in range(3):                                        # one diagonal per face per panel
            for ci in range(4):
                a, b = rings[k][ci], rings[k][(ci + 1) % 4]
                c, d = rings[k + 1][(ci + 1) % 4], rings[k + 1][ci]
                m.tube("metal_dark", [(*a, g + LEVELS[k][0]), (*c, g + LEVELS[k + 1][0])], .055, 4, dark)
                m.tube("metal_dark", [(*b, g + LEVELS[k][0]), (*d, g + LEVELS[k + 1][0])], .055, 4, dark)
        for sa, sb in CORNERS:                                    # peak pyramid
            x, y = _wx(UE, sa * LEVELS[3][1], sb * LEVELS[3][1])
            m.tube("metal_dark", [(x, y, g + LEVELS[3][0]), (*TWR, g + PEAK)], .07, 4, dark)
        for z, root, tip, tz in ARMS:                             # crossarms + insulators
            for s in (1, -1):
                x0, y0 = _wx(UE, 0, s * root); x1, y1 = _wx(UE, 0, s * tip)
                m.tube("metal_dark", [(x0, y0, g + z), (x1, y1, g + tz)], .08, 4, dark)
                m.tube("flat", [(x1, y1, g + tz), (x1, y1, g + tz - INS)], .07, 6, "#8a8f88")
    return g


def _conductors(m, g, lod):
    steel = "#6e7276"
    n = 7 if not lod else 4
    for z, root, tip, tz in ARMS:
        h = tz - INS
        for s in (1, -1):
            bx, by = _wx(UE, 0, s * tip)
            for tw, span, smax, ldraw in SPANS:
                pts = []
                for t in np.linspace(0.0, 1.0, n):
                    x = bx + tw[0] * ldraw * t
                    y = by + tw[1] * ldraw * t
                    sag = smax * 4.0 * (ldraw * t) * (span - ldraw * t) / (span * span)
                    pts.append((x, y, ground(x, y) + h - sag))
                m.tube("metal", pts, .035, 4, steel, caps=False)


def _rail(m, lod):
    iron, dark = "#565f57", "#4b524c"
    for run in RUNS:
        P = np.asarray(run, float)
        d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        if lod:
            s = np.r_[0.0, np.arange(5.0, d[-1] - 1e-6, 5.0), d[-1]]
            Q = np.column_stack([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])])
            for a, b in zip(Q[:-1], Q[1:]):
                za, zb = ground(*a), ground(*b)
                m.box("metal_dark", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 + FH / 2),
                      (math.hypot(*(b - a)), .05, FH), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), dark)
            continue
        s = np.r_[0.0, np.arange(2.6, d[-1] - 1e-6, 2.6), d[-1]]
        Q = np.column_stack([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])])
        Z = ground(Q[:, 0], Q[:, 1])
        for (x, y), z in zip(Q, Z):                               # posts
            m.box("metal_dark", (x, y, z + FH / 2), (.07, .07, FH + .1), 0, dark)
        for vz in (.18, FH - .03):                                # two rails
            m.tube("metal_dark", [(x, y, z + vz) for (x, y), z in zip(Q, Z)], .025, 4, iron)
        for i in range(len(Q) - 1):                               # bars between posts
            a, b = Q[i], Q[i + 1]
            n = max(2, int(math.hypot(*(b - a)) / 1.0))
            for k in range(n):
                p = a + (b - a) * k / n
                zz = ground(*p)
                m.tube("metal_dark", [(p[0], p[1], zz + .10), (p[0], p[1], zz + FH)], .015, 4, iron, caps=False)


def _stones(m, lod):
    (da, db), O, ang = STONES
    r = rng("c58_-23", "stones")
    inner = shapely.make_valid(shapely.intersection(
        shapely.Polygon(RING), shbox(9802, -6198, 9998, -6002))).buffer(-2.0)
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ba, bb = -sa, ca
    for i in range(-14, 15):
        for j in range(-10, 11):
            x = O[0] + ca * i * da + ba * j * db + r.uniform(-.25, .25)
            y = O[1] + sa * i * da + bb * j * db + r.uniform(-.25, .25)
            if not inner.contains(shapely.Point(x, y)): continue
            if math.hypot(x - TWR[0], y - TWR[1]) < 5.0: continue
            if r.random() < .08: continue
            h = r.uniform(.55, .8) if r.random() > .12 else r.uniform(.8, .95)
            rot = ang - 90.0 + r.uniform(-4, 4)
            col = STONE_COL[r.randrange(len(STONE_COL))]
            z = ground(x, y)
            if lod:
                m.box("stone", (x, y, z + h / 2), (.42, .10, h), rot, col)
            else:
                m.box("stone", (x, y, z + h / 2), (.42, .10, h), rot, col)
                if r.random() < .2:                               # a few with a cap stone
                    m.box("stone", (x, y, z + h + .035), (.46, .14, .07), rot, "#8f8b82")


def _portal(m):
    con, dark = "#a9a49a", "#232527"
    x, y = PORTAL
    gz = ground(x, y)
    rot = math.degrees(math.atan2(2.1, 0.22)) - 90.0              # across the flow
    fx, fy = math.cos(math.radians(rot + 90)), math.sin(math.radians(rot + 90))
    for s in (1, -1):                                             # piers
        m.box("concrete", (x + s * .85 * -fy, y + s * .85 * fx, gz + .75), (.45, .40, 1.5), rot + 90.0, con)
    m.box("concrete", (x, y, gz + 1.72), (2.3, .40, .45), rot + 90.0, con)   # lintel
    m.box("flat", (x, y, gz + .75), (.30, 1.25, 1.50), rot + 90.0, dark)     # the dark opening


def build(cell, m, lod):
    g = _pylon(m, lod)
    _conductors(m, g, lod)
    _rail(m, lod)
    _stones(m, lod)
    P, Z = _dense(STREAM_S, 7.0)
    if lod == 0:
        m.ribbon("gravel", P, 3.4, Z + .07, "#8d8878")
        m.ribbon("water", P, 1.7, Z + .16, "#54707c")
        Q, W = _dense(STREAM_N, 4.0)
        m.ribbon("water", Q, 1.7, W + .16, "#54707c")
        _portal(m)
    else:
        m.ribbon("water", P, 1.9, Z + .16, "#54707c")


def place(cell):
    for x, y in LAMPS:
        yield "lights/lamp_steel", x, y, ground(x, y), 0.0, 1.0
    yield "furniture/bin_steel", 9826.5, -6152.5, ground(9826.5, -6152.5), 0.0, 1.0
    yield "furniture/bin_steel", 9908.0, -6157.0, ground(9908.0, -6157.0), 0.0, 1.0