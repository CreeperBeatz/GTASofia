"""c41_03 - the big grass roundabout at the NW edge of Mladost 1, under the viaduct.

What the map says here: a ring of 28 flagpoles around the grass circle, five
roadside billboard points, the Q Center office slab with its entrance on the
roundabout side, one small retail pavilion. Nothing renders flagpole or
billboard points, so this file does; plus a worn paving forecourt in front of
the Q Center door and a couple of benches and bins for the footpath.
"""
import math

from shapely.geometry import Point, LineString

from ks import Mesh, Wall, D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- named sizes
POLE_H = 9.0            # flagpole height on the roundabout ring
POLE_R = 0.055
FINIAL = ((0.0, 0.0), (0.07, 0.0), (0.09, 0.09), (0.0, 0.2))
FLAG_BANDS = ("#eceae2", "#20724a", "#b23a30")   # white / green / red, hanging limp
FLAG_W = 1.5
FLAG_H = 0.36
BB_W = 5.6              # unipole billboard: panel width, post height, panel height
BB_POST = 2.4
BB_H = 2.7
FORE_W = 2.8            # width of the Q Center forecourt paving
Z_PATH = 0.13           # paved path stands a touch above grass (0.06)


def _pts(cell, kind):
    return [p for p in D.points.get(kind, ()) if p["cell"] == cell]


def _class_at(sf, x, y):
    pt = Point(x, y)
    for cls, g in sf.items():
        if g.contains(pt):
            return cls
    return None


def _nearest(g, pt):
    """Nearest point on the boundary of a (Multi)Polygon geometry."""
    best, bd = None, 1e9
    for gm in (g.geoms if hasattr(g, "geoms") else [g]):
        if gm.geom_type != "Polygon":
            continue
        q = gm.exterior.interpolate(gm.exterior.project(pt))
        d = math.hypot(q.x - pt.x, q.y - pt.y)
        if d < bd:
            best, bd = q, d
    return best


_BAD = ("building", "cut", "carriageway", "tram_bed", "water", "steps")


def _free(sf, x, y):
    c = _class_at(sf, x, y)
    return c is not None and c not in _BAD and not R.in_lane(x, y, 0.2)


def _flagpole(m, x, y, h, ex, ey, bands):
    """One pole on the ring: bar, ball finial, tricolour hanging from the top."""
    gz = ground(x, y)
    top = gz + h
    m.tube("metal", [(x, y, gz - 0.3), (x, y, top)], POLE_R, 6, "#8f8c84")
    m.revolve("metal", FINIAL, (x, y, top), 6, "#a9a69d")
    for k, col in enumerate(bands):
        za = top - 0.12 - FLAG_H * k
        zb = za - FLAG_H + 0.04
        m.quad("fabric", (x, y, za), (x + ex * FLAG_W, y + ey * FLAG_W, za - 0.06),
               (x + ex * FLAG_W, y + ey * FLAG_W, zb - 0.06), (x, y, zb), color=col)


def _flagpoles(m, cell):
    cx, cy = 6515.0, -947.0            # centre of the flagpole ring (map data)
    for p in _pts(cell, "flagpole"):
        r = rng(p["x"], p["y"], "pole")
        rx, ry = p["x"] - cx, p["y"] - cy
        n = math.hypot(rx, ry) or 1.0
        tx, ty = -ry / n, rx / n       # tangent to the ring
        s = 1.0 if r.random() < 0.5 else -1.0
        ex, ey = tx * s, ty * s
        h = POLE_H + r.uniform(-0.4, 0.6)
        _flagpole(m, p["x"], p["y"], h, ex, ey, FLAG_BANDS)


def _billboards(m, cell):
    """Unipole roadside billboards: one post, blank pale panel, facing the road."""
    for p in _pts(cell, "billboard"):
        rs = R.drivable_near(p["x"], p["y"], 90)
        if not rs:
            continue
        q = min(rs, key=lambda q: R.line(q).distance(Point(p["x"], p["y"])))
        l = R.line(q)
        s = l.project(Point(p["x"], p["y"]))
        pr = l.interpolate(s)
        dx, dy = p["x"] - pr.x, p["y"] - pr.y
        n = math.hypot(dx, dy) or 1.0
        dx, dy = dx / n, dy / n
        if n < 1.5:                    # standing on the road line: use across it
            dx, dy = -l.tangent(s)[1], l.tangent(s)[0]
        gz = ground(p["x"], p["y"])
        rot = math.degrees(math.atan2(dy, dx)) + 90.0
        m.box("metal_dark", (p["x"], p["y"], gz + BB_POST / 2 - 0.2), (0.16, 0.16, BB_POST + 0.4), rot, "#565a5c")
        m.box("flat", (p["x"], p["y"], gz + BB_POST + BB_H / 2), (BB_W, 0.14, BB_H), rot, "#d9d6cd")
        m.box("metal_dark", (p["x"], p["y"], gz + BB_POST + BB_H + 0.05), (BB_W, 0.18, 0.1), rot, "#565a5c")


