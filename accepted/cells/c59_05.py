"""c59_05 - the grass buffer south of the refinery works: the 1970s admin block
(w167326535) with its worn footpath, benches and flower beds, the big sorting hall
with a concrete apron on the service road, drums and pallets by the small sheds."""
import math
import numpy as np
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PX, PY = math.cos(math.radians(48)), math.sin(math.radians(48))

DRUMC = ["#7d5a40", "#6e7a72", "#8a8f8c", "#96897a", "#5f6d74", "#84705a"]


def _g(x, y):
    return float(ground(x, y))


def _trees(cell):
    return [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]


def _ok(cell, x, y, bpolys, trees, lane=True, tree_gap=2.0):
    """Free open ground: inside the cell, out of buildings, out of traffic lanes, clear of trunks."""
    b = cell_box(cell).bounds
    if not (b[0] + .6 <= x <= b[2] - .6 and b[1] + .6 <= y <= b[3] - .6):
        return False
    p = Point(x, y)
    if any(g.distance(p) < .4 for g in bpolys):
        return False
    if lane and R.in_lane(x, y):
        return False
    return all((x - tx) ** 2 + (y - ty) ** 2 > tree_gap ** 2 for tx, ty in trees)


def face_quad(m, mat, cx, cy, z0, z1, f, w, h, color=None, uv=None):
    """Vertical quad centred on (cx, cy) between z0..z1, facing the horizontal direction f=(fx, fy)."""
    fx, fy = f
    wx, wy = -fy, fx                                  # width axis: left of f
    a = (cx - wx * w / 2, cy - wy * w / 2, z0)
    b = (cx + wx * w / 2, cy + wy * w / 2, z0)
    c = (cx + wx * w / 2, cy + wy * w / 2, z0 + h)
    d = (cx - wx * w / 2, cy - wy * w / 2, z0 + h)
    m.quad(mat, a, b, c, d, color=color, uv=uv)


def _zsurf(x, y, sf):
    z = _g(x, y)
    for k in ("pavement", "path_paved", "cycleway", "steps"):
        if k in sf and sf[k].contains(Point(x, y)):
            return z + .13
    return z


def drum(m, x, y, r, z=None):
    m.revolve("metal", [(0, 0), (.285, 0), (.285, .86), (0, .86)], (x, y, _g(x, y) if z is None else z),
              8, r.choice(DRUMC))


def drum_stack(m, x, y, r, n=3):
    for i in range(n):
        drum(m, x + r.uniform(-.12, .12) * i, y + r.uniform(-.12, .12) * i, r, _g(x, y) + i * .86)


def pallet(m, x, y, rot, r):
    z = _g(x, y)
    m.box("wood", (x, y, z + .07), (1.2, .8, .14), rot=rot, color="#8a7452")
    if r.random() < .55:
        m.box("wood", (x, y, z + .28), (1.1, .75, .28), rot=rot + r.uniform(-8, 8), color=r.choice(["#9a8462", "#7c6a4e"]))


def wall_row(m, b, r, cell, bpolys, trees, kinds, target, off=3.2, step=5.5):
    """Junk along the outer wall of a building that faces `target` (an open point)."""
    Rg = np.array(b.ring)
    mid = (Rg + np.roll(Rg, -1, 0)) / 2
    t = np.asarray(target, float)
    i = int(np.argmin(np.hypot(mid[:, 0] - t[0], mid[:, 1] - t[1])))
    p, q = Rg[i], Rg[(i + 1) % len(Rg)]
    e = q - p; Ln = float(np.hypot(*e)); e /= Ln
    nrm = np.array([e[1], -e[0]])                       # ring is ccw: this points outwards
    if float(np.dot(nrm, t - mid[i])) < 0:
        nrm = -nrm
    rot = math.degrees(math.atan2(e[1], e[0]))
    n = max(2, int(Ln / step))
    for k in range(n):
        u = Ln * (k + .5) / n + r.uniform(-.8, .8)
        x, y = p + e * u + nrm * (off + r.uniform(-.5, .5))
        if not _ok(cell, x, y, bpolys, trees, lane=False):
            continue
        kind = kinds[k % len(kinds)]
        if kind == "drum":
            drum_stack(m, x, y, r, r.randint(1, 2))
        elif kind == "tyre":
            for i2 in range(r.randint(3, 5)):
                m.revolve("rubber", [(0, _g(x, y) + i2 * .23), (.44, _g(x, y) + i2 * .23),
                                     (.44, _g(x, y) + i2 * .23 + .23), (0, _g(x, y) + i2 * .23 + .23)],
                          (x + r.uniform(-.06, .06), y + r.uniform(-.06, .06), 0), 8, "#232527")
        elif kind == "pallet":
            pallet(m, x, y, rot + r.uniform(-10, 10), r)


