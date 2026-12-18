"""c54_04 - Druzhba north-west edge: car-repair hall, garage co-op, transport shed
and the old rail siding that crosses the north-west corner.

The ground here is compacted industrial gravel, not a street: work yards in front
of the halls, worn dirt paths between them, a ballast bed under the rails (no
shared module models rail_rail), a couple of wire fences and the odd container.
Muted, dusty, worked-out colours - nothing shines here."""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box as sbox

from ks import D, ground, rng
from ks import roads as RO

# ---------------------------------------------------------------- named sizes
RAIL_TOP = .28            # ballast crest above the local ground
RAIL_HALF = .7175         # rail centre from track centre (1435 gauge + head width)
SLEEP_STEP = .7           # sleeper spacing
SLEEP_LEN = 2.5           # sleeper length across the track
SLEEP_W = .26
SLEEP_H = .12
RESAMPLE = 2.5            # track polyline step for the ballast sweep
TRACK_CLIP = .6           # clip tracks this far inside the cell box: the 2.1 m
                          # ballast end-cap then stays inside the +2 m tolerance
FENCE_H = 1.5
FENCE_STEP = 3.0
YARD_DZ = .07             # gravel yards over the terrain's own 0.035-0.045 drape
PATH_DZ = .10             # worn dirt over the yards
OIL_DZ = .13              # oil / damp over the dirt
YARD_TINTS = ("#cfccc5", "#bdb9b2", "#b2aea7", "#c6c2bb")
PATH_TINT = "#c2bdb2"
OIL_TINT = "#6e675c"
BALLAST_TINT = "#807d76"          # grey granite ballast, darker than the pale terrain
FENCE_TINT = "#514f4a"
DRUM_TINTS = ("#6e675e", "#5d655f", "#77685a")

# rail_rail ways that cross this cell (clipped to the cell box at run time)
TRACKS = (
    ((8866.1, -382.8), (9182.7, -669.6), (9239.0, -721.3)),      # main line, electrified
    ((9250.6, -723.2), (9147.2, -629.0), (9010.8, -505.9)),      # main line, second track
    ((9254.7, -720.4), (9092.4, -573.3)),                        # siding
    ((9250.6, -723.2), (9182.7, -669.6)),                        # crossover
    ((9092.4, -573.3), (9147.2, -629.0)),                        # siding connector
)

# work yards: polygon in front of the door faces, roads and buildings cut out later
YARDS = (
    ("auto", ((9009.4, -735.9), (9035.1, -753.7), (9030.6, -760.3), (9004.9, -742.5))),
    ("garage", ((9019.3, -686.1), (9009.5, -701.0), (9004.5, -697.7), (9014.3, -682.8))),
    ("office", ((9061.0, -779.0), (9130.5, -824.8), (9127.2, -829.8), (9057.7, -784.0))),
    ("brick", ((9134.4, -662.8), (9160.0, -687.6), (9166.97, -680.41), (9141.37, -655.61))),
    ("shed", ((9035.0, -625.2), (9007.7, -662.0), (9002.5, -658.1), (9029.8, -621.3))),
)

# worn dirt paths: door face -> road, kept inside the cell
PATHS = (
    ((9022.3, -744.8), (9017.7, -751.4)),      # repair-hall doors to road 1
    ((9015.0, -690.5), (9011.5, -695.5)),      # garage co-op to road 2
    ((9147.2, -675.2), (9152.2, -669.7)),      # brick block entrance to road 4
    ((9044.0, -660.0), (9040.0, -663.5)),      # house to the wood path
    ((9056.0, -637.5), (9051.0, -641.0)),      # second house
)

# oil / damp patches in the repair yard (south-west of the hall face), irregular rings
OIL = (
    ((9019.5, -747.2), (9021.4, -748.2), (9022.6, -749.6), (9021.6, -751.2),
     (9019.8, -751.6), (9018.2, -750.6), (9018.0, -749.0)),
    ((9019.2, -750.4), (9020.8, -751.2), (9021.4, -752.4), (9020.2, -753.4),
     (9018.6, -753.0), (9017.8, -751.8)),
)

