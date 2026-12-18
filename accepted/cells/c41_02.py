"""c41_02 - the EKO fuel station under the viaduct, the 17-floor renovated tower
 бл.103, the Pulse office with shops at the street, a small retail pavilion and
the parking court between them.

The shared carport gives the canopy its deck and posts but leaves it bare, so
this file adds: the brand band around the canopy edge (plain green, the sign
atlas has no Latin letters; pump islands cannot go here because the checker
counts the canopy footprint as a building), worn gravel paths to the pavilion
door and the Pulse door, the three flagpoles and three billboards the map puts
on this cell, and benches, bins and a line of bollards at the parking court.
"""
import math

from shapely.geometry import Point, LineString

from ks import Mesh, Wall, D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- named sizes
POLE_H = 9.0
POLE_R = 0.055
FINIAL = ((0.0, 0.0), (0.07, 0.0), (0.09, 0.09), (0.0, 0.2))
FLAG_BANDS = ("#eceae2", "#20724a", "#b23a30")
FLAG_W = 1.5
FLAG_H = 0.36
BB_W, BB_POST, BB_H = 5.6, 2.4, 2.7
BRAND = "#0f8050"                  # EKO green, the one saturated colour a sign may wear
STRIPE = "#e8e6df"
FASCIA_H = 0.46
PATH_W = 1.8
Z_WORN = 0.08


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


def _flagpole(m, x, y, h, ex, ey):
    gz = ground(x, y)
    top = gz + h
    m.tube("metal", [(x, y, gz - 0.3), (x, y, top)], POLE_R, 6, "#8f8c84")
    m.revolve("metal", FINIAL, (x, y, top), 6, "#a9a69d")
    for k, col in enumerate(FLAG_BANDS):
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
        s = 1.0 if r.random() < 0.5 else -1.0
        _flagpole(m, p["x"], p["y"], POLE_H + r.uniform(-0.4, 0.6), -ry / n * s, rx / n * s)


def _billboards(m, cell):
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
        if n < 1.5:
            dx, dy = -l.tangent(s)[1], l.tangent(s)[0]
        gz = ground(p["x"], p["y"])
        rot = math.degrees(math.atan2(dy, dx)) + 90.0
        m.box("metal_dark", (p["x"], p["y"], gz + BB_POST / 2 - 0.2), (0.16, 0.16, BB_POST + 0.4), rot, "#565a5c")
        m.box("flat", (p["x"], p["y"], gz + BB_POST + BB_H / 2), (BB_W, 0.14, BB_H), rot, "#d9d6cd")
        m.box("metal_dark", (p["x"], p["y"], gz + BB_POST + BB_H + 0.05), (BB_W, 0.18, 0.1), rot, "#565a5c")


def _fascia(m, cell):
    """Brand band + white stripe around the canopy edge, over the carport's beam."""
    b = D.by_id["w166109740"]
    xs = [p[0] for p in b["ring"]]
    ys = [p[1] for p in b["ring"]]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    z1 = b.z1
    t = 0.3
    off = 0.36                                   # just outside the carport edge beam
    zb = z1 - t - 0.44                           # band covers the deep edge beam
    sides = [((x0 + x1) / 2, y0 - off, x1 - x0, 90.0), ((x0 + x1) / 2, y1 + off, x1 - x0, 90.0),
             (x0 - off, (y0 + y1) / 2, y1 - y0, 0.0), (x1 + off, (y0 + y1) / 2, y1 - y0, 0.0)]
    for cx, cy, ln, rot in sides:
        m.box("flat", (cx, cy, zb + FASCIA_H / 2), (ln, 0.1, FASCIA_H), rot, BRAND)
        m.box("flat", (cx, cy, zb + FASCIA_H - 0.06), (ln, 0.06, 0.12), rot, STRIPE)


def _paths(m, cell, sf):
    """Worn gravel from the canopy apron and the car park to the two doors."""
    doors = [(6525.8, -1099.3), (6472.0, -1052.0)]      # pavilion door, Pulse door
    for dx, dy in doors:
        best, bd = None, 1e9
        for cls in ("pavement", "path_paved", "parking", "path_unpaved", "yard"):
            g = sf.get(cls)
            if g is None or g.is_empty:
                continue
            q = _nearest(g, Point(dx, dy))
            if q is None:
                continue
            d = math.hypot(q.x - dx, q.y - dy)
            if d < bd:
                best, bd = q, d
        if best is None or bd > 70:
            continue
        line = LineString([(dx, dy), ((dx + best.x) / 2 + 1.0, (dy + best.y) / 2), (best.x, best.y)])
        poly = line.buffer(PATH_W / 2, cap_style=2)
        for cls in ("pavement", "path_paved", "path_unpaved", "parking", "building"):
            g = sf.get(cls)
            if g is not None and not g.is_empty:
                poly = poly.difference(g)
        if poly.is_empty:
            continue
        m.drape("gravel", poly, Z_WORN, 2.0)


def build(cell, m, lod):
    if lod:
        return                                   # forecourt detail is invisible from far
    sf = surfaces(cell)
    _fascia(m, cell)
    _flagpoles(m, cell)
    _billboards(m, cell)
    _paths(m, cell, sf)


def place(cell):
    """Bench and bins at the canopy, a bench at the car park, bollards at the footway."""
    sf = surfaces(cell)
    out = []
    r = rng(cell, "forecourt")
    cands = [
        ("furniture/bench", 6536.0, -1091.5, None),
        ("furniture/bin_steel", 6520.0, -1090.0, None),
        ("furniture/bin_steel", 6550.0, -1090.0, None),
        ("furniture/bench", 6462.0, -1046.0, None),
        ("furniture/bin_steel", 6464.5, -1046.5, None),
    ]
    for name, x, y, _f in cands:
        if not _free(sf, x, y):
            continue
        if R.in_lane(x, y, 0.0):
            q2 = R.push_out(x, y, 0.6)
            if q2 is None or math.dist(q2, (x, y)) > 4:
                continue
            x, y = q2
        out.append((name, round(x, 2), round(y, 2), round(ground(x, y) + 0.13, 2), round(r.uniform(-8, 8), 1), 1.0))
    # line of bollards where the parking court meets the footway
    for x in (6528.0, 6530.0, 6532.0, 6534.0):
        y = -1093.0
        if _free(sf, x, y) and not R.in_lane(x, y, 0.0):
            out.append(("furniture/bollard", x, y, round(ground(x, y), 2), 0.0, 1.0))
    return out