def worn_path(m, pts, w=1.5):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape("gravel", g, dz=.09, step=3, color="#b5aea1")


def edge_facing(m, b, target):
    """The longest edge of building b whose midpoint is closest to point target; returns (p, q, outnormal)."""
    Rg = np.array(b.ring)
    d = np.roll(Rg, -1, 0) - Rg
    L = np.hypot(d[:, 0], d[:, 1])
    mid = (Rg + np.roll(Rg, -1, 0)) / 2
    t = np.asarray(target, float)
    # score: length weight, distance penalty
    best, bi = -1e18, None
    for i in range(len(Rg)):
        s = L[i] - 2.0 * float(np.hypot(*(mid[i] - t)))
        if s > best:
            best, bi = s, i
    p, q = Rg[bi], Rg[(bi + 1) % len(Rg)]
    e = q - p; Ln = float(np.hypot(*e)); e /= Ln
    nrm = np.array([e[1], -e[0]])                       # outward for ccw ring
    if float(np.dot(nrm, t - (p + q) / 2)) < 0:
        nrm = -nrm
    return p, q, nrm, math.degrees(math.atan2(e[1], e[0]))


def build(cell, m, lod):
    r = rng(cell, "works")
    bpolys = [b.poly() for b in D.buildings if b.cell == cell]
    trees = _trees(cell)
    by = {b.id: b for b in D.buildings if b.cell == cell}

    # the service road that clips this cell runs SW->NE around (10075,-538)->(10103,-494)
    road = LineString([(10075, -538), (10103, -494)])

    if lod > 0:                                        # far: only worn ground reads
        worn_path(m, [(10108, -494), (10128, -486), (10150, -474), (10172, -464)], 1.4)
        worn_path(m, [(10075, -538), (10088, -543), (10097, -546)], 1.4)
        return

    # ---- concrete apron along the hall (w167327003) edge that faces the service road
    if "w167327003" in by:
        p, q, nrm, rot = edge_facing(m, by["w167327003"], (10089, -516))
        L = float(np.hypot(*(q - p)))
        a1, a2 = p - nrm * .15, q - nrm * .15
        w = 7.0
        g = Polygon([a1, a2, a2 + nrm * w, a1 + nrm * w])
        m.drape("paving_slab", g, dz=.08, step=3, color="#b3aea2")
        # kerb strip on the outer edge, with two gaps where the path crosses
        k1, k2 = a1 + nrm * w, a2 + nrm * w
        m.sweep("kerb", [(-.12, .0), (-.12, .16), (.12, .16), (.12, .0)], [k1, k1 + (k2 - k1) * .38],
                z=lambda xs, ys: ground(xs, ys), closed=True, color="#a9a49a")
        m.sweep("kerb", [(-.12, .0), (-.12, .16), (.12, .16), (.12, .0)], [k1 + (k2 - k1) * .52, k2],
                z=lambda xs, ys: ground(xs, ys), closed=True, color="#a9a49a")

    # ---- worn paths: from the road to the admin block door and along the hall
    worn_path(m, [(10108, -494), (10128, -486), (10150, -474), (10172, -464)], 1.4)
    worn_path(m, [(10075, -538), (10088, -543), (10097, -546)], 1.4)
    worn_path(m, [(10150, -474), (10158, -492)], 1.2)

    # ---- flower beds + a bench in front of the 3-floor admin block (w167326535)
    office = by.get("w167326535")
    if office is not None:
        p, q, nrm, rot = edge_facing(m, office, (10150, -474))
        mid = (p + q) / 2
        for u in (-6.0, 4.0):
            cxy = mid + nrm * 5.0 + (q - p) / np.hypot(*(q - p)) * u
            if _ok(cell, cxy[0], cxy[1], bpolys, trees, lane=False, tree_gap=2.5):
                e = (q - p) / np.hypot(*(q - p))
                w2, d2 = 3.2, 1.4
                g = Polygon([cxy - e * w2 / 2 - nrm * d2 / 2, cxy + e * w2 / 2 - nrm * d2 / 2,
                             cxy + e * w2 / 2 + nrm * d2 / 2, cxy - e * w2 / 2 + nrm * d2 / 2])
                m.drape("soil", g, dz=.09, step=1.5, color="#6e5a44")
                m.sweep("kerb", [(-.1, .0), (-.1, .14), (.1, .14), (.1, .0)],
                        [cxy - e * w2 / 2, cxy + e * w2 / 2], z=lambda xs, ys: ground(xs, ys),
                        closed=True, color="#a9a49a")

    # ---- junk on the open faces of the small sheds and the workshop
    for bid, kinds, tgt in (("w167326810", ["drum", "pallet", "tyre", "pallet"], (10118, -568)),
                            ("w339369311", ["pallet", "drum", "pallet"], (10076, -492)),
                            ("w167326615", ["drum", "pallet", "tyre"], (10110, -420))):
        if bid in by:
            wall_row(m, by[bid], r, cell, bpolys, trees, kinds, tgt)

    # ---- transformer kiosk on a gravel pad in the open ground west of the admin block
    tx, ty = 10112., -462.
    if _ok(cell, tx, ty, bpolys, trees):
        m.drape("gravel", Polygon([(tx - 2, ty - 1.6), (tx + 2, ty - 1.6), (tx + 2, ty + 1.6), (tx - 2, ty + 1.6)]), dz=.09, step=2)
        zt = _g(tx, ty); c, s = PX, PY
        m.box("concrete", (tx, ty, zt + 1.15), (2.2, 1.5, 2.3), rot=48, color="#a8a49a")
        m.box("roof_bitumen", (tx, ty, zt + 2.36), (2.4, 1.7, .12), rot=48, color="#878c8d")
        face_quad(m, "metal", tx + c * 1.12, ty + s * 1.12, zt + .2, zt + 1.9, (c, s), 1.0, 1.7, "#6e7a72")
        a = (tx + c * 1.13, ty + s * 1.13, zt + 1.95)
        m.tri("sign", [a, (a[0] - s * .4, a[1] + c * .4, a[2]), (a[0] - s * .2, a[1] + c * .2, a[2] + .36)], None, "#d8b52a")


