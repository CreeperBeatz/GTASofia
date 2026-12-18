"""c19_10: Millennium tower at Vitosha Blvd, tram stop at Pencho Slaveykov, village houses.

build(): the six roadside billboards (blank faded panels - no fake brands) and the
three parking-entrance booths with barriers.  place(): benches and bins on the
pavements by the tram stop and the tower entrance plaza.
"""
import math
import shapely
from shapely.geometry import Point
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces

BLANK = "#d8d5cc"           # sun-faded blank billboard face
POST = "#3c4045"            # dark steel posts
BOOTH = "#c7c3b9"           # concrete booth
ARM = "#d9d6cd"             # barrier arm white-ish
RED = "#b23a30"             # barrier stripes


def _roads(cell):
    out = []
    for r in D.in_cell("roads", cell):
        if r.get("kind") in ("primary", "primary_link", "secondary", "tertiary", "residential"):
            out.append(r["pts"])
    return out


def _near_road(pts_list, x, y):
    """Nearest point + segment direction on the road network."""
    best = None
    for pts in pts_list:
        for a, b in zip(pts, pts[1:]):
            ax, ay, bx, by = a[0], a[1], b[0], b[1]
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy
            t = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
            qx, qy = ax + t * dx, ay + t * dy
            d = math.hypot(x - qx, y - qy)
            if best is None or d < best[0]:
                ang = math.degrees(math.atan2(dy, dx)) if L2 > 1e-9 else 0.0
                best = (d, qx, qy, ang)
    return best


def _billboard(m, x, y, ang, r):
    """Blank roadside billboard: two steel posts, faded panel facing the traffic."""
    z = ground(x, y)
    rot = ang + 90.0                       # panel face normal along the road -> faces traffic
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    for u in (-1.35, 1.35):                # posts
        m.box("metal_dark", (x + u * ca, y + u * sa, z + 1.4), (0.16, 0.16, 2.8), rot, POST)
    m.box("metal", (x, y, z + 3.95), (3.6, 0.16, 2.5), rot, BLANK)      # panel
    m.box("metal_dark", (x, y, z + 2.68), (3.7, 0.10, 0.08), rot, POST)  # bottom rail
    m.box("metal_dark", (x, y, z + 5.22), (3.7, 0.10, 0.08), rot, POST)  # top rail
    if r.random() < .5:                    # a faint support strut behind (visible from the back)
        m.box("metal_dark", (x - 1.4 * ca, y - 1.4 * sa, z + 2.2), (0.10, 1.6, 0.10), rot, POST)


def _booth(m, x, y, away, r):
    """Parking entrance: small concrete booth + boom barrier towards the lot."""
    z = ground(x, y)
    ang = math.degrees(math.atan2(away[1], away[0]))
    m.box("concrete_panel", (x, y, z + 1.15), (1.7, 1.7, 2.3), 0.0, BOOTH)
    m.box("roof_bitumen", (x, y, z + 2.36), (2.05, 2.05, 0.12), 0.0, "#4a4d50")
    m.box("glass_shop", (x + .87 * math.cos(math.radians(ang + 90)), y + .87 * math.sin(math.radians(ang + 90)), z + 1.5),
          (0.9, 0.9, 0.8), 0.0, "#8fa3ab")   # window on the road side
    # barrier post 1.6 m into the lot, arm parallel to the road back to the booth
    px, py = x + 1.6 * math.cos(math.radians(ang)), y + 1.6 * math.sin(math.radians(ang))
    m.box("metal_dark", (px, py, z + 0.55), (0.24, 0.24, 1.1), 0.0, POST)
    mx, my = (px + x) / 2, (py + y) / 2
    m.box("metal", (mx, my, z + 1.02), (1.9, 0.10, 0.12), ang, ARM)
    for u in (-0.6, 0.1, 0.7):
        m.box("metal", (mx + u * math.cos(math.radians(ang)), my + u * math.sin(math.radians(ang)), z + 1.02),
              (0.32, 0.11, 0.13), ang, RED)


def build(cell, m, lod):
    r = rng(cell, "details")
    rl = _roads(cell)
    for p in D.points.get("billboard", ()):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        nr = _near_road(rl, x, y)
        if nr is None:
            continue
        _billboard(m, x, y, nr[3], r)
    for p in D.points.get("parking_entrance", ()):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        nr = _near_road(rl, x, y)
        if nr is None:
            continue
        # the OSM point sits in the lane; the booth stands on the yard beside it
        for (px, py), (bx, by) in (((2151.1, 490.6), (2154.0, 482.5)),
                                   ((2129.7, 487.0), (2129.7, 479.5)),
                                   ((2087.2, 491.2), (2079.0, 487.0))):
            if math.hypot(x - px, y - py) < 2.0:
                x, y = bx, by
                break
        away = (x - nr[1], y - nr[2])            # from road towards the lot
        _booth(m, x, y, away, r)


# ---- props -----------------------------------------------------------------

def _snap(paved, x, y):
    if paved is None or paved.is_empty:
        return x, y
    pt = Point(x, y)
    if paved.contains(pt):
        return x, y
    _, q = nearest_points(paved, pt)
    return q.x, q.y


def place(cell):
    S = surfaces(cell)
    pav = S.get("pavement")
    # tram stop by Pencho Slaveykov: two benches + a bin on the pavement
    tx, ty = 2126.3, 584.7
    for bx, by, rot in ((2127.5, 589.0, 118.0), (2130.5, 592.0, 118.0)):
        x, y = _snap(pav, bx, by)
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.13, rot, 1.0
    x, y = _snap(pav, 2128.0, 587.5)
    yield "furniture/bin_steel", x, y, ground(x, y) + 0.13, 30.0, 1.0
    # tower entrance plaza (pavement SW of the tower): benches + bins + a few bollards
    for bx, by, rot in ((2092.0, 507.0, 315.0), (2099.0, 516.0, 315.0), (2106.0, 524.0, 300.0)):
        x, y = _snap(pav, bx, by)
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.13, rot, 1.0
    for bx, by in ((2095.0, 512.0), (2090.0, 503.0)):
        x, y = _snap(pav, bx, by)
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.13, 0.0, 1.0