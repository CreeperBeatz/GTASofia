"""c-11_15, Suhodol east edge: the fenced works yard (ВОЦ), warehouses, sheds, round tanks
and two old village houses. The generic modules leave the ground a plain lawn: this cell
lays the gravel yards the machines stand on, the worn dirt tracks between them, parked
cars, containers and bins, the brick chimney stack of the boiler house, street lamps and
a bench in the house yard. Sizes in metres."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box
from ks import D, ground, rng, surfaces
from ks import roads as R
from ks.mesh import _offset

PAD_Z, PATH_Z = .09, .12          # gravel yard / worn dirt track above the terrain
BASE = ("grass", "yard", "industrial", "bare")
BOX = box(-4000, 1400, -3800, 1600)                  # the cell: nothing of ours leaves it

# ---- the mainline through the cell corner: the ground pipeline leaves the corridor
# a flat grey pad, so the cell draws its own track — ballast shoulder, concrete
# sleepers on a global arc-length grid, two rails on the map's centre line. -------
RAIL_KINDS = ("rail", "rail_rail", "rail_light_rail", "rail_narrow_gauge")
RAIL_OFF = 1.435 / 2 + .035              # rail centre from track centre, 1435 gauge
SLEEP_L, SLEEP_W, SLEEP_H = 2.5, .24, .14
SLEEP_PITCH = .65                        # concrete sleeper spacing
BALLAST_DZ, RAIL_H = .05, .11            # ballast shoulder over the terrain / rail over sleeper
RAIL_TINT = "#7d7469"                    # rusty web, toned head: rails read dark, not pale

# ---- footprints that are real and must stay clear -------------------------------
FOOT = {b["id"]: Polygon(b["ring"]) for b in D.in_cell("buildings", "c-11_15")}
HOUSE_PLOT = Polygon([(-3887.5, 1468.2), (-3871.0, 1446.9), (-3845.6, 1472.9), (-3849.4, 1477.8),
                      (-3862.2, 1488.9), (-3875.9, 1509.0)])          # the fenced yard of w239560088
CHIMNEY = (-3908.49, 1513.36)                                          # D.points chimney

# ---- worn tracks people really take --------------------------------------------
PATHS = [
    [(-3948.6, 1477.8), (-3951.0, 1465.0), (-3952.6, 1455.0)],         # road mouth to the tanks
    [(-3952.6, 1455.0), (-3960.0, 1462.0), (-3964.0, 1470.0)],         # tanks to the two sheds
    [(-3946.0, 1480.0), (-3936.0, 1477.0), (-3924.0, 1472.0), (-3916.0, 1468.0)],   # road to the loading doors
    [(-3919.1, 1539.3), (-3920.0, 1520.0), (-3919.0, 1509.0)],         # main road to the third tank
    [(-3892.0, 1462.0), (-3880.0, 1466.0), (-3872.0, 1470.0)],         # road to the house yard gate
    [(-3935.9, 1533.5), (-3928.0, 1526.0), (-3920.0, 1520.0)],         # two-floor house to the track
]

# ---- parked cars: x, y, heading deg ---------------------------------------------
CARS = [
    (-3917.4, 1466.7, -25.0), (-3913.0, 1464.6, -25.0),               # at the loading doors
    (-3962.0, 1468.0, 40.0), (-3945.0, 1503.0, 20.0),                 # by the sheds
    (-3923.0, 1532.0, -58.0), (-3926.5, 1526.0, -58.0),               # verge of the main road
    (-3876.0, 1466.0, 30.0),                                          # inside the house yard
]
CONTAINERS = [(-3895.0, 1483.0, 32.0, "container"), (-3891.5, 1479.5, 32.0, "container_green"),
              (-3958.5, 1476.5, 55.0, "container")]
BINS = [(-3860.0, 1476.0, 0.0), (-3925.0, 1474.0, 0.0)]
BENCH = [(-3866.0, 1483.0, 90.0)]
LAMPS = [(-3922.27, 1524.8, 122.0), (-3944.5, 1479.0, 115.0), (-3890.0, 1462.0, 60.0)]


def _base(cell):
    gs = [g for k, g in surfaces(cell).items() if k in BASE]
    return shapely.unary_union(gs) if gs else shapely.Polygon()


def _avoid(cell):
    """Rails, roads and building footprints: nothing of ours lies on them."""
    gs = []
    for r in D.roads:
        if len(r["pts"]) < 2 or r.get("bridge"):
            continue
        k = r["kind"]
        if k.startswith("rail"):
            gs.append(LineString(r["pts"]).buffer(2.6))
        elif k in ("footway", "steps", "cycleway"):
            gs.append(LineString(r["pts"]).buffer(.9))
        else:
            gs.append(LineString(r["pts"]).buffer((r.get("width") or 4.0) / 2 + .5))
    for g in FOOT.values():
        gs.append(g.buffer(.3))
    return shapely.unary_union(gs)


def _drape(cell, m, shapes, avoid, mat, dz, step=4.0):
    for g in shapes:
        if g.is_empty:
            continue
        g = g.difference(avoid)
        if g.area < 1.5:
            continue
        m.drape(mat, g, dz, step)


def _resample(ls, step=18.0):
    pts = [tuple(c)[:2] for c in ls.coords]
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        la = math.dist(a, b)
        if la > step:
            k = int(la // step)
            out += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(1, k)]
        out.append(b)
    return out


def _tracks(m, lod, footu):
    """Ballast, sleepers and rails along every ground-level rail line crossing the cell.
    Clipped to the cell box; the neighbour cell draws the same centre line, so the
    seam matches. Sleeper grid runs on the global arc length: continuous across cells."""
    for r in D.roads:
        if r["kind"] not in RAIL_KINDS or r.get("bridge") or len(r["pts"]) < 2:
            continue
        full = LineString(r["pts"])
        if not full.intersects(BOX):
            continue
        bed = full.intersection(BOX).buffer(1.8).intersection(BOX).difference(footu)
        if not bed.is_empty and bed.area > 2:
            m.drape("ballast", bed, BALLAST_DZ, 4.0 if lod == 0 else 8.0)
        ztop = lambda xs, ys: ground(xs, ys) + BALLAST_DZ + SLEEP_H
        for part in shapely.get_parts(full.intersection(BOX)):
            if part.geom_type != "LineString":
                continue
            if lod == 0:
                s0, s1 = full.project(Point(part.coords[0])), full.project(Point(part.coords[-1]))
                for k in range(math.ceil(s0 / SLEEP_PITCH), math.floor(s1 / SLEEP_PITCH) + 1):
                    s = k * SLEEP_PITCH
                    if s < s0 + .35 or s > s1 - .35:            # keep sleepers off the cell cut
                        continue
                    p = full.interpolate(s)
                    e, d = full.interpolate(max(s - .5, 0.0)), full.interpolate(min(s + .5, full.length))
                    dx, dy = d.x - e.x, d.y - e.y
                    L = math.hypot(dx, dy) or 1.0
                    ux, uy, nx, ny = dx / L, dy / L, -dy / L, dx / L
                    zt = float(ground(p.x, p.y)) + BALLAST_DZ + SLEEP_H
                    f = rng(r["id"] + "#" + str(k), "slp").uniform(.84, 1.06)
                    col = "#%02x%02x%02x" % (min(255, int(0xa2 * f)), min(255, int(0x9d * f)), min(255, int(0x92 * f)))
                    Q = lambda a, b: (p.x + ux * a + nx * b, p.y + uy * a + ny * b)
                    m.quad("concrete", (*Q(-SLEEP_W / 2, -SLEEP_L / 2), zt), (*Q(SLEEP_W / 2, -SLEEP_L / 2), zt),
                           (*Q(SLEEP_W / 2, SLEEP_L / 2), zt), (*Q(-SLEEP_W / 2, SLEEP_L / 2), zt), color=col)
            pts = np.asarray(_resample(part))[:, :2]
            for sgn in (1, -1):
                if lod == 0:
                    m.sweep("rail", [(-.035, 0), (-.035, RAIL_H), (.035, RAIL_H), (.035, 0)],
                            _offset(pts, sgn * RAIL_OFF), z=ztop, color=RAIL_TINT)
                else:
                    m.ribbon("rail", pts, .07, lambda xs, ys: ground(xs, ys) + BALLAST_DZ + SLEEP_H - .02,
                             offset=sgn * RAIL_OFF, color=RAIL_TINT)


def build(cell, m, lod):
    r = rng(cell, "works-yard")
    base, avoid = _base(cell), _avoid(cell)
    F = [FOOT[i] for i in ("w167324540", "w239560087", "w239560104", "w1088718623",
                           "w1088718624", "w1088718626", "w1088718625", "w239560101")]
    # gravel yards: around the halls and sheds, a ring of ballast gravel under the tanks,
    # the fenced house yard turned to gravel court
    aprons = [F[0].buffer(4.5), F[1].buffer(3.0), F[2].buffer(3.0), F[7].buffer(2.5),
              shapely.unary_union([F[3].buffer(2.2), F[4].buffer(2.2), F[5].buffer(2.2), F[6].buffer(1.8)]),
              HOUSE_PLOT.buffer(-.4)]
    _drape(cell, m, aprons, avoid, "gravel", PAD_Z, step=4.0 if lod == 0 else 9.0)
    if lod == 0:                                     # far away the thin tracks do not read
        # worn dirt tracks on top of it and on the grass
        for line in PATHS:
            g = LineString(line).buffer(1.1, cap_style=2).intersection(base).difference(avoid)
            if not g.is_empty and g.area > 1.5:
                m.drape("soil", g, PATH_Z, 3.0)
        # two vegetable beds and a clothes post in the house yard
        for i, (bx, by) in enumerate(((-3860.0, 1462.0), (-3856.0, 1466.0))):
            g = Polygon([(bx, by), (bx + 4.2, by - 2.1), (bx + 5.0, by - 1.0), (bx + .8, by + 1.1)])
            if HOUSE_PLOT.buffer(-.6).contains(g):
                m.drape("soil", g, .10, 2.0)
                m.box("wood", (bx + 2.9, by - .55, ground(bx, by) + .16), (4.4, .12, .12), -27, "#a8946f")
    # the brick chimney stack of the boiler house, and a low stack base
    x, y = CHIMNEY
    g = float(ground(x, y))
    m.drape("concrete", Point(x, y).buffer(1.6), .10, 2.0)
    m.tube("brick", [(x, y, g - .4), (x, y, g + 10.5)], [1.05, .62], 12, "#96705a")
    m.tube("brick", [(x, y, g + 10.3), (x, y, g + 10.62)], [.74, .74], 12, "#8a6350")
    m.tube("concrete", [(x, y, g + 10.62), (x, y, g + 10.70)], [.70, .52], 12, "#b3aea2")
    if lod == 0:                                   # soot stain and a crawl hole at the base
        m.tube("flat", [(x, y, g + 9.6), (x, y, g + 10.4)], [.66, .64], 12, "#5c534c")
        m.box("flat", (x + .95, y - .95, g + .35), (.5, .5, .7), 40, "#3a3d40")
    _tracks(m, lod, shapely.unary_union(list(FOOT.values())))
    m.cover("c-11_15")


def place(cell):
    avoid = _avoid(cell)
    base = _base(cell)
    for x, y, rot in CARS:
        p = Point(x, y)
        if R.in_lane(x, y, .4) or avoid.contains(p) or not (base.buffer(.01).union(
                shapely.unary_union([g.difference(avoid) for g in
                                     (FOOT["w167324540"].buffer(4.5), FOOT["w239560087"].buffer(3.0),
                                      FOOT["w239560104"].buffer(3.0), HOUSE_PLOT.buffer(-.4))]))).contains(p):
            continue
        yield "vehicles/" + rng(cell, "car", x, y).choice(["hatch", "logan", "wagon", "punto", "compact", "ducato"]), x, y, float(ground(x, y)) + PAD_Z, rot, 1.0
    for x, y, rot, kind in CONTAINERS:
        yield "furniture/" + kind, x, y, float(ground(x, y)) + PAD_Z, rot, 1.0
    for x, y, rot in BINS:
        yield "furniture/bin_steel", x, y, float(ground(x, y)) + .06, rot, 1.0
    for x, y, rot in BENCH:
        yield "furniture/bench_iron", x, y, float(ground(x, y)) + .06, rot, 1.0
    for x, y, rot in LAMPS:
        yield "lights/lamp_conc", x, y, float(ground(x, y)) + .06, rot, 1.0
    for x, y in ((-3897.5, 1486.5), (-3893.0, 1481.0), (-3954.5, 1471.0)):
        yield "furniture/trashbag", x, y, float(ground(x, y)) + PAD_Z, rng(cell, "bag", x, y).uniform(0, 180), 1.0