"""c50_06: the rail yard on the eastern industrial fringe of Slatina.

The map carries standard-gauge spurs (rail_rail, gauge 1435, service=spur)
crossing the cell, but no ground module draws them: this file lays the ballast
bed, sleepers and rails itself, plus the 110 kV tower that stands in the yard
(the power=line runs over it and nothing renders it yet).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, cell_box

GAUGE = 1.435
RAIL_W = 0.07
RAIL_OFF = GAUGE / 2 + RAIL_W / 2          # 0.7525 m, rail centre from track centre
SLEEP_L, SLEEP_W, SLEEP_H = 2.5, 0.24, 0.16
PITCH = 0.65                               # dense yard: one pitch, sleepers stay visible
BED_DZ = 0.20                              # ballast top above the ground
SLEEP_DZ = 0.02
RAIL_DZ = SLEEP_DZ + SLEEP_H + 0.10        # rail head above ballast top
RAIL_TINT = "#8d9094"
SLEEP_BASE = (0xa2, 0x9d, 0x92)

TOWER_H = 30.0
WIRE_ATT = 19.0                            # conductor attachment height on the tower
WIRE_TOP = 29.3                            # earth-wire height
PHASES = (-2.8, 0.0, 2.8)


def _rail_quads(m, mat, pts, width, dz, color):
    """Flat rail-head ribbon following the ground, one quad per segment."""
    for a, b in zip(pts[:-1], pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        if L < 1e-6: continue
        nx, ny = -dy / L * width / 2, dx / L * width / 2
        za, zb = ground(*a) + dz, ground(*b) + dz
        m.quad(mat, (a[0] - nx, a[1] - ny, za), (b[0] - nx, b[1] - ny, zb),
               (b[0] + nx, b[1] + ny, zb), (a[0] + nx, a[1] + ny, za), color=color)


def _sleeper(m, p, d, z, color):
    n = (-d[1], d[0])
    Q = lambda a, b: (p[0] + d[0] * a + n[0] * b, p[1] + d[1] * a + n[1] * b)
    w, l = SLEEP_W / 2, SLEEP_L / 2
    m.quad("concrete", (*Q(-w, -l), z), (*Q(w, -l), z), (*Q(w, l), z), (*Q(-w, l), z), color=color)


def _tower(m, x, y, lod, r):
    """110 kV steel tower: tapered four-leg mast, two cross-arms, an earth peak."""
    z0 = ground(x, y)
    if lod == 0:
        for lx, ly in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            leg = [(x + lx * 2.6, y + ly * 2.6, z0), (x + lx * .7, y + ly * .7, z0 + 24.0),
                   (x + lx * .4, y + ly * .4, z0 + TOWER_H)]
            m.tube("metal_dark", leg, .14, sides=4, color="#787e83")
        for zz, hw in ((2.0, 2.5), (7.0, 2.1), (12.0, 1.7), (17.0, 1.3), (21.0, 1.0), (24.0, .8)):
            ring = [(x - hw, y - hw, z0 + zz), (x + hw, y - hw, z0 + zz),
                    (x + hw, y + hw, z0 + zz), (x - hw, y + hw, z0 + zz)]
            for a, b in zip(ring, ring[1:] + ring[:1]):
                m.tube("metal_dark", [a, b], .07, sides=3, color="#787e83")
        for zz, hw in ((WIRE_ATT, 3.4), (25.0, 2.4)):
            for sgn in (-1, 1):
                m.tube("metal_dark", [(x, y + sgn * hw, z0 + zz), (x, y + sgn * (hw + .7), z0 + zz)],
                       .09, sides=3, color="#787e83")
        m.tube("metal_dark", [(x, y, z0 + 24.0), (x, y, z0 + TOWER_H + 1.5)], .10, sides=4, color="#787e83")
    else:
        m.tube("metal_dark", [(x, y, z0), (x, y, z0 + TOWER_H)], .9, sides=4, color="#6d7276")
        m.box("metal_dark", (x, y, z0 + WIRE_ATT), (7.0, .3, .3), 0, "#6d7276")


def _wire(m, a, b, za, zb, off, sag, bx):
    """One conductor from a to b (xy), sagging parabolically between attachments."""
    n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 12))
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    pts = []
    for i in range(n + 1):
        t = i / n
        s = 4.0 * sag * t * (1 - t)
        x = min(max(a[0] + dx * t + nx * off, bx[0] + .01), bx[2] - .01)
        y = min(max(a[1] + dy * t + ny * off, bx[1] + .01), bx[3] - .01)
        pts.append((x, y, za + (zb - za) * t - s))
    m.tube("metal_dark", pts, .035, sides=3, caps=False, color="#5a5e62")


def build(cell, m, lod):
    bx = cell_box(cell)
    r = rng(cell, "rail")
    # ---- standard-gauge spurs: ballast bed first, as one union so overlaps never flicker
    parts = []
    for road in D.roads:
        if road["kind"] != "rail_rail": continue
        g = LineString([p[:2] for p in road["pts"]])
        if not g.intersects(bx): continue
        clip = g.intersection(bx)
        for q in getattr(clip, "geoms", [clip]):
            if q.geom_type == "LineString" and q.length > 4: parts.append(q)
    if parts:
        bed = shapely.union_all([p.buffer(1.9) for p in parts])
        m.drape("ballast", bed, BED_DZ, 4 if lod == 0 else 16)
        for i, part in enumerate(parts):
            off = i * .006
            coords = np.asarray(part.coords)[:, :2]
            if lod == 0:
                s0, s1 = 0.0, part.length
                n = max(2, int(part.length / PITCH))
                for k in range(n + 1):
                    s = s0 + (s1 - s0) * k / n
                    p = part.interpolate(s)
                    q1, q2 = part.interpolate(min(s + .5, s1)), part.interpolate(max(s - .5, 0))
                    d = np.array([q1.x - q2.x, q1.y - q2.y])
                    dl = math.hypot(*d) or 1.0
                    d = (d[0] / dl, d[1] / dl)
                    f = rng(f"{cell}#slp{k}", "slp").uniform(.84, 1.06)
                    col = "#%02x%02x%02x" % tuple(min(255, int(c * f)) for c in SLEEP_BASE)
                    _sleeper(m, (p.x, p.y), d, ground(p.x, p.y) + BED_DZ + SLEEP_DZ + SLEEP_H + off, col)
            for sgn in (1, -1):
                o = _offset2(coords, sgn * RAIL_OFF)
                _rail_quads(m, "rail", o, RAIL_W, BED_DZ + RAIL_DZ + off, RAIL_TINT)
    # ---- 110 kV line: tower in the yard + conductors crossing the cell
    line = None
    for l in D.lines:
        if (l.get("kind") or "") == "power=line" and any(bx.bounds[0] <= p[0] <= bx.bounds[2] and bx.bounds[1] <= p[1] <= bx.bounds[3] for p in l["pts"]):
            line = l; break
    if line:
        g = LineString([p[:2] for p in line["pts"]])
        clip = g.intersection(bx)
        runs = [q for q in getattr(clip, "geoms", [clip]) if q.geom_type == "LineString" and q.length > 1]
        towers = [p for p in D.points.get("tower", []) if p["cell"] == cell]
        for t in towers:
            _tower(m, t["x"], t["y"], lod, r)
        # anchors: run ends and tower feet, in order along the line
        anchors = []
        for run in runs:
            cs = [tuple(c) for c in np.asarray(run.coords)[:, :2]]
            anchors.append(cs[0])
            for t in towers:
                if run.distance(Point(t["x"], t["y"])) < 2.0: anchors.append((t["x"], t["y"]))
            anchors.append(cs[-1])
        anchors.sort(key=lambda p: g.project(Point(p)))
        for a, b in zip(anchors[:-1], anchors[1:]):
            za, zb = ground(*a) + WIRE_ATT, ground(*b) + WIRE_ATT
            span = math.hypot(b[0] - a[0], b[1] - a[1])
            sag = min(4.5, span * .022)
            for off in PHASES: _wire(m, a, b, za, zb, off, sag, bx.bounds)
            if lod == 0:
                _wire(m, a, b, ground(*a) + WIRE_TOP, ground(*b) + WIRE_TOP, 0.0, sag * .9, bx.bounds)


def _offset2(pts, d):
    out = []
    n = len(pts)
    for i, p in enumerate(pts):
        a = pts[max(0, i - 1)]; b = pts[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1.0
        out.append((p[0] - dy / L * d, p[1] + dx / L * d))
    return out


def place(cell):
    r = rng(cell, "yard")
    g = ground
    # containers and a cabinet in the open yard between the two long warehouses
    yield "furniture/container", 8296.0, -388.5, g(8296.0, -388.5), 12, 1.0
    yield "furniture/container_green", 8301.5, -386.0, g(8301.5, -386.0), -78, 1.0
    yield "furniture/cabinet", 8268.0, -382.5, g(8268.0, -382.5), 8, 1.0
    # parked workhorses on the paved yard, clear of the service road to the south
    yield "vehicles/hatch", 8308.0, -383.0, g(8308.0, -383.0), 160, 1.0
    yield "vehicles/saloon", 8313.0, -384.5, g(8313.0, -384.5), 155, 1.0
    yield "vehicles/merc", 8288.0, -376.0, g(8288.0, -376.0), -100, 1.0
    yield "furniture/bin_steel", 8276.5, -385.5, g(8276.5, -385.5), 0, 1.0
    yield "furniture/hydrant", 8258.0, -372.0, g(8258.0, -372.0), 0, 1.0