def place(cell):
    r = rng(cell, "props")
    sf = surfaces(cell)
    bpolys = [b.poly() for b in D.buildings if b.cell == cell]
    trees = _trees(cell)

    def ok(x, y, gap=2.2):
        return _ok(cell, x, y, bpolys, trees, tree_gap=gap)

    # work vans on the concrete apron by the sorting hall
    road = LineString([(10075, -538), (10103, -494)])
    d = np.array([road.interpolate(0).x, road.interpolate(0).y])
    e = road.interpolate(road.length); e = np.array([e.x, e.y])
    t = e - d; t /= np.hypot(*t)
    nrm = np.array([t[1], -t[0]])                       # SE side: between road and hall
    for k, model in enumerate(["vehicles/ducato", "vehicles/minivan", "vehicles/wagon"]):
        q = d + t * (6 + k * 7) + nrm * 5.8
        p = R.push_out(q[0], q[1]) or (q[0], q[1])
        if ok(*p, 2.6):
            yield model, p[0], p[1], _zsurf(*p, sf), math.degrees(math.atan2(t[1], t[0])) + r.uniform(-4, 4), 1.0

    # two concrete street lamps along the service road inside this cell
    for s in (8, 26):
        q = d + t * min(s, road.length) + nrm * 3.0
        if ok(q[0], q[1], 1.5):
            yield "lights/lamp_conc", q[0], q[1], _g(q[0], q[1]), math.degrees(math.atan2(-nrm[1], -nrm[0])), 1.0

    # bench on the worn path in front of the admin block
    bx, by_ = 10152., -473.
    if ok(bx, by_, 2.5):
        yield "furniture/bench", bx, by_, _zsurf(bx, by_, sf), 48, 1.0

    # one waste container by the workshop
    for (x, y, a) in ((10086, -536, 48), (10118, -478, 136)):
        if ok(x, y, 2.5):
            yield "furniture/container", x, y, _zsurf(x, y, sf), a, 1.0