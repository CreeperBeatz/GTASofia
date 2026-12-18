"""c06_26 - the old quarter and the little park north of it.

  - "Криви огледала": the mirror installation the map names in the park,
    modelled as three tilted curved polished-steel panels
  - the info board "Птиците на София" and the park playground (swing + slide)
  - two small fenced kitchen gardens in front of the old houses on Богданци
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from shapely.geometry import Polygon


def _ccw(b):
    R = [tuple(p) for p in b["ring"]]
    a = sum(R[i][0] * R[(i + 1) % len(R)][1] - R[(i + 1) % len(R)][0] * R[i][1] for i in range(len(R)))
    return R, (1.0 if a > 0 else -1.0)


def _wall_pt(b, edge_i, at):
    R, s = _ccw(b)
    p, q = R[edge_i], R[(edge_i + 1) % len(R)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    return (p[0] + dx / L * at, p[1] + dy / L * at), (s * dy / L, -s * dx / L)


def _region(cell):
    from ks.data import locate
    reg = locate(cell)[0]
    if reg:
        D.use(reg)


# ---------------------------------------------------------------- the mirror installation
MIRROR = "#93a0a6"          # dull polished steel; "#dde2e5" read as white plastic in renders


def _mirror_panel(m, cx, cy, cz, a_out, r=1.9, half=0.95, h=2.3, tilt=.86, n=8):
    """One curved mirror: an arc of radius r around (cx,cy), standing h high,
    leaning in by `tilt` at the top. Drawn both sides 3 cm apart."""
    for sgn in (1.0, -1.0):
        rr = r + sgn * .015
        for i in range(n):
            t0 = -half + 2 * half * i / n
            t1 = -half + 2 * half * (i + 1) / n
            pts = []
            for t, rad, zz in ((t0, rr, cz), (t1, rr, cz), (t1, rr * tilt, cz + h), (t0, rr * tilt, cz + h)):
                a = a_out + t
                pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad, zz))
            m.quad("metal", pts[0], pts[1], pts[2], pts[3], color=MIRROR)
            m.quad("metal", pts[3], pts[2], pts[1], pts[0], color=MIRROR)


def _kitchen_garden(m, b, edge_i, side_off, along, w, r):
    """Small fenced plot in front of a house: posts and two wires, dirt inside"""
    p, n = _wall_pt(b, edge_i, along)
    cx, cy = p[0] + n[0] * side_off, p[1] + n[1] * side_off
    a = math.atan2(n[1], n[0]) + math.pi / 2          # along the wall
    ux, uy = math.cos(a), math.sin(a)
    vx, vy = n[0], n[1]
    corners = [(cx + ux * s * w / 2 + vx * t * side_off / 2, cy + uy * s * w / 2 + vy * t * side_off / 2)
               for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    # soil inside
    m.drape("soil", Polygon(corners), .09, 3.0)
    # posts + two wires around
    for i in range(4):
        p0, p1 = corners[i], corners[(i + 1) % 4]
        L = math.dist(p0, p1)
        npost = max(2, round(L / 2.2))
        for k in range(npost + 1):
            t = k / npost
            x = p0[0] + (p1[0] - p0[0]) * t
            y = p0[1] + (p1[1] - p0[1]) * t
            gz = float(ground(x, y)) + .06
            m.box("wood", (x, y, gz + .45), (.07, .07, .9), rot=math.degrees(a), color="#7d6a54")
        for hgt in (.45, .85):
            z0, z1 = float(ground(*p0)) + .06 + hgt, float(ground(*p1)) + .06 + hgt
            m.quad("metal_dark", (*p0, z0 + .01), (*p1, z1 + .01), (*p1, z1 - .01), (*p0, z0 - .01))
            m.quad("metal_dark", (*p1, z1 + .01), (*p0, z0 + .01), (*p0, z0 - .01), (*p1, z1 - .01))
    # a couple of rows of vegetables
    for k in range(r.randint(3, 5)):
        t = r.uniform(-.4, .4)
        x = cx + ux * t * w + r.uniform(-.8, .8)
        y = cy + uy * t * w + r.uniform(-.8, .8)
        m.box("hedge", (x, y, float(ground(x, y)) + .22), (r.uniform(.6, 1.4), r.uniform(.5, 1.0), .3),
              rot=r.uniform(0, 180), color="#7c8a5e")


def build(cell, m, lod):
    if lod > 0:
        return
    _region(cell)
    r = rng(cell, "park")

    # ---- "Криви огледала" at the point the map names
    cx, cy = -473.26, 3753.75
    cz = float(ground(cx, cy)) + .13
    for k, a in enumerate((20, 140, 260)):
        a = math.radians(a)
        _mirror_panel(m, cx + math.cos(a) * 1.1, cy + math.sin(a) * 1.1, cz,
                      a + math.pi + r.uniform(-.2, .2))

    # ---- kitchen gardens in front of the old houses
    for bid, edge, off, along, w in (
            ("w167325326", 1, 5.0, 9.0, 10.0),    # 15, toward the service road
            ("w167325346", 2, 5.0, 8.0, 9.0)):    # 17, toward Богданци
        b = D.by_id.get(bid)
        if b:
            _kitchen_garden(m, b, edge, off, along, w, rng(bid, "garden"))


def place(cell):
    _region(cell)
    from ks import roads as R
    from shapely.ops import nearest_points
    g = lambda x, y: float(ground(x, y)) + .06

    def ok(x, y):
        return not R.in_lane(x, y, .4)

    # the info board "Птиците на София", facing the nearest paved path
    bx, by = -494.83, 3750.21
    rot = 90.0
    try:
        sf = surfaces(cell)
        gpath = sf.get("path_paved")
        if gpath is not None:
            q = nearest_points(Point(bx, by), gpath)[1]
            rot = math.degrees(math.atan2(by - q.y, bx - q.x))     # +x of the board to the path
    except Exception:
        pass
    if ok(bx, by):
        yield "furniture/info_board", bx, by, g(bx, by), rot, 1.0

    # the mapped playground in the park: swing + slide
    for name, x, y, rot in (("furniture/swing", -460.2, 3774.0, 100), ("furniture/slide", -457.4, 3776.8, 280)):
        if ok(x, y):
            yield name, x, y, g(x, y), rot, 1.0