# wire fence runs (post to post), kept clear of the driving lanes and the paths
FENCES = (
    ((9006.0, -741.5), (9014.0, -747.2)),
    ((9019.5, -751.0), (9031.0, -759.0)),
    ((9014.3, -682.8), (9004.5, -697.7)),
)


def _resample(pts, step):
    p = np.asarray(pts, float)[:, :2]
    out = [tuple(p[0])]
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, int(round(math.dist(a, b) / step)))
        out += [tuple(a + (b - a) * i / n) for i in range(1, n + 1)]
    return out


def _offsetpts(p, off):
    """Polyline shifted sideways by off metres (left of travel)."""
    p = np.asarray(p, float)[:, :2]
    d = np.gradient(p, axis=0)
    n = np.column_stack([-d[:, 1], d[:, 0]])
    n /= np.linalg.norm(n, axis=1)[:, None]
    return [tuple(q) for q in p + n * off]


def _cuts(cell):
    """What the yards must not cover: driving lanes and building footprints."""
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 + .4, cap_style=2)
                              for r in RO.drivable() if not r.get("tunnel") and not r.get("bridge")])
    bld = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                             if shapely.box(*D.cells[cell]["bounds"]).buffer(60).intersects(b.poly())])
    return lane, bld


def _tracks(m, cell, lod):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    cb = sbox(x0 + TRACK_CLIP, y0 + TRACK_CLIP, x1 - TRACK_CLIP, y1 - TRACK_CLIP)
    bed = [(-2.1, -.12), (-1.6, RAIL_TOP), (1.6, RAIL_TOP), (2.1, -.12)]
    head = [(-.04, 0), (-.04, .10), (.04, .10), (.04, 0)]
    for pts in TRACKS:
        g = LineString(pts).intersection(cb)
        if g.is_empty:
            continue
        for s in (g.geoms if g.geom_type == "MultiLineString" else [g]):
            p = _resample(s.coords, RESAMPLE)
            if len(p) < 2:
                continue
            m.sweep("ballast", bed, p, z=ground, color=BALLAST_TINT)
            for off in (-RAIL_HALF, RAIL_HALF):
                q = _offsetpts(p, off)
                if lod == 0:
                    m.sweep("rail", head, q, z=lambda xs, ys: ground(xs, ys) + RAIL_TOP + .02)
                else:
                    m.ribbon("rail", q, .08, lambda xs, ys: ground(xs, ys) + RAIL_TOP + .06)
            if lod == 0:
                q = _resample(s.coords, SLEEP_STEP)
                for i in range(1, len(q) - 1):
                    x, y = q[i]
                    a = math.degrees(math.atan2(q[i + 1][1] - q[i - 1][1], q[i + 1][0] - q[i - 1][0]))
                    m.box("concrete", (x, y, ground(x, y) + RAIL_TOP + SLEEP_H / 2), (SLEEP_LEN, SLEEP_W, SLEEP_H), rot=a, color="#8d8a83")


def _fence(m, p0, p1):
    a = np.asarray(p0, float); b = np.asarray(p1, float)
    n = max(2, int(round(math.dist(a, b) / FENCE_STEP)))
    q = [a + (b - a) * i / n for i in range(n + 1)]
    for t in q:
        m.box("metal_dark", (t[0], t[1], ground(t[0], t[1]) + FENCE_H / 2), (.07, .07, FENCE_H), color=FENCE_TINT)
    for hz in (.55, 1.05, 1.45):
        m.tube("metal_dark", [(t[0], t[1], ground(t[0], t[1]) + hz) for t in q], .012, sides=3, color=FENCE_TINT)


def build(cell, m, lod):
    if lod >= 2:
        return
    cb = sbox(*D.cells[cell]["bounds"])
    lane, bld = _cuts(cell)
    r = rng(cell, "yards")
    for name, ring in YARDS:
        g = Polygon(ring).intersection(cb).difference(lane).difference(bld)
        if g.area > 20:
            m.drape("gravel", g, YARD_DZ, 2 if lod == 0 else 4, r.choice(YARD_TINTS))
    for ring in OIL:
        if lod == 0:
            m.drape("soil", Polygon(ring).intersection(cb), OIL_DZ, 2, OIL_TINT)
    for pts in PATHS:
        m.ribbon("soil", pts, 1.6, lambda xs, ys: ground(xs, ys) + PATH_DZ, color=PATH_TINT)
    _tracks(m, cell, lod)
    if lod == 0:
        for p0, p1 in FENCES:
            _fence(m, p0, p1)
        # oil drums and a pallet or two in the repair yard
        rr = rng(cell, "drums")
        for x, y in ((9018.0, -747.6), (9020.2, -750.9), (9017.8, -748.8)):
            m.revolve("metal", [(0.0, 0), (.30, 0), (.30, .88), (0.0, .88)], (x, y, ground(x, y) + YARD_DZ),
                      sides=8, color=rr.choice(DRUM_TINTS))
        m.box("wood", (9025.9, -755.2, ground(9025.9, -755.2) + YARD_DZ + .07), (1.2, 1.0, .14), rot=20, color="#9a8f7c")


def place(cell):
    g = ground
    # parked workhorses: yard of the repair hall (south-west of its face), garage co-op, entrances
    yield "vehicles/ducato", 9017.5, -744.5, g(9017.5, -744.5) + .05, -35, 1.0
    yield "vehicles/hatch", 9023.9, -748.4, g(9023.9, -748.4) + .05, -35, 1.0
    yield "vehicles/vaz", 9010.5, -692.5, g(9010.5, -692.5) + .05, -33, 1.0
    yield "vehicles/wagon", 9012.5, -689.5, g(9012.5, -689.5) + .05, -33, 1.0
    yield "vehicles/minivan", 9082.5, -796.5, g(9082.5, -796.5) + .05, -33, 1.0
    yield "vehicles/saloon", 9128.0, -742.0, g(9128.0, -742.0) + .05, -37, 1.0
    yield "vehicles/compact", 9046.0, -640.0, g(9046.0, -640.0) + .05, 53, 1.0
    yield "vehicles/ducato", 9033.3, -652.5, g(9033.3, -652.5) + .05, 53, 1.0
    yield "vehicles/logan", 9152.0, -676.0, g(9152.0, -676.0) + .05, 138, 1.0
    # yard furniture
    yield "furniture/container", 9025.3, -752.8, g(9025.3, -752.8) + .05, -35, 1.0
    yield "furniture/container_green", 9010.8, -687.5, g(9010.8, -687.5) + .05, -33, 1.0
    yield "furniture/bin_steel", 9022.2, -751.3, g(9022.2, -751.3) + .05, 15, 1.0
    yield "furniture/bin_steel", 9020.6, -752.4, g(9020.6, -752.4) + .05, 80, 1.0
    yield "furniture/bin_steel", 9073.9, -789.8, g(9073.9, -789.8) + .05, -35, 1.0
    yield "furniture/bin_steel", 9146.0, -672.0, g(9146.0, -672.0) + .05, 138, 1.0
    yield "furniture/cabinet", 9013.0, -692.0, g(9013.0, -692.0) + .05, -33, 1.0
    yield "furniture/info_board", 9015.5, -689.5, g(9015.5, -689.5) + .05, 147, 1.0
    yield "furniture/bench", 9061.5, -648.0, g(9061.5, -648.0) + .05, 20, 1.0
    yield "furniture/bike_rack", 9064.4, -783.7, g(9064.4, -783.7) + .05, -33, 1.0
    # bollards in front of the office entrance strip (the part inside this cell)
    for x, y in ((9066.4, -785.8), (9077.6, -793.1), (9087.4, -799.3)):
        yield "furniture/bollard", x, y, g(x, y) + .05, 0, 1.0