def _forecourt(m, cell, sf):
    """Worn paving from the Q Center door towards the nearest footway."""
    b = D.by_id["w207086240"]
    p, q = b["ring"][0], b["ring"][1]                  # edge 0 of the outline
    lx, ly = q[0] - p[0], q[1] - p[1]
    n = math.hypot(lx, ly) or 1.0
    lx, ly = lx / n, ly / n
    door = (p[0] + lx * 28.73, p[1] + ly * 28.73)      # main entrance, from the data
    nx, ny = ly, -lx                                    # outward normal (ccw outline)
    g = sf.get("pavement")
    end = None
    if g is not None and not g.is_empty:
        end = _nearest(g, Point(door))
    else:
        rs = R.drivable_near(door[0], door[1], 60)
        if rs:
            end = Point(door[0] + nx * 18.0, door[1] + ny * 18.0)
    if end is None:
        return
    mid = ((door[0] + end.x) / 2 + nx * 0.0, (door[1] + end.y) / 2)
    line = LineString([door, mid, (end.x, end.y)])
    poly = line.buffer(FORE_W / 2, cap_style=2)
    for cls in ("pavement", "path_paved", "path_unpaved", "parking"):
        g2 = sf.get(cls)
        if g2 is not None and not g2.is_empty:
            poly = poly.difference(g2)
    if poly.is_empty:
        return
    m.drape("paving_slab", poly, Z_PATH, 2.0)


def build(cell, m, lod):
    if lod:
        return                                   # ring of poles is invisible from far
    sf = surfaces(cell)
    _flagpoles(m, cell)
    _billboards(m, cell)
    _forecourt(m, cell, sf)


_HARDSURF = ("pavement", "path_paved", "path_unpaved", "parking")


def place(cell):
    """Benches and bins for the footpath round the roundabout and the Q Center door."""
    sf = surfaces(cell)
    r = rng(cell, "street_furniture")
    out = []
    b = D.by_id["w207086240"]
    p, q = b["ring"][0], b["ring"][1]              # edge 0 of the outline
    lx, ly = q[0] - p[0], q[1] - p[1]
    n = math.hypot(lx, ly) or 1.0
    lx, ly = lx / n, ly / n
    door = (p[0] + lx * 28.73, p[1] + ly * 28.73)
    nx, ny = ly, -lx
    cands = [   # on the forecourt this file paves: any ground class will do
        ("furniture/bench", door[0] + nx * 7.0 - lx * 3.0, door[1] + ny * 7.0 - ly * 3.0, None),
        ("furniture/bench", door[0] + nx * 7.0 + lx * 3.0, door[1] + ny * 7.0 + ly * 3.0, None),
        ("furniture/bin_steel", door[0] + nx * 5.0 + lx * 1.6, door[1] + ny * 5.0 + ly * 1.6, None),
        ("furniture/bin_steel", door[0] + nx * 5.0 - lx * 1.6, door[1] + ny * 5.0 - ly * 1.6, None),
    ]
    # benches on the footway outside the ring road, if there is one to stand on
    g = sf.get("pavement")
    if g is not None and not g.is_empty:
        for a in (30, 120, 210, 300):
            x = 6515.0 + 92.0 * math.cos(math.radians(a))
            y = -947.0 + 92.0 * math.sin(math.radians(a))
            if g.contains(Point(x, y)):
                cands.append(("furniture/bench", x, y, (nx, ny)))
                break
    for name, x, y, face in cands:
        cls = _class_at(sf, x, y)
        if cls in _BAD or R.in_lane(x, y, 0.0):
            continue
        if face is None and cls not in _HARDSURF and cls not in ("yard", "grass"):
            continue
        if face is not None and cls not in _HARDSURF:
            continue
        if R.in_lane(x, y, 0.0):
            q2 = R.push_out(x, y, 0.6)
            if q2 is None or math.dist(q2, (x, y)) > 4:
                continue
            x, y = q2
        if face is None:
            rot = math.degrees(math.atan2(-ny, -nx)) + r.uniform(-6, 6)   # face the entrance
        else:
            rot = math.degrees(math.atan2(-face[1], -face[0])) + r.uniform(-6, 6)
        out.append((name, round(x, 2), round(y, 2), round(ground(x, y) + 0.13, 2), round(rot, 1), 1.0))
    return out