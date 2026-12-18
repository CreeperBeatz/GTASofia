"""Cell c28_-2 (Simeonovsko shose 4, the business yard north of the Hotel ZOO
block): the numbered lattice power tower at the boulevard crossing, groups of
grey waste containers by the warehouses, a small paved forecourt garden north
of the little office block, and a couple of work vans in the yard.  Flat
service-yard place, so nothing tall near the carriageway."""
import math
import shapely
from shapely.geometry import Polygon, Point
from ks import ground, rng
from ks import roads as R

# ------------------------------------------------------------------ helpers (copied, self-contained)
def _blob(cx, cy, r, rr, n=9, wob=.35, sq=1.0, ang=0.0):
    pts = []
    for k in range(n):
        a = ang + 2 * math.pi * k / n
        rad = r * (1 + rr.uniform(-wob, wob))
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a) * sq))
    return Polygon(pts)


def _drapes(m, mat, g, dz, step, color):
    """drape() but tolerant of MultiPolygons after a clip."""
    geoms = getattr(g, "geoms", [g])
    for p in geoms:
        if p.is_empty or p.area < .2: continue
        m.drape(mat, p, dz, step, color)


# ------------------------------------------------------------------ lattice power tower (point "tower", ref 13)
TWR = (3963.83, -1993.14)
TWR_H = 15.0          # m to the cross-arm
TWR_B = 1.7           # base width
TWR_T = 0.55          # top width


def _tower(m, lod, r):
    x0, y0 = TWR
    z0 = float(ground(x0, y0))
    h, bw, tw = TWR_H, TWR_B, TWR_T
    # 4 corner legs, tapering; panels of braces between them
    legs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            legs.append([(x0 + sx * bw / 2, y0 + sy * bw / 2, z0), (x0 + sx * tw / 2, y0 + sy * tw / 2, z0 + h)])
    nseg = 6
    pairs = [((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))]
    for i in range(nseg):
        f0, f1 = i / nseg, (i + 1) / nseg
        z0s, z1s = z0 + h * f0, z0 + h * f1
        w0 = bw + (tw - bw) * f0
        w1 = bw + (tw - bw) * f1
        for leg in legs:                       # the legs themselves
            a = (leg[0][0] + (leg[1][0] - leg[0][0]) * f0, leg[0][1] + (leg[1][1] - leg[0][1]) * f0, z0s)
            b = (leg[0][0] + (leg[1][0] - leg[0][0]) * f1, leg[0][1] + (leg[1][1] - leg[0][1]) * f1, z1s)
            m.tube("metal_dark", [a, b], .055, 4 if lod else 5, "#5a5d5c")
        if lod == 0:                           # ring + X braces on every face
            for (s0x, s0y), (s1x, s1y) in pairs:
                p00 = (x0 + s0x * w0 / 2, y0 + s0y * w0 / 2, z0s)
                p10 = (x0 + s1x * w0 / 2, y0 + s1y * w0 / 2, z0s)
                p01 = (x0 + s0x * w1 / 2, y0 + s0y * w1 / 2, z1s)
                p11 = (x0 + s1x * w1 / 2, y0 + s1y * w1 / 2, z1s)
                m.tube("metal_dark", [p00, p10], .03, 4, "#5a5d5c")     # horizontal
                m.tube("metal_dark", [p00, p11], .025, 4, "#55585a")    # X
                m.tube("metal_dark", [p10, p01], .025, 4, "#55585a")
        if i == 0:                             # concrete footings
            for leg in legs:
                m.box("concrete", (leg[0][0], leg[0][1], z0 + .18), (.5, .5, .36), 0, "#a19d93", bottom=False)
    # cross-arm with three insulators at the top
    za = z0 + h - .1
    m.tube("metal_dark", [(x0 - 1.3, y0, za), (x0 + 1.3, y0, za)], .05, 4, "#5a5d5c")
    m.tube("metal_dark", [(x0 - 1.3, y0, za), (x0, y0, za + 1.1)], .035, 4, "#5a5d5c")
    m.tube("metal_dark", [(x0 + 1.3, y0, za), (x0, y0, za + 1.1)], .035, 4, "#5a5d5c")
    if lod == 0:
        for dx in (-1.05, 0, 1.05):
            m.tube("pvc", [(x0 + dx, y0, za - .5), (x0 + dx, y0, za)], .06, 6, "#7c8894")   # insulators
            m.tube("metal_dark", [(x0 + dx, y0, za - .62), (x0 + dx, y0, za - .5)], .02, 4, "#6a6d66")
    m.cover("tower-pt")


