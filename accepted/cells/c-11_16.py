"""c-11_16, Suhodol east: the depot court where the long concrete garage row meets the
corrugated shed. The generic module leaves one flat lawn over the whole court: this cell lays
the gravel forecourts in front of the garage shutters and the shed door row, the worn dirt
spurs from the service road round the shed to both door rows, parked cars along the shed and
in the court, containers, bins, street lamps and the two concrete utility poles the map puts
in the trees. Sizes in metres."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box
from ks import D, ground, rng, surfaces
from ks import roads as R
from ks.mesh import _offset

PAD_Z, PATH_Z = .09, .12          # gravel forecourt / worn dirt track above the terrain
BASE = ("grass", "yard", "industrial", "bare")
BOX = box(-4000, 1600, -3800, 1800)                  # the cell: nothing of ours leaves it

# ---- the mainline along the cell's south-west edge: the ground pipeline leaves the
# corridor a flat grey pad, so the cell draws its own track — ballast shoulder,
# concrete sleepers on a global arc-length grid, two rails on the map's centre line.
RAIL_KINDS = ("rail", "rail_rail", "rail_light_rail", "rail_narrow_gauge")
RAIL_OFF = 1.435 / 2 + .035              # rail centre from track centre, 1435 gauge
SLEEP_L, SLEEP_W, SLEEP_H = 2.5, .24, .14
SLEEP_PITCH = .65                        # concrete sleeper spacing
BALLAST_DZ, RAIL_H = .05, .11            # ballast shoulder over the terrain / rail over sleeper
RAIL_TINT = "#7d7469"                    # rusty web, toned head: rails read dark, not pale

# ---- footprints that are real and must stay clear -------------------------------
FOOT = {b["id"]: Polygon(b["ring"]) for b in D.in_cell("buildings", "c-11_16")}
F601, F692 = FOOT["w167323601"], FOOT["w167324692"]
POLES = [(-3857.16, 1749.1), (-3972.39, 1642.77)]    # D.points utility poles

# ---- gravel forecourts: strip along the garage shutter wall and the shed door wall
APRONS = [
    [(-3926.4, 1722.6), (-3932.6, 1737.7), (-3929.5, 1739.0), (-3923.2, 1723.9)],   # w167323601 shutters
    [(-3897.3, 1730.2), (-3905.1, 1749.1), (-3902.0, 1750.4), (-3894.1, 1731.5)],   # w167324692 doors
]

# ---- worn dirt spurs: road mouth round the shed to the two door rows -------------
PATHS = [
    [(-3923.0, 1727.0), (-3914.0, 1727.5), (-3906.0, 1730.0), (-3900.0, 1735.0), (-3897.5, 1740.0)],
    [(-3928.5, 1731.0), (-3925.0, 1730.0), (-3920.0, 1728.0), (-3914.0, 1727.5)],
]

# ---- parked cars: x, y, heading deg ---------------------------------------------
CARS = [
    (-3897.87, 1736.06, -66.5), (-3899.72, 1740.30, -66.5), (-3901.56, 1744.53, -66.5),   # verge before the shed doors
    (-3916.00, 1724.50, 22.0),                                          # in the court by the shed's south wall
]
CONTAINERS = [(-3910.5, 1752.0, 113.5, "container"), (-3924.5, 1726.0, 22.4, "container_green")]
BINS = [(-3903.2, 1747.6, 0.0), (-3925.2, 1726.5, 0.0)]
LAMPS = [(-3922.0, 1723.0, 45.0), (-3891.0, 1742.0, 250.0)]             # court end, and across the road at the doors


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


def _pole(m, x, y):
    """The map's concrete utility pole: shaft, cross-arm, two insulators, gravel collar."""
    g = float(ground(x, y))
    m.drape("concrete", Point(x, y).buffer(.7), .10, 2.0)
    m.tube("concrete", [(x, y, g - .4), (x, y, g + 8.4)], [.17, .10], 8, "#b0aca0")
    m.box("concrete", (x, y, g + 7.55), (1.7, .14, .14), 25, "#a8a49a")
    for s in (-.62, .62):
        m.tube("flat", [(x + s * .906, y + s * .423, g + 7.62), (x + s * .906, y + s * .423, g + 7.82)],
               [.05, .05], 6, "#6e7a72")
    m.tube("concrete", [(x, y, g + 8.4), (x, y, g + 8.75)], [.10, .02], 8, "#b0aca0")


def build(cell, m, lod):
    avoid = _avoid(cell)
    base = _base(cell)
    # gravel forecourts in front of the two door rows
    _drape(cell, m, [Polygon(a).intersection(BOX) for a in APRONS], avoid, "gravel", PAD_Z,
           step=4.0 if lod == 0 else 9.0)
    # worn dirt spurs on top of them and on the court
    if lod == 0:
        for line in PATHS:
            g = LineString(line).buffer(1.1, cap_style=2).intersection(base).difference(avoid)
            if not g.is_empty and g.area > 1.5:
                m.drape("soil", g, PATH_Z, 3.0)
    # the two utility poles standing in the trees
    for x, y in POLES:
        _pole(m, x, y)
    _tracks(m, lod, shapely.unary_union(list(FOOT.values())))
    m.cover("c-11_16")


def place(cell):
    avoid = _avoid(cell)
    base = _base(cell)
    yard = shapely.unary_union([Polygon(a).intersection(BOX) for a in APRONS] +
                               [g.difference(avoid) for g in (F601.buffer(4.0), F692.buffer(3.0))])
    for x, y, rot in CARS:
        p = Point(x, y)
        if R.in_lane(x, y, .4) or avoid.contains(p) or not (base.buffer(.01).union(yard)).contains(p):
            continue
        yield "vehicles/" + rng(cell, "car", x, y).choice(["hatch", "logan", "wagon", "punto", "compact", "ducato"]), x, y, float(ground(x, y)) + PAD_Z, rot, 1.0
    for x, y, rot, kind in CONTAINERS:
        yield "furniture/" + kind, x, y, float(ground(x, y)) + PAD_Z, rot, 1.0
    for x, y, rot in BINS:
        yield "furniture/bin_steel", x, y, float(ground(x, y)) + .06, rot, 1.0
    for x, y, rot in LAMPS:
        yield "lights/lamp_conc", x, y, float(ground(x, y)) + .06, rot, 1.0
    for x, y in ((-3903.8, 1746.8), (-3921.2, 1722.2), (-3915.0, 1723.5)):
        yield "furniture/trashbag", x, y, float(ground(x, y)) + PAD_Z, rng(cell, "bag", x, y).uniform(0, 180), 1.0