# ------------------------------------------------------------------ forecourt garden north of the little office
# (leisure=garden area at 3871,-1967; the office m2388018024 stands in its
#  south half, so everything is clipped against that real footprint)
GARDEN = (3871.0, -1965.8)
OFFICE_RING = [(3869.28, -1979.55), (3887.74, -1983.6), (3890.03, -1973.23), (3871.58, -1969.18)]
GBOX = shapely.box(3862.0, -1973.5, 3880.0, -1960.5)


def _garden(m, lod, r):
    x0, y0 = GARDEN
    if lod: return
    clip = Polygon(OFFICE_RING).buffer(.15)
    g = _blob(x0, y0, 6.2, r, n=11, wob=.12).intersection(GBOX).difference(clip)
    _drapes(m, "paving_slab", g, .13, 3.0, "#c6c2b8")
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        bx, by = x0 + 4.2 * math.cos(a), y0 + 4.2 * math.sin(a)
        bed = _blob(bx, by, 1.7, r, n=9, wob=.3).difference(clip)
        _drapes(m, "grass", bed, .26, 2.0, "#6f8f52" if k % 2 else "#7a9a58")
        # a few flowers: tiny muted tints on the bed, only where there is bed left
        for j in range(4):
            fx = bx + r.uniform(-1.1, 1.1); fy = by + r.uniform(-1.1, 1.1)
            if clip.contains(Point(fx, fy)) or not bed.buffer(.3).contains(Point(fx, fy)): continue
            m.drape("flat", _blob(fx, fy, .1, r, n=6, wob=.4), .3, 1.0,
                    r.choice(["#8a4a3c", "#9a7a34", "#6a4a66", "#96525c"]))
    m.cover("garden-c28_-2")


# ------------------------------------------------------------------ cell entry points
def build(cell, m, lod):
    r = rng(cell, "yard")
    _tower(m, lod, r)
    _garden(m, lod, r)


def place(cell):
    r = rng(cell, "place")
    # waste-container groups: by the parking aisle west of the warehouses,
    # and by the service road between the office blocks
    for x, y, rot in ((3818.5, -1959.0, 12), (3820.5, -1962.5, 12), (3817.0, -1963.5, 12)):
        q = R.push_out(x, y, .8)
        if q: yield "furniture/container", q[0], q[1], float(ground(*q)), rot, 1.0
    q = R.push_out(3823.5, -1958.0, .8)
    if q: yield "furniture/container_green", q[0], q[1], float(ground(*q)), 12, 1.0
    for x, y in ((3861.0, -1988.0), (3863.5, -1988.6), (3912.0, -1972.0)):
        q = R.push_out(x, y, .7)
        if q: yield "furniture/bin_steel", q[0], q[1], float(ground(*q)), r.uniform(0, 180), 1.0
    # benches on the paved forecourt north of the office (all spots verified clear)
    for x, y, rot in ((3866.5, -1962.2, 100), (3871.5, -1961.8, 90), (3876.5, -1962.4, 80)):
        yield "furniture/bench_iron", x, y, float(ground(x, y)) + .13, rot, 1.0
    # two work vans in the yard by the warehouses
    for x, y, rot in ((3852.0, -1990.0, 95), (3846.0, -1990.5, 95)):
        q = R.push_out(x, y, 1.2)
        if q and not R.prop_blocks_lane("vehicles/ducato", q[0], q[1], rot):
            yield "vehicles/ducato", q[0], q[1], float(ground(*q)), rot